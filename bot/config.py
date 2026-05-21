"""
Centralised configuration — loads credentials and constants from
environment variables (or a .env file via python-dotenv).

Secrets are validated at startup so the application fails fast with a
clear message instead of crashing mid-request.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Load .env from the project root (two levels up from this file)
# ---------------------------------------------------------------------------
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_ENV_PATH = _PROJECT_ROOT / ".env"
load_dotenv(dotenv_path=_ENV_PATH)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
DEFAULT_TESTNET_BASE_URL = "https://testnet.binancefuture.com"
DEFAULT_RECV_WINDOW = 5000  # milliseconds


@dataclass(frozen=True)
class Settings:
    """Immutable application settings populated from the environment."""

    api_key: str
    api_secret: str
    base_url: str = field(default=DEFAULT_TESTNET_BASE_URL)
    recv_window: int = field(default=DEFAULT_RECV_WINDOW)

    def __post_init__(self) -> None:
        if not self.api_key:
            raise ValueError(
                "BINANCE_API_KEY is not set. "
                "Please add it to your .env file or export it as an environment variable."
            )
        if not self.api_secret:
            raise ValueError(
                "BINANCE_API_SECRET is not set. "
                "Please add it to your .env file or export it as an environment variable."
            )


def load_settings() -> Settings:
    """Build a ``Settings`` instance from environment variables.

    Raises ``SystemExit`` with a human-readable message when required
    variables are missing.
    """
    try:
        return Settings(
            api_key=os.getenv("BINANCE_API_KEY", ""),
            api_secret=os.getenv("BINANCE_API_SECRET", ""),
            base_url=os.getenv(
                "BINANCE_TESTNET_BASE_URL", DEFAULT_TESTNET_BASE_URL
            ),
            recv_window=int(
                os.getenv("BINANCE_RECV_WINDOW", str(DEFAULT_RECV_WINDOW))
            ),
        )
    except ValueError as exc:
        print(f"\n[ERROR] Configuration error: {exc}\n", file=sys.stderr)
        sys.exit(1)
