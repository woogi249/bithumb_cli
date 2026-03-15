# Bithumb CLI

AI-agent-first Bithumb CLI with predictable JSON output. Standalone package for [Bithumb](https://www.bithumb.com) exchange using **API v2.1.5** (JWT authentication, REST).

## Features

- **Machine-readable output**: Default `--output json` prints only `{"success": true, "data": ...}` to stdout; errors go to stderr as JSON with `error_code`, `message`, `suggested_action`.
- **Human-friendly**: Use `--output rich` for tables and formatted output.
- **Commands**: `market` (list-markets, get-ticker, get-orderbook), `account` (balance), `order` (chance, place, list, get, cancel), `deposit` (list, get), `withdraw` (list, get), `service` (wallet-status), `configure` (save API credentials).

## Install

From the `bithumb_cli` directory:

```bash
poetry install
```

This installs the `bithumb` console script.

## Configure

Set API credentials (v2.1.5 API Key and Secret Key from Bithumb):

```bash
bithumb configure
```

Or use environment variables:

- `BITHUMB_API_KEY`
- `BITHUMB_SECRET_KEY`

Config file is saved to `~/.bithumb/config.json` (mode 0o600).

## Usage

- **List markets**: `bithumb market list-markets`
- **Ticker**: `bithumb market get-ticker --market KRW-BTC`
- **Orderbook**: `bithumb market get-orderbook --market KRW-BTC`
- **Balance**: `bithumb account balance` (requires credentials)
- **Order chance**: `bithumb order chance --market KRW-BTC`
- **Place order**: `bithumb order place --market KRW-BTC --side bid --ord-type limit --volume 0.001 --price 50000000`
- **List orders**: `bithumb order list --state wait`
- **Cancel order**: `bithumb order cancel <uuid>`
- **AI help**: `bithumb --ai-help` (prints token-optimized command list as JSON for LLM agents)

## API

- **Base URL**: `https://api.bithumb.com`
- **Authentication**: JWT (v2.1.5) with `access_key`, `nonce` (UUID), `timestamp` (ms), and optional `query_hash` (SHA512) for signed requests.
- **Docs**: [Bithumb API v2.1.5](https://apidocs.bithumb.com/v2.1.5/reference), [Authentication](https://apidocs.bithumb.com/v2.1.5/docs/%EC%9D%B8%EC%A6%9D-%ED%97%A4%EB%8D%94-%EB%A7%8C%EB%93%A4%EA%B8%B0).

## Development

- **Tests**: `poetry run pytest` (uses respx to mock HTTP; no real API calls).
- **Lint**: Run your preferred linter on `bithumb_cli/` and `tests/`.

## License

MIT.
