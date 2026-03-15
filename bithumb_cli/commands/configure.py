"""
Configure command: interactive prompt for api_key and secret_key, save to ~/.bithumb/config.json.
"""

from __future__ import annotations

from pathlib import Path

import typer

from bithumb_cli.auth import DEFAULT_CONFIG_PATH, BithumbCredentials, save_config

configure_app = typer.Typer(help="Configure Bithumb API credentials (saved to ~/.bithumb/config.json).")


@configure_app.callback(invoke_without_command=True)
def configure(
    ctx: typer.Context,
    config_path: Path = typer.Option(
        None,
        "--config-path",
        "-c",
        path_type=Path,
        help="Override config file path (default: ~/.bithumb/config.json).",
    ),
) -> None:
    """
    Interactively set Bithumb API credentials and save to config file.

    Prompts for api_key and secret_key (secret_key is masked). If the config
    file already exists, asks for confirmation before overwriting. File is
    written with permissions 0o600 (read/write owner only).
    """
    path = config_path or DEFAULT_CONFIG_PATH
    if path.exists():
        overwrite = typer.confirm(
            f"Config file already exists at {path}. Overwrite?",
            default=False,
        )
        if not overwrite:
            typer.echo("Aborted.", err=True)
            raise typer.Exit(0)
    api_key = typer.prompt("Bithumb API Key", hide_input=False)
    secret_key = typer.prompt("Bithumb Secret Key", hide_input=True)
    if not api_key or not secret_key:
        typer.echo("API key and secret key are required.", err=True)
        raise typer.Exit(1)
    creds = BithumbCredentials(api_key=api_key.strip(), secret_key=secret_key.strip())
    save_config(creds, path=path)
    typer.echo(f"Credentials saved to {path} (mode 0o600).", err=True)
