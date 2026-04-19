from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


def _get_float(name: str, default: float) -> float:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return float(value)


def _get_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return int(value)


def _get_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    products_url: str = os.getenv("PRODUCTS_URL", "https://api.exchange.coinbase.com/products")
    request_timeout_seconds: int = _get_int("REQUEST_TIMEOUT_SECONDS", 20)
    granularity_seconds: int = _get_int("GRANULARITY_SECONDS", 60)
    candle_limit: int = _get_int("CANDLE_LIMIT", 60)
    loop_interval_seconds: int = _get_int("LOOP_INTERVAL_SECONDS", 60)

    quote_currency: str = os.getenv("QUOTE_CURRENCY", "USD")
    product_suffix: str = os.getenv("PRODUCT_SUFFIX", "-USD")
    top_n_products: int = _get_int("TOP_N_PRODUCTS", 80)

    starting_balance_eur: float = _get_float("STARTING_BALANCE_EUR", 100.0)
    position_size_fraction: float = _get_float("POSITION_SIZE_FRACTION", 0.95)
    fee_rate: float = _get_float("FEE_RATE", 0.001)

    min_price_change_5m: float = _get_float("MIN_PRICE_CHANGE_5M", 0.008)
    min_price_change_15m: float = _get_float("MIN_PRICE_CHANGE_15M", 0.015)
    min_volume_ratio: float = _get_float("MIN_VOLUME_RATIO", 1.8)
    min_breakout_pct: float = _get_float("MIN_BREAKOUT_PCT", 0.001)
    max_spread_pct: float = _get_float("MAX_SPREAD_PCT", 0.012)

    stop_loss_pct: float = _get_float("STOP_LOSS_PCT", 0.009)
    take_profit_pct: float = _get_float("TAKE_PROFIT_PCT", 0.018)
    trailing_arm_pct: float = _get_float("TRAILING_ARM_PCT", 0.01)
    trailing_giveback_pct: float = _get_float("TRAILING_GIVEBACK_PCT", 0.006)
    max_hold_minutes: int = _get_int("MAX_HOLD_MINUTES", 35)

    output_state_path: str = os.getenv("OUTPUT_STATE_PATH", "data/portfolio_state.json")
    trade_log_path: str = os.getenv("TRADE_LOG_PATH", "data/trades.csv")
    equity_log_path: str = os.getenv("EQUITY_LOG_PATH", "data/equity.csv")
    scan_log_path: str = os.getenv("SCAN_LOG_PATH", "data/scan_candidates.csv")

    enable_telegram: bool = _get_bool("ENABLE_TELEGRAM", False)
    telegram_bot_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    telegram_chat_id: str = os.getenv("TELEGRAM_CHAT_ID", "")


SETTINGS = Settings()
