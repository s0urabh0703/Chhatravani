"""Server-side owner login challenge verification."""
import json
import urllib.parse
import urllib.request
from flask import current_app, request, abort


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def verify_owner_challenge():
    if current_app.config.get("APP_ENV") != "production":
        return

    secret = current_app.config.get("TURNSTILE_SECRET_KEY")
    if not secret:
        abort(503)

    token = request.form.get("cf-turnstile-response", "")

    if not token or len(token) > 2048:
        abort(400, "Complete the security challenge and try again.")

    payload = urllib.parse.urlencode({
        "secret": secret,
        "response": token,
    }).encode("utf-8")

    req = urllib.request.Request(
        "https://challenges.cloudflare.com/turnstile/v0/siteverify",
        data=payload,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )

    try:
        opener = urllib.request.build_opener(NoRedirect())
        with opener.open(req, timeout=5) as response:
            raw = response.read(16385)

        if len(raw) > 16384:
            raise ValueError("Unexpected verification response")

        result = json.loads(raw)
        if not isinstance(result, dict):
            raise ValueError("Invalid verification response")

    except (OSError, ValueError):
        abort(503, "Security verification temporarily unavailable.")

    if (
        result.get("success") is not True
        or result.get("hostname") != "chhatravani.onrender.com"
        or result.get("action") != "owner_login"
    ):
        abort(400, "Security challenge expired or invalid. Reload and try again.")
