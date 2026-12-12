"""Administrator commands: `sah admin ...`."""

from typing import Any

import typer
from rich.table import Table

from cli.api_client import ApiError
from cli.commands.auth import require_login
from cli.output import console, print_success

ADMIN_CATEGORIES = "/api/admin/categories"
ADMIN_PROVIDERS = "/api/admin/providers"
COMMISSION_HELP = "Commission in percent, such as 12.5, or 'default' for the platform rate."

admin_app = typer.Typer(help="Run the platform (administrators only).", no_args_is_help=True)
category_app = typer.Typer(help="Manage service categories.", no_args_is_help=True)
admin_app.add_typer(category_app, name="category")


@admin_app.command("providers")
def list_providers(
    ctx: typer.Context,
    status: str = typer.Option("pending", help="pending, verified, rejected, suspended or all."),
) -> None:
    """Providers to review, oldest first, with their contact details."""
    require_login(ctx)
    query = "" if status == "all" else f"?status={status}"
    providers = ctx.obj.api.get(ADMIN_PROVIDERS + query)
    if not providers:
        console.print("No providers found." if status == "all" else f"No {status} providers.")
        return
    table = Table("ID", "Provider", "City", "Experience", "Contact", "Status", header_style="bold")
    for provider in providers:
        account = provider["user"]
        table.add_row(
            str(provider["id"]),
            f"{provider['display_name']}\n[dim]{provider['title']}[/dim]",
            provider["city"],
            f"{provider['years_experience']} years",
            f"{account['full_name']}\n{account['phone']}\n{account['email']}",
            provider["status"],
        )
    console.print(table)


@admin_app.command("verify")
def verify_provider(
    ctx: typer.Context,
    provider_id: int = typer.Argument(..., help="ID from `sah admin providers`."),
    approve: bool = typer.Option(False, "--approve", help="Approve, or reinstate if suspended."),
    reject: bool = typer.Option(False, "--reject"),
    suspend: bool = typer.Option(False, "--suspend", help="Hide a verified provider."),
    note: str = typer.Option("", help="Shown to the provider; required to reject or suspend."),
) -> None:
    """Record your decision after checking a provider's documents."""
    choices = {"approve": approve, "reject": reject, "suspend": suspend}
    decisions = [decision for decision, chosen in choices.items() if chosen]
    if len(decisions) != 1:
        raise ApiError("Choose one of --approve, --reject or --suspend.")
    require_login(ctx)
    body = {"decision": decisions[0], "note": note}
    provider = ctx.obj.api.put(f"{ADMIN_PROVIDERS}/{provider_id}/verify", body)
    print_success(f"{provider['display_name']} is now {provider['status']}")


@category_app.command("list")
def list_categories(ctx: typer.Context) -> None:
    """Show every category, including disabled ones."""
    require_login(ctx)
    table = Table("ID", "Name", "Status", "Commission", "Order", header_style="bold", box=None)
    for category in ctx.obj.api.get(ADMIN_CATEGORIES):
        table.add_row(*_row(category, indent=""))
        for subcategory in category["subcategories"]:
            table.add_row(*_row(subcategory, indent="  └ "))
    console.print(table)


@category_app.command("add")
def add_category(
    ctx: typer.Context,
    name: str = typer.Option(..., prompt="Name"),
    description: str = typer.Option("", help="A short line customers see."),
    parent: int | None = typer.Option(None, help="Parent category ID, to add a subcategory."),
    commission: str = typer.Option("default", help=COMMISSION_HELP),
) -> None:
    """Add a category, or a subcategory with --parent."""
    require_login(ctx)
    body = {
        "name": name,
        "description": description,
        "parent_id": parent,
        "commission_bps": _basis_points(commission),
    }
    category = ctx.obj.api.post(ADMIN_CATEGORIES, body)
    print_success(f"Category added: {category['name']} (ID {category['id']})")


@category_app.command("edit")
def edit_category(
    ctx: typer.Context,
    category_id: int = typer.Argument(..., help="ID from `sah admin category list`."),
    name: str | None = typer.Option(None),
    description: str | None = typer.Option(None),
    order: int | None = typer.Option(None, help="Position in the list; lower comes first."),
    commission: str | None = typer.Option(None, help=COMMISSION_HELP),
) -> None:
    """Change a category; anything you leave out stays the same."""
    changes: dict[str, Any] = {}
    if name is not None:
        changes["name"] = name
    if description is not None:
        changes["description"] = description
    if order is not None:
        changes["sort_order"] = order
    if commission is not None:
        changes["commission_bps"] = _basis_points(commission)
    _update(ctx, category_id, changes)
    print_success("Category updated")


@category_app.command("disable")
def disable_category(ctx: typer.Context, category_id: int) -> None:
    """Hide a category (and its subcategories) from customers."""
    _update(ctx, category_id, {"is_active": False})
    print_success("Category disabled")


@category_app.command("enable")
def enable_category(ctx: typer.Context, category_id: int) -> None:
    """Show a disabled category to customers again."""
    _update(ctx, category_id, {"is_active": True})
    print_success("Category enabled")


def _update(ctx: typer.Context, category_id: int, changes: dict[str, Any]) -> None:
    """Sends the category's current settings with the given changes applied."""
    require_login(ctx)
    current = _find(ctx.obj.api.get(ADMIN_CATEGORIES), category_id)
    fields = ["name", "description", "sort_order", "is_active", "commission_bps"]
    body = {field: current[field] for field in fields} | changes
    ctx.obj.api.put(f"{ADMIN_CATEGORIES}/{category_id}", body)


def _find(tree: list[dict[str, Any]], category_id: int) -> dict[str, Any]:
    for category in tree:
        candidates: list[dict[str, Any]] = [category, *category["subcategories"]]
        for candidate in candidates:
            if candidate["id"] == category_id:
                return candidate
    raise ApiError(f"There is no category with ID {category_id}.")


def _basis_points(commission: str) -> int | None:
    if commission.strip().lower() == "default":
        return None
    try:
        return round(float(commission.rstrip("%")) * 100)
    except ValueError as error:
        raise ApiError("Commission must be a number, such as 12.5, or 'default'.") from error


def _row(category: dict[str, Any], indent: str) -> list[str]:
    bps = category["commission_bps"]
    return [
        str(category["id"]),
        indent + category["name"],
        "[green]Active[/green]" if category["is_active"] else "[red]Disabled[/red]",
        "Platform default" if bps is None else f"{bps / 100:g}%",
        str(category["sort_order"]),
    ]
