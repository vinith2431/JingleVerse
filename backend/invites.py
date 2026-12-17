import hashlib
import hmac
import re
import secrets


TOKEN_BYTES = 32
TOKEN_LENGTH = 43

TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_-]{43}")
DIGEST_PATTERN = re.compile(r"[0-9a-f]{64}")


def _hash_token(token: str) -> str:
    """Return the SHA-256 digest of an invitation token."""
    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def issue_invite() -> tuple[str, str]:
    """Generate a secure invitation token and its digest."""

    token = secrets.token_urlsafe(TOKEN_BYTES)
    digest = _hash_token(token)

    return token, digest


def verify_invite(
    token: str,
    digest: str,
) -> bool:
    """Verify a submitted token against its stored digest."""

    if not isinstance(token, str):
        return False

    if not isinstance(digest, str):
        return False

    if not TOKEN_PATTERN.fullmatch(token):
        return False

    if not DIGEST_PATTERN.fullmatch(digest):
        return False

    submitted_digest = _hash_token(token)

    return hmac.compare_digest(
        submitted_digest,
        digest,
    )
