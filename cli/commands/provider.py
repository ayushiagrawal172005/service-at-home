"""Provider commands: `sah provider ...`."""

from typing import Any

import typer
from rich.table import Table

from cli.commands.auth import require_login
from cli.output import console, print_success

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
def show_own_profile(ctx: typer.Context) -> None:
    """Your provider profile and where its verification stands."""
    require_login(ctx)
    provider = ctx.obj.api.get("/api/providers/me")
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
    ctx: typer.Context, provider_id: int = typer.Argument(..., help="The provider's ID.")
) -> None:
    """A verified provider's public profile (no login needed)."""
    provider = ctx.obj.api.get(f"/api/providers/{provider_id}")
    table = _details(provider)
    table.add_row("Verified since", provider["verified_on"])
    console.print(table)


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
