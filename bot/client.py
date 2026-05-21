"""
Low-level Binance Futures Testnet HTTP client.

Responsibilities:
* HMAC-SHA256 request signing
* Credential injection via ``Settings``
* Timestamp & recvWindow management
* Robust response parsing with structured error handling

This module knows nothing about order semantics — it only knows how to
send authenticated requests to the Binance Futures REST API.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import httpx

from .config import Settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Custom exceptions
# ---------------------------------------------------------------------------

class BinanceAPIError(Exception):
    """Raised when Binance returns a recognised error response."""

    def __init__(self, status_code: int, code: int, message: str) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(
            f"Binance API error {code} (HTTP {status_code}): {message}"
        )


class BinanceRequestError(Exception):
    """Raised for network / transport-level failures."""


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------

class BinanceClient:
    """Thin, reusable HTTP client for the Binance Futures Testnet API.

    Parameters
    ----------
    settings:
        A ``Settings`` instance carrying credentials and base URL.
    """

    # Futures order endpoint
    ORDER_ENDPOINT = "/fapi/v1/order"

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._base_url = settings.base_url.rstrip("/")
        self._http = httpx.Client(
            base_url=self._base_url,
            headers={
                "X-MBX-APIKEY": settings.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            },
            timeout=httpx.Timeout(10.0, connect=5.0),
        )
        logger.info(
            "BinanceClient initialised — base_url=%s", self._base_url
        )

    # ---- context-manager support ----
    def __enter__(self) -> "BinanceClient":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()

    def close(self) -> None:
        """Close the underlying HTTP transport."""
        self._http.close()
        logger.debug("BinanceClient HTTP transport closed.")

    # ------------------------------------------------------------------
    # Signing
    # ------------------------------------------------------------------
    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Add ``timestamp``, ``recvWindow``, and ``signature`` to *params*."""
        params["timestamp"] = int(time.time() * 1000)
        params["recvWindow"] = self._settings.recv_window

        query_string = urlencode(params)
        signature = hmac.new(
            self._settings.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    # ------------------------------------------------------------------
    # Request helpers
    # ------------------------------------------------------------------
    def _request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = True,
    ) -> Dict[str, Any]:
        """Send an HTTP request and return the parsed JSON body.

        Raises
        ------
        BinanceAPIError
            When the API returns a JSON error body.
        BinanceRequestError
            On network / transport failures.
        """
        params = dict(params or {})

        if signed:
            params = self._sign(params)

        # Log request (secrets are redacted by the formatter)
        logger.info(
            "API request  ➜  %s %s | params=%s",
            method.upper(),
            path,
            urlencode(params),
        )

        try:
            response = self._http.request(method, path, params=params)
        except httpx.TimeoutException as exc:
            logger.error("Request timed out: %s %s — %s", method, path, exc)
            raise BinanceRequestError(
                f"Request to {path} timed out."
            ) from exc
        except httpx.HTTPError as exc:
            logger.error("HTTP transport error: %s %s — %s", method, path, exc)
            raise BinanceRequestError(
                f"Network error while calling {path}: {exc}"
            ) from exc

        # Parse response
        logger.info(
            "API response ◀  HTTP %s | %d bytes",
            response.status_code,
            len(response.content),
        )

        try:
            data: Dict[str, Any] = response.json()
        except Exception:
            logger.error(
                "Non-JSON response body: %s", response.text[:500]
            )
            raise BinanceRequestError(
                f"Non-JSON response (HTTP {response.status_code}): "
                f"{response.text[:200]}"
            )

        # Binance error responses carry ``code`` and ``msg``
        if "code" in data and data["code"] < 0:
            logger.warning(
                "Binance API error — code=%s msg=%s",
                data["code"],
                data.get("msg", ""),
            )
            raise BinanceAPIError(
                status_code=response.status_code,
                code=data["code"],
                message=data.get("msg", "Unknown error"),
            )

        logger.debug("Response body: %s", data)
        return data

    # ------------------------------------------------------------------
    # Public API surface
    # ------------------------------------------------------------------
    def place_order(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Place a new futures order.

        Parameters
        ----------
        params:
            Validated order parameters (symbol, side, type, quantity, …).

        Returns
        -------
        dict
            The full order response from Binance.
        """
        return self._request("POST", self.ORDER_ENDPOINT, params=params)

    def get_server_time(self) -> Dict[str, Any]:
        """Fetch the server time — useful for connectivity checks."""
        return self._request(
            "GET", "/fapi/v1/time", signed=False
        )

    def ping(self) -> bool:
        """Quick connectivity check. Returns *True* if the API is reachable."""
        try:
            self._request("GET", "/fapi/v1/ping", signed=False)
            return True
        except (BinanceAPIError, BinanceRequestError):
            return False
