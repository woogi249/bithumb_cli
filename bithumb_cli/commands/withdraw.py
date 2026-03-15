"""
Withdrawal commands: list, get.

Bithumb v2.1.5 Private API. Requires JWT. Withdrawal execution (krw/coin) can be added per API docs.
"""

from __future__ import annotations

import asyncio
import json
import sys
from typing import Any, List, Optional

import typer
from rich.console import Console
from rich.table import Table

from bithumb_cli.auth import get_credentials
from bithumb_cli.http_client import AuthError, BithumbAPIError, request_json_private
from bithumb_cli.output import is_rich, print_success_stdout

withdraw_app = typer.Typer(help="Withdrawals (list, get, chance). Requires API credentials.")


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
    out = {"success": False, "error_code": error_code, "message": message}
    if status_code is not None:
        out["status_code"] = status_code
    if details:
        out["details"] = details
    print(json.dumps(out, ensure_ascii=False, separators=(",", ":")), file=sys.stderr)
    sys.stderr.flush()
    raise typer.Exit(code=exit_code)


@withdraw_app.command("chance")
def withdraw_chance(
    ctx: typer.Context,
    currency: Optional[str] = typer.Option(None, "--currency", "-c", help="Currency code for withdraw chance (e.g. KRW, BTC)."),
    compact: bool = typer.Option(True, "--compact/--no-compact", help="Compact output."),
) -> None:
    """Get withdraw possibility/limits for a currency (GET /v1/withdraws/chance). Upbit-aligned."""
    creds = get_credentials()
    if creds is None:
        _print_error_stderr(
            "AUTH_ERROR",
            "Missing API credentials. Run 'bithumb configure'.",
            exit_code=3,
        )
    params: dict = {}
    if currency:
        params["currency"] = currency
    try:
        data = _run(request_json_private("GET", "/v1/withdraws/chance", credentials=creds, params=params or None))
    except AuthError as exc:
        _print_error_stderr(exc.error_code, exc.message, exit_code=exc.exit_code)
    except BithumbAPIError as exc:
        _print_error_stderr(exc.error_code, exc.message, status_code=exc.status_code, details=exc.details, exit_code=exc.exit_code)
    if is_rich(ctx):
        Console().print_json(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print_success_stdout(data)


def _print_rich_list(data: List[Any], title: str = "Withdrawals") -> None:
    if not data:
        Console().print(f"{title}: No data")
        return
    t = Table(title=title)
    for key in data[0].keys() if isinstance(data[0], dict) else []:
        t.add_column(key)
    for row in data:
        if isinstance(row, dict):
            t.add_row(*[str(row.get(k, "")) for k in data[0].keys()])
    Console().print(t)


@withdraw_app.command("list")
def list_withdrawals(
    ctx: typer.Context,
    currency: Optional[str] = typer.Option(None, "--currency", "-c", help="Filter by currency."),
    limit: int = typer.Option(20, "--limit", "-l", help="Max items to return."),
    compact: bool = typer.Option(True, "--compact/--no-compact", help="Compact output."),
) -> None:
    """List withdrawals (Bithumb v2.1.5 withdraw list endpoint)."""
    creds = get_credentials()
    if creds is None:
        _print_error_stderr("AUTH_ERROR", "Missing API credentials. Run 'bithumb configure'.", exit_code=3)
    params: dict = {}
    if currency:
        params["currency"] = currency
    try:
        data = _run(request_json_private("GET", "/v1/withdraws", credentials=creds, params=params or None))
    except AuthError as exc:
        _print_error_stderr(exc.error_code, exc.message, exit_code=exc.exit_code)
    except BithumbAPIError as exc:
        _print_error_stderr(exc.error_code, exc.message, status_code=exc.status_code, details=exc.details, exit_code=exc.exit_code)
    if isinstance(data, list) and limit > 0:
        data = data[:limit]
    if is_rich(ctx):
        _print_rich_list(data if isinstance(data, list) else [data])
    else:
        print_success_stdout(data)


@withdraw_app.command("get")
def get_withdrawal(
    ctx: typer.Context,
    withdraw_id: str = typer.Argument(..., help="Withdrawal UUID or id."),
    compact: bool = typer.Option(True, "--compact/--no-compact", help="Compact output."),
) -> None:
    """Get a single withdrawal."""
    creds = get_credentials()
    if creds is None:
        _print_error_stderr("AUTH_ERROR", "Missing API credentials. Run 'bithumb configure'.", exit_code=3)
    try:
        data = _run(request_json_private("GET", f"/v1/withdraw/{withdraw_id}", credentials=creds))
    except AuthError as exc:
        _print_error_stderr(exc.error_code, exc.message, exit_code=exc.exit_code)
    except BithumbAPIError as exc:
        _print_error_stderr(exc.error_code, exc.message, status_code=exc.status_code, details=exc.details, exit_code=exc.exit_code)
    if is_rich(ctx):
        Console().print_json(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print_success_stdout(data)
