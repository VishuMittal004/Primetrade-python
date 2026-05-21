"""
CLI interface for the Binance Futures Testnet Trading Bot.

Built with Typer for clean, type-annotated commands with automatic
help generation and validation.
"""

from __future__ import annotations

import os
import sys
from typing import Optional

# Ensure UTF-8 output on Windows
if sys.platform == "win32":
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import typer
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, FloatPrompt, Prompt
from rich.table import Table
from rich.text import Text

from .bot.client import BinanceClient
from .bot.config import load_settings
from .bot.logging_config import setup_logging
from .bot.orders import OrderResult, OrderService

# ---------------------------------------------------------------------------
# Typer app
# ---------------------------------------------------------------------------
app = typer.Typer(
    name="trading-bot",
    help=(
        "Binance Futures Testnet Trading Bot -- "
        "place MARKET and LIMIT orders from the command line."
    ),
    add_completion=False,
    no_args_is_help=False,  # Allow running interactive by default
    rich_markup_mode="rich",
)

console = Console()
err_console = Console(stderr=True)


# ---------------------------------------------------------------------------
# Helpers — rich output
# ---------------------------------------------------------------------------

def _print_request_summary(result: OrderResult) -> None:
    """Display a styled table of the order request parameters."""
    table = Table(
        title="[ORDER REQUEST]",
        show_header=True,
        header_style="bold cyan",
        border_style="dim",
        title_style="bold",
    )
    table.add_column("Parameter", style="bold white", min_width=14)
    table.add_column("Value", style="yellow")

    params = result.request_params
    table.add_row("Symbol", str(params.get("symbol", "—")))
    table.add_row("Side", str(params.get("side", "—")))
    table.add_row("Type", str(params.get("type", "—")))
    table.add_row("Quantity", str(params.get("quantity", "—")))
    if "price" in params:
        table.add_row("Price", str(params["price"]))
    if "timeInForce" in params:
        table.add_row("Time in Force", str(params["timeInForce"]))
    if "stopPrice" in params:
        table.add_row("Stop Price", str(params["stopPrice"]))

    console.print()
    console.print(table)


def _print_response_summary(result: OrderResult) -> None:
    """Display a styled table of the order response."""
    table = Table(
        title="[ORDER RESPONSE]",
        show_header=True,
        header_style="bold green",
        border_style="dim",
        title_style="bold",
    )
    table.add_column("Field", style="bold white", min_width=16)
    table.add_column("Value", style="bright_green")

    table.add_row("Order ID", str(result.order_id or "—"))
    table.add_row("Client Order ID", str(result.client_order_id or "—"))
    table.add_row("Symbol", str(result.symbol or "—"))
    table.add_row("Side", str(result.side or "—"))
    table.add_row("Type", str(result.order_type or "—"))
    table.add_row("Status", str(result.status or "—"))
    table.add_row("Orig Qty", str(result.orig_qty or "—"))
    table.add_row("Executed Qty", str(result.executed_qty or "—"))
    table.add_row("Avg Price", str(result.avg_price or "—"))
    table.add_row("Price", str(result.price or "—"))
    table.add_row("Time in Force", str(result.time_in_force or "—"))

    console.print(table)


def _print_result_banner(result: OrderResult) -> None:
    """Print a coloured success / failure banner."""
    if result.success:
        console.print(
            Panel(
                Text("[OK]  Order placed successfully!", style="bold bright_green"),
                border_style="green",
                padding=(1, 2),
            )
        )
    else:
        console.print(
            Panel(
                Text(
                    f"[FAIL]  Order failed: {result.error_message}",
                    style="bold red",
                ),
                border_style="red",
                padding=(1, 2),
            )
        )


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

@app.command("place-order")
def place_order(
    symbol: str = typer.Option(
        ..., "--symbol", "-s", help="Trading pair symbol (e.g. BTCUSDT)."
    ),
    side: str = typer.Option(
        ..., "--side", help="Order side: BUY or SELL."
    ),
    order_type: str = typer.Option(
        ..., "--type", "-t", help="Order type: MARKET or LIMIT."
    ),
    quantity: float = typer.Option(
        ..., "--quantity", "-q", help="Order quantity (must be > 0)."
    ),
    price: Optional[float] = typer.Option(
        None, "--price", "-p",
        help="Limit price (required for LIMIT, ignored for MARKET).",
    ),
    stop_price: Optional[float] = typer.Option(
        None, "--stop-price",
        help="Stop price (for STOP / TAKE_PROFIT order types).",
    ),
    time_in_force: Optional[str] = typer.Option(
        None, "--tif",
        help="Time in force: GTC (default for LIMIT), IOC, FOK, GTX.",
    ),
    verbose: bool = typer.Option(
        False, "--verbose", "-v",
        help="Show debug-level logs in the console.",
    ),
) -> None:
    """Place a futures order on Binance Futures Testnet.

    \b
    Examples
    --------
      # Market buy
      python -m trading_bot.cli place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

      # Limit sell
      python -m trading_bot.cli place-order --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 70000
    """
    setup_logging(verbose=verbose)
    settings = load_settings()

    with BinanceClient(settings) as client:
        svc = OrderService(client)
        result = svc.place_order(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
            time_in_force=time_in_force,
        )

    _print_request_summary(result)
    if result.success:
        _print_response_summary(result)
    _print_result_banner(result)

    if not result.success:
        raise typer.Exit(code=1)


@app.command("ping")
def ping(
    verbose: bool = typer.Option(
        False, "--verbose", "-v",
        help="Show debug-level logs in the console.",
    ),
) -> None:
    """Check connectivity to the Binance Futures Testnet API."""
    setup_logging(verbose=verbose)
    settings = load_settings()

    with BinanceClient(settings) as client:
        ok = client.ping()

    if ok:
        console.print(
            Panel(
                Text("[OK]  Connected to Binance Futures Testnet!", style="bold bright_green"),
                border_style="green",
                padding=(1, 2),
            )
        )
    else:
        err_console.print(
            Panel(
                Text("[FAIL]  Cannot reach Binance Futures Testnet.", style="bold red"),
                border_style="red",
                padding=(1, 2),
            )
        )
        raise typer.Exit(code=1)


@app.command("server-time")
def server_time(
    verbose: bool = typer.Option(
        False, "--verbose", "-v",
        help="Show debug-level logs in the console.",
    ),
) -> None:
    """Fetch and display the Binance Futures Testnet server time."""
    setup_logging(verbose=verbose)
    settings = load_settings()

    with BinanceClient(settings) as client:
        data = client.get_server_time()

    import datetime

    ts = data.get("serverTime", 0)
    dt = datetime.datetime.fromtimestamp(ts / 1000, tz=datetime.timezone.utc)

    table = Table(title="[SERVER TIME]", border_style="dim", title_style="bold")
    table.add_column("Field", style="bold white")
    table.add_column("Value", style="cyan")
    table.add_row("Timestamp (ms)", str(ts))
    table.add_row("UTC", dt.strftime("%Y-%m-%d %H:%M:%S UTC"))

    console.print()
    console.print(table)


@app.command("interactive")
def interactive(
    verbose: bool = typer.Option(
        False, "--verbose", "-v",
        help="Show debug-level logs in the console.",
    ),
) -> None:
    """Launch interactive order wizard."""
    setup_logging(verbose=verbose)
    settings = load_settings()

    console.print(
        Panel(
            Text("Interactive Binance Futures Order Wizard", style="bold cyan"),
            border_style="cyan",
            padding=(1, 2)
        )
    )

    action = Prompt.ask(
        "Select Action",
        choices=["Place Order", "Ping Connection", "Check Server Time", "Exit"],
        default="Place Order",
    )

    if action == "Exit":
        console.print("[yellow]Exiting interactive wizard.[/yellow]")
        raise typer.Exit()

    if action == "Ping Connection":
        with BinanceClient(settings) as client:
            ok = client.ping()
        if ok:
            console.print("[green][OK] Connected to Binance Futures Testnet![/green]")
        else:
            console.print("[red][FAIL] Cannot reach Binance Futures Testnet.[/red]")
        raise typer.Exit()

    if action == "Check Server Time":
        with BinanceClient(settings) as client:
            data = client.get_server_time()
        import datetime
        ts = data.get("serverTime", 0)
        dt = datetime.datetime.fromtimestamp(ts / 1000, tz=datetime.timezone.utc)
        console.print(f"[cyan]Server Time: {dt.strftime('%Y-%m-%d %H:%M:%S UTC')} ({ts} ms)[/cyan]")
        raise typer.Exit()

    # Place Order menu path
    symbol = Prompt.ask("Enter Symbol", default="BTCUSDT").strip().upper()
    side = Prompt.ask("Select Side", choices=["BUY", "SELL"], default="BUY")
    order_type = Prompt.ask("Select Order Type", choices=["MARKET", "LIMIT"], default="MARKET")
    quantity = FloatPrompt.ask("Enter Quantity (must be > 0)")

    price = None
    if order_type == "LIMIT":
        price = FloatPrompt.ask("Enter Limit Price (must be > 0)")

    # Confirm
    console.print("\n[bold yellow]Order Summary to Place:[/bold yellow]")
    console.print(f"  • Symbol:   [green]{symbol}[/green]")
    console.print(f"  • Side:     [green]{side}[/green]")
    console.print(f"  • Type:     [green]{order_type}[/green]")
    console.print(f"  • Quantity: [green]{quantity}[/green]")
    if price is not None:
        console.print(f"  • Price:    [green]{price}[/green]")

    confirmed = Confirm.ask("Do you want to submit this order?", default=True)
    if not confirmed:
        console.print("[yellow]Order cancelled.[/yellow]")
        raise typer.Exit()

    with BinanceClient(settings) as client:
        svc = OrderService(client)
        result = svc.place_order(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
        )

    _print_request_summary(result)
    if result.success:
        _print_response_summary(result)
    _print_result_banner(result)

    if not result.success:
        raise typer.Exit(code=1)


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    verbose: bool = typer.Option(
        False, "--verbose", "-v",
        help="Show debug-level logs in the console.",
    ),
):
    """Binance Futures Testnet Trading Bot CLI."""
    if ctx.invoked_subcommand is None:
        interactive(verbose=verbose)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    app()

