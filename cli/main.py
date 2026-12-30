"""The `sah` command."""

from dataclasses import dataclass

import typer

from cli.api_client import ApiClient, ApiError
from cli.commands import admin, auth, availability, bookings, catalog, profile, provider
from cli.output import console, print_error, print_success, print_warning
from cli.session_store import SessionStore

app = typer.Typer(
    help="Service at Home — book trusted professionals from your terminal.",
    no_args_is_help=True,
)

for account_command in (auth.signup, auth.login, auth.logout, auth.whoami, auth.change_password):
    app.command()(account_command)
app.add_typer(profile.profile_app, name="profile")
app.add_typer(profile.address_app, name="address")
app.command()(catalog.categories)
app.command()(catalog.search)
app.command()(catalog.show)
app.command()(catalog.quote)
app.command()(availability.availability)
app.command()(bookings.book)
app.command()(bookings.bookings)
app.add_typer(bookings.booking_app, name="booking")
provider.provider_app.add_typer(availability.hours_app, name="hours")
provider.provider_app.command("block")(availability.block_time)
provider.provider_app.command("unblock")(availability.unblock_time)
app.add_typer(provider.provider_app, name="provider")
app.add_typer(admin.admin_app, name="admin")


@dataclass
class CliContext:
    store: SessionStore
    api: ApiClient


@app.callback()
def connect(ctx: typer.Context) -> None:
    # Tests pass their own CliContext through `obj`; normal runs build the real one.
    if ctx.obj is None:
        store = SessionStore.default()
        ctx.obj = CliContext(store=store, api=ApiClient(store.api_url, token=store.token))


@app.command()
def status(ctx: typer.Context) -> None:
    """Check that the server is running and healthy."""
    report = ctx.obj.api.get("/api/health")
    if report["status"] == "ok":
        print_success(f"Server is running at {ctx.obj.store.api_url}")
    else:
        print_warning(f"Server is running, but the database is {report['database']}")


@app.command()
def config(
    ctx: typer.Context,
    api_url: str | None = typer.Option(None, "--api-url", help="Server address to use."),
) -> None:
    """Show or change CLI settings."""
    if api_url:
        ctx.obj.store.save_api_url(api_url)
        print_success("Settings saved")
    console.print(f"Server address: [bold]{ctx.obj.store.api_url}[/bold]")


def main() -> None:
    try:
        app()
    except ApiError as error:
        print_error(str(error))
        raise SystemExit(1) from error
