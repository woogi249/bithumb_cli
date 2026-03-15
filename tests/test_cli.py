"""
CLI integration tests: JSON output, error on stderr, no real HTTP.

Uses Typer CliRunner and respx to mock Bithumb API. No network calls.
WebSocket stream tests use mocked websockets (no real wss connection).
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, patch

import httpx
import respx
from typer.testing import CliRunner

from bithumb_cli.main import app


class TestHelp:
    """Basic CLI help and --ai-help."""

    def test_help_exit_zero(self, cli_runner: CliRunner) -> None:
        result = cli_runner.invoke(app, ["--help"])
        assert result.exit_code == 0
        assert "bithumb" in result.stdout.lower() or "Bithumb" in result.stdout

    def test_ai_help_prints_json(self, cli_runner: CliRunner) -> None:
        result = cli_runner.invoke(app, ["--ai-help"])
        assert result.exit_code == 0
        parsed = json.loads(result.stdout)
        assert "commands" in parsed
        assert isinstance(parsed["commands"], list)


class TestMarketListMarkets:
    """market list-markets: stdout is valid JSON with success and data."""

    def test_list_markets_stdout_is_valid_json(
        self,
        cli_runner: CliRunner,
        sample_markets_response: list,
    ) -> None:
        with respx.mock(assert_all_called=False) as router:
            router.get(url__regex=r"^https://api\.bithumb\.com/v1/market/all").mock(
                return_value=httpx.Response(200, json=sample_markets_response)
            )
            result = cli_runner.invoke(app, ["market", "list-markets", "--limit", "10"])
        assert result.exit_code == 0, f"stderr: {result.stderr}"
        parsed = json.loads(result.stdout)
        assert parsed.get("success") is True
        assert "data" in parsed
        assert isinstance(parsed["data"], list)
        stripped = result.stdout.strip()
        assert stripped.startswith("{") and stripped.endswith("}")

    def test_list_markets_stdout_has_no_ansi(
        self,
        cli_runner: CliRunner,
        sample_markets_response: list,
    ) -> None:
        with respx.mock(assert_all_called=False) as router:
            router.get(url__regex=r"^https://api\.bithumb\.com/v1/market/all").mock(
                return_value=httpx.Response(200, json=sample_markets_response)
            )
            result = cli_runner.invoke(app, ["market", "list-markets"])
        assert result.exit_code == 0
        assert "\x1b" not in result.stdout


class TestErrorStandardization:
    """Errors must be JSON on stderr, non-zero exit."""

    def test_4xx_returns_standardized_error_on_stderr(self, cli_runner: CliRunner) -> None:
        with respx.mock(assert_all_called=False) as router:
            router.get(url__regex=r"^https://api\.bithumb\.com/v1/market/all").mock(
                return_value=httpx.Response(
                    400,
                    json={"error": {"name": "invalid_parameter", "message": "Bad request"}},
                )
            )
            result = cli_runner.invoke(app, ["market", "list-markets"])
        assert result.exit_code != 0
        if result.stderr:
            parsed = json.loads(result.stderr)
            assert parsed.get("success") is False
            assert "error_code" in parsed
            assert "message" in parsed


class TestStreamTicker:
    """stream ticker with mocked WebSocket: one message then exit by --count 1."""

    def test_stream_ticker_mock_receives_one_message(self, cli_runner: CliRunner) -> None:
        """With websockets mocked, stream ticker --count 1 prints one NDJSON line and exits 0."""
        sentinel = b'{"type":"ticker","code":"KRW-BTC","trade_price":"50000000"}'
        first_call = [True]

        class FakeAsyncIterator:
            def __aiter__(self) -> "FakeAsyncIterator":
                return self

            async def __anext__(self) -> bytes:
                if first_call[0]:
                    first_call[0] = False
                    return sentinel
                raise StopAsyncIteration

        fake_ws = AsyncMock()
        fake_ws.send = AsyncMock()

        def _aiter(_: object = None) -> FakeAsyncIterator:
            return FakeAsyncIterator()

        fake_ws.__aiter__ = _aiter

        class FakeCM:
            async def __aenter__(self) -> AsyncMock:
                return fake_ws

            async def __aexit__(self, *args: object) -> None:
                pass

        with patch("bithumb_cli.ws_client.websockets.connect", return_value=FakeCM()):
            result = cli_runner.invoke(
                app,
                ["stream", "ticker", "--market", "KRW-BTC", "--count", "1"],
            )
        assert result.exit_code == 0, f"stderr: {result.stderr}"
        lines = [ln for ln in result.stdout.strip().split("\n") if ln]
        assert len(lines) >= 1, f"expected at least 1 NDJSON line, got: {result.stdout!r}"
        first = json.loads(lines[0])
        assert first.get("type") == "ticker"
        assert first.get("code") == "KRW-BTC"
