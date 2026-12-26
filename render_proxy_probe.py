import os
import json
from waitress import serve

def probe(environ, start_response):
    result = {
        "scheme": environ.get("wsgi.url_scheme"),
        "forwarded_proto": environ.get("HTTP_X_FORWARDED_PROTO"),
        "forwarded_for": environ.get("HTTP_X_FORWARDED_FOR"),
        "remote_addr": environ.get("REMOTE_ADDR")
    }

    print(json.dumps(result), flush=True)

    start_response("200 OK", [
        ("Content-Type", "text/plain"),
        ("Cache-Control", "no-store")
    ])
    return [b"Proxy diagnostic active"]

if __name__ == "__main__":
    serve(
        probe,
        host="0.0.0.0",
        port=int(os.environ["PORT"]),
        clear_untrusted_proxy_headers=False,
        threads=2
    )
