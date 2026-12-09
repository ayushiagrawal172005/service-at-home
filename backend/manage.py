"""Server administration commands (`sah-server`)."""

import typer
import uvicorn

app = typer.Typer(help="Run and administer the Service at Home server.", no_args_is_help=True)


@app.callback()
def server_commands() -> None:
    """Keeps `run` as a named sub-command while it is the only one."""


@app.command()
def run(
    host: str = typer.Option("127.0.0.1", help="Address to listen on."),
    port: int = typer.Option(8000, help="Port to listen on."),
    reload: bool = typer.Option(False, help="Restart automatically when code changes."),
) -> None:
    """Start the API server."""
    uvicorn.run("backend.main:app", host=host, port=port, reload=reload)
