"""Shared database-backed login throttling and session binding."""
import hashlib
import hmac
import time
import secrets
from flask import session, current_app, request, abort
from flask_login import login_user
from sqlalchemy import text
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db

DUMMY_HASH = generate_password_hash('not-a-real-account-password')

def fingerprint(user):
    payload = repr((user.id, user.password_hash, user.role, user.college_id, user.is_active_user, user.session_version))
    return hmac.new(current_app.secret_key.encode(), payload.encode(), hashlib.sha256).hexdigest()

def revoke_sessions(user):
    """Rotate within the caller transaction; never restore a prior version."""
    user.session_version = secrets.token_hex(32)

def authenticate(user, password):
    if not 1 <= len(password) <= 128:
        return False
    valid = check_password_hash(user.password_hash if user else DUMMY_HASH, password)
    return bool(user and valid)

def start_session(user):
    if not user.is_active:
        return False
    session.clear()
    if not login_user(user, remember=False):
        return False
    session['_remember'] = 'clear'
    session['cv_auth_binding'] = fingerprint(user)
    session['cv_auth_time'] = int(time.time())
    return True

def session_valid(user):
    stamp = session.get('cv_auth_time')
    binding = session.get('cv_auth_binding')
    return (isinstance(stamp, int) and 0 <= time.time()-stamp <= 8*3600
            and isinstance(binding, str) and hmac.compare_digest(binding, fingerprint(user)))


def login_buckets(endpoint, email, ip, shared_proxy=False):
    portal = endpoint or "unknown"

    if portal == "admin.login":
        return [
            ("owner:global", 20),
            ("owner:account", 8),
        ]

    keys = [(f"account:{email}", 8)]

    if shared_proxy:
        keys.append((f"portal:{portal}", 120))
    else:
        keys.append((f"ip:{ip}", 40))

    return keys


def throttle_login():
    # Never consume unverified forwarding headers.
    import os

    window = int(time.time()) // 900
    email = request.form.get("email", "").strip().lower()[:120]
    ip = request.remote_addr or "unknown"

    shared_proxy = (
        current_app.config.get("APP_ENV") == "production"
        and os.environ.get("RENDER") == "true"
    )

    keys = login_buckets(
        request.endpoint, email, ip, shared_proxy
    )

    blocked = False

    with db.engine.begin() as conn:
        for raw, limit in sorted(keys):
            key = hmac.new(
                current_app.secret_key.encode(),
                raw.encode(),
                hashlib.sha256
            ).hexdigest()

            conn.execute(text(
                "INSERT INTO login_attempts "
                "(bucket, window_id, attempts) "
                "VALUES (:k,:w,1) "
                "ON DUPLICATE KEY UPDATE "
                "attempts=LEAST(attempts+1,1000000)"
            ), {"k": key, "w": window})

            count = conn.execute(text(
                "SELECT attempts FROM login_attempts "
                "WHERE bucket=:k AND window_id=:w"
            ), {"k": key, "w": window}).scalar_one()

            blocked |= count > limit

        conn.execute(text(
            "DELETE FROM login_attempts "
            "WHERE window_id < :old LIMIT 1000"
        ), {"old": window-4})

    if blocked:
        abort(429)
