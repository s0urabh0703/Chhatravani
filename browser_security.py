"""Browser policy; report-only CSP until portal compatibility is verified."""
CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self'; "
       "object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'")
BASELINE = "object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'"

def apply_browser_security(headers, *, production, secure, static=False):
    headers['X-Content-Type-Options'] = 'nosniff'
    headers['X-Frame-Options'] = 'DENY'
    headers['Referrer-Policy'] = 'same-origin'
    headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
    from flask import has_request_context, request

    policy = CSP
    if has_request_context() and request.endpoint == 'admin.login' and production:
        policy = policy.replace(
            "script-src 'self';",
            "script-src 'self' https://challenges.cloudflare.com;"
        )
        policy += "; frame-src https://challenges.cloudflare.com"

    headers['Content-Security-Policy'] = policy
    headers['Content-Security-Policy-Report-Only'] = policy
    if not static:
        headers['Cache-Control'] = 'private, no-store'
    if production and secure:
        headers['Strict-Transport-Security'] = 'max-age=31536000'
    return headers
