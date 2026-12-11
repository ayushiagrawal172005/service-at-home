"""Server administration commands (`sah-server`)."""

import typer
import uvicorn

from backend.core.config import Settings
from backend.core.database import Database
from backend.core.errors import DomainError
from backend.core.security import PasswordHasher, TokenService
from backend.modules.auth.rate_limiter import LoginRateLimiter
from backend.modules.auth.service import AuthService
from backend.modules.categories.repository import CategoryRepository
from backend.modules.categories.seed_data import load_catalogue
from backend.modules.categories.service import CategoryService
from backend.modules.users.domain import AccountDetails, NewPassword
from backend.modules.users.repository import UserRepository

app = typer.Typer(help="Run and administer the Service at Home server.", no_args_is_help=True)


@app.command()
def run(
    host: str = typer.Option("127.0.0.1", help="Address to listen on."),
    port: int = typer.Option(8000, help="Port to listen on."),
    reload: bool = typer.Option(False, help="Restart automatically when code changes."),
) -> None:
    """Start the API server."""
    uvicorn.run("backend.main:app", host=host, port=port, reload=reload)


@app.command()
def migrate() -> None:
    """Create the database tables, or update them to the latest version."""
    Database(Settings.from_environment().database_url).migrate()
    typer.secho("✔ Database is up to date", fg="green")


@app.command("seed-categories")
def seed_categories() -> None:
    """Load the starting service categories into an empty catalogue."""
    database = Database(Settings.from_environment().database_url)
    with database.transaction() as session:
        loaded = load_catalogue(CategoryService(CategoryRepository(session)))
    if loaded:
        typer.secho("✔ Service categories loaded", fg="green")
    else:
        typer.secho("! Categories already exist, so nothing was loaded", fg="yellow")


@app.command("create-admin")
def create_admin(
    full_name: str = typer.Option(..., prompt="Full name"),
    email: str = typer.Option(..., prompt="Email"),
    phone: str = typer.Option(..., prompt="Mobile number"),
    city: str = typer.Option(..., prompt="City"),
    password: str = typer.Option(..., prompt=True, hide_input=True, confirmation_prompt=True),
) -> None:
    """Create an administrator account (admins cannot sign up through the apps)."""
    settings = Settings.from_environment()
    try:
        details = AccountDetails.create(full_name=full_name, email=email, phone=phone, city=city)
        with Database(settings.database_url).transaction() as session:
            auth = AuthService(
                UserRepository(session),
                hasher=PasswordHasher(settings.password_hash_rounds),
                tokens=TokenService(settings.secret_key),
                login_limiter=LoginRateLimiter(),
            )
            admin = auth.create_admin(details, NewPassword(password))
    except DomainError as error:
        typer.secho(f"✖ {error.message}", fg="red")
        raise typer.Exit(1) from error
    typer.secho(f"✔ Admin account created for {admin.email}", fg="green")
