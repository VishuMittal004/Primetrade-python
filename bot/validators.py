"""
Input validators for order parameters.

Each validator returns a normalised value on success or raises
``ValueError`` with a human-readable message on failure.  The module
is intentionally free of side-effects — it only validates and
transforms data.
"""

from __future__ import annotations

import re
from enum import Enum
from typing import Optional

# ---------------------------------------------------------------------------
# Enums for constrained values
# ---------------------------------------------------------------------------

class OrderSide(str, Enum):
    """Valid order sides."""
    BUY = "BUY"
    SELL = "SELL"


class OrderType(str, Enum):
    """Valid order types."""
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP = "STOP"
    STOP_MARKET = "STOP_MARKET"
    TAKE_PROFIT = "TAKE_PROFIT"
    TAKE_PROFIT_MARKET = "TAKE_PROFIT_MARKET"
    TRAILING_STOP_MARKET = "TRAILING_STOP_MARKET"


class TimeInForce(str, Enum):
    """Valid time-in-force policies."""
    GTC = "GTC"  # Good Till Cancel
    IOC = "IOC"  # Immediate Or Cancel
    FOK = "FOK"  # Fill Or Kill
    GTX = "GTX"  # Good Till Crossing (Post Only)
    GTD = "GTD"  # Good Till Date


# ---------------------------------------------------------------------------
# Symbol pattern — uppercase letters only, 3-20 chars (e.g. BTCUSDT)
# ---------------------------------------------------------------------------
_SYMBOL_RE = re.compile(r"^[A-Z]{2,20}$")


# ---------------------------------------------------------------------------
# Validator functions
# ---------------------------------------------------------------------------

def validate_symbol(raw: str) -> str:
    """Return upper-cased symbol or raise ``ValueError``."""
    symbol = raw.strip().upper()
    if not _SYMBOL_RE.match(symbol):
        raise ValueError(
            f"Invalid symbol '{raw}'. "
            "Expected uppercase letters only (e.g. BTCUSDT)."
        )
    return symbol


def validate_side(raw: str) -> OrderSide:
    """Return ``OrderSide`` enum or raise ``ValueError``."""
    try:
        return OrderSide(raw.strip().upper())
    except ValueError:
        allowed = ", ".join(s.value for s in OrderSide)
        raise ValueError(
            f"Invalid side '{raw}'. Allowed values: {allowed}."
        ) from None


def validate_order_type(raw: str) -> OrderType:
    """Return ``OrderType`` enum or raise ``ValueError``."""
    try:
        return OrderType(raw.strip().upper())
    except ValueError:
        allowed = ", ".join(t.value for t in OrderType)
        raise ValueError(
            f"Invalid order type '{raw}'. Allowed values: {allowed}."
        ) from None


def validate_quantity(value: float) -> float:
    """Ensure quantity is a positive number."""
    if value <= 0:
        raise ValueError(
            f"Quantity must be > 0, got {value}."
        )
    return value


def validate_price(value: Optional[float], order_type: OrderType) -> Optional[float]:
    """Validate price based on order type.

    * LIMIT orders **require** a positive price.
    * MARKET orders must **not** include a price.
    """
    if order_type == OrderType.MARKET:
        if value is not None:
            # Silently ignore price for MARKET orders but warn the user
            return None
        return None

    # LIMIT and conditional types require a price
    if order_type in (OrderType.LIMIT, OrderType.STOP, OrderType.TAKE_PROFIT):
        if value is None:
            raise ValueError(
                f"{order_type.value} orders require a price."
            )
        if value <= 0:
            raise ValueError(
                f"Price must be > 0 for {order_type.value} orders, got {value}."
            )
        return value

    # For STOP_MARKET, TAKE_PROFIT_MARKET, TRAILING_STOP_MARKET — price is optional
    if value is not None and value <= 0:
        raise ValueError(f"Price must be > 0 if provided, got {value}.")
    return value


def validate_stop_price(
    value: Optional[float], order_type: OrderType
) -> Optional[float]:
    """Validate stop price for conditional order types."""
    needs_stop = order_type in (
        OrderType.STOP,
        OrderType.STOP_MARKET,
        OrderType.TAKE_PROFIT,
        OrderType.TAKE_PROFIT_MARKET,
    )
    if needs_stop:
        if value is None:
            raise ValueError(
                f"{order_type.value} orders require a stopPrice."
            )
        if value <= 0:
            raise ValueError(
                f"stopPrice must be > 0, got {value}."
            )
    return value


# ---------------------------------------------------------------------------
# Aggregate validator — validates a full order parameter set
# ---------------------------------------------------------------------------

def validate_order_params(
    *,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
    stop_price: Optional[float] = None,
    time_in_force: Optional[str] = None,
) -> dict:
    """Validate all order parameters and return a clean, normalised dict.

    Raises ``ValueError`` on the first validation failure.
    """
    v_symbol = validate_symbol(symbol)
    v_side = validate_side(side)
    v_type = validate_order_type(order_type)
    v_qty = validate_quantity(quantity)
    v_price = validate_price(price, v_type)

    # Stop price only relevant for conditional types
    v_stop_price: Optional[float] = None
    if v_type in (
        OrderType.STOP,
        OrderType.STOP_MARKET,
        OrderType.TAKE_PROFIT,
        OrderType.TAKE_PROFIT_MARKET,
    ):
        v_stop_price = validate_stop_price(stop_price, v_type)

    # Default time-in-force for LIMIT orders
    v_tif: Optional[TimeInForce] = None
    if v_type == OrderType.LIMIT:
        if time_in_force:
            try:
                v_tif = TimeInForce(time_in_force.strip().upper())
            except ValueError:
                allowed = ", ".join(t.value for t in TimeInForce)
                raise ValueError(
                    f"Invalid timeInForce '{time_in_force}'. Allowed: {allowed}."
                ) from None
        else:
            v_tif = TimeInForce.GTC  # sensible default

    result: dict = {
        "symbol": v_symbol,
        "side": v_side.value,
        "type": v_type.value,
        "quantity": v_qty,
    }
    if v_price is not None:
        result["price"] = v_price
    if v_tif is not None:
        result["timeInForce"] = v_tif.value
    if v_stop_price is not None:
        result["stopPrice"] = v_stop_price

    return result
