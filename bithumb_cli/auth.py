"""
Authentication module: credentials loading, config file, secret masking, JWT generation.

- Environment variables (BITHUMB_API_KEY, BITHUMB_SECRET_KEY) take priority.
- Optional ~/.bithumb/config.json for interactive use; save_config uses chmod 0o600.
- Bithumb v2.1.5: JWT with access_key, nonce (UUID), timestamp (ms), query_hash (SHA512).
- Secrets are never logged or repr'd in plain text; use mask_secret() for any display.
"""

from __future__ import annotations

import json
import os
import stat
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import jwt
from pydantic import BaseModel, ConfigDict, Field

DEFAULT_CONFIG_PATH = Path.home() / ".bithumb" / "config.json"


def mask_secret(value: str, *, visible: int = 4) -> str:
    """
    Mask a secret so it is safe to log or display.

    Example: 'abcd1234wxyz' -> 'abcd****wxyz'.
    Never use raw secrets in stderr, stdout, or logs.
    """
    if not value:
        return "***"
    if len(value) <= visible * 2:
        return "*" * len(value)
    prefix = value[:visible]
    suffix = value[-visible:]
    return f"{prefix}{'*' * 4}{suffix}"


class BithumbCredentials(BaseModel):
    """Bithumb API credentials for private endpoints (JWT v2.1.5)."""

    model_config = ConfigDict(extra="ignore", arbitrary_types_allowed=False)

    api_key: str = Field(..., description="Bithumb API key (access_key).")
    secret_key: str = Field(..., description="Bithumb Secret key.")

    def masked_dict(self) -> dict:
        """Return a dict with masked secrets for logging."""
        return {
            "api_key": mask_secret(self.api_key),
            "secret_key": mask_secret(self.secret_key),
        }

    def __repr__(self) -> str:
        return f"BithumbCredentials({self.masked_dict()})"

    def __str__(self) -> str:
        return self.__repr__()


def load_from_env() -> Optional[BithumbCredentials]:
    """
    Load credentials from environment variables.

    Expected: BITHUMB_API_KEY, BITHUMB_SECRET_KEY.
    Returns None if either is missing or empty.
    """
    api_key = os.getenv("BITHUMB_API_KEY")
    secret = os.getenv("BITHUMB_SECRET_KEY")
    if not api_key or not secret:
        return None
    return BithumbCredentials(api_key=api_key.strip(), secret_key=secret.strip())


def load_from_config(path: Optional[Path] = None) -> Optional[BithumbCredentials]:
    """
    Load credentials from a JSON config file.

    Default path: ~/.bithumb/config.json.
    Expects api_key and secret_key (or access_key/secret_key for compatibility).
    Returns None if file does not exist, is invalid JSON, or missing required keys.
    """
    cfg_path = path or DEFAULT_CONFIG_PATH
    if not cfg_path.exists():
        return None
    try:
        with cfg_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return None
    # Accept both api_key and access_key for key name
    api_key = data.get("api_key") or data.get("access_key")
    secret_key = data.get("secret_key")
    if not api_key or not secret_key:
        return None
    return BithumbCredentials(api_key=api_key, secret_key=secret_key)


def get_credentials(path: Optional[Path] = None) -> Optional[BithumbCredentials]:
    """
    Resolve credentials: environment variables first, then config file.

    Use this for any command that needs JWT (e.g. account, order).
    """
    creds = load_from_env()
    if creds is not None:
        return creds
    return load_from_config(path=path)


def save_config(credentials: BithumbCredentials, path: Optional[Path] = None) -> None:
    """
    Write credentials to config file and set file mode to 0o600 (read/write owner only).

    Creates parent directory if needed. Used by `bithumb configure`.
    """
    cfg_path = path or DEFAULT_CONFIG_PATH
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "api_key": credentials.api_key,
        "secret_key": credentials.secret_key,
    }
    with cfg_path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    try:
        cfg_path.chmod(stat.S_IRUSR | stat.S_IWUSR)  # 0o600
    except OSError:
        pass  # e.g. Windows may not support chmod as on Unix


@dataclass
class JWTOptions:
    """Options for JWT generation (Bithumb v2.1.5 private API)."""

    nonce: Optional[str] = None
    timestamp: Optional[int] = None
    query_hash: Optional[str] = None
    query_hash_alg: str = "SHA512"


def generate_jwt(credentials: BithumbCredentials, options: Optional[JWTOptions] = None) -> str:
    """
    Generate a JWT for Bithumb v2.1.5 private REST API.

    Payload: access_key, nonce (UUID), timestamp (ms); optionally query_hash and query_hash_alg.
    Caller must never print this token.
    """
    opts = options or JWTOptions()
    payload = {
        "access_key": credentials.api_key,
        "nonce": opts.nonce or str(uuid.uuid4()),
        "timestamp": opts.timestamp if opts.timestamp is not None else int(time.time() * 1000),
    }
    if opts.query_hash is not None:
        payload["query_hash"] = opts.query_hash
        payload["query_hash_alg"] = opts.query_hash_alg
    token = jwt.encode(payload, credentials.secret_key, algorithm="HS256")
    return token if isinstance(token, str) else token.decode("utf-8")
