"""Provider commands: `sah provider ...`."""

from typing import Any

import typer
from rich.table import Table

from cli.api_client import ApiError
from cli.commands.auth import require_login
from cli.commands.catalog import UNIT_NAMES, paise, price_label
from cli.output import JSON_OPTION, console, print_json, print_success, print_warning

OWN_PROFILE = "/api/providers/profile"
STATUS_TEXT = {
    "pending": "[yellow]Waiting for verification[/yellow]",
    "verified": "[green]Verified[/green]",
    "rejected": "[red]Not approved[/red]",
    "suspended": "[red]Suspended[/red]",
}

provider_app = typer.Typer(help="Offer your services as a professional.", no_args_is_help=True)


@provider_app.command("setup")
def setup(
    ctx: typer.Context,
    display_name: str = typer.Option(..., prompt="Name customers see (you or your business)"),
    title: str = typer.Option(..., prompt="Professional title (for example Licensed electrician)"),
    years_experience: int = typer.Option(..., prompt="Years of experience"),
    city: str = typer.Option(..., prompt="City you work in"),
    bio: str = typer.Option(..., prompt="About you (at least 20 characters)"),
) -> None:
    """Become a provider. An admin verifies your profile before customers can book you."""
    require_login(ctx)
    details = {
        "display_name": display_name,
        "title": title,
        "years_experience": years_experience,
        "city": city,
        "bio": bio,
    }
    ctx.obj.api.post(OWN_PROFILE, details)
    print_success("Provider profile created. Our team will contact you to verify it.")


@provider_app.command("me")
def show_own_profile(ctx: typer.Context, as_json: bool = JSON_OPTION) -> None:
    """Your provider profile and where its verification stands."""
    require_login(ctx)
    provider = ctx.obj.api.get("/api/providers/me")
    if as_json:
        print_json(provider)
        return
    table = _details(provider)
    table.add_row("Status", STATUS_TEXT[provider["status"]])
    if provider["verification_note"]:
        table.add_row("Note from our team", provider["verification_note"])
    console.print(table)


@provider_app.command("update")
def update_own_profile(
    ctx: typer.Context,
    display_name: str | None = typer.Option(None),
    title: str | None = typer.Option(None),
    years_experience: int | None = typer.Option(None),
    city: str | None = typer.Option(None),
    bio: str | None = typer.Option(None),
) -> None:
    """Change your provider profile; anything you leave out stays the same."""
    require_login(ctx)
    current = ctx.obj.api.get("/api/providers/me")
    given = {
        "display_name": display_name,
        "title": title,
        "years_experience": years_experience,
        "city": city,
        "bio": bio,
    }
    changes = {field: value for field, value in given.items() if value is not None}
    provider = ctx.obj.api.put(OWN_PROFILE, {field: current[field] for field in given} | changes)
    print_success("Provider profile updated")
    if current["status"] == "rejected" and provider["status"] == "pending":
        print_success("Sent to our team for review again")


@provider_app.command("view")
def view_provider(
    ctx: typer.Context,
    provider_id: int = typer.Argument(..., help="The provider's ID."),
    as_json: bool = JSON_OPTION,
) -> None:
    """A verified provider's public profile and services (no login needed)."""
    provider = ctx.obj.api.get(f"/api/providers/{provider_id}")
    services = ctx.obj.api.get("/api/services", {"provider_id": provider_id})["items"]
    if as_json:
        print_json(provider | {"services": services})
        return
    table = _details(provider)
    table.add_row("Verified since", provider["verified_on"])
    offers = [
        f"{service['title']} — {price_label(service)}  [dim](sah show {service['id']})[/dim]"
        for service in services
    ]
    table.add_row("Services", "\n".join(offers) or "None listed yet")
    console.print(table)


@provider_app.command("listings")
def list_own_listings(ctx: typer.Context, as_json: bool = JSON_OPTION) -> None:
    """Your services, and whether customers can see them."""
    require_login(ctx)
    listings = ctx.obj.api.get("/api/services/mine")
    if as_json:
        print_json(listings)
        return
    if not listings:
        console.print(
            "You have no services yet. Add one with: [bold]sah provider add-listing[/bold]"
        )
        return
    table = Table("ID", "Service", "Price", "Customers see it?", header_style="bold")
    for listing in listings:
        table.add_row(
            str(listing["id"]),
            f"{listing['title']}\n[dim]{listing['category']['name']} · {listing['city']}[/dim]",
            price_label(listing),
            _visibility(listing),
        )
    console.print(table)
    if any(listing["is_active"] and not listing["is_visible"] for listing in listings):
        console.print(
            "[dim]Services show once you are verified, while their category is offered.[/dim]"
        )


@provider_app.command("add-listing")
def add_listing(
    ctx: typer.Context,
    category_id: int = typer.Option(..., "--category", prompt="Category ID (see `sah categories`)"),
    title: str = typer.Option(..., prompt="Title (for example Ceiling fan installation)"),
    description: str = typer.Option(..., prompt="Description (at least 20 characters)"),
    pricing: str = typer.Option(..., "--type", prompt="Pricing: hourly, daily or fixed"),
    price: float = typer.Option(..., prompt="Price in ₹ (per hour, per day, or for the job)"),
    min_units: int | None = typer.Option(None, "--min", help="Fewest hours or days per booking."),
    max_units: int | None = typer.Option(None, "--max", help="Most hours or days per booking."),
    duration: int | None = typer.Option(None, help="Minutes a fixed-price job takes."),
    city: str | None = typer.Option(None),
) -> None:
    """Offer a new service. Customers see it once you are verified."""
    require_login(ctx)
    listing = {
        "category_id": category_id,
        "title": title,
        "description": description,
        "pricing_model": pricing,
        "price_paise": paise(price),
        **_booking_terms(pricing, min_units, max_units, duration),
        "city": city or typer.prompt("City", default=ctx.obj.api.get("/api/providers/me")["city"]),
    }
    created = ctx.obj.api.post("/api/services", listing)
    print_success(f"Service added: {created['title']} (ID {created['id']})")
    if not created["is_visible"]:
        print_warning("Customers will see it once our team verifies your provider profile.")


@provider_app.command("edit-listing")
def edit_listing(
    ctx: typer.Context,
    listing_id: int = typer.Argument(..., help="ID from `sah provider listings`."),
    category_id: int | None = typer.Option(None, "--category"),
    title: str | None = typer.Option(None),
    description: str | None = typer.Option(None),
    price: float | None = typer.Option(None, help="New price in ₹."),
    min_units: int | None = typer.Option(None, "--min"),
    max_units: int | None = typer.Option(None, "--max"),
    duration: int | None = typer.Option(None, help="Minutes a fixed-price job takes."),
    city: str | None = typer.Option(None),
    active: bool | None = typer.Option(None, "--active/--paused", help="Resume or pause it."),
) -> None:
    """Change one of your services; anything you leave out stays the same."""
    require_login(ctx)
    current = _own_listing(ctx, listing_id)
    given = {
        "category_id": category_id,
        "title": title,
        "description": description,
        "price_paise": None if price is None else paise(price),
        "min_units": min_units,
        "max_units": max_units,
        "duration_minutes": duration,
        "city": city,
        "is_active": active,
    }
    body = _settings_of(current) | {
        field: value for field, value in given.items() if value is not None
    }
    ctx.obj.api.put(f"/api/services/{listing_id}", body)
    print_success("Service updated")


@provider_app.command("remove-listing")
def remove_listing(
    ctx: typer.Context,
    listing_id: int = typer.Argument(..., help="ID from `sah provider listings`."),
) -> None:
    """Take a service off the platform. Bring it back with `edit-listing ID --active`."""
    require_login(ctx)
    ctx.obj.api.delete(f"/api/services/{listing_id}")
    print_success("Service removed. Customers can no longer find it.")


def _booking_terms(
    pricing: str, min_units: int | None, max_units: int | None, duration: int | None
) -> dict[str, int]:
    """Asks only what this pricing model needs: a job length, or the hours or days allowed."""
    if pricing == "fixed":
        return {"duration_minutes": duration or typer.prompt("Minutes the job takes", type=int)}
    unit = UNIT_NAMES.get(pricing, ("unit", "units"))[1]
    least = min_units or typer.prompt(f"Fewest {unit} per booking", type=int, default=1)
    most = max_units or typer.prompt(f"Most {unit} per booking", type=int, default=least)
    return {"min_units": least, "max_units": most}


def _own_listing(ctx: typer.Context, listing_id: int) -> dict[str, Any]:
    for listing in ctx.obj.api.get("/api/services/mine"):
        if listing["id"] == listing_id:
            found: dict[str, Any] = listing
            return found
    raise ApiError(f"You have no service with ID {listing_id}.")


def _settings_of(listing: dict[str, Any]) -> dict[str, Any]:
    fields = ["title", "description", "pricing_model", "price_paise", "min_units", "max_units"]
    return {field: listing[field] for field in fields} | {
        "category_id": listing["category"]["id"],
        "duration_minutes": listing["duration_minutes"],
        "city": listing["city"],
        "is_active": listing["is_active"],
    }


def _visibility(listing: dict[str, Any]) -> str:
    if not listing["is_active"]:
        return "[dim]Paused[/dim]"
    if listing["is_visible"]:
        return "[green]Yes[/green]"
    return "[yellow]Not yet[/yellow]"


def _details(provider: dict[str, Any]) -> Table:
    table = Table.grid(padding=(0, 2))
    table.add_column(style="dim")
    table.add_column()
    table.add_row("Name", f"[bold]{provider['display_name']}[/bold]  [dim]#{provider['id']}[/dim]")
    table.add_row("Title", provider["title"])
    table.add_row("City", provider["city"])
    table.add_row("Experience", f"{provider['years_experience']} years")
    table.add_row("About", provider["bio"])
    return table
