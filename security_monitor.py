"""Bounded, privacy-minimized HTTP security telemetry, single-process writer."""
import json
import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path
from datetime import datetime, timezone

LOGIN_ENDPOINTS = frozenset(('auth.student_login', 'management.login', 'authority.login', 'admin.login'))
STATUS_EVENTS = {400:'bad_request', 401:'authentication_required', 403:'access_denied', 405:'method_denied', 413:'request_too_large', 429:'rate_limited'}


def classify(status, endpoint, method, admin_path=False, insecure=False):
    if status >= 500:
        return 'server_error'
    if insecure and status == 400:
        return 'insecure_request_rejected'
    if admin_path and status == 404:
        return 'admin_not_found_or_gateway_denied'
    if endpoint in LOGIN_ENDPOINTS and method == 'POST' and status == 401:
        return 'login_rejected'
    return STATUS_EVENTS.get(status)


def record(event, status=None):
    # Callers supply only fixed event names, never request data.
    allowed = set(STATUS_EVENTS.values()) | {'server_error','insecure_request_rejected','admin_not_found_or_gateway_denied','login_rejected','monitor_started'}
    if event not in allowed:
        raise ValueError('Unknown security event')
    return json.dumps({'utc':datetime.now(timezone.utc).isoformat(), 'event':event, 'status':status}, separators=(',', ':'))


def install_security_monitor(app):
    from flask import request
    if app.config.get('APP_ENV') != 'production':
        return
    directory = Path(app.instance_path) / 'security_logs'
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    handler = RotatingFileHandler(directory / 'security.jsonl', maxBytes=2*1024*1024, backupCount=4, encoding='utf-8')
    logger = logging.Logger('chhatravani.security', logging.INFO)
    logger.propagate = False
    logger.addHandler(handler)

    if os.environ.get('RENDER') == 'true':
        console = logging.StreamHandler()
        console.setFormatter(logging.Formatter('%(message)s'))
        logger.addHandler(console)
    app.extensions['security_monitor'] = logger
    logger.info(record('monitor_started'))

    @app.after_request
    def monitor_response(response):
        path = request.path.casefold()
        event = classify(response.status_code, request.endpoint, request.method,
                         (path == '/admin' or path.startswith('/admin/') or path == '/owner' or path.startswith('/owner/')),
                         not request.is_secure)
        if event:
            logger.info(record(event, response.status_code))
        return response
