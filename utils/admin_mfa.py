"""RFC 6238 TOTP (SHA-1, six digits, 30-second period)."""
import base64
import hashlib
import hmac
import re
import struct


def decode_secret(value):
    if not re.fullmatch(r'[A-Z2-7]{32}', value or ''):
        raise ValueError('Expected a 32-character Base32 secret')
    return base64.b32decode(value)


def code_at(secret, step):
    digest = hmac.new(decode_secret(secret), struct.pack('>Q', step), hashlib.sha1).digest()
    offset = digest[-1] & 15
    return f'{(struct.unpack(">I", digest[offset:offset+4])[0] & 0x7fffffff) % 1000000:06d}'


def matching_step(secret, code, now):
    if not re.fullmatch(r'[0-9]{6}', code or ''):
        return None
    step = int(now) // 30
    for candidate in (step, step-1, step+1):
        if candidate >= 0 and hmac.compare_digest(code_at(secret, candidate), code):
            return candidate
    return None
