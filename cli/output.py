"""Consistent terminal output."""

import json
from typing import Any

import typer
from rich.console import Console

console = Console()

JSON_OPTION = typer.Option(False, "--json", help="Print the data as JSON, for scripts.")


def print_json(data: Any) -> None:
    """Plain JSON with no tables or colours, so scripts can read it."""
    typer.echo(json.dumps(data, indent=2))


def print_success(message: str) -> None:
    console.print(f"[green]✔[/green] {message}")


def print_warning(message: str) -> None:
    console.print(f"[yellow]![/yellow] {message}")


def print_error(message: str) -> None:
    console.print(f"[red]✖ {message}[/red]")
