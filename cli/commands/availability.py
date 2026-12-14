"""Working hours and time off: `sah provider hours`, `sah provider block` / `unblock`
and `sah availability`. Working hours are Indian time."""

from datetime import datetime
from typing import Any

import typer
from rich.table import Table

from cli.commands.auth import require_login
from cli.commands.catalog import local_time
from cli.output import JSON_OPTION, console, print_json, print_success, print_warning

OWN_AVAILABILITY = "/api/providers/availability"
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
TIME_FORMATS = ["%Y-%m-%d %H:%M"]

hours_app = typer.Typer(
    help="When you work. Customers can book you only in these hours.", no_args_is_help=True
)


@hours_app.command("show")
def show_hours(ctx: typer.Context, as_json: bool = JSON_OPTION) -> None:
    """Your working hours, booking policy and the times you have blocked."""
    require_login(ctx)
    own = ctx.obj.api.get(OWN_AVAILABILITY)
    if as_json:
        print_json(own)
        return
    _print_availability(own, is_own=True)


@hours_app.command("set")
def set_hours(ctx: typer.Context) -> None:
    """Enter your hours for each weekday, such as 09:00-18:00, or "off"."""
    require_login(ctx)
    current = ctx.obj.api.get(OWN_AVAILABILITY)
    console.print(
        "[dim]Indian time. Several stretches: 09:00-13:00, 16:00-20:00. "
        "Past midnight: 20:00-08:00.[/dim]"
    )
    hours = [
        entry
        for weekday, name in enumerate(WEEKDAYS)
        for entry in _ask_day(weekday, name, _day_text(current["hours"], weekday))
    ]
    policy = {
        "min_notice_hours": typer.prompt(
            "Minimum notice, in hours", default=current["min_notice_hours"], type=int
        ),
        "max_advance_days": typer.prompt(
            "How many days ahead customers can book", default=current["max_advance_days"], type=int
        ),
    }
    saved = ctx.obj.api.put(OWN_AVAILABILITY, {"hours": hours} | policy)
    print_success("Working hours saved.")
    _print_availability(saved, is_own=True)


def block_time(
    ctx: typer.Context,
    starts: datetime = typer.Option(
        ..., "--from", formats=TIME_FORMATS, help='Your local time, such as "2026-12-24 00:00".'
    ),
    ends: datetime = typer.Option(..., "--to", formats=TIME_FORMATS),
    reason: str = typer.Option("", help="Only you see this."),
) -> None:
    """Block time you are away, such as a holiday. Customers cannot book into it."""
    require_login(ctx)
    period = {
        "starts_at": starts.astimezone().isoformat(),
        "ends_at": ends.astimezone().isoformat(),
        "reason": reason,
    }
    block = ctx.obj.api.post(f"{OWN_AVAILABILITY}/blocks", period)
    print_success(f"Blocked {local_time(block['starts_at'])} to {local_time(block['ends_at'])}.")
    console.print(f"[dim]Undo with: sah provider unblock {block['id']}[/dim]")


def unblock_time(
    ctx: typer.Context,
    block_id: int = typer.Argument(..., help="ID from `sah provider hours show`."),
) -> None:
    """Remove a blocked period, so customers can book that time again."""
    require_login(ctx)
    ctx.obj.api.delete(f"{OWN_AVAILABILITY}/blocks/{block_id}")
    print_success("Blocked period removed.")


def availability(
    ctx: typer.Context,
    provider_id: int = typer.Argument(..., help="ID from `sah show`."),
    as_json: bool = JSON_OPTION,
) -> None:
    """When a provider works (no login needed)."""
    hours = ctx.obj.api.get(f"/api/providers/{provider_id}/availability")
    if as_json:
        print_json(hours)
        return
    _print_availability(hours)


def _ask_day(weekday: int, name: str, current: str) -> list[dict[str, Any]]:
    while True:
        answer = typer.prompt(name, default=current)
        try:
            return _parse_day(weekday, answer)
        except ValueError:
            print_warning('Write hours like 09:00-18:00, separate stretches with commas, or "off".')


def _parse_day(weekday: int, answer: str) -> list[dict[str, Any]]:
    if answer.strip().lower() in ("", "off"):
        return []
    entries = []
    for stretch in answer.split(","):
        starts, ends = (_clock_time(part) for part in stretch.split("-"))
        entries.append({"weekday": weekday, "starts": starts, "ends": ends})
    return entries


def _clock_time(text: str) -> str:
    """ "9:00" becomes "09:00"; anything else that is not a time raises ValueError."""
    return datetime.strptime(text.strip(), "%H:%M").strftime("%H:%M")


def _day_text(hours: list[dict[str, Any]], weekday: int) -> str:
    stretches = [
        f"{entry['starts'][:5]}-{entry['ends'][:5]}"
        for entry in hours
        if entry["weekday"] == weekday
    ]
    return ", ".join(stretches) or "off"


def _print_availability(availability: dict[str, Any], is_own: bool = False) -> None:
    _print_week(availability, is_own)
    if availability["blocked"]:
        _print_blocks(availability["blocked"], is_own)


def _print_week(availability: dict[str, Any], is_own: bool) -> None:
    if not availability["hours"]:
        if is_own:
            print_warning("Customers cannot book you until you set hours: sah provider hours set")
        else:
            console.print("This provider has not set their working hours yet.")
        return
    week = Table("Day", "Hours (Indian time)", header_style="bold")
    for weekday, name in enumerate(WEEKDAYS):
        text = _day_text(availability["hours"], weekday)
        week.add_row(name, "[dim]Off[/dim]" if text == "off" else text)
    console.print(week)
    console.print(
        f"[dim]Book at least {availability['min_notice_hours']} hours ahead, "
        f"up to {availability['max_advance_days']} days ahead.[/dim]"
    )


def _print_blocks(blocked: list[dict[str, Any]], is_own: bool) -> None:
    columns = ["ID", "Away from", "Until", "Reason"] if is_own else ["Away from", "Until"]
    table = Table(*columns, header_style="bold")
    for block in blocked:
        times = [local_time(block["starts_at"]), local_time(block["ends_at"])]
        table.add_row(*([str(block["id"]), *times, block["reason"]] if is_own else times))
    console.print(table)
