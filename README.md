> **⚠ NOTE:** A task-link mismatch occurred during the hiring process — the assignment provided in the role email differed from the one referenced in the submission form. To ensure no requirement was missed, both projects were completed and submitted separately.

# Binance Futures Testnet Trading Bot

A modular, production-ready Python CLI application for placing **MARKET** and **LIMIT** futures orders on the [Binance Futures Testnet](https://testnet.binancefuture.com/) (USDT-M).

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Setup](#setup)
- [Usage](#usage)
- [CLI Reference](#cli-reference)
- [Logging](#logging)
- [Assumptions & Design Decisions](#assumptions--design-decisions)
- [Troubleshooting](#troubleshooting)

---

## Overview

This application provides a clean, extensible interface for interacting with Binance Futures Testnet. It supports:

| Feature | Details |
|---|---|
| **Order Types** | `MARKET`, `LIMIT`, plus conditional types (`STOP`, `STOP_MARKET`, `TAKE_PROFIT`, `TAKE_PROFIT_MARKET`, `TRAILING_STOP_MARKET`) |
| **Order Sides** | `BUY`, `SELL` |
| **Authentication** | HMAC-SHA256 signed requests via API key/secret |
| **Input Validation** | Symbol format, side/type enum validation, price/quantity checks |
| **Logging** | Rotating file logs with secret redaction |
| **CLI** | Rich, colour-coded output with tables and panels |

> ⚠️ **Testnet Only** — This application is hardcoded to use the Binance Futures **Testnet** base URL (`https://testnet.binancefuture.com`). It will **never** execute trades on the live Binance exchange.

---

## Architecture

```
trading_bot/
├── bot/
│   ├── __init__.py          # Package metadata
│   ├── client.py            # Low-level HTTP client with HMAC signing
│   ├── config.py            # Centralised env-based configuration
│   ├── logging_config.py    # Rotating file logger with secret redaction
│   ├── orders.py            # Order placement façade & result model
│   └── validators.py        # Input validation with enums & regex
├── cli.py                   # Typer CLI — place-order, ping, server-time
├── main.py                  # Programmatic entry point for library usage
├── __init__.py              # Package marker
├── __main__.py              # Enables `python -m trading_bot.cli`
├── .env.example             # Environment variable template
├── requirements.txt         # Python dependencies
├── README.md                # This file
└── logs/                    # Auto-created log directory
    └── trading_bot.log      # Rotating log file
```

### Module Responsibilities

| Module | Role |
|---|---|
| `config.py` | Loads `.env`, validates credentials, exposes immutable `Settings` dataclass |
| `client.py` | HMAC-SHA256 signing, HTTP transport via `httpx`, structured error classes |
| `validators.py` | Pure validation functions — no side effects, raise `ValueError` on failure |
| `orders.py` | Orchestrates validation → API call → result packaging via `OrderService` |
| `logging_config.py` | Sets up rotating file handler + console handler, redacts secrets from logs |
| `cli.py` | Thin Typer shell — parses args, calls `OrderService`, renders Rich output |

---

## Setup

### Prerequisites

- **Python 3.9+**
- **pip** (or your preferred package manager)
- A **Binance Futures Testnet** account with API keys

### Step-by-Step Setup Guide

#### 1. Navigate to the project root directory
Open your command terminal (Command Prompt, PowerShell, or terminal shell) and navigate to the directory that contains the `trading_bot` folder:
```bash
# E.g. on Windows if downloaded to Downloads:
cd "C:\Users\username\Downloads\New folder"
```

> ⚠️ **CRITICAL PATH WARNING**: Do not run package commands (`python -m trading_bot.cli ...`) from *inside* the `trading_bot` directory. Always run them from the parent directory (`New folder` in the example above) so that Python can find the package structure properly.

#### 2. Create and Activate Virtual Environment (Recommended)
```bash
# Create the environment
python -m venv .venv

# Activate on Windows:
.venv\Scripts\activate

# Activate on macOS / Linux:
source .venv/bin/activate
```

#### 3. Install Dependencies
```bash
pip install -r trading_bot/requirements.txt
```

#### 4. Configure Environment Variables
1. Duplicate the template `.env.example` file located in `trading_bot/` and save the new file as `.env` inside the `trading_bot/` folder.
2. Open the new `.env` file in a text editor and fill in your API keys:
   ```env
   BINANCE_API_KEY=your_testnet_api_key_here
   BINANCE_API_SECRET=your_testnet_api_secret_here
   ```

##### How to Get Binance Testnet API Keys:
1. Open your browser and visit: [https://testnet.binancefuture.com/](https://testnet.binancefuture.com/)
2. Register a new test account or log in (you can log in using Google/email).
3. Scroll to the lower panel under the price chart and click the **API Key** tab.
4. Click **Generate API Key**, and copy both the **API Key** and **Secret Key** into your `.env` file.

---

## Usage

Make sure you are running commands from the directory **containing** the `trading_bot` folder:

```bash
# Make sure you are in: C:\Users\vishu\Downloads\New folder
```

### 1. Interactive Mode Wizard (Highly Recommended)
If you run the CLI without any arguments or options, it launches a user-friendly, interactive step-by-step menu. You don't need to specify flags or parameters!

```bash
python -m trading_bot.cli
```

This will guide you through:
1. **Selecting Action**: Choose from `Place Order`, `Ping Connection`, `Check Server Time`, or `Exit`.
2. **Details Input**: Enter the Symbol (e.g. `BTCUSDT`), Side (`BUY`/`SELL`), Type (`MARKET`/`LIMIT`), Quantity, and Price (if LIMIT).
3. **Summary & Confirmation**: Displays a preview of your order and prompts: `Do you want to submit this order? [y/n]`.
4. **Execution**: Submits to the exchange and prints a structured response table.

*(You can also start it explicitly by running `python -m trading_bot.cli interactive`)*

---

### 2. Direct Commands (Script / Automation Mode)
To bypass the interactive prompt and execute commands directly:

#### Check API Connection
```bash
python -m trading_bot.cli ping
```

#### Fetch Server Time
```bash
python -m trading_bot.cli server-time
```

#### Place a MARKET Order
```bash
python -m trading_bot.cli place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

#### Place a LIMIT Order
```bash
python -m trading_bot.cli place-order --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 70000
```

#### Place a STOP Order (Bonus)
```bash
python -m trading_bot.cli place-order --symbol ETHUSDT --side SELL --type STOP --quantity 0.01 --price 3500 --stop-price 3450
```

#### Verbose/Debug Mode
Add `--verbose` or `-v` to print logs directly to your console screen:
```bash
python -m trading_bot.cli ping --verbose
```

---

### Tips & Common Pitfalls

- **ModuleNotFoundError / No module named 'trading_bot'**:
  This happens if you run the command while inside the `trading_bot` directory. Run `cd ..` to go to the parent directory, then try again.
  
- **Invalid Symbol Reject (Validation Failed)**:
  Entering a single letter or invalid pair (e.g., `B`) will be rejected by the validation parser before making any request. Use uppercase pairs like `BTCUSDT` or `ETHUSDT`.

- **Insufficient Margin (Error -2019)**:
  Binance Futures Testnet relies on virtual account balances. If you try to place a large order (like `1.0` or `2.0` BTC) you will get a margin error. Please specify small quantities like `0.001` or `0.0001` for testing.


---

## CLI Reference

### `place-order`

| Option | Short | Required | Description |
|---|---|---|---|
| `--symbol` | `-s` | ✅ | Trading pair (e.g. `BTCUSDT`) |
| `--side` | | ✅ | `BUY` or `SELL` |
| `--type` | `-t` | ✅ | `MARKET`, `LIMIT`, `STOP`, `STOP_MARKET`, etc. |
| `--quantity` | `-q` | ✅ | Order quantity (> 0) |
| `--price` | `-p` | ❌ | Limit price (required for LIMIT/STOP) |
| `--stop-price` | | ❌ | Stop trigger price (for STOP types) |
| `--tif` | | ❌ | Time in force: `GTC`, `IOC`, `FOK`, `GTX` |
| `--verbose` | `-v` | ❌ | Show debug logs in console |

### `ping`

No additional options. Checks API connectivity.

### `server-time`

No additional options. Displays server timestamp.

---

## Logging

Logs are written to `trading_bot/logs/trading_bot.log` with:

- **Rotation**: 5 MB per file, 3 backups
- **Level**: DEBUG (file), WARNING (console, unless `--verbose`)
- **Secret redaction**: API keys and signatures are automatically masked in log output

### Sample Log Entry

```
2026-05-21 10:30:45 | INFO     | trading_bot.bot.client | BinanceClient initialised — base_url=https://testnet.binancefuture.com
2026-05-21 10:30:45 | INFO     | trading_bot.bot.orders | Placing BUY MARKET order — symbol=BTCUSDT qty=0.001 price=N/A
2026-05-21 10:30:45 | INFO     | trading_bot.bot.client | API request  ➜  POST /fapi/v1/order | params=symbol=BTCUSDT&side=BUY&type=MARKET&quantity=0.001&timestamp=...&recvWindow=5000&signature=***
2026-05-21 10:30:46 | INFO     | trading_bot.bot.client | API response ◀  HTTP 200 | 423 bytes
2026-05-21 10:30:46 | INFO     | trading_bot.bot.orders | Order placed — orderId=123456789 status=FILLED executedQty=0.001
```

---

## Assumptions & Design Decisions

1. **Testnet only** — The base URL defaults to `https://testnet.binancefuture.com` and cannot be changed to the production URL without modifying the code. This is intentional for safety.

2. **Direct REST over SDK** — The bot uses `httpx` with manual HMAC-SHA256 signing rather than the `python-binance` SDK. This demonstrates deeper understanding of the API protocol and avoids SDK-specific quirks.

3. **Non-throwing order service** — `OrderService.place_order()` never raises exceptions. Instead, it returns an `OrderResult` dataclass with `success=False` and an `error_message`. This makes error handling explicit and composable for callers.

4. **Default `timeInForce=GTC`** — LIMIT orders default to Good-Til-Cancel if no `--tif` flag is provided, which is the most common behaviour for limit orders.

5. **Rich CLI output** — The CLI uses `rich` tables and panels for readable, colour-coded output. This is styled for terminal clarity, not for machine parsing.

6. **Immutable Settings** — The `Settings` dataclass is frozen to prevent accidental mutation after initialisation.

7. **Extensible order types** — The validator supports additional order types (STOP, STOP_MARKET, TAKE_PROFIT, etc.) as a bonus feature. The CLI seamlessly supports them via the `--type`, `--stop-price` flags.

---

## Troubleshooting

### `Configuration error: BINANCE_API_KEY is not set`

Your `.env` file is missing or does not contain valid credentials. Make sure:
- The `.env` file exists in the `trading_bot/` directory
- It contains `BINANCE_API_KEY=...` and `BINANCE_API_SECRET=...`
- There are no extra spaces or quotes around the values

### `Binance API error -1021: Timestamp for this request is outside of the recvWindow`

Your system clock is out of sync with Binance's servers. Fix:
- Sync your system clock (e.g. `w32tm /resync` on Windows, `ntpdate` on Linux)
- Increase `BINANCE_RECV_WINDOW` in your `.env` (e.g. `10000`)

### `Binance API error -1022: Signature for this request is not valid`

Your API secret is incorrect. Double-check:
- You copied the **Secret Key** (not the API Key) into `BINANCE_API_SECRET`
- There are no trailing whitespace characters

### `Binance API error -4164: Order's notional must be no smaller than ...`

The order value (quantity × price) is below Binance's minimum. Increase the quantity.

### `Request timed out`

The testnet may be slow or down. Retry after a moment, or check [Binance Testnet Status](https://testnet.binancefuture.com/).

### Logs not appearing

Make sure the `logs/` directory is writable. The application creates it automatically, but filesystem permissions may prevent this on some systems.

---

## Deployment Options

This application is ready for production packaging and deployment.

### Option A: Local CLI Installation
You can install this package locally to run the command `trading-bot` from anywhere on your machine:
```bash
# Navigate to the project root (where pyproject.toml is located)
pip install .

# Now you can run it from any directory!
trading-bot ping
trading-bot place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
trading-bot
```

### Option B: Docker Containerization
A `Dockerfile` is provided at the root of the project to isolate and run the application inside a container.

1. **Build the image**:
   ```bash
   docker build -t binance-trading-bot .
   ```

2. **Run in interactive mode (passes no arguments, which triggers the interactive wizard)**:
   ```bash
   docker run -it --env-file .env binance-trading-bot
   ```

3. **Run specific commands**:
   ```bash
   docker run -it --env-file .env binance-trading-bot ping
   docker run -it --env-file .env binance-trading-bot place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
   ```

4. **Persist Logs from Container**:
   You can mount the `logs/` directory to your host machine:
   ```bash
   docker run -it --env-file .env -v $(pwd)/logs:/app/logs binance-trading-bot ping
   ```

---

## License

This project is provided as-is for evaluation purposes. Not intended for production trading.

