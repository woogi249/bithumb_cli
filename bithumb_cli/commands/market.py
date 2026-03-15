"""
Market data commands: list markets, ticker, orderbook.

Bithumb v2.1.5 Public API. All numeric fields use Decimal and serialize as strings for precision.
"""

from __future__ import annotations

import asyncio
import json
from decimal import Decimal
from typing import Any, Dict, List, Optional

import typer
from pydantic import BaseModel, ConfigDict, field_serializer
from rich.console import Console
from rich.table import Table

from bithumb_cli.http_client import BithumbAPIError, request_json
from bithumb_cli.output import is_rich, print_success_stdout

market_app = typer.Typer(help="Market data: markets, tickers, orderbooks, candles, trades.")


def _run(coro):
    return asyncio.run(coro)


# ---------- Market list (GET /v1/market/all) ----------


@market_app.command("list-markets")
def list_markets(
    ctx: typer.Context,
    limit: int = typer.Option(50, "--limit", "-l", help="Max number of markets to return."),
    compact: bool = typer.Option(True, "--compact/--no-compact", help="Compact output for agents."),
) -> None:
    """List all trading markets (GET /v1/market/all)."""
    try:
        data = _run(request_json("GET", "/v1/market/all"))
    except BithumbAPIError as e:
        raise typer.Exit(e.exit_code)
    if not isinstance(data, list):
        print_success_stdout(data)
        return
    if limit > 0:
        data = data[:limit]
    if is_rich(ctx):
        console = Console()
        table = Table(title="Markets")
        table.add_column("market", style="cyan")
        table.add_column("korean_name", style="green")
        table.add_column("english_name", style="green")
        for row in data:
            if isinstance(row, dict):
                table.add_row(
                    row.get("market", row.get("market_code", "")) or "",
                    row.get("korean_name", ""),
                    row.get("english_name", ""),
                )
        console.print(table)
        return
    print_success_stdout(data)


# ---------- Ticker (GET /v1/ticker or similar; path may vary by doc) ----------


@market_app.command("get-ticker")
def get_ticker(
    ctx: typer.Context,
    market: str = typer.Option(..., "--market", "-m", help="Market code (e.g. KRW-BTC or BTC_KRW)."),
    compact: bool = typer.Option(True, "--compact/--no-compact", help="Compact output."),
) -> None:
    """Get current ticker for a market."""
    # Bithumb may use market in path or query; try query param first
    try:
        data = _run(request_json("GET", "/v1/ticker", params={"market": market}))
    except BithumbAPIError as e:
        raise typer.Exit(e.exit_code)
    if is_rich(ctx):
        console = Console()
        if isinstance(data, dict):
            console.print_json(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            console.print(data)
        return
    print_success_stdout(data)


# ---------- Orderbook (GET /v1/orderbook) ----------


@market_app.command("get-orderbook")
def get_orderbook(
    ctx: typer.Context,
    market: str = typer.Option(..., "--market", "-m", help="Market code."),
    limit: int = typer.Option(10, "--limit", "-l", help="Number of bid/ask levels (default 10)."),
    compact: bool = typer.Option(True, "--compact/--no-compact", help="Compact output."),
) -> None:
    """Get orderbook for a market."""
    try:
        data = _run(request_json("GET", "/v1/orderbook", params={"market": market}))
    except BithumbAPIError as e:
        raise typer.Exit(e.exit_code)
    if is_rich(ctx):
        console = Console()
        if isinstance(data, dict):
            console.print_json(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            console.print(data)
        return
    print_success_stdout(data)


# ---------- Candles (GET /v1/candles/minutes/{unit}; Upbit-aligned options) ----------

CANDLES_MAX_COUNT = 200
MINUTE_UNITS = (1, 3, 5, 10, 15, 30, 60)


@market_app.command("get-candles")
def get_candles(
    ctx: typer.Context,
    market: str = typer.Option(..., "--market", "-m", help="Market symbol, e.g. KRW-BTC."),
    unit: int = typer.Option(
        1,
        "--unit",
        "-u",
        help="Minute candle interval: 1, 3, 5, 10, 15, 30, 60.",
    ),
    limit: int = typer.Option(
        5,
        "--limit",
        "-l",
        help="Number of candles (capped at 200 by API, default 5).",
    ),
    to: Optional[str] = typer.Option(
        None,
        "--to",
        help="End time in ISO 8601 format (e.g. 2026-03-13T21:58:37). Omitted if API does not support.",
    ),
    compact: bool = typer.Option(
        True,
        "--compact/--no-compact",
        help="Return only essential OHLCV fields (default: compact).",
    ),
) -> None:
    """Get minute candles (GET /v1/candles/minutes/{unit}). Upbit-aligned CLI."""
    if unit not in MINUTE_UNITS:
        import sys
        err = {"success": False, "error_code": "VALIDATION_ERROR", "message": f"unit must be one of: {', '.join(str(u) for u in MINUTE_UNITS)}", "suggested_action": "use_valid_candle_unit"}
        print(json.dumps(err, ensure_ascii=False, separators=(",", ":")), file=sys.stderr)
        sys.stderr.flush()
        raise typer.Exit(1)
    effective_limit = min(limit, CANDLES_MAX_COUNT)
    params: Dict[str, Any] = {"market": market, "count": effective_limit}
    if to:
        params["to"] = to
    try:
        data = _run(request_json("GET", f"/v1/candles/minutes/{unit}", params=params))
    except BithumbAPIError as e:
        raise typer.Exit(e.exit_code)
    if not isinstance(data, list):
        print_success_stdout(data)
        return
    if is_rich(ctx):
        console = Console()
        console.print_json(json.dumps(data, ensure_ascii=False, indent=2))
        return
    print_success_stdout(data)


# ---------- Trades (GET /v1/trades/ticks; Upbit-aligned options) ----------

TRADES_MAX_COUNT = 500


@market_app.command("get-trades")
def get_trades(
    ctx: typer.Context,
    market: str = typer.Option(..., "--market", "-m", help="Market symbol, e.g. KRW-BTC."),
    limit: int = typer.Option(
        10,
        "--limit",
        "-l",
        help="Number of trades (capped at 500 by API, default 10).",
    ),
    cursor: Optional[str] = typer.Option(
        None,
        "--cursor",
        help="Pagination cursor: use the last sequential_id from the previous response for the next call.",
    ),
    to: Optional[str] = typer.Option(
        None,
        "--to",
        help="End time in ISO 8601 format. Omitted if API does not support.",
    ),
    compact: bool = typer.Option(
        True,
        "--compact/--no-compact",
        help="Return compact JSON including sequential_id for pagination (default: compact).",
    ),
) -> None:
    """Get recent trades (GET /v1/trades/ticks). Upbit-aligned CLI."""
    effective_limit = min(limit, TRADES_MAX_COUNT)
    params: Dict[str, Any] = {"market": market, "count": effective_limit}
    if cursor:
        params["cursor"] = cursor
    if to:
        params["to"] = to
    try:
        data = _run(request_json("GET", "/v1/trades/ticks", params=params))
    except BithumbAPIError as e:
        raise typer.Exit(e.exit_code)
    if not isinstance(data, list):
        print_success_stdout(data)
        return
    if is_rich(ctx):
        console = Console()
        console.print_json(json.dumps(data, ensure_ascii=False, indent=2))
        return
    print_success_stdout(data)
