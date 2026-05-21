"""
Order placement façade.

Sits between the CLI / external callers and the low-level
``BinanceClient``.  Validates inputs, delegates to the client, and
returns structured results.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from .client import BinanceAPIError, BinanceClient, BinanceRequestError
from .validators import validate_order_params

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Result container
# ---------------------------------------------------------------------------

@dataclass
class OrderResult:
    """Structured result of an order placement attempt."""

    success: bool
    request_params: Dict[str, Any]
    response: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None

    # Convenience accessors ------------------------------------------------
    @property
    def order_id(self) -> Optional[int]:
        return (self.response or {}).get("orderId")

    @property
    def status(self) -> Optional[str]:
        return (self.response or {}).get("status")

    @property
    def executed_qty(self) -> Optional[str]:
        return (self.response or {}).get("executedQty")

    @property
    def avg_price(self) -> Optional[str]:
        return (self.response or {}).get("avgPrice")

    @property
    def client_order_id(self) -> Optional[str]:
        return (self.response or {}).get("clientOrderId")

    @property
    def orig_qty(self) -> Optional[str]:
        return (self.response or {}).get("origQty")

    @property
    def price(self) -> Optional[str]:
        return (self.response or {}).get("price")

    @property
    def order_type(self) -> Optional[str]:
        return (self.response or {}).get("type")

    @property
    def side(self) -> Optional[str]:
        return (self.response or {}).get("side")

    @property
    def symbol(self) -> Optional[str]:
        return (self.response or {}).get("symbol")

    @property
    def time_in_force(self) -> Optional[str]:
        return (self.response or {}).get("timeInForce")


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------

class OrderService:
    """High-level order-placement service.

    Usage::

        with OrderService(client) as svc:
            result = svc.place_order(
                symbol="BTCUSDT", side="BUY",
                order_type="MARKET", quantity=0.001,
            )
    """

    def __init__(self, client: BinanceClient) -> None:
        self._client = client

    # Context-manager passthrough
    def __enter__(self) -> "OrderService":
        return self

    def __exit__(self, *_: Any) -> None:
        pass

    # ------------------------------------------------------------------
    def place_order(
        self,
        *,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        stop_price: Optional[float] = None,
        time_in_force: Optional[str] = None,
    ) -> OrderResult:
        """Validate, submit, and return the result of a single order.

        This method **never raises** — errors are captured in
        ``OrderResult.error_message`` so the caller can decide how to
        present them.
        """
        # 1. Validate ----------------------------------------------------
        try:
            params = validate_order_params(
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=quantity,
                price=price,
                stop_price=stop_price,
                time_in_force=time_in_force,
            )
        except ValueError as exc:
            logger.warning("Validation failed: %s", exc)
            return OrderResult(
                success=False,
                request_params={
                    "symbol": symbol,
                    "side": side,
                    "type": order_type,
                    "quantity": quantity,
                },
                error_message=str(exc),
            )

        # 2. Submit -------------------------------------------------------
        logger.info(
            "Placing %s %s order — symbol=%s qty=%s price=%s",
            params.get("side"),
            params.get("type"),
            params.get("symbol"),
            params.get("quantity"),
            params.get("price", "N/A"),
        )

        try:
            response = self._client.place_order(params)
        except BinanceAPIError as exc:
            logger.error("Order rejected by Binance: %s", exc)
            return OrderResult(
                success=False,
                request_params=params,
                error_message=str(exc),
            )
        except BinanceRequestError as exc:
            logger.error("Network error during order: %s", exc)
            return OrderResult(
                success=False,
                request_params=params,
                error_message=str(exc),
            )
        except Exception as exc:  # pragma: no cover — safety net
            logger.exception("Unexpected error during order placement")
            return OrderResult(
                success=False,
                request_params=params,
                error_message=f"Unexpected error: {exc}",
            )

        logger.info(
            "Order placed — orderId=%s status=%s executedQty=%s",
            response.get("orderId"),
            response.get("status"),
            response.get("executedQty"),
        )

        return OrderResult(
            success=True,
            request_params=params,
            response=response,
        )
