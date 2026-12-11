"""Browsing the catalogue: `sah categories`."""

import typer
from rich.tree import Tree

from cli.output import console


def categories(ctx: typer.Context) -> None:
    """Show the service categories (no login needed)."""
    catalogue = ctx.obj.api.get("/api/categories")
    if not catalogue:
        console.print("There are no service categories yet.")
        return
    tree = Tree("[bold]Service categories[/bold]")
    for category in catalogue:
        branch = tree.add(f"[bold]{category['name']}[/bold] [dim]#{category['id']}[/dim]")
        for subcategory in category["subcategories"]:
            branch.add(f"{subcategory['name']} [dim]#{subcategory['id']}[/dim]")
    console.print(tree)
