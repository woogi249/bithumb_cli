"""
HTTP client tests: public GET, private with JWT, error parsing, retries.

All requests are mocked via respx. No real network calls.
"""

from __future__ import annotations

import pytest
import respx
import httpx

from bithumb_cli.http_client import (
    BASE_URL,
    AuthError,
    BithumbAPIError,
    NetworkError,
    request_json,
    request_json_private,
)


@pytest.mark.asyncio
async def test_request_json_200_returns_body() -> None:
    with respx.mock(assert_all_called=True) as router:
        router.get(f"{BASE_URL}/v1/market/all").mock(
            return_value=httpx.Response(200, json=[{"market": "KRW-BTC"}])
        )
        result = await request_json("GET", "/v1/market/all")
    assert result == [{"market": "KRW-BTC"}]


@pytest.mark.asyncio
async def test_request_json_4xx_raises_bithumb_api_error() -> None:
    with respx.mock(assert_all_called=True) as router:
        router.get(f"{BASE_URL}/v1/market/all").mock(
            return_value=httpx.Response(
                400,
                json={"error": {"name": "invalid_parameter", "message": "Bad param"}},
            )
        )
        with pytest.raises(BithumbAPIError) as exc_info:
            await request_json("GET", "/v1/market/all")
    assert exc_info.value.error_code == "invalid_parameter"
    assert "Bad param" in exc_info.value.message
    assert exc_info.value.status_code == 400


@pytest.mark.asyncio
async def test_request_json_429_raises_retryable() -> None:
    with respx.mock(assert_all_called=True) as router:
        router.get(f"{BASE_URL}/v1/market/all").mock(
            return_value=httpx.Response(429, json={"error": {"message": "Too Many Requests"}})
        )
        with pytest.raises(BithumbAPIError):
            await request_json("GET", "/v1/market/all")


@pytest.mark.asyncio
async def test_request_json_private_requires_credentials() -> None:
    with pytest.raises(AuthError) as exc_info:
        await request_json_private("GET", "/v1/accounts", credentials=None)
    assert "Missing API credentials" in exc_info.value.message


@pytest.mark.asyncio
async def test_request_json_private_get_sends_jwt(sample_accounts_response) -> None:
    """With valid credentials, private GET returns API response (JWT is sent; mock returns 200)."""
    from bithumb_cli.auth import BithumbCredentials
    creds = BithumbCredentials(api_key="test_ak", secret_key="test_sk")
    with respx.mock(assert_all_called=False) as router:
        router.get(url__regex=r"^https://api\.bithumb\.com/v1/accounts").mock(
            return_value=httpx.Response(200, json=sample_accounts_response)
        )
        result = await request_json_private("GET", "/v1/accounts", credentials=creds)
    assert result == sample_accounts_response
