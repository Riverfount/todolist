"""Integration tests — /api/v1/auth/*"""
import pytest

from application.schemas.schemas import TokenOutput
from domain.exceptions import InvalidCredentials, RefreshTokenNotFound


def _token_output() -> TokenOutput:
    return TokenOutput(access_token="access.token", refresh_token="raw_refresh")


# ── POST /api/v1/auth/login ───────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_login_returns_200_with_tokens(client, uc):
    uc.login.execute.return_value = _token_output()

    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "s3cur3P@ss"},
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["access_token"] == "access.token"
    assert body["refresh_token"] == "raw_refresh"
    assert body["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_returns_401_on_invalid_credentials(client, uc):
    uc.login.execute.side_effect = InvalidCredentials()

    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "wrong"},
    )

    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_login_returns_422_when_body_missing(client, uc):
    resp = await client.post("/api/v1/auth/login", json={})

    assert resp.status_code == 422
    uc.login.execute.assert_not_called()


# ── POST /api/v1/auth/refresh ─────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_refresh_returns_200_with_new_tokens(client, uc):
    uc.refresh_tokens.execute.return_value = _token_output()

    resp = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": "old_raw_token"},
    )

    assert resp.status_code == 200
    assert resp.json()["access_token"] == "access.token"


@pytest.mark.asyncio
async def test_refresh_returns_401_when_token_not_found(client, uc):
    uc.refresh_tokens.execute.side_effect = RefreshTokenNotFound()

    resp = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": "invalid"},
    )

    assert resp.status_code == 401


# ── POST /api/v1/auth/logout ──────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_logout_returns_204(client, uc):
    uc.logout.execute.return_value = None

    resp = await client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": "some_token"},
    )

    assert resp.status_code == 204
    uc.logout.execute.assert_called_once()


@pytest.mark.asyncio
async def test_logout_returns_401_when_token_not_found(client, uc):
    uc.logout.execute.side_effect = RefreshTokenNotFound()

    resp = await client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": "ghost"},
    )

    assert resp.status_code == 401
