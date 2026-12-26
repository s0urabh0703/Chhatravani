"""Server-only private Supabase object transport."""
import json
import re
import urllib.request
import urllib.error
from flask import current_app

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def request(method, path, data=None, mime=None):
    c = current_app.config
    url = c['SUPABASE_URL']
    key = c['SUPABASE_SECRET_KEY']
    if not re.fullmatch(r'https://[a-z0-9]+\.supabase\.co', url) or not key.startswith('sb_secret_'):
        raise RuntimeError('Invalid storage configuration')
    headers = {'apikey': key, 'Cache-Control': 'no-store'}
    if mime: headers['Content-Type'] = mime
    if method == 'POST': headers['x-upsert'] = 'false'
    req = urllib.request.Request(url+'/storage/v1'+path, data=data, headers=headers, method=method)
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=30) as r:
            return r.status, r.read(5*1024*1024+1)
    except urllib.error.HTTPError as e:
        with e: return e.code, b''
    except (OSError, urllib.error.URLError):
        raise RuntimeError('Storage unavailable') from None

class RemoteObject:
    def __init__(self, bucket, name):
        self.bucket, self.name = bucket, name
    def unlink(self, missing_ok=False):
        status, _ = request('DELETE', '/object/'+self.bucket, json.dumps({'prefixes':[self.name]}).encode(), 'application/json')
        if status not in (200,204):
            current_app.logger.error('Private storage cleanup failed')
            if not missing_ok: raise RuntimeError('Storage cleanup failed')
