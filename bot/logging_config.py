"""
Structured logging configuration.

* Writes detailed logs (DEBUG+) to ``logs/trading_bot.log`` with rotation.
* Emits concise logs (WARNING+) to stderr so the CLI stays clean.
* Never logs secret values — the formatter redacts ``apiKey`` / ``signature``
  query-string parameters automatically.
"""

from __future__ import annotations

import logging
import re
from logging.handlers import RotatingFileHandler
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOG_DIR = _PROJECT_ROOT / "logs"
LOG_FILE = LOG_DIR / "trading_bot.log"

# ---------------------------------------------------------------------------
# Secret-redacting formatter
# ---------------------------------------------------------------------------
_SECRET_PATTERN = re.compile(
    r"((?:apiKey|signature|secretKey)=)([^&\s]+)", re.IGNORECASE
)


class _RedactingFormatter(logging.Formatter):
    """Replaces known secret query-string values with ``***``."""

    def format(self, record: logging.LogRecord) -> str:  # noqa: A003
        message = super().format(record)
        return _SECRET_PATTERN.sub(r"\1***", message)


# ---------------------------------------------------------------------------
# Public setup helper
# ---------------------------------------------------------------------------

def setup_logging(*, verbose: bool = False) -> None:
    """Configure root logger with file + console handlers.

    Parameters
    ----------
    verbose:
        When *True* the console handler is lowered to DEBUG so every log
        line also appears on-screen (useful during development).
    """
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)

    # Avoid duplicate handlers on repeated calls (e.g. tests)
    if root.handlers:
        return

    fmt = _RedactingFormatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # ---- File handler (rotating, 5 MB × 3 backups) ----
    fh = RotatingFileHandler(
        LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(fmt)
    root.addHandler(fh)

    # ---- Console handler ----
    ch = logging.StreamHandler()
    ch.setLevel(logging.DEBUG if verbose else logging.WARNING)
    ch.setFormatter(fmt)
    root.addHandler(ch)
