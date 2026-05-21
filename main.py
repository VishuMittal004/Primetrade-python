"""
Programmatic entry point — importable by other Python code.

Usage::

    from trading_bot.main import run_order

    result = run_order(
        symbol="BTCUSDT",
        side="BUY",
        order_type="MARKET",
        quantity=0.001,
    )
"""

from __future__ import annotations

from typing import Optional

from trading_bot.bot.client import BinanceClient
from trading_bot.bot.config import load_settings
from trading_bot.bot.logging_config import setup_logging
from trading_bot.bot.orders import OrderResult, OrderService


def run_order(
    *,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
    stop_price: Optional[float] = None,
    time_in_force: Optional[str] = None,
    verbose: bool = False,
) -> OrderResult:
    """Validate, submit, and return the result of a single order.

    This is a convenience function that wires together the config,
    client, and order service so external callers don't have to.
    """
    setup_logging(verbose=verbose)
    settings = load_settings()

    with BinanceClient(settings) as client:
        svc = OrderService(client)
        return svc.place_order(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
            time_in_force=time_in_force,
        )
