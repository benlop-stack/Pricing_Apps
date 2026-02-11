"""CLI entry point for the pricing scraper agent."""

import asyncio
from datetime import datetime

import click
from rich.console import Console
from rich.table import Table

from pricing_scraper.engine import create_engine
from pricing_scraper.exporters import export_csv, export_json
from pricing_scraper.stores import get_store, list_stores

console = Console()


async def _run_search(
    store_name: str,
    query: str,
    max_results: int,
    headless: bool,
) -> list:
    """Execute the search and return products."""
    store_cls = get_store(store_name)
    async with create_engine(headless=headless) as engine:
        scraper = store_cls(engine)
        console.print(
            f"[bold]Searching [cyan]{scraper.store_name}[/cyan] for "
            f"'[yellow]{query}[/yellow]'...[/bold]\n"
        )
        products = await scraper.search_products(query, max_results=max_results)
    return products


def _display_results(products: list) -> None:
    """Print a rich table of results to the terminal."""
    if not products:
        console.print("[red]No products found.[/red]")
        return

    table = Table(title="Search Results", show_lines=True)
    table.add_column("#", style="dim", width=4)
    table.add_column("Product", style="bold", max_width=50)
    table.add_column("Price", justify="right", style="green")
    table.add_column("Was", justify="right", style="dim")
    table.add_column("Discount", justify="right", style="magenta")
    table.add_column("Brand", max_width=20)
    table.add_column("URL", max_width=60, overflow="fold")

    for i, p in enumerate(products, 1):
        was = f"${p.original_price:.2f}" if p.original_price else ""
        disc = f"{p.discount_pct}%" if p.discount_pct else ""
        price = f"${p.price:.2f}" if p.price is not None else "N/A"
        table.add_row(str(i), p.name, price, was, disc, p.brand, p.url)

    console.print(table)
    console.print(f"\n[bold]{len(products)}[/bold] product(s) found.\n")


@click.group()
def cli():
    """Pricing Scraper Agent - Collect product prices from retail stores."""
    pass


@cli.command()
@click.argument("query")
@click.option(
    "-s", "--store",
    default="ace",
    show_default=True,
    help="Store to search (use 'list' command to see available stores).",
)
@click.option("-n", "--max-results", default=20, show_default=True, help="Max results.")
@click.option("--csv", "csv_path", default=None, help="Export results to CSV file.")
@click.option("--json", "json_path", default=None, help="Export results to JSON file.")
@click.option("--no-headless", is_flag=True, help="Show the browser window (useful for debugging).")
def search(query, store, max_results, csv_path, json_path, no_headless):
    """Search a store for product prices.

    Example: pricing-scraper search "cordless drill" --store ace --csv results.csv
    """
    products = asyncio.run(
        _run_search(store, query, max_results, headless=not no_headless)
    )
    _display_results(products)

    if csv_path:
        path = export_csv(products, csv_path)
        console.print(f"[green]CSV exported to {path}[/green]")
    if json_path:
        path = export_json(products, json_path)
        console.print(f"[green]JSON exported to {path}[/green]")


@cli.command(name="list")
def list_cmd():
    """List available stores."""
    stores = list_stores()
    console.print("[bold]Available stores:[/bold]\n")
    for s in stores:
        console.print(f"  - {s}")
    console.print(f"\nTotal: {len(stores)} store(s)")


@cli.command()
@click.argument("query")
@click.option("-n", "--max-results", default=10, show_default=True, help="Max results per store.")
@click.option("--csv", "csv_path", default=None, help="Export results to CSV file.")
@click.option("--json", "json_path", default=None, help="Export results to JSON file.")
def compare(query, max_results, csv_path, json_path):
    """Search ALL stores and compare prices side by side.

    Example: pricing-scraper compare "hammer"
    """
    all_products = []
    stores = list_stores()

    async def _compare():
        async with create_engine(headless=True) as engine:
            for store_name in stores:
                store_cls = get_store(store_name)
                scraper = store_cls(engine)
                console.print(f"[bold]Searching [cyan]{scraper.store_name}[/cyan]...[/bold]")
                products = await scraper.search_products(query, max_results=max_results)
                all_products.extend(products)
        return all_products

    asyncio.run(_compare())

    # Sort by price (cheapest first), products without price at the end
    all_products.sort(key=lambda p: (p.price is None, p.price or 0))
    _display_results(all_products)

    if csv_path:
        path = export_csv(all_products, csv_path)
        console.print(f"[green]CSV exported to {path}[/green]")
    if json_path:
        path = export_json(all_products, json_path)
        console.print(f"[green]JSON exported to {path}[/green]")


if __name__ == "__main__":
    cli()
