import hashlib
import os
import secrets
import time
import base64
import click
from flask import Blueprint, abort, current_app, render_template, request, session, redirect, url_for
from flask_login import current_user, logout_user
from sqlalchemy import text
from extensions import db
from models import User, College, Complaint, ManagementProfile
from utils.login_security import authenticate, start_session
from utils.admin_mfa import decode_secret, matching_step

admin = Blueprint('admin', __name__, url_prefix='/owner')
OWNER = 'admin@chhatravani.in'


def configured_secret():
    value = os.environ.get('ADMIN_TOTP_SECRET', '')
    try:
        decode_secret(value)
    except ValueError:
        abort(503, 'Administrator MFA is not configured.')
    return value


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


@admin.before_request
def protect_admin():
    if not request.is_secure and not (request.remote_addr in ('127.0.0.1', '::1') and not current_app.config['SESSION_COOKIE_SECURE']):
        abort(403)
    if request.endpoint == 'admin.login':
        return
    if not current_user.is_authenticated:
        return redirect(url_for('admin.login'))
    if current_user.role != 'system_admin' or current_user.email != OWNER:
        abort(403)
    token = session.get('admin_token')
    if not isinstance(token, str):
        abort(403)
    now = int(time.time())
    with db.engine.begin() as conn:
        result = conn.execute(text('UPDATE admin_session SET last_seen=:now WHERE owner_id=:id AND token_hash=:token AND secret_hash=:secret AND last_seen>=:idle AND expires_at>:now'), dict(now=now,id=current_user.id,token=digest(token),secret=digest(configured_secret()),idle=now-900))
        valid = result.rowcount == 1
    if not valid:
        logout_user(); session.clear(); session['_remember']='clear'
        return redirect(url_for('admin.login'))


@admin.route('/login', methods=['GET','POST'])
def login():
    error = None
    if request.method == 'POST':
        secret = configured_secret()
        email = request.form.get('email','').strip().lower()
        password = request.form.get('password','')
        user = User.query.filter_by(email=OWNER,role='system_admin',is_active_user=True).first() if email == OWNER else None
        valid = authenticate(user,password)
        step = matching_step(secret,request.form.get('otp',''),time.time())
        if valid and step is not None:
            token = secrets.token_urlsafe(32)
            now = int(time.time())
            with db.engine.begin() as conn:
                conn.execute(text('INSERT IGNORE INTO admin_session (owner_id,last_step,last_seen,expires_at,token_hash,secret_hash) VALUES (:id,-1,0,0,\'\',\'\')'),dict(id=user.id))
                result = conn.execute(text('UPDATE admin_session SET last_step=:step,last_seen=:now,expires_at=:expiry,token_hash=:token,secret_hash=:secret WHERE owner_id=:id AND last_step<:step'),dict(step=step,now=now,expiry=now+28800,token=digest(token),secret=digest(secret),id=user.id))
                accepted = result.rowcount == 1
            if accepted and start_session(user):
                session['admin_token']=token
                return redirect(url_for('admin.dashboard'))
        error = 'Invalid credentials or expired authentication code.'
    return render_template('admin/login.html',error=error), (401 if error else 200)


@admin.get('/dashboard')
def dashboard():
    counts = [('Institutions',College.query.filter_by(is_archived=False).count()),('Students',User.query.filter_by(role='student').filter((User.college_id.is_(None)) | User.college.has(is_archived=False)).count()),('Complaints',Complaint.query.filter(Complaint.college.has(is_archived=False)).count()),('Verified institutions',College.query.filter_by(verification_status='Verified',is_active=True,is_archived=False).count()),('Pending college requests',College.query.filter_by(data_source='User submitted',verification_status='Pending',is_archived=False).count()),('Pending management',ManagementProfile.query.filter_by(verification_status='Pending').filter(ManagementProfile.user.has(User.college.has(is_archived=False))).count())]
    return render_template('admin/dashboard.html',counts=counts)


@admin.post('/logout')
def logout():
    with db.engine.begin() as conn:
        conn.execute(text('UPDATE admin_session SET token_hash=\'\',expires_at=0 WHERE owner_id=:id AND token_hash=:token'),dict(id=current_user.id,token=digest(session['admin_token'])))
    logout_user(); session.clear(); session['_remember']='clear'
    return redirect(url_for('admin.login'))


def register_admin_commands(app):
    @app.cli.command('generate-admin-mfa')
    def generate_admin_mfa():
        from utils.management_commands import require_admin
        user = require_admin()
        if user.email != OWNER:
            raise click.ClickException('Not the configured owner.')
        if os.environ.get('ADMIN_TOTP_SECRET'):
            raise click.ClickException('MFA already configured. Use owner-controlled recovery.')
        click.echo(base64.b32encode(secrets.token_bytes(20)).decode())

# Register owner records on the same protected blueprint.
from routes import admin_records
from routes import admin_complaints
