from __future__ import annotations

from statistics import mean
from typing import List, Optional

from .config import SETTINGS
from .models import Candle, PumpCandidate


def _pct_change(a: float, b: float) -> float:
    if a == 0:
        return 0.0
    return (b - a) / a


def build_candidate(product_id: str, candles: List[Candle], spread_pct: Optional[float]) -> Optional[PumpCandidate]:
    if len(candles) < 25:
        return None

    last = candles[-1]
    c_5 = candles[-6]
    c_15 = candles[-16]

    price_change_5m = _pct_change(c_5.close, last.close)
    price_change_15m = _pct_change(c_15.close, last.close)

    recent_volumes = [c.volume for c in candles[-6:-1]]
    baseline_volumes = [c.volume for c in candles[-21:-1]]
    if not baseline_volumes:
        return None
    recent_avg = mean(recent_volumes) if recent_volumes else 0.0
    baseline_avg = mean(baseline_volumes)
    volume_ratio = (recent_avg / baseline_avg) if baseline_avg > 0 else 0.0

    recent_high = max(c.high for c in candles[-11:-1])
    breakout_pct = _pct_change(recent_high, last.close)

    if spread_pct is not None and spread_pct > SETTINGS.max_spread_pct:
        return None

    if price_change_5m < SETTINGS.min_price_change_5m:
        return None
    if price_change_15m < SETTINGS.min_price_change_15m:
        return None
    if volume_ratio < SETTINGS.min_volume_ratio:
        return None
    if breakout_pct < SETTINGS.min_breakout_pct:
        return None

    score = (
        (price_change_5m * 120)
        + (price_change_15m * 70)
        + (volume_ratio * 1.6)
        + (breakout_pct * 110)
    )
    if spread_pct is not None:
        score -= spread_pct * 120

    reason = (
        f"5m={price_change_5m:.3%}, "
        f"15m={price_change_15m:.3%}, "
        f"vol_ratio={volume_ratio:.2f}, "
        f"breakout={breakout_pct:.3%}, "
        f"spread={spread_pct if spread_pct is not None else 'n/a'}"
    )

    return PumpCandidate(
        product_id=product_id,
        last_price=last.close,
        price_change_5m=price_change_5m,
        price_change_15m=price_change_15m,
        volume_ratio=volume_ratio,
        breakout_pct=breakout_pct,
        spread_pct=spread_pct,
        score=round(score, 4),
        reason=reason,
    )
