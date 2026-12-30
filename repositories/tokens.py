import base64
import binascii
import hashlib
import hmac
import re
import secrets

from .models import AccessToken

TOKEN_FORMAT = re.compile(r"[0-9a-f]{16}\.[A-Za-z0-9_-]{43}")


def token_digest(secret):
    return hashlib.sha256(secret.encode("ascii")).hexdigest()


def issue_token(owner, label):
    secret = f"{secrets.token_hex(8)}.{secrets.token_urlsafe(32)}"
    AccessToken.objects.create(owner=owner, label=label, prefix=secret[:16], digest=token_digest(secret))
    return secret


def token_owner(header):
    scheme, _, encoded = header.partition(" ")
    if scheme.lower() != "basic" or len(encoded) > 512:
        return None
    try:
        value = base64.b64decode(encoded, validate=True).decode("ascii")
    except (ValueError, binascii.Error):
        return None
    username, separator, secret = value.partition(":")
    if not separator or not TOKEN_FORMAT.fullmatch(secret):
        return None
    token = AccessToken.objects.select_related("owner").filter(
        prefix=secret[:16], owner__username=username.lower(), owner__is_active=True,
    ).first()
    stored_digest = token.digest if token else "0" * 64
    if hmac.compare_digest(stored_digest, token_digest(secret)) and token:
        return token.owner
    return None
