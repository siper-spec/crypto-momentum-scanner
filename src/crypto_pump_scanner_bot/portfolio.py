from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Tuple

import pandas as pd

from .config import SETTINGS
from .models import PortfolioState, Position, TradeRecord


class PortfolioManager:
    def __init__(self) -> None:
        self.state_path = Path(SETTINGS.output_state_path)
        self.trade_log_path = Path(SETTINGS.trade_log_path)
        self.equity_log_path = Path(SETTINGS.equity_log_path)

        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.trade_log_path.parent.mkdir(parents=True, exist_ok=True)
        self.equity_log_path.parent.mkdir(parents=True, exist_ok=True)

    def load_state(self) -> PortfolioState:
        if not self.state_path.exists():
            return PortfolioState(
                cash_eur=SETTINGS.starting_balance_eur,
                realized_pnl_eur=0.0,
                wins=0,
                losses=0,
                position=None,
            )

        payload = json.loads(self.state_path.read_text())
        position = payload.get("position")
        return PortfolioState(
            cash_eur=float(payload["cash_eur"]),
            realized_pnl_eur=float(payload["realized_pnl_eur"]),
            wins=int(payload["wins"]),
            losses=int(payload["losses"]),
            position=Position(**position) if position else None,
        )

    def save_state(self, state: PortfolioState) -> None:
        self.state_path.write_text(json.dumps(asdict(state), indent=2))

    def execute_buy(
        self,
        state: PortfolioState,
        product_id: str,
        price: float,
        timestamp_ms: int,
        reason: str,
    ) -> Tuple[PortfolioState, TradeRecord]:
        gross_eur = state.cash_eur * SETTINGS.position_size_fraction
        fee = gross_eur * SETTINGS.fee_rate
        net_eur = max(0.0, gross_eur - fee)
        qty = net_eur / price if price > 0 else 0.0

        state.cash_eur -= gross_eur
        state.position = Position(
            product_id=product_id,
            entry_price=price,
            quantity=qty,
            entry_time_ms=timestamp_ms,
            stop_loss_price=price * (1.0 - SETTINGS.stop_loss_pct),
            take_profit_price=price * (1.0 + SETTINGS.take_profit_pct),
            highest_price_seen=price,
        )

        record = TradeRecord(
            product_id=product_id,
            side="BUY",
            price=price,
            quantity=qty,
            timestamp_ms=timestamp_ms,
            reason=reason,
            pnl_eur=0.0,
        )
        return state, record

    def execute_sell(
        self,
        state: PortfolioState,
        price: float,
        timestamp_ms: int,
        reason: str,
    ) -> Tuple[PortfolioState, TradeRecord]:
        if state.position is None:
            raise ValueError("No open position to sell")

        position = state.position
        gross_value = position.quantity * price
        fee = gross_value * SETTINGS.fee_rate
        net_value = gross_value - fee

        entry_value = position.quantity * position.entry_price
        pnl = net_value - entry_value

        state.cash_eur += net_value
        state.realized_pnl_eur += pnl
        if pnl >= 0:
            state.wins += 1
        else:
            state.losses += 1

        record = TradeRecord(
            product_id=position.product_id,
            side="SELL",
            price=price,
            quantity=position.quantity,
            timestamp_ms=timestamp_ms,
            reason=reason,
            pnl_eur=pnl,
        )
        state.position = None
        return state, record

    def append_trade(self, record: TradeRecord) -> None:
        row = pd.DataFrame([asdict(record)])
        if self.trade_log_path.exists():
            row.to_csv(self.trade_log_path, mode="a", header=False, index=False)
        else:
            row.to_csv(self.trade_log_path, index=False)

    def append_equity(self, timestamp_ms: int, mark_price: float, state: PortfolioState) -> None:
        equity = state.cash_eur
        position_product = None
        qty = 0.0
        if state.position is not None:
            equity += state.position.quantity * mark_price
            position_product = state.position.product_id
            qty = state.position.quantity

        row = pd.DataFrame([{
            "timestamp_ms": timestamp_ms,
            "equity_eur": equity,
            "cash_eur": state.cash_eur,
            "position_product": position_product,
            "position_qty": qty,
            "mark_price": mark_price,
            "realized_pnl_eur": state.realized_pnl_eur,
        }])

        if self.equity_log_path.exists():
            row.to_csv(self.equity_log_path, mode="a", header=False, index=False)
        else:
            row.to_csv(self.equity_log_path, index=False)
