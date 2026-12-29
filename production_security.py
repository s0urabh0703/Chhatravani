"""Fail-closed production policy. No proxy headers are trusted here."""
import os
import re
import base64
import binascii


def configure_security(config, env=None):
    env = os.environ if env is None else env
    mode = env.get('APP_ENV', 'development')
    if mode not in ('development', 'production'):
        raise RuntimeError('APP_ENV must be development or production')
    config['APP_ENV'] = mode
    if mode == 'development':
        return
    if config.get('DEBUG') or config.get('TESTING') or env.get('FLASK_DEBUG', '0').lower() not in ('0', 'false', ''):
        raise RuntimeError('Production forbids debug and testing')
    key = config.get('SECRET_KEY')
    if not isinstance(key, str) or not re.fullmatch(r'[0-9a-fA-F]{64}', key) or len(set(key.lower())) < 12:
        raise RuntimeError('Production SECRET_KEY must be generated with secrets.token_hex(32)')
    url = config['SQLALCHEMY_DATABASE_URI']
    if url.drivername != 'mysql+mysqlconnector' or not (
        url.username == 'chhatravani_app'
        or (
            url.username == 'T5AJFaQ1FWQNFn3.chhatravani_app'
            and url.host == 'gateway01.ap-southeast-1.prod.aws.tidbcloud.com'
            and url.port == 4000
            and config.get('DB_TLS') is True
        )
    ) or not url.password or url.database != 'chhatravani':
        raise RuntimeError('Production requires the restricted application database account')
    if url.host not in (
        '127.0.0.1',
        'localhost',
        '::1',
        'gateway01.ap-southeast-1.prod.aws.tidbcloud.com',
    ):
        raise RuntimeError('Unapproved production database host')

    if env.get('RENDER') == 'true' and url.host != 'gateway01.ap-southeast-1.prod.aws.tidbcloud.com':
        raise RuntimeError('Render requires the approved cloud database')

    if url.host == 'gateway01.ap-southeast-1.prod.aws.tidbcloud.com':
        if url.username != 'T5AJFaQ1FWQNFn3.chhatravani_app':
            raise RuntimeError('Invalid cloud database account')

        args = config.get('SQLALCHEMY_ENGINE_OPTIONS', {}).get('connect_args', {})

        if (
            config.get('DB_TLS') is not True
            or args.get('ssl_disabled') is not False
            or args.get('ssl_verify_cert') is not True
            or args.get('ssl_verify_identity') is not True
            or not args.get('ssl_ca')
        ):
            raise RuntimeError('Cloud database requires verified TLS')

        if config.get('STORAGE_BACKEND') != 'supabase':
            raise RuntimeError('Cloud deployment requires private cloud storage')

    site_key = env.get('TURNSTILE_SITE_KEY', '').strip()
    secret_key = env.get('TURNSTILE_SECRET_KEY', '').strip()

    if not site_key or not secret_key:
        raise RuntimeError('Production requires owner Turnstile credentials')

    config['TURNSTILE_SITE_KEY'] = site_key
    config['TURNSTILE_SECRET_KEY'] = secret_key

    secret = env.get('ADMIN_TOTP_SECRET', '')
    try:
        decoded = base64.b32decode(secret.upper() + '=' * (-len(secret) % 8))
        if len(decoded) < 20 or len(set(decoded)) < 10:
            raise ValueError()
    except (ValueError, binascii.Error):
        raise RuntimeError('Production requires a valid owner MFA secret') from None
    hosts = [h.strip().lower() for h in env.get('TRUSTED_HOSTS', '').split(',')]
    pattern = r'(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z](?:[a-z0-9-]{0,61}[a-z0-9])?'
    if not all(re.fullmatch(pattern, h) and not h.endswith(('.localhost', '.local', '.test', '.invalid', '.example')) for h in hosts):
        raise RuntimeError('Production requires explicit DNS hostnames in TRUSTED_HOSTS')
    config.update(DEBUG=False, TESTING=False, SESSION_COOKIE_SECURE=True,
                  REMEMBER_COOKIE_SECURE=True, TRUSTED_HOSTS=hosts,
                  PREFERRED_URL_SCHEME='https')
