"""
Agent integration: export-schema (OpenAI/Anthropic tool format), help, mcp-serve placeholder.

Upbit-aligned structure. Self-discoverable CLI for LLM agents; error responses include suggested_action.
"""

from __future__ import annotations

import json
import sys
from typing import List

import typer

agent_app = typer.Typer(help="Agent integration: schema export, token-optimized help, MCP.")


def _fn(name: str, description: str, parameters: dict) -> dict:
    return {"type": "function", "function": {"name": name, "description": description, "parameters": parameters}}


def _openai_tools_schema() -> List[dict]:
    """OpenAI function calling / Anthropic tool format for Bithumb CLI commands."""
    return [
        _fn("market_list_markets", "List all trading markets.",
            {"type": "object", "properties": {"limit": {"type": "integer", "default": 50}, "compact": {"type": "boolean", "default": True}}}),
        _fn("market_get_ticker", "Get latest ticker for a market. Returns JSON with success and data.",
            {"type": "object", "properties": {"market": {"type": "string", "description": "e.g. KRW-BTC"}, "compact": {"type": "boolean", "default": True}}, "required": ["market"]}),
        _fn("market_get_orderbook", "Get orderbook for a market.",
            {"type": "object", "properties": {"market": {"type": "string"}, "limit": {"type": "integer", "default": 10}, "compact": {"type": "boolean", "default": True}}, "required": ["market"]}),
        _fn("market_get_candles", "Get minute candles for a market. Unit: 1,3,5,10,15,30,60.",
            {"type": "object", "properties": {"market": {"type": "string"}, "unit": {"type": "integer", "default": 1}, "limit": {"type": "integer", "default": 5}, "to": {"type": "string", "description": "ISO 8601"}, "compact": {"type": "boolean", "default": True}}, "required": ["market"]}),
        _fn("market_get_trades", "Get recent trades. Use cursor from response for next page.",
            {"type": "object", "properties": {"market": {"type": "string"}, "limit": {"type": "integer", "default": 10}, "cursor": {"type": "string"}, "to": {"type": "string"}, "compact": {"type": "boolean", "default": True}}, "required": ["market"]}),
        _fn("account_balance", "List account balances. Requires API credentials.",
            {"type": "object", "properties": {"compact": {"type": "boolean", "default": True}}}),
        _fn("order_chance", "Get order possibility for a market. Requires API credentials.",
            {"type": "object", "properties": {"market": {"type": "string"}}, "required": ["market"]}),
        _fn("order_place", "Place an order. Requires API credentials.",
            {"type": "object", "properties": {"market": {"type": "string"}, "side": {"type": "string", "enum": ["bid", "ask"]}, "ord_type": {"type": "string"}, "volume": {"type": "string"}, "price": {"type": "string"}, "compact": {"type": "boolean", "default": True}}, "required": ["market", "side"]}),
        _fn("order_list", "List orders by state.",
            {"type": "object", "properties": {"state": {"type": "string"}, "market": {"type": "string"}, "limit": {"type": "integer", "default": 100}, "compact": {"type": "boolean", "default": True}}}),
        _fn("order_get", "Get a single order by UUID. Requires API credentials.",
            {"type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]}),
        _fn("order_cancel", "Cancel an order. Requires API credentials.",
            {"type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]}),
        _fn("deposit_list", "List deposits. Requires API credentials.",
            {"type": "object", "properties": {"currency": {"type": "string"}, "limit": {"type": "integer", "default": 20}, "compact": {"type": "boolean", "default": True}}}),
        _fn("deposit_get", "Get a single deposit by ID. Requires API credentials.",
            {"type": "object", "properties": {"deposit_id": {"type": "string"}}, "required": ["deposit_id"]}),
        _fn("deposit_krw", "List KRW (fiat) deposits. Requires API credentials.",
            {"type": "object", "properties": {"limit": {"type": "integer", "default": 20}, "compact": {"type": "boolean", "default": True}}}),
        _fn("withdraw_list", "List withdrawals. Requires API credentials.",
            {"type": "object", "properties": {"currency": {"type": "string"}, "limit": {"type": "integer", "default": 20}, "compact": {"type": "boolean", "default": True}}}),
        _fn("withdraw_get", "Get a single withdrawal by ID. Requires API credentials.",
            {"type": "object", "properties": {"withdraw_id": {"type": "string"}}, "required": ["withdraw_id"]}),
        _fn("withdraw_chance", "Get withdraw possibility/limits for a currency. Requires API credentials.",
            {"type": "object", "properties": {"currency": {"type": "string"}, "compact": {"type": "boolean", "default": True}}}),
        _fn("service_status", "Get wallet/deposit-withdrawal service status. Requires API credentials.",
            {"type": "object", "properties": {"compact": {"type": "boolean", "default": True}}}),
        _fn("stream_ticker", "Stream ticker as NDJSON. Use --count or --duration to avoid infinite run.",
            {"type": "object", "properties": {"market": {"type": "string"}, "count": {"type": "integer", "default": 0}, "duration": {"type": "integer", "default": 0}, "compact": {"type": "boolean", "default": True}}, "required": ["market"]}),
        _fn("stream_orderbook", "Stream orderbook as NDJSON. Use --count or --duration to avoid infinite run.",
            {"type": "object", "properties": {"market": {"type": "string"}, "count": {"type": "integer", "default": 0}, "duration": {"type": "integer", "default": 0}, "compact": {"type": "boolean", "default": True}}, "required": ["market"]}),
        _fn("stream_trade", "Stream trade (fill) events as NDJSON. Use --count or --duration to avoid infinite run.",
            {"type": "object", "properties": {"market": {"type": "string"}, "count": {"type": "integer", "default": 0}, "duration": {"type": "integer", "default": 0}, "compact": {"type": "boolean", "default": True}}, "required": ["market"]}),
        _fn("stream_candle", "Stream candle updates as NDJSON. Use --count or --duration to avoid infinite run.",
            {"type": "object", "properties": {"market": {"type": "string"}, "unit": {"type": "string", "default": "1m"}, "count": {"type": "integer", "default": 0}, "duration": {"type": "integer", "default": 0}, "compact": {"type": "boolean", "default": True}}, "required": ["market"]}),
        _fn("stream_my_order", "Stream my order events as NDJSON. Requires API credentials. Use --count or --duration.",
            {"type": "object", "properties": {"market": {"type": "string"}, "count": {"type": "integer", "default": 0}, "duration": {"type": "integer", "default": 0}, "compact": {"type": "boolean", "default": True}}}),
        _fn("stream_my_asset", "Stream my asset balance updates as NDJSON. Requires API credentials. Use --count or --duration.",
            {"type": "object", "properties": {"count": {"type": "integer", "default": 0}, "duration": {"type": "integer", "default": 0}, "compact": {"type": "boolean", "default": True}}}),
    ]


@agent_app.command("export-schema")
def export_schema(
    format_type: str = typer.Option("openai", "--format", "-f", help="openai (default) or anthropic"),
) -> None:
    """Output OpenAI function calling / Anthropic tool JSON schema. Pipe into agent system prompt."""
    tools = _openai_tools_schema()
    out = {"tools": tools} if format_type.lower() == "openai" else {"tool_use": tools}
    print(json.dumps(out, ensure_ascii=False, indent=2))


def _ai_help_content() -> str:
    """Token-optimized help: command names and essential args only (aligned with main --ai-help)."""
    return json.dumps(
        {
            "commands": [
                {"path": "market list-markets", "args": ["--limit"], "types": {"limit": "int"}},
                {"path": "market get-ticker", "args": ["--market"], "types": {"market": "str"}},
                {"path": "market get-orderbook", "args": ["--market", "--limit"], "types": {"market": "str", "limit": "int"}},
                {"path": "market get-candles", "args": ["--market", "--unit", "--limit", "--to"], "types": {"market": "str", "unit": "int", "limit": "int", "to": "str|None"}},
                {"path": "market get-trades", "args": ["--market", "--limit", "--cursor", "--to"], "types": {"market": "str", "limit": "int", "cursor": "str|None", "to": "str|None"}},
                {"path": "account balance", "args": ["--compact"], "types": {"compact": "bool"}},
                {"path": "order chance", "args": ["--market"], "types": {"market": "str"}},
                {"path": "order place", "args": ["--market", "--side", "--ord-type", "--volume", "--price"], "types": {"market": "str", "side": "str", "volume": "str|None", "price": "str|None"}},
                {"path": "order list", "args": ["--state", "--market"], "types": {"state": "str", "market": "str|None"}},
                {"path": "deposit list", "args": ["--currency", "--limit"], "types": {"currency": "str|None", "limit": "int"}},
                {"path": "deposit krw", "args": ["--limit"], "types": {"limit": "int"}},
                {"path": "withdraw list", "args": ["--currency", "--limit"], "types": {"currency": "str|None", "limit": "int"}},
                {"path": "withdraw chance", "args": ["--currency"], "types": {"currency": "str|None"}},
                {"path": "stream ticker", "args": ["--market", "--count", "--duration"], "types": {"market": "str", "count": "int", "duration": "int"}},
                {"path": "stream orderbook", "args": ["--market", "--count", "--duration"], "types": {"market": "str", "count": "int", "duration": "int"}},
                {"path": "stream trade", "args": ["--market", "--count", "--duration"], "types": {"market": "str", "count": "int", "duration": "int"}},
            ],
            "output": "stdout=JSON or JSONL (stream); stderr=errors with suggested_action",
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )


@agent_app.command("help")
def ai_help() -> None:
    """Print token-optimized CLI usage as JSON (command names, args, types only). For LLM consumption."""
    print(_ai_help_content())


@agent_app.command("mcp-serve")
def mcp_serve() -> None:
    """Placeholder: future stdio-based MCP server. Reads JSON-RPC from stdin, responds on stdout."""
    err = json.dumps(
        {"success": False, "error_code": "NOT_IMPLEMENTED", "message": "MCP server not implemented. Architecture reserved for future stdio JSON-RPC."},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    print(err, file=sys.stderr)
    sys.stderr.flush()
    raise typer.Exit(1)
