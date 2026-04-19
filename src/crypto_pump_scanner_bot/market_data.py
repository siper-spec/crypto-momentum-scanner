from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, List, Optional

import requests

from .config import SETTINGS
from .models import Candle


class CoinbaseScannerClient:
    def __init__(self) -> None:
        self.session = requests.Session()

    def list_products(self) -> List[str]:
        response = self.session.get(
            SETTINGS.products_url,
            timeout=SETTINGS.request_timeout_seconds,
            headers={"Accept": "application/json"},
        )
        response.raise_for_status()
        rows = response.json()

        filtered: List[str] = []
        for row in rows:
            product_id = row.get("id")
            if not product_id or not isinstance(product_id, str):
                continue
            if not product_id.endswith(SETTINGS.product_suffix):
                continue
            if row.get("trading_disabled") is True:
                continue
            status = str(row.get("status", "")).lower()
            if status and status not in {"online", "active"}:
                continue
            filtered.append(product_id)

        return filtered[: SETTINGS.top_n_products]

    def fetch_candles(self, product_id: str) -> List[Candle]:
        end_time = datetime.now(timezone.utc)
        start_time = end_time - timedelta(seconds=SETTINGS.granularity_seconds * SETTINGS.candle_limit)

        url = f"{SETTINGS.products_url}/{product_id}/candles"
        params = {
            "granularity": SETTINGS.granularity_seconds,
            "start": start_time.isoformat(),
            "end": end_time.isoformat(),
        }

        response = self.session.get(
            url,
            params=params,
            timeout=SETTINGS.request_timeout_seconds,
            headers={"Accept": "application/json"},
        )
        response.raise_for_status()

        rows: List[Any] = response.json()
        candles: List[Candle] = []
        for row in rows:
            candles.append(
                Candle(
                    open_time_ms=int(row[0]) * 1000,
                    low=float(row[1]),
                    high=float(row[2]),
                    open=float(row[3]),
                    close=float(row[4]),
                    volume=float(row[5]),
                )
            )

        candles.sort(key=lambda c: c.open_time_ms)
        return candles

    def fetch_ticker_price(self, product_id: str) -> tuple[float, Optional[float]]:
        url = f"{SETTINGS.products_url}/{product_id}/ticker"
        response = self.session.get(
            url,
            timeout=SETTINGS.request_timeout_seconds,
            headers={"Accept": "application/json"},
        )
        response.raise_for_status()
        payload = response.json()

        price = float(payload["price"])
        best_bid = payload.get("bid")
        best_ask = payload.get("ask")
        spread_pct: Optional[float] = None
        if best_bid is not None and best_ask is not None:
            bid = float(best_bid)
            ask = float(best_ask)
            if price > 0:
                spread_pct = (ask - bid) / price
        return price, spread_pct
