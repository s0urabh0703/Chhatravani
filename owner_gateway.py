"""Additional owner access gate; never replaces password or MFA."""
import os
import re
import hmac
import ipaddress
from flask import request, abort


def gateway_policy(env):
    token = env.get('OWNER_GATEWAY_TOKEN', '')
    if not re.fullmatch(r'[0-9a-f]{64}', token) or len(set(token)) < 12:
        raise RuntimeError('Production requires a generated OWNER_GATEWAY_TOKEN')
    raw = env.get('OWNER_ALLOWED_NETWORKS', '')
    try:
        networks = tuple(ipaddress.ip_network(x.strip(), strict=True) for x in raw.split(',')) if raw.strip() else ()
        if any(n.prefixlen == 0 for n in networks):
            raise ValueError()
    except ValueError:
        raise RuntimeError('Invalid OWNER_ALLOWED_NETWORKS') from None
    return token, networks


def install_owner_gateway(app, env=None):
    if app.config['APP_ENV'] != 'production':
        return
    env = os.environ if env is None else env
    token, networks = gateway_policy(env)

    if env.get('RENDER') == 'true' and networks:
        raise RuntimeError(
            'Owner network restrictions require verified client IP addresses'
        )

    @app.before_request
    def require_owner_gateway():
        path = request.path.casefold()
        if request.blueprint != 'admin' and path != '/admin' and not path.startswith('/admin/'):
            return
        supplied = request.headers.get('X-Owner-Gateway', '')
        if not request.is_secure or not re.fullmatch(r'[0-9a-f]{64}', supplied) or not hmac.compare_digest(token, supplied):
            abort(404)
        if networks:
            try:
                address = ipaddress.ip_address(request.remote_addr)
            except ValueError:
                abort(404)
            if not any(address in n for n in networks):
                abort(404)
