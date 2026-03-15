"""
Service commands: wallet status, etc.

Bithumb v2.1.5 Private API. Requires JWT.
"""

from __future__ import annotations

import asyncio
import json
import sys
from typing import Any, Optional

import typer
from rich.console import Console
from rich.table import Table

from bithumb_cli.auth import get_credentials
from bithumb_cli.http_client import AuthError, BithumbAPIError, request_json_private
from bithumb_cli.output import is_rich, print_success_stdout

service_app = typer.Typer(help="Service info. Requires API credentials.")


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


def _print_rich_table(data: Any, title: str) -> None:
    rows = data if isinstance(data, list) else [data]
    if not rows:
        Console().print(f"{title}: No data")
        return
    first = rows[0]
    keys = first.keys() if isinstance(first, dict) else []
    t = Table(title=title)
    for k in keys:
        t.add_column(k)
    for row in rows:
        if isinstance(row, dict):
            t.add_row(*[str(row.get(k, "")) for k in keys])
        else:
            t.add_row(str(row))
    Console().print(t)


def _status_impl(ctx: typer.Context) -> None:
    """Get wallet/deposit-withdrawal status (Upbit 'service status' equivalent)."""
    creds = get_credentials()
    if creds is None:
        _print_error_stderr("AUTH_ERROR", "Missing API credentials. Run 'bithumb configure'.", exit_code=3)
    try:
        data = _run(request_json_private("GET", "/v1/status/wallet", credentials=creds))
    except AuthError as exc:
        _print_error_stderr(exc.error_code, exc.message, exit_code=exc.exit_code)
    except BithumbAPIError as exc:
        _print_error_stderr(exc.error_code, exc.message, status_code=exc.status_code, details=exc.details, exit_code=exc.exit_code)
    if is_rich(ctx):
        _print_rich_table(data if isinstance(data, list) else [data], "Wallet Status")
    else:
        print_success_stdout(data)


@service_app.command("status")
def status(ctx: typer.Context) -> None:
    """Get deposit/withdrawal wallet service status (Upbit-aligned name)."""
    _status_impl(ctx)


@service_app.command("wallet-status", deprecated=True)
def wallet_status(ctx: typer.Context) -> None:
    """Deprecated. Use 'service status'. Get wallet status (Bithumb v2.1.5)."""
    _status_impl(ctx)
