import json

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings


def _fernet():
    if not settings.FIELD_ENCRYPTION_KEY:
        raise ValueError("FIELD_ENCRYPTION_KEY is not configured")
    return Fernet(settings.FIELD_ENCRYPTION_KEY.encode())


def encrypt_dict(value):
    return _fernet().encrypt(json.dumps(value).encode()).decode()


def decrypt_dict(value):
    if not value:
        return {}
    try:
        return json.loads(_fernet().decrypt(value.encode()).decode())
    except (InvalidToken, json.JSONDecodeError) as exc:
        raise ValueError("Stored integration credentials cannot be decrypted") from exc
