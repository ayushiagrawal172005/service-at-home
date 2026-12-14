"""Profile and saved-address commands: `sah profile ...` and `sah address ...`."""

from typing import Any

import typer
from rich.table import Table

from cli.commands.auth import require_login, whoami
from cli.output import JSON_OPTION, console, print_json, print_success

profile_app = typer.Typer(help="View or update your personal details.", no_args_is_help=True)
address_app = typer.Typer(help="Manage the addresses you book services at.", no_args_is_help=True)

profile_app.command("show")(whoami)


@profile_app.command("update")
def update_profile(
    ctx: typer.Context,
    full_name: str | None = typer.Option(None, help="Your new full name."),
    city: str | None = typer.Option(None, help="Your new city."),
) -> None:
    """Change your name or city; anything you leave out is asked for."""
    require_login(ctx)
    current = ctx.obj.api.get("/api/auth/me")
    changes = {
        "full_name": full_name or typer.prompt("Full name", default=current["full_name"]),
        "city": city or typer.prompt("City", default=current["city"]),
    }
    ctx.obj.api.put("/api/users/profile", changes)
    print_success("Profile updated")


@address_app.command("list")
def list_addresses(ctx: typer.Context, as_json: bool = JSON_OPTION) -> None:
    """Show your saved addresses."""
    require_login(ctx)
    addresses = ctx.obj.api.get("/api/users/addresses")
    if as_json:
        print_json(addresses)
        return
    if not addresses:
        console.print("You have no saved addresses yet. Add one with: [bold]sah address add[/bold]")
        return
    console.print(_address_table(addresses))


@address_app.command("add")
def add_address(
    ctx: typer.Context,
    label: str = typer.Option(..., prompt="Label (for example Home or Office)"),
    line1: str = typer.Option(..., prompt="House / flat and street"),
    line2: str = typer.Option(
        "", prompt="Area or landmark (optional)", show_default=False, help="Optional."
    ),
    city: str = typer.Option(..., prompt="City"),
    state: str = typer.Option(..., prompt="State"),
    pincode: str = typer.Option(..., prompt="PIN code"),
) -> None:
    """Save a new address."""
    require_login(ctx)
    details = {
        "label": label,
        "line1": line1,
        "line2": line2,
        "city": city,
        "state": state,
        "pincode": pincode,
    }
    address = ctx.obj.api.post("/api/users/addresses", details)
    print_success(f"Address saved: {address['label']} (ID {address['id']})")


@address_app.command("remove")
def remove_address(
    ctx: typer.Context, address_id: int = typer.Argument(..., help="ID from `sah address list`.")
) -> None:
    """Remove a saved address."""
    require_login(ctx)
    ctx.obj.api.delete(f"/api/users/addresses/{address_id}")
    print_success("Address removed")


def _address_table(addresses: list[dict[str, Any]]) -> Table:
    table = Table("ID", "Label", "Address", header_style="bold", box=None, padding=(0, 2, 0, 0))
    for address in addresses:
        table.add_row(str(address["id"]), address["label"], _one_line(address))
    return table


def _one_line(address: dict[str, Any]) -> str:
    parts = [address["line1"], address["line2"], address["city"], address["state"]]
    return ", ".join(part for part in parts if part) + f" {address['pincode']}"
