"""Private image storage; never serve legacy static files."""
import re
import io
from pathlib import Path
from uuid import uuid4
from PIL import Image
from flask import current_app, abort, send_file

KINDS = ('complaint_images', 'profile_photos', 'resolution_evidence')

def folder(kind):
    if kind not in KINDS: raise ValueError('Invalid storage kind')
    return Path(current_app.instance_path) / kind

def safe_path(kind, name):
    if not isinstance(name, str) or not re.fullmatch(r'[a-fA-F0-9]{32}\.(jpg|jpeg|png|webp)', name):
        raise ValueError('Invalid image name')
    path = folder(kind) / name
    if path.is_symlink() or path.parent.is_symlink(): raise ValueError('Unsafe path')
    return path

def clean_image(stream):
    stream.seek(0, 2)
    if stream.tell() > 5*1024*1024: raise ValueError('Image too large')
    stream.seek(0)
    with Image.open(stream, formats=('JPEG','PNG','WEBP')) as im:
        if im.format not in ('JPEG','PNG','WEBP') or im.width*im.height > 20000000 or getattr(im,'n_frames',1)!=1:
            raise ValueError('Unsupported image')
        im.load()
        with im.convert('RGB') as rgb:
            clean = Image.new('RGB', rgb.size)
            try:
                clean.paste(rgb)
            except Exception:
                clean.close()
                raise
            return clean

def save_image(stream, kind):
    with clean_image(stream) as clean:
        name = uuid4().hex + '.jpg'
        path = safe_path(kind,name)
        if current_app.config.get('STORAGE_BACKEND') == 'supabase':
            from utils.cloud_storage import request, RemoteObject
            bucket = kind.replace('_', '-')
            out = io.BytesIO()
            clean.save(out, 'JPEG', quality=85)
            data = out.getvalue()
            if len(data) > 5*1024*1024: raise ValueError('Encoded image too large')
            status, _ = request('POST', '/object/'+bucket+'/'+name, data, 'image/jpeg')
            if status not in (200,201): raise RuntimeError('Image upload failed')
            return name, RemoteObject(bucket,name)
        path.parent.mkdir(parents=True,exist_ok=True)
        created = False
        try:
            with path.open('xb') as out:
                created = True
                clean.save(out,'JPEG',quality=85)
        except Exception:
            if created:
                path.unlink(missing_ok=True)
            raise
    return name, path

def download(kind,name,attachment=True):
    try: path = safe_path(kind,name)
    except ValueError: abort(404)
    if current_app.config.get('STORAGE_BACKEND') == 'supabase':
        from utils.cloud_storage import request
        status, data = request('GET', '/object/authenticated/'+kind.replace('_','-')+'/'+name)
        if status != 200 or len(data)>5*1024*1024: abort(404 if status==404 else 503)
        response = send_file(io.BytesIO(data), mimetype='image/jpeg', as_attachment=attachment,
                             download_name='evidence.jpg' if attachment else 'profile.jpg', max_age=0)
        response.headers['Cache-Control'] = 'private, no-store'
        return response
    if not path.is_file(): abort(404)
    return send_file(path,as_attachment=attachment,download_name='evidence'+path.suffix if attachment else 'profile'+path.suffix,max_age=0)
