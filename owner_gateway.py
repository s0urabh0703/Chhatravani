"""Retire legacy owner URLs; authentication remains on the owner blueprint."""
from flask import request, abort


def install_owner_gateway(app, env=None):
    @app.before_request
    def block_legacy_owner_urls():
        path = request.path.casefold()

        if path == "/admin" or path.startswith("/admin/"):
            abort(404)
