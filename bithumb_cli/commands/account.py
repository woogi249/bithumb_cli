"""
Account (asset) commands: balance.

Requires JWT; uses request_json_private. GET /v1/accounts.
"""

from __future__ import annotations

import asyncio
import json
import sys
from decimal import Decimal
from typing import Any, List, Optional

import typer
from pydantic import BaseModel, ConfigDict, field_serializer
from rich.console import Console
from rich.table import Table

from bithumb_cli.auth import get_credentials
from bithumb_cli.http_client import AuthError, BithumbAPIError, request_json_private
from bithumb_cli.output import is_rich, print_success_stdout

account_app = typer.Typer(help="Account balances (requires API credentials).")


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


def _print_rich_balance(data: List[Any]) -> None:
    if not data:
        Console().print("No balances")
        return
    t = Table(title="Balances")
    for key in data[0].keys():
        t.add_column(key)
    for row in data:
        t.add_row(*[str(row.get(k, "")) for k in data[0].keys()])
    Console().print(t)


@account_app.command("balance")
def balance(
    ctx: typer.Context,
    hide_dust: bool = typer.Option(
        True,
        "--hide-dust/--no-hide-dust",
        help="Exclude currencies with zero total amount (default: true).",
    ),
    compact: bool = typer.Option(
        True,
        "--compact/--no-compact",
        help="Return compact JSON (default: compact).",
    ),
) -> None:
    """List account balances (GET /v1/accounts)."""
    creds = get_credentials()
    if creds is None:
        _print_error_stderr(
            "AUTH_ERROR",
            "Missing API credentials. Set BITHUMB_API_KEY and BITHUMB_SECRET_KEY or run 'bithumb configure'.",
            exit_code=3,
        )
    try:
        raw_json = _run(request_json_private("GET", "/v1/accounts", credentials=creds))
    except AuthError as exc:
        _print_error_stderr(exc.error_code, exc.message, status_code=exc.status_code, details=exc.details, exit_code=exc.exit_code)
    except BithumbAPIError as exc:
        _print_error_stderr(exc.error_code, exc.message, status_code=exc.status_code, details=exc.details, exit_code=exc.exit_code)

    if not isinstance(raw_json, list):
        if is_rich(ctx):
            Console().print_json(json.dumps(raw_json, ensure_ascii=False, indent=2))
        else:
            print_success_stdout(raw_json)
        return

    out_list: List[dict] = []
    for item in raw_json:
        if not isinstance(item, dict):
            out_list.append(item)
            continue
        balance_val = item.get("balance") or item.get("balance_available") or "0"
        locked = item.get("locked") or item.get("balance_locked") or "0"
        try:
            total = Decimal(str(balance_val)) + Decimal(str(locked))
        except Exception:
            total = Decimal("0")
        if hide_dust and total <= 0:
            continue
        d = dict(item)
        d["total_amount"] = str(total)
        out_list.append(d)

    if is_rich(ctx):
        _print_rich_balance(out_list)
    else:
        print_success_stdout(out_list)
