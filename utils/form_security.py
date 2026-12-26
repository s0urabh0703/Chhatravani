import secrets, hmac
from flask import session, request, abort

def form_token():
    if 'registration_csrf' not in session: session['registration_csrf'] = secrets.token_hex(32)
    return session['registration_csrf']

def check_form():
    expected = session.get('registration_csrf','')
    supplied = request.form.get('csrf_token','')
    if not expected or not hmac.compare_digest(expected.encode(), supplied.encode()): abort(400)
