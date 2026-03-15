"""
WebSocket client unit tests: payload building, JWT masking, connect_and_stream with mock.

No real network; stream CLI can be exercised with mocked websockets.
"""

from __future__ import annotations

import asyncio
import json
from unittest.mock import AsyncMock, patch

import pytest

from bithumb_cli.ws_client import (
    WS_PRIVATE_URL,
    WS_PUBLIC_URL,
    build_subscription_payload,
    connect_and_stream,
    mask_ws_payload,
)


class TestBuildSubscriptionPayload:
    """build_subscription_payload returns correct structure."""

    def test_public_payload_has_ticket_type_format(self) -> None:
        payload = build_subscription_payload("ticker", ["KRW-BTC"])
        assert len(payload) >= 3
        assert isinstance(payload[0], dict)
        assert "ticket" in payload[0]
        assert isinstance(payload[0]["ticket"], str)
        assert len(payload[0]["ticket"]) > 0
        assert payload[1] == {"type": "ticker", "codes": ["KRW-BTC"]}
        assert payload[2] == {"format": "DEFAULT"}

    def test_private_payload_includes_token(self) -> None:
        payload = build_subscription_payload("myOrder", ["KRW-BTC"], token="eyJhbGci.xxx.yyy")
        assert len(payload) == 4
        assert payload[3] == {"token": "eyJhbGci.xxx.yyy"}

    def test_no_codes_uses_type_only(self) -> None:
        payload = build_subscription_payload("myAsset", [])
        assert payload[1] == {"type": "myAsset"}

    def test_format_type_override(self) -> None:
        payload = build_subscription_payload("ticker", ["X"], format_type="SIMPLE")
        assert payload[2] == {"format": "SIMPLE"}


class TestMaskWsPayload:
    """JWT and token values are masked for safe stderr/log output."""

    def test_token_key_masked(self) -> None:
        payload = [{"ticket": "a"}, {"token": "eyJhbGciOiJIUzI1NiJ9.xxx.yyy"}]
        masked = mask_ws_payload(payload)
        assert masked[1]["token"] == "***"

    def test_jwt_like_string_masked_in_list(self) -> None:
        payload = [{"ticket": "a"}, "eyJhbGci.xxx.yyy"]
        masked = mask_ws_payload(payload)
        assert masked[1] == "***"

    def test_ticket_and_type_unchanged(self) -> None:
        payload = build_subscription_payload("ticker", ["KRW-BTC"])
        masked = mask_ws_payload(payload)
        assert masked[0]["ticket"] == payload[0]["ticket"]
        assert masked[1] == payload[1]
        assert masked[2] == payload[2]

    def test_deep_copy_does_not_mutate_original(self) -> None:
        payload = build_subscription_payload("ticker", ["KRW-BTC"], token="secret.jwt.here")
        original_third = payload[3]
        masked = mask_ws_payload(payload)
        assert payload[3]["token"] == "secret.jwt.here"
        assert masked[3]["token"] == "***"


class TestWsConstants:
    """URLs and timeouts are set."""

    def test_public_url_is_wss(self) -> None:
        assert WS_PUBLIC_URL.startswith("wss://")
        assert "bithumb" in WS_PUBLIC_URL.lower()

    def test_private_url_is_wss(self) -> None:
        assert WS_PRIVATE_URL.startswith("wss://")
        assert "private" in WS_PRIVATE_URL.lower()


class TestConnectAndStreamWithMock:
    """connect_and_stream with mocked websockets: one message then exit by count."""

    @pytest.mark.asyncio
    async def test_receives_one_message_and_stops_by_count(self) -> None:
        """When count=1, one message is printed to stdout and stream exits gracefully."""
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
            import sys
            from io import StringIO
            old_stdout = sys.stdout
            old_stderr = sys.stderr
            sys.stdout = StringIO()
            sys.stderr = StringIO()
            try:
                await connect_and_stream(
                    "ticker",
                    ["KRW-BTC"],
                    count=1,
                    duration_sec=0,
                    on_message=lambda msg: json.dumps(msg, separators=(",", ":")),
                )
                printed = sys.stdout.getvalue()
            finally:
                sys.stdout = old_stdout
                sys.stderr = old_stderr

            lines = [ln for ln in printed.strip().split("\n") if ln]
            assert len(lines) >= 1, f"expected at least 1 line on stdout, got: {printed!r}"
            first = json.loads(lines[0])
            assert first.get("type") == "ticker"
            assert first.get("code") == "KRW-BTC"
