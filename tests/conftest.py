"""
Shared pytest fixtures and mocks for bithumb-cli tests.

No real HTTP requests to Bithumb API. All HTTP is mocked via respx.
Auth tests use tmp_path / monkeypatch to avoid touching real ~/.bithumb.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import httpx
import pytest
import respx
from typer.testing import CliRunner

BITHUMB_BASE = "https://api.bithumb.com"


def _sample_markets_payload() -> List[Dict[str, Any]]:
    """Minimal valid Bithumb GET /v1/market/all response."""
    return [
        {"market": "KRW-BTC", "market_code": "KRW-BTC", "korean_name": "비트코인", "english_name": "Bitcoin"},
        {"market": "KRW-ETH", "market_code": "KRW-ETH", "korean_name": "이더리움", "english_name": "Ethereum"},
    ]


@pytest.fixture
def sample_markets_response() -> List[Dict[str, Any]]:
    """Raw market list JSON as returned by Bithumb API (GET /v1/market/all)."""
    return _sample_markets_payload()


@pytest.fixture
def cli_runner() -> CliRunner:
    """Typer CliRunner for invoking the app without subprocess."""
    return CliRunner(mix_stderr=False)


@pytest.fixture
def fake_config_dir(tmp_path: Path) -> Path:
    """Temporary directory for config file (replaces ~/.bithumb in tests)."""
    d = tmp_path / "bithumb"
    d.mkdir(parents=True)
    return d


@pytest.fixture
def fake_config_path(fake_config_dir: Path) -> Path:
    """Path to a config file that may or may not exist."""
    return fake_config_dir / "config.json"


def write_config(path: Path, api_key: str, secret_key: str) -> None:
    """Write a minimal config JSON to path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"api_key": api_key, "secret_key": secret_key}, indent=2),
        encoding="utf-8",
    )


@pytest.fixture
def sample_accounts_response() -> List[Dict[str, Any]]:
    """Minimal valid Bithumb GET /v1/accounts response."""
    return [
        {"currency": "KRW", "balance": "1000000", "locked": "0", "avg_buy_price": "0"},
        {"currency": "BTC", "balance": "0.5", "locked": "0.1", "avg_buy_price": "50000000"},
    ]
