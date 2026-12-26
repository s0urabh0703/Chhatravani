"""Loopback-only WSGI launcher. Requires a same-host TLS reverse proxy."""
import os


def server_options(env):
    if env.get('APP_ENV') != 'production':
        raise RuntimeError('Explicit APP_ENV=production required')
    if env.get('TLS_PROXY_READY') != 'yes':
        raise RuntimeError('Configure and verify the TLS reverse proxy first')
    return dict(host='127.0.0.1', port=8080, threads=4,
                connection_limit=100, channel_timeout=30,
                max_request_header_size=32768,
                max_request_body_size=8*1024*1024,
                expose_tracebacks=False, clear_untrusted_proxy_headers=True,
                trusted_proxy='127.0.0.1', trusted_proxy_count=1,
                trusted_proxy_headers={'x-forwarded-for', 'x-forwarded-proto'})


def validate_app(app):
    c = app.config
    if (c.get('APP_ENV') != 'production' or c.get('DEBUG') or c.get('TESTING')
            or not c.get('SESSION_COOKIE_SECURE') or not c.get('REMEMBER_COOKIE_SECURE')
            or not c.get('TRUSTED_HOSTS')):
        raise RuntimeError('Unsafe application configuration')


def main():
    # Check before importing the application or loading its database configuration.
    options = server_options(os.environ)
    from app import app
    validate_app(app)
    from waitress import serve
    serve(app, **options)


if __name__ == '__main__':
    main()
