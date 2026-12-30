"""Account commands: sign up, log in and out, see who you are, change your password."""

from typing import Any

import typer
from rich.table import Table

from cli.output import JSON_OPTION, console, print_error, print_json, print_success, print_warning

PASSWORD_HELP = "At least 8 characters, including a letter and a number."


def signup(
    ctx: typer.Context,
    full_name: str = typer.Option(..., prompt="Full name"),
    email: str = typer.Option(..., prompt="Email"),
    phone: str = typer.Option(..., prompt="Mobile number"),
    city: str = typer.Option(..., prompt="City"),
    password: str = typer.Option(
        ..., prompt=True, hide_input=True, confirmation_prompt=True, help=PASSWORD_HELP
    ),
) -> None:
    """Create your account."""
    account = {"full_name": full_name, "email": email, "phone": phone, "city": city}
    user = ctx.obj.api.post("/api/auth/register", account | {"password": password})
    _log_in(ctx, user["email"], password)
    print_success(f"Welcome, {user['full_name']}! Your account is ready and you are logged in.")


def login(
    ctx: typer.Context,
    identifier: str = typer.Option(..., prompt="Email or mobile number"),
    password: str = typer.Option(..., prompt=True, hide_input=True),
) -> None:
    """Log in with your email address or mobile number."""
    _log_in(ctx, identifier, password)
    user = ctx.obj.api.get("/api/auth/me")
    print_success(f"Logged in as {user['full_name']}")


def logout(ctx: typer.Context) -> None:
    """Log out on all your devices."""
    if ctx.obj.store.token is None:
        print_warning("You are not logged in.")
        return
    try:
        ctx.obj.api.post("/api/auth/logout")
    finally:
        ctx.obj.store.forget_token()
    print_success("Logged out on all your devices")


def whoami(ctx: typer.Context, as_json: bool = JSON_OPTION) -> None:
    """Show the account you are logged in with."""
    require_login(ctx)
    user = ctx.obj.api.get("/api/auth/me")
    if as_json:
        print_json(user)
        return
    console.print(_account_table(user))


def change_password(
    ctx: typer.Context,
    current_password: str = typer.Option(..., prompt="Current password", hide_input=True),
    new_password: str = typer.Option(
        ...,
        prompt="New password",
        hide_input=True,
        confirmation_prompt=True,
        help=PASSWORD_HELP,
    ),
) -> None:
    """Change your password; your other devices are logged out."""
    require_login(ctx)
    email = ctx.obj.api.get("/api/auth/me")["email"]
    passwords = {"current_password": current_password, "new_password": new_password}
    ctx.obj.api.post("/api/auth/change-password", passwords)
    _log_in(ctx, email, new_password)
    print_success("Password changed. Your other devices have been logged out.")


def _log_in(ctx: typer.Context, identifier: str, password: str) -> None:
    credentials = {"identifier": identifier, "password": password}
    token = ctx.obj.api.post("/api/auth/token", credentials)["access_token"]
    ctx.obj.store.save_token(token)
    ctx.obj.api.use_token(token)


def require_login(ctx: typer.Context) -> None:
    if ctx.obj.store.token is None:
        print_error("You are not logged in. Run: sah login")
        raise typer.Exit(1)


def _account_table(user: dict[str, Any]) -> Table:
    table = Table(show_header=False, box=None, padding=(0, 2, 0, 0))
    table.add_row("[dim]Name[/dim]", f"[bold]{user['full_name']}[/bold]")
    table.add_row("[dim]Email[/dim]", user["email"])
    table.add_row("[dim]Mobile[/dim]", f"+91 {user['phone']}")
    table.add_row("[dim]City[/dim]", user["city"])
    table.add_row("[dim]Roles[/dim]", ", ".join(role.title() for role in user["roles"]))
    return table
