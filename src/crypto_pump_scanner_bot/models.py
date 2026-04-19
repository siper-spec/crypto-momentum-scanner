from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class Candle:
    open_time_ms: int
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass
class PumpCandidate:
    product_id: str
    last_price: float
    price_change_5m: float
    price_change_15m: float
    volume_ratio: float
    breakout_pct: float
    spread_pct: Optional[float]
    score: float
    reason: str


@dataclass
class Position:
    product_id: str
    entry_price: float
    quantity: float
    entry_time_ms: int
    stop_loss_price: float
    take_profit_price: float
    highest_price_seen: float


@dataclass
class PortfolioState:
    cash_eur: float
    realized_pnl_eur: float
    wins: int
    losses: int
    position: Optional[Position] = None


@dataclass
class TradeRecord:
    product_id: str
    side: str
    price: float
    quantity: float
    timestamp_ms: int
    reason: str
    pnl_eur: float = 0.0


@dataclass
class Decision:
    action: str
    product_id: Optional[str]
    price: float
    reason: str
    candidate_score: Optional[float] = None
