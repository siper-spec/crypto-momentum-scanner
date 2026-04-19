from __future__ import annotations

from typing import List, Optional

from .config import SETTINGS
from .models import Decision, PortfolioState, PumpCandidate


def choose_best_candidate(candidates: List[PumpCandidate]) -> Optional[PumpCandidate]:
    if not candidates:
        return None
    ranked = sorted(candidates, key=lambda c: c.score, reverse=True)
    return ranked[0]


def decide_entry(state: PortfolioState, best: Optional[PumpCandidate], latest_time_ms: int) -> Decision:
    if state.position is not None:
        raise ValueError("decide_entry called with open position")
    if best is None:
        return Decision(action="HOLD", product_id=None, price=0.0, reason="No qualified pump candidate")
    return Decision(
        action="BUY",
        product_id=best.product_id,
        price=best.last_price,
        reason=f"Top-ranked pump candidate: {best.reason}",
        candidate_score=best.score,
    )


def decide_exit(
    state: PortfolioState,
    current_price: float,
    latest_time_ms: int,
) -> Decision:
    if state.position is None:
        raise ValueError("decide_exit called without open position")

    position = state.position
    held_minutes = max(0.0, (latest_time_ms - position.entry_time_ms) / 60000.0)

    if current_price > position.highest_price_seen:
        position.highest_price_seen = current_price

    if current_price <= position.stop_loss_price:
        return Decision(
            action="SELL",
            product_id=position.product_id,
            price=current_price,
            reason="Stop loss hit",
        )

    if current_price >= position.take_profit_price:
        return Decision(
            action="SELL",
            product_id=position.product_id,
            price=current_price,
            reason="Take profit hit",
        )

    if position.highest_price_seen >= position.entry_price * (1.0 + SETTINGS.trailing_arm_pct):
        trailing_floor = position.highest_price_seen * (1.0 - SETTINGS.trailing_giveback_pct)
        if current_price <= trailing_floor:
            return Decision(
                action="SELL",
                product_id=position.product_id,
                price=current_price,
                reason="Trailing stop giveback hit",
            )

    if held_minutes >= SETTINGS.max_hold_minutes:
        return Decision(
            action="SELL",
            product_id=position.product_id,
            price=current_price,
            reason="Max hold time reached",
        )

    return Decision(
        action="HOLD",
        product_id=position.product_id,
        price=current_price,
        reason="Position open",
    )
