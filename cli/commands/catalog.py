"""Browsing the catalogue: `sah categories`, `sah search`, `sah show` and `sah quote`."""

from datetime import datetime
from typing import Any

import typer
from rich.table import Table
from rich.tree import Tree

from cli.output import JSON_OPTION, console, print_json

UNIT_NAMES = {"hourly": ("hour", "hours"), "daily": ("day", "days")}
SORT_HELP = "recommended, price_low, price_high, experience or newest."


def categories(ctx: typer.Context, as_json: bool = JSON_OPTION) -> None:
    """Show the service categories (no login needed)."""
    catalogue = ctx.obj.api.get("/api/categories")
    if as_json:
        print_json(catalogue)
        return
    if not catalogue:
        console.print("There are no service categories yet.")
        return
    tree = Tree("[bold]Service categories[/bold]  [dim]#ID · name for --category[/dim]")
    for category in catalogue:
        branch = tree.add(f"[bold]{category['name']}[/bold] {_ids(category)}")
        for subcategory in category["subcategories"]:
            branch.add(f"{subcategory['name']} {_ids(subcategory)}")
    console.print(tree)


def search(
    ctx: typer.Context,
    query: str = typer.Option("", "--query", "-q", help="Words to look for."),
    category: str = typer.Option(
        "", help="Category slug as shown by `sah categories`, such as electricians."
    ),
    city: str = typer.Option(""),
    min_price: float | None = typer.Option(None, help="Lowest price in ₹."),
    max_price: float | None = typer.Option(None, help="Highest price in ₹."),
    pricing: str = typer.Option("", "--type", help="hourly, daily or fixed."),
    sort: str = typer.Option("recommended", help=SORT_HELP),
    page: int = typer.Option(1),
    as_json: bool = JSON_OPTION,
) -> None:
    """Find services you can book (no login needed)."""
    filters = {
        "q": query,
        "category": category,
        "city": city,
        "min_price_paise": None if min_price is None else paise(min_price),
        "max_price_paise": None if max_price is None else paise(max_price),
        "pricing_model": pricing,
        "sort": sort,
        "page": page,
    }
    results = ctx.obj.api.get("/api/services", filters)
    if as_json:
        print_json(results)
        return
    if not results["items"]:
        console.print("No services match your search.")
        return
    table = Table("ID", "Service", "City", "Price", header_style="bold")
    for listing in results["items"]:
        offered_by = f"{listing['provider']['display_name']} · {listing['category']['name']}"
        table.add_row(
            str(listing["id"]),
            f"{listing['title']}\n[dim]{offered_by}[/dim]",
            listing["city"],
            price_label(listing),
        )
    console.print(table)
    console.print(
        f"[dim]Page {results['page']} of {results['pages']} · {results['total']} found[/dim]"
    )
    if results["page"] < results["pages"]:
        console.print(f"[dim]Next page: add --page {results['page'] + 1}[/dim]")


def show(
    ctx: typer.Context,
    listing_id: int = typer.Argument(..., help="ID from `sah search`."),
    as_json: bool = JSON_OPTION,
) -> None:
    """Everything about one service (no login needed)."""
    listing = ctx.obj.api.get(f"/api/services/{listing_id}")
    if as_json:
        print_json(listing)
        return
    provider = listing["provider"]
    table = Table.grid(padding=(0, 2))
    table.add_column(style="dim")
    table.add_column()
    table.add_row("Service", f"[bold]{listing['title']}[/bold]  [dim]#{listing['id']}[/dim]")
    table.add_row("Category", listing["category"]["name"])
    table.add_row("Price", price_label(listing))
    table.add_row("Booking", booking_terms(listing))
    table.add_row("City", listing["city"])
    table.add_row(
        "Provider",
        f"{provider['display_name']} — {provider['title']}, {provider['years_experience']} years"
        f"  [dim](sah provider view {provider['id']})[/dim]",
    )
    table.add_row("About", listing["description"])
    console.print(table)
    console.print(
        f'[dim]Price for your dates: sah quote {listing["id"]} --start "YYYY-MM-DD HH:MM"'
        f" --units {listing['min_units']}[/dim]"
    )


def quote(
    ctx: typer.Context,
    listing_id: int = typer.Argument(..., help="ID from `sah search`."),
    start: datetime = typer.Option(
        ..., formats=["%Y-%m-%d %H:%M"], help='Your local time, such as "2026-12-20 10:00".'
    ),
    units: int = typer.Option(1, help="Hours or days to book; a fixed-price job is 1."),
    as_json: bool = JSON_OPTION,
) -> None:
    """The full price of a booking, without booking (no login needed)."""
    request = {
        "listing_id": listing_id,
        "starts_at": start.astimezone().isoformat(),
        "units": units,
    }
    breakdown = ctx.obj.api.post("/api/bookings/quote", request)
    if as_json:
        print_json(breakdown)
        return
    console.print(price_table(breakdown["lines"], breakdown["total_paise"]))
    console.print(
        f"[dim]{local_time(breakdown['starts_at'])} to {local_time(breakdown['ends_at'])}[/dim]"
    )


def price_table(lines: list[dict[str, Any]], total_paise: int) -> Table:
    table = Table.grid(padding=(0, 3))
    table.add_column()
    table.add_column(justify="right")
    for line in lines:
        table.add_row(line["label"], rupees(line["amount_paise"]))
    table.add_row("[bold]Total[/bold]", f"[bold]{rupees(total_paise)}[/bold]")
    return table


def local_time(iso_time: str) -> str:
    """20 Dec 2026, 10:00 AM in this computer's time zone."""
    return datetime.fromisoformat(iso_time).astimezone().strftime("%d %b %Y, %I:%M %p")


def paise(rupees: float) -> int:
    return round(rupees * 100)


def rupees(amount_paise: int) -> str:
    """₹1,23,456 or ₹499.50: grouped the Indian way."""
    whole, fraction = divmod(amount_paise, 100)
    digits = str(whole)
    head, tail = digits[:-3], digits[-3:]
    groups = [head[max(end - 2, 0) : end] for end in range(len(head), 0, -2)][::-1]
    text = ",".join([*groups, tail])
    return f"₹{text}" + (f".{fraction:02d}" if fraction else "")


def price_label(listing: dict[str, Any]) -> str:
    if listing["pricing_model"] == "fixed":
        return f"{rupees(listing['price_paise'])} for the job"
    return f"{rupees(listing['price_paise'])} / {UNIT_NAMES[listing['pricing_model']][0]}"


def booking_terms(listing: dict[str, Any]) -> str:
    if listing["pricing_model"] == "fixed":
        return f"Takes about {duration_text(listing['duration_minutes'])}"
    least, most = listing["min_units"], listing["max_units"]
    unit = UNIT_NAMES[listing["pricing_model"]][1]
    return f"Book {least} {unit}" if least == most else f"Book {least} to {most} {unit}"


def duration_text(minutes: int) -> str:
    """90 becomes "1 hour 30 minutes"."""
    hours, rest = divmod(minutes, 60)
    parts = []
    if hours:
        parts.append(f"{hours} hour" + ("s" if hours > 1 else ""))
    if rest:
        parts.append(f"{rest} minutes")
    return " ".join(parts)


def _ids(category: dict[str, Any]) -> str:
    return f"[dim]#{category['id']} · {category['slug']}[/dim]"
