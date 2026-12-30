"""Booking commands: `sah book`, `sah bookings` and `sah booking ...`."""

from collections.abc import Callable
from datetime import datetime
from typing import Any

import typer
from rich.table import Table

from cli.commands.auth import require_login
from cli.commands.catalog import local_time, price_table, rupees
from cli.output import JSON_OPTION, console, print_json, print_success, print_warning

STATUS_STYLES = {
    "pending": "yellow",
    "accepted": "blue",
    "in_progress": "cyan",
    "completed": "green",
    "rejected": "red",
    "cancelled": "dim",
}
# How a step reads in the history; the other statuses read as themselves.
HAPPENED = {"pending": "Requested", "in_progress": "Work started"}
ACTION_HELP = {
    "accept": "Accept a booking request (providers).",
    "reject": "Reject a booking request (providers).",
    "start": "Mark that the work has started (providers).",
    "complete": "Mark that the work is done (providers).",
    "cancel": "Cancel a booking before the work starts.",
}

booking_app = typer.Typer(help="See one booking and move it along.", no_args_is_help=True)


def book(
    ctx: typer.Context,
    listing_id: int = typer.Argument(..., help="ID from `sah search`."),
    start: datetime = typer.Option(
        ...,
        formats=["%Y-%m-%d %H:%M"],
        prompt="Start (YYYY-MM-DD HH:MM)",
        help='Your local time, such as "2026-12-20 10:00".',
    ),
    units: int = typer.Option(1, help="Hours or days to book; a fixed-price job is 1."),
    address_id: int | None = typer.Option(
        None, "--address", help="ID from `sah address list`; asked if left out."
    ),
    notes: str = typer.Option("", help="Anything the provider should know."),
) -> None:
    """Request a booking. You see the full price before anything is sent."""
    require_login(ctx)
    address_id = address_id or _choose_address(ctx)
    starts_at = start.astimezone().isoformat()
    quote = ctx.obj.api.post(
        "/api/bookings/quote", {"listing_id": listing_id, "starts_at": starts_at, "units": units}
    )
    console.print(price_table(quote["lines"], quote["total_paise"]))
    console.print(f"[dim]{local_time(quote['starts_at'])} to {local_time(quote['ends_at'])}[/dim]")
    if not typer.confirm("Send this booking request?", default=True):
        print_warning("Nothing was booked.")
        return
    booking = ctx.obj.api.post(
        "/api/bookings",
        {
            "listing_id": listing_id,
            "starts_at": starts_at,
            "units": units,
            "address_id": address_id,
            "notes": notes,
        },
    )
    print_success(
        f"Booking request sent (ID {booking['id']}). The provider will accept or reject it."
    )
    console.print(f"[dim]Follow it with: sah booking show {booking['id']}[/dim]")


def bookings(
    ctx: typer.Context,
    side: str = typer.Option(
        "customer", "--as", help="customer for bookings you made, provider for ones made with you."
    ),
    status: str = typer.Option(
        "", help="pending, accepted, in_progress, completed, rejected or cancelled."
    ),
    as_json: bool = JSON_OPTION,
) -> None:
    """Your bookings, latest first."""
    require_login(ctx)
    found = ctx.obj.api.get("/api/bookings", {"as": side, "status": status or None})
    if as_json:
        print_json(found)
        return
    if not found:
        console.print("No bookings yet." if not status else f"No {_status_text(status)} bookings.")
        return
    as_provider = side == "provider"
    table = Table(
        "ID", "Service", "When", "Status", "You earn" if as_provider else "Total",
        header_style="bold",
    )  # fmt: skip
    for booking in found:
        who = booking["customer_name"] if as_provider else booking["provider"]["display_name"]
        amount = booking["provider_earning_paise"] if as_provider else booking["total_paise"]
        table.add_row(
            str(booking["id"]),
            f"{booking['service_title']}\n[dim]{who}[/dim]",
            local_time(booking["starts_at"]),
            status_label(booking["status"]),
            rupees(amount),
        )
    console.print(table)
    console.print("[dim]Details: sah booking show ID[/dim]")


@booking_app.command("show")
def show_booking(
    ctx: typer.Context,
    booking_id: int = typer.Argument(..., help="ID from `sah bookings`."),
    as_json: bool = JSON_OPTION,
) -> None:
    """Everything about one booking, with its history."""
    require_login(ctx)
    booking = ctx.obj.api.get(f"/api/bookings/{booking_id}")
    if as_json:
        print_json(booking)
        return
    _print_booking(booking)


def _action_command(action: str) -> Callable[..., None]:
    def command(
        ctx: typer.Context,
        booking_id: int = typer.Argument(..., help="ID from `sah bookings`."),
        reason: str = typer.Option("", help="Shown to the other person."),
    ) -> None:
        require_login(ctx)
        booking = ctx.obj.api.put(f"/api/bookings/{booking_id}/{action}", {"reason": reason})
        print_success(f"Booking {booking_id} is now {_status_text(booking['status'])}.")

    command.__doc__ = ACTION_HELP[action]
    return command


for _action in ACTION_HELP:
    booking_app.command(_action)(_action_command(_action))


def _choose_address(ctx: typer.Context) -> int:
    addresses = ctx.obj.api.get("/api/users/addresses")
    if not addresses:
        print_warning("Add the address for the service first: sah address add")
        raise typer.Exit(1)
    for address in addresses:
        console.print(f"  [bold]{address['id']}[/bold]  {address['label']} — {address['line1']}")
    chosen: int = typer.prompt("Address ID", default=addresses[0]["id"], type=int)
    return chosen


def _print_booking(booking: dict[str, Any]) -> None:
    table = Table.grid(padding=(0, 2))
    table.add_column(style="dim")
    table.add_column()
    table.add_row("Booking", f"[bold]#{booking['id']}[/bold]  {status_label(booking['status'])}")
    table.add_row("Service", booking["service_title"])
    table.add_row("Provider", booking["provider"]["display_name"])
    table.add_row("Customer", booking["customer_name"])
    table.add_row("When", f"{local_time(booking['starts_at'])} to {local_time(booking['ends_at'])}")
    table.add_row("Address", booking["address_text"])
    if booking["notes"]:
        table.add_row("Notes", booking["notes"])
    console.print(table)
    console.print()
    console.print(price_table(booking["price_lines"], booking["total_paise"]))
    if booking["provider_earning_paise"] is not None:
        console.print(f"[dim]You earn {rupees(booking['provider_earning_paise'])}[/dim]")
    console.print("\n[bold]History[/bold]")
    for event in booking["events"]:
        note = f" — {event['note']}" if event["note"] else ""
        happened = HAPPENED.get(event["to_status"], event["to_status"].capitalize())
        console.print(
            f"  [dim]{local_time(event['at'])}[/dim]  {happened} by the {event['party']}{note}"
        )
    if booking["actions"]:
        steps = " · ".join(f"sah booking {action} {booking['id']}" for action in booking["actions"])
        console.print(f"\n[dim]Next: {steps}[/dim]")


def _status_text(status: str) -> str:
    return status.replace("_", " ")


def status_label(status: str) -> str:
    style = STATUS_STYLES[status]
    return f"[{style}]{_status_text(status).capitalize()}[/{style}]"
