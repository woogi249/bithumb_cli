"""
Order commands: chance, place, list, get, cancel.

Bithumb v2.1.5: GET /v1/orders/chance, POST /v1/orders, GET /v1/orders, GET /v1/order/{uuid}, DELETE /v1/order.
"""

from __future__ import annotations

import asyncio
import json
import sys
import uuid
from typing import Any, List, Optional

import typer
from rich.console import Console
from rich.table import Table

from bithumb_cli.auth import get_credentials
from bithumb_cli.http_client import AuthError, BithumbAPIError, request_json_private
from bithumb_cli.output import is_rich, print_success_stdout

order_app = typer.Typer(help="Orders (place, list, cancel). Requires API credentials.")


def _run(coro):
    return asyncio.run(coro)


def _print_error_stderr(
    error_code: str,
    message: str,
    *,
    status_code: Optional[int] = None,
    details: Optional[dict] = None,
    exit_code: int = 1,
) -> None:
    out: dict = {"success": False, "error_code": error_code, "message": message}
    if status_code is not None:
        out["status_code"] = status_code
    if details:
        out["details"] = details
    print(json.dumps(out, ensure_ascii=False, separators=(",", ":")), file=sys.stderr)
    sys.stderr.flush()
    raise typer.Exit(code=exit_code)


def _print_rich(data: Any) -> None:
    if isinstance(data, list) and data and isinstance(data[0], dict):
        t = Table(title="Orders")
        for key in data[0].keys():
            t.add_column(key)
        for row in data:
            t.add_row(*[str(row.get(k, "")) for k in data[0].keys()])
        Console().print(t)
    else:
        Console().print_json(json.dumps(data, ensure_ascii=False, indent=2))


@order_app.command("chance")
def chance(
    ctx: typer.Context,
    market: str = typer.Option(..., "--market", "-m", help="Market symbol, e.g. KRW-BTC."),
    compact: bool = typer.Option(True, "--compact/--no-compact", help="Compact output."),
) -> None:
    """Get order possibility for a market (GET /v1/orders/chance)."""
    creds = get_credentials()
    if creds is None:
        _print_error_stderr("AUTH_ERROR", "Missing API credentials. Run 'bithumb configure'.", exit_code=3)
    try:
        data = _run(request_json_private("GET", "/v1/orders/chance", credentials=creds, params={"market": market}))
    except AuthError as exc:
        _print_error_stderr(exc.error_code, exc.message, exit_code=exc.exit_code)
    except BithumbAPIError as exc:
        _print_error_stderr(exc.error_code, exc.message, status_code=exc.status_code, details=exc.details, exit_code=exc.exit_code)
    if is_rich(ctx):
        _print_rich([data] if isinstance(data, dict) else data)
    else:
        print_success_stdout(data)


@order_app.command("place")
def place(
    ctx: typer.Context,
    market: str = typer.Option(..., "--market", "-m", help="Market symbol."),
    side: str = typer.Option(..., "--side", "-s", help="bid or ask."),
    ord_type: str = typer.Option("limit", "--ord-type", help="limit, price, or market."),
    volume: Optional[str] = typer.Option(None, "--volume", "-v", help="Order volume."),
    price: Optional[str] = typer.Option(None, "--price", "-p", help="Order price."),
    max_total: float = typer.Option(0, "--max-total", help="Safety cap (0 = unlimited)."),
    compact: bool = typer.Option(True, "--compact/--no-compact", help="Compact output."),
) -> None:
    """Place an order (POST /v1/orders). Uses client-side identifier for idempotency."""
    creds = get_credentials()
    if creds is None:
        _print_error_stderr("AUTH_ERROR", "Missing API credentials. Run 'bithumb configure'.", exit_code=3)
    body: dict = {
        "market": market,
        "side": side,
        "ord_type": ord_type,
        "identifier": uuid.uuid4().hex,
    }
    if volume is not None:
        body["volume"] = volume
    if price is not None:
        body["price"] = price
    if max_total > 0 and price and volume:
        try:
            total = float(price) * float(volume)
            if total > max_total:
                _print_error_stderr("SAFETY_LIMIT_EXCEEDED", f"Order total {total} exceeds --max-total {max_total}.", exit_code=1)
        except (TypeError, ValueError):
            pass
    try:
        data = _run(request_json_private("POST", "/v1/orders", credentials=creds, json_body=body))
    except AuthError as exc:
        _print_error_stderr(exc.error_code, exc.message, exit_code=exc.exit_code)
    except BithumbAPIError as exc:
        _print_error_stderr(exc.error_code, exc.message, status_code=exc.status_code, details=exc.details, exit_code=exc.exit_code)
    if is_rich(ctx):
        _print_rich([data] if isinstance(data, dict) else data)
    else:
        print_success_stdout(data)


@order_app.command("list")
def list_orders(
    ctx: typer.Context,
    state: str = typer.Option("wait", "--state", "-s", help="wait, done, or cancel."),
    market: Optional[str] = typer.Option(None, "--market", "-m", help="Filter by market."),
    limit: int = typer.Option(100, "--limit", "-l", help="Max orders to return."),
    compact: bool = typer.Option(True, "--compact/--no-compact", help="Compact output."),
) -> None:
    """List orders (GET /v1/orders)."""
    creds = get_credentials()
    if creds is None:
        _print_error_stderr("AUTH_ERROR", "Missing API credentials. Run 'bithumb configure'.", exit_code=3)
    params: dict = {"state": state}
    if market:
        params["market"] = market
    try:
        data = _run(request_json_private("GET", "/v1/orders", credentials=creds, params=params))
    except AuthError as exc:
        _print_error_stderr(exc.error_code, exc.message, exit_code=exc.exit_code)
    except BithumbAPIError as exc:
        _print_error_stderr(exc.error_code, exc.message, status_code=exc.status_code, details=exc.details, exit_code=exc.exit_code)
    if isinstance(data, list) and limit > 0:
        data = data[:limit]
    if is_rich(ctx):
        _print_rich(data if isinstance(data, list) else [data])
    else:
        print_success_stdout(data)


@order_app.command("get")
def get_order(
    ctx: typer.Context,
    order_id: str = typer.Argument(..., help="Order UUID."),
    compact: bool = typer.Option(True, "--compact/--no-compact", help="Compact output."),
) -> None:
    """Get a single order (GET /v1/order/{uuid})."""
    creds = get_credentials()
    if creds is None:
        _print_error_stderr("AUTH_ERROR", "Missing API credentials. Run 'bithumb configure'.", exit_code=3)
    try:
        data = _run(request_json_private("GET", f"/v1/order/{order_id}", credentials=creds))
    except AuthError as exc:
        _print_error_stderr(exc.error_code, exc.message, exit_code=exc.exit_code)
    except BithumbAPIError as exc:
        _print_error_stderr(exc.error_code, exc.message, status_code=exc.status_code, details=exc.details, exit_code=exc.exit_code)
    if is_rich(ctx):
        Console().print_json(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print_success_stdout(data)


@order_app.command("cancel")
def cancel(
    ctx: typer.Context,
    order_id: str = typer.Argument(..., help="Order UUID to cancel."),
    compact: bool = typer.Option(True, "--compact/--no-compact", help="Compact output."),
) -> None:
    """Cancel an order (DELETE /v1/order)."""
    creds = get_credentials()
    if creds is None:
        _print_error_stderr("AUTH_ERROR", "Missing API credentials. Run 'bithumb configure'.", exit_code=3)
    try:
        data = _run(request_json_private("DELETE", "/v1/order", credentials=creds, params={"uuid": order_id}))
    except AuthError as exc:
        _print_error_stderr(exc.error_code, exc.message, exit_code=exc.exit_code)
    except BithumbAPIError as exc:
        _print_error_stderr(exc.error_code, exc.message, status_code=exc.status_code, details=exc.details, exit_code=exc.exit_code)
    if is_rich(ctx):
        Console().print_json(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print_success_stdout(data)
