"""Administrator commands: `sah admin ...`."""

from typing import Any

import typer
from rich.table import Table

from cli.api_client import ApiError
from cli.commands.auth import require_login
from cli.commands.bookings import status_label
from cli.commands.catalog import local_time, rupees
from cli.output import JSON_OPTION, console, print_json, print_success

ADMIN_CATEGORIES = "/api/admin/categories"
ADMIN_PROVIDERS = "/api/admin/providers"
ADMIN_USERS = "/api/admin/users"
AUDIT_ACTIONS = {
    "provider.approve": "Approved provider",
    "provider.reject": "Rejected provider",
    "provider.suspend": "Suspended provider",
    "category.create": "Added category",
    "category.update": "Changed category",
    "user.suspend": "Suspended account",
    "user.activate": "Activated account",
    "booking.cancel": "Cancelled booking",
}
COMMISSION_HELP = "Commission in percent, such as 12.5, or 'default' for the platform rate."

admin_app = typer.Typer(help="Run the platform (administrators only).", no_args_is_help=True)
category_app = typer.Typer(help="Manage service categories.", no_args_is_help=True)
admin_app.add_typer(category_app, name="category")


@admin_app.command("providers")
def list_providers(
    ctx: typer.Context,
    status: str = typer.Option("pending", help="pending, verified, rejected, suspended or all."),
    as_json: bool = JSON_OPTION,
) -> None:
    """Providers to review, oldest first, with their contact details."""
    require_login(ctx)
    providers = ctx.obj.api.get(ADMIN_PROVIDERS, {"status": "" if status == "all" else status})
    if as_json:
        print_json(providers)
        return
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


@admin_app.command("dashboard")
def dashboard(ctx: typer.Context, as_json: bool = JSON_OPTION) -> None:
    """Platform figures: accounts, providers, services, bookings and money."""
    require_login(ctx)
    figures = ctx.obj.api.get("/api/admin/dashboard")
    if as_json:
        print_json(figures)
        return
    table = Table.grid(padding=(0, 3))
    table.add_column(style="dim")
    table.add_column(justify="right")
    table.add_row("Accounts", str(figures["users"]))
    table.add_row("Providers", str(figures["providers"]))
    table.add_row("  verified", str(figures["verified_providers"]))
    table.add_row("  waiting for review", str(figures["pending_verifications"]))
    table.add_row("Live services", str(figures["live_listings"]))
    for status, count in figures["bookings_by_status"].items():
        table.add_row(f"Bookings {status.replace('_', ' ')}", str(count))
    table.add_row("Completed bookings value", rupees(figures["completed_value_paise"]))
    table.add_row("Commission earned", f"[bold]{rupees(figures['commission_paise'])}[/bold]")
    console.print(table)


@admin_app.command("users")
def list_users(
    ctx: typer.Context,
    search: str = typer.Option("", "--search", "-q", help="Part of a name, email or mobile."),
    role: str = typer.Option("", help="provider or admin; everyone when left out."),
    as_json: bool = JSON_OPTION,
) -> None:
    """Find accounts, newest first (up to 50)."""
    require_login(ctx)
    accounts = ctx.obj.api.get(ADMIN_USERS, {"q": search, "role": role or None})
    if as_json:
        print_json(accounts)
        return
    if not accounts:
        console.print("No accounts match.")
        return
    table = Table("ID", "Name", "Contact", "Roles", "Status", header_style="bold")
    for account in accounts:
        roles = ["admin"] if account["is_admin"] else []
        if account["provider_status"]:
            roles.append(f"provider ({account['provider_status']})")
        table.add_row(
            str(account["id"]),
            account["full_name"],
            f"{account['email']}\n{account['phone']}",
            ", ".join(roles) or "customer",
            "[green]Active[/green]" if account["is_active"] else "[red]Suspended[/red]",
        )
    console.print(table)


@admin_app.command("suspend")
def suspend_user(
    ctx: typer.Context,
    user_id: int = typer.Argument(..., help="ID from `sah admin users`."),
    reason: str = typer.Option("", help="Kept in the audit log."),
) -> None:
    """Log someone out everywhere and keep them out; their services are hidden."""
    require_login(ctx)
    account = ctx.obj.api.put(f"{ADMIN_USERS}/{user_id}/suspend", {"reason": reason})
    print_success(f"{account['full_name']} is suspended.")


@admin_app.command("activate")
def activate_user(
    ctx: typer.Context,
    user_id: int = typer.Argument(..., help="ID from `sah admin users`."),
    reason: str = typer.Option("", help="Kept in the audit log."),
) -> None:
    """Let a suspended account log in again."""
    require_login(ctx)
    account = ctx.obj.api.put(f"{ADMIN_USERS}/{user_id}/activate", {"reason": reason})
    print_success(f"{account['full_name']} is active again.")


@admin_app.command("bookings")
def list_bookings(
    ctx: typer.Context,
    status: str = typer.Option(
        "", help="pending, accepted, in_progress, completed, rejected or cancelled."
    ),
    as_json: bool = JSON_OPTION,
) -> None:
    """Every booking on the platform, latest first."""
    require_login(ctx)
    found = ctx.obj.api.get("/api/admin/bookings", {"status": status or None})
    if as_json:
        print_json(found)
        return
    if not found:
        console.print("No bookings found.")
        return
    table = Table("ID", "Service", "When", "Status", "Total", header_style="bold")
    for booking in found:
        people = f"{booking['customer_name']} → {booking['provider']['display_name']}"
        table.add_row(
            str(booking["id"]),
            f"{booking['service_title']}\n[dim]{people}[/dim]",
            local_time(booking["starts_at"]),
            status_label(booking["status"]),
            rupees(booking["total_paise"]),
        )
    console.print(table)
    console.print("[dim]Details: sah booking show ID · cancel with: sah booking cancel ID[/dim]")


@admin_app.command("audit-log")
def audit_log(ctx: typer.Context, as_json: bool = JSON_OPTION) -> None:
    """The latest 100 admin actions, newest first."""
    require_login(ctx)
    entries = ctx.obj.api.get("/api/admin/audit-log")
    if as_json:
        print_json(entries)
        return
    if not entries:
        console.print("No admin actions yet.")
        return
    table = Table("When", "Admin", "Action", "Details", header_style="bold")
    for entry in entries:
        table.add_row(
            local_time(entry["at"]),
            entry["admin_name"],
            AUDIT_ACTIONS[entry["action"]],
            entry["details"],
        )
    console.print(table)


@category_app.command("list")
def list_categories(ctx: typer.Context, as_json: bool = JSON_OPTION) -> None:
    """Show every category, including disabled ones."""
    require_login(ctx)
    catalogue = ctx.obj.api.get(ADMIN_CATEGORIES)
    if as_json:
        print_json(catalogue)
        return
    table = Table("ID", "Name", "Status", "Commission", "Order", header_style="bold", box=None)
    for category in catalogue:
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
