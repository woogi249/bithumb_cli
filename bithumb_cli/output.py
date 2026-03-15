"""
Output helpers: JSON success envelope, rich format detection.

Used by main.py and commands. No dependency on commands to avoid circular import.
"""

from __future__ import annotations

import json
from typing import Any

import typer


def print_success_stdout(data: Any) -> None:
    """Print standardized success envelope as pure JSON to stdout. No extra text or ANSI."""
    payload = {"success": True, "data": data}
    print(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))


def is_rich(ctx: typer.Context) -> bool:
    """True if global --output rich was set."""
    root = ctx
    while getattr(root, "parent", None) is not None:
        root = root.parent
    if not getattr(root, "obj", None):
        return False
    out = getattr(root.obj, "output", None)
    return out is not None and getattr(out, "value", str(out)) == "rich"
