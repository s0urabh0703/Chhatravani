"""Render WSGI launcher."""
import os

from serve_production import validate_app


def main():
    if os.environ.get("APP_ENV") != "production":
        raise RuntimeError("Production mode required")

    if os.environ.get("RENDER") != "true":
        raise RuntimeError("Render environment required")

    if os.environ.get("RENDER_PROXY_VERIFIED") != "yes":
        raise RuntimeError("Render proxy verification required")

    port = int(os.environ["PORT"])

    if not 1 <= port <= 65535:
        raise RuntimeError("Invalid port")

    from app import app
    from waitress import serve

    validate_app(app)

    serve(
        app,
        host="0.0.0.0",
        port=port,
        threads=2,
        connection_limit=50,
        channel_timeout=30,
        max_request_header_size=32768,
        max_request_body_size=8*1024*1024,
        expose_tracebacks=False,
        clear_untrusted_proxy_headers=True,
        trusted_proxy="127.0.0.1",
        trusted_proxy_count=1,
        trusted_proxy_headers={"x-forwarded-proto"}
    )


if __name__ == "__main__":
    main()

