"""Unit tests — JWTSecurity (no database required)."""
from datetime import timedelta
from uuid import uuid4

import pytest

from adapters.external.security import JWTSecurity
from domain.exceptions import InvalidToken

SECRET = "test-secret-key"
ALGORITHM = "HS256"


@pytest.fixture
def security() -> JWTSecurity:
    return JWTSecurity(
        secret=SECRET,
        algorithm=ALGORITHM,
        access_expire_minutes=30,
        refresh_expire_days=7,
    )


# ── Password hashing ──────────────────────────────────────────────────────────

def test_hash_password_returns_different_hash_each_time(security):
    h1 = security.hash_password("mypassword")
    h2 = security.hash_password("mypassword")
    assert h1 != h2  # bcrypt uses random salt


def test_verify_password_correct(security):
    hashed = security.hash_password("mypassword")
    assert security.verify_password("mypassword", hashed) is True


def test_verify_password_wrong(security):
    hashed = security.hash_password("mypassword")
    assert security.verify_password("wrongpassword", hashed) is False


# ── Access token ──────────────────────────────────────────────────────────────

def test_create_and_decode_access_token(security):
    user_id = uuid4()
    token = security.create_access_token(user_id)
    payload = security.decode_token(token)
    assert payload["sub"] == str(user_id)
    assert payload["type"] == "access"


def test_decode_token_raises_on_invalid_token(security):
    with pytest.raises(InvalidToken):
        security.decode_token("not.a.valid.token")


def test_decode_token_raises_on_wrong_secret(security):
    other = JWTSecurity(
        secret="different-secret",
        algorithm=ALGORITHM,
        access_expire_minutes=30,
        refresh_expire_days=7,
    )
    token = other.create_access_token(uuid4())
    with pytest.raises(InvalidToken):
        security.decode_token(token)


def test_decode_token_raises_when_type_is_not_access(security):
    """A refresh token (no 'type': 'access') must be rejected."""
    from jose import jwt
    from datetime import datetime, UTC

    payload = {
        "sub": str(uuid4()),
        "type": "refresh",
        "exp": datetime.now(UTC) + timedelta(days=7),
    }
    token = jwt.encode(payload, SECRET, algorithm=ALGORITHM)
    with pytest.raises(InvalidToken):
        security.decode_token(token)


# ── Refresh token ─────────────────────────────────────────────────────────────

def test_create_refresh_token_returns_tuple(security):
    user_id = uuid4()
    raw, token_hash, expires_at = security.create_refresh_token(user_id)
    assert isinstance(raw, str) and len(raw) > 10
    assert isinstance(token_hash, str) and len(token_hash) == 64  # sha256 hex
    assert expires_at is not None


def test_create_refresh_token_hash_is_sha256_of_raw(security):
    import hashlib
    user_id = uuid4()
    raw, token_hash, _ = security.create_refresh_token(user_id)
    expected = hashlib.sha256(raw.encode()).hexdigest()
    assert token_hash == expected


def test_create_refresh_tokens_are_unique(security):
    user_id = uuid4()
    raw1, _, _ = security.create_refresh_token(user_id)
    raw2, _, _ = security.create_refresh_token(user_id)
    assert raw1 != raw2
