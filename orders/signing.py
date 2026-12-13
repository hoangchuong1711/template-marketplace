import base64
import json
import re
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured, ValidationError


def private_key():
    try:
        if settings.LICENSE_PRIVATE_KEY_BASE64:
            raw = base64.b64decode(settings.LICENSE_PRIVATE_KEY_BASE64, validate=True)
            key = Ed25519PrivateKey.from_private_bytes(raw)
        elif settings.LICENSE_PRIVATE_KEY_PATH:
            key = serialization.load_pem_private_key(Path(settings.LICENSE_PRIVATE_KEY_PATH).read_bytes(), password=None)
        else:
            raise ValueError('missing key')
        if not isinstance(key, Ed25519PrivateKey) or not settings.LICENSE_KEY_ID:
            raise ValueError('invalid key configuration')
        return key
    except (OSError, ValueError, TypeError) as exc:
        raise ImproperlyConfigured('Chưa cấu hình khóa ký license Ed25519 hợp lệ.') from exc


def canonical(payload):
    return json.dumps(payload, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('utf-8')


def license_payload(license):
    return {'schema': 1, 'key_id': license.signing_key_id, 'license': str(license.key),
            'product_id': license.order_item.product_id, 'version_id': license.order_item.version_id,
            'issued_at': license.issued_at.isoformat(), 'domain': license.domain or None}


def sign_license(license):
    license.signing_key_id = settings.LICENSE_KEY_ID
    license.payload = license_payload(license)
    license.signature = base64.b64encode(private_key().sign(canonical(license.payload))).decode('ascii')
    license.save(update_fields=['signing_key_id', 'payload', 'signature'])


def signature_valid(license):
    if license.signing_key_id != settings.LICENSE_KEY_ID or license.payload != license_payload(license):
        return False
    try:
        private_key().public_key().verify(base64.b64decode(license.signature, validate=True), canonical(license.payload))
        return True
    except (ValueError, InvalidSignature):
        return False


def normalize_domain(value):
    value = value.strip().lower()
    if not value or any(char in value for char in '/:@?#\\'):
        raise ValidationError('Chỉ nhập hostname, ví dụ example.com hoặc localhost.')
    try:
        domain = value.encode('idna').decode('ascii')
    except UnicodeError as exc:
        raise ValidationError('Domain không hợp lệ.') from exc
    labels = domain.split('.')
    if len(domain) > 253 or any(not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', label) for label in labels):
        raise ValidationError('Domain không hợp lệ.')
    return domain
