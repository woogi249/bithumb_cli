"""
HTTP client for Bithumb API v2.1.5: async httpx with tenacity backoff and standardized errors.

- Base URL: https://api.bithumb.com
- Retries on 429 and 5xx with exponential backoff.
- Private API: request_json_private with JWT (access_key, nonce, timestamp, query_hash SHA512).
- Error response format: { "error": { "message": "...", "name": "code" } }.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import httpx
from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

BASE_URL = "https://api.bithumb.com"


class BithumbAPIError(Exception):
    """
    Base exception for Bithumb API failures.

    Attributes:
        error_code: Machine-friendly code (e.g. HTTP_429, jwt_verification).
        message: Human-readable message.
        status_code: HTTP status if applicable.
        details: Extra context (e.g. response body).
        exit_code: Recommended process exit code (1=general, 2=network, 3=auth).
    """

    def __init__(
        self,
        error_code: str,
        message: str,
        *,
        status_code: Optional[int] = None,
        details: Optional[Dict[str, Any]] = None,
        exit_code: int = 1,
    ) -> None:
        super().__init__(message)
        self.error_code = error_code
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        self.exit_code = exit_code

    def to_dict(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {"error_code": self.error_code, "message": self.message}
        if self.status_code is not None:
            out["status_code"] = self.status_code
        if self.details:
            out["details"] = self.details
        return out


class NetworkError(BithumbAPIError):
    """Network or timeout failure; exit_code 2."""

    def __init__(self, message: str, *, details: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(
            error_code="NETWORK_ERROR",
            message=message,
            status_code=None,
            details=details,
            exit_code=2,
        )


class AuthError(BithumbAPIError):
    """Authentication or JWT error; exit_code 3."""

    def __init__(
        self,
        message: str,
        *,
        status_code: Optional[int] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            error_code="AUTH_ERROR",
            message=message,
            status_code=status_code,
            details=details,
            exit_code=3,
        )


class RetryableBithumbError(BithumbAPIError):
    """Transient error (429, 5xx) that tenacity will retry."""

    pass


def _parse_error_body(response: httpx.Response) -> tuple[str, str]:
    """Extract error code and message from Bithumb error body. Returns (error_code, message)."""
    try:
        data = response.json()
    except json.JSONDecodeError:
        return f"HTTP_{response.status_code}", response.text or "Non-success response"
    err = data.get("error") if isinstance(data, dict) else None
    if isinstance(err, dict):
        name = err.get("name") or "unknown"
        msg = err.get("message") or str(err)
        return name, msg
    return f"HTTP_{response.status_code}", str(data)


async def _do_request(
    method: str,
    path: str,
    *,
    params: Optional[Dict[str, Any]] = None,
    headers: Optional[Dict[str, str]] = None,
    json_body: Optional[Dict[str, Any]] = None,
    timeout: float = 10.0,
) -> Any:
    """Single HTTP request; raises RetryableBithumbError, BithumbAPIError, or NetworkError."""
    url = f"{BASE_URL}{path}"
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            if json_body is not None:
                response = await client.request(
                    method=method.upper(),
                    url=url,
                    headers=headers,
                    json=json_body,
                )
            else:
                response = await client.request(
                    method=method.upper(),
                    url=url,
                    params=params,
                    headers=headers,
                )
    except httpx.RequestError as exc:
        raise NetworkError(
            message=f"Network error: {exc.request.url!s}",
            details={"reason": str(exc)},
        ) from exc

    if response.status_code in (429, 500, 502, 503, 504):
        try:
            body = response.json()
        except json.JSONDecodeError:
            body = {"raw": response.text}
        raise RetryableBithumbError(
            error_code=f"HTTP_{response.status_code}",
            message="Transient error from Bithumb API (retryable).",
            status_code=response.status_code,
            details={"body": body},
        )

    if not (200 <= response.status_code < 300):
        err_code, err_msg = _parse_error_body(response)
        try:
            body = response.json()
        except json.JSONDecodeError:
            body = {"raw": response.text}
        raise BithumbAPIError(
            error_code=err_code,
            message=err_msg,
            status_code=response.status_code,
            details={"body": body},
        )

    try:
        return response.json()
    except json.JSONDecodeError as exc:
        raise BithumbAPIError(
            error_code="INVALID_JSON",
            message="Invalid JSON in Bithumb response.",
            status_code=response.status_code,
            details={"raw": response.text},
        ) from exc


async def request_json(
    method: str,
    path: str,
    *,
    params: Optional[Dict[str, Any]] = None,
    headers: Optional[Dict[str, str]] = None,
    timeout: float = 10.0,
) -> Any:
    """
    Perform JSON request to Bithumb public API with exponential backoff on 429 and 5xx.

    Raises NetworkError or BithumbAPIError with structured to_dict().
    """
    async for attempt in AsyncRetrying(
        retry=retry_if_exception_type(RetryableBithumbError),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=5),
        stop=stop_after_attempt(5),
        reraise=True,
    ):
        with attempt:
            return await _do_request(
                method=method,
                path=path,
                params=params,
                headers=headers,
                timeout=timeout,
            )
    return None  # unreachable


def _compute_query_hash_for_get(params: Optional[Dict[str, Any]]) -> str:
    """Compute SHA512 hex digest of query string for GET (Bithumb v2.1.5 private API)."""
    if not params:
        return hashlib.sha512(b"").hexdigest()
    qs = urlencode(sorted(params.items()))
    return hashlib.sha512(qs.encode()).hexdigest()


def _compute_query_hash_for_body(json_body: Optional[Dict[str, Any]]) -> str:
    """Compute SHA512 hex digest of JSON body for POST/PUT/DELETE (Bithumb v2.1.5)."""
    body_str = json.dumps(json_body or {}, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha512(body_str.encode()).hexdigest()


async def request_json_private(
    method: str,
    path: str,
    credentials: Any,
    *,
    params: Optional[Dict[str, Any]] = None,
    json_body: Optional[Dict[str, Any]] = None,
    timeout: float = 10.0,
    allow_retry: bool = True,
) -> Any:
    """
    Perform authenticated JSON request to Bithumb v2.1.5 private API.

    JWT payload: access_key, nonce (UUID), timestamp (ms); for GET with params or POST/PUT/DELETE
    with body, include query_hash (SHA512 hex) and query_hash_alg. Raises AuthError if credentials
    is None. When allow_retry is True, retries on 429 and 5xx.
    """
    from bithumb_cli.auth import JWTOptions, generate_jwt

    if credentials is None:
        raise AuthError(
            message="Missing API credentials. Set BITHUMB_API_KEY and BITHUMB_SECRET_KEY or run 'bithumb configure'.",
        )
    method_upper = method.upper()
    if method_upper == "GET" or (method_upper == "DELETE" and params and not json_body):
        query_hash = _compute_query_hash_for_get(params)
    else:
        query_hash = _compute_query_hash_for_body(json_body)
    options = JWTOptions(query_hash=query_hash, query_hash_alg="SHA512")
    token = generate_jwt(credentials, options)
    headers = {"Authorization": f"Bearer {token}"}
    if json_body is not None:
        headers["Content-Type"] = "application/json; charset=utf-8"

    async def _one_request() -> Any:
        if json_body is not None:
            return await _do_request(
                method=method,
                path=path,
                headers=headers,
                json_body=json_body,
                timeout=timeout,
            )
        return await _do_request(
            method=method,
            path=path,
            params=params,
            headers=headers,
            timeout=timeout,
        )

    if not allow_retry:
        return await _one_request()

    async for attempt in AsyncRetrying(
        retry=retry_if_exception_type(RetryableBithumbError),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=5),
        stop=stop_after_attempt(5),
        reraise=True,
    ):
        with attempt:
            return await _one_request()
    return None  # unreachable
