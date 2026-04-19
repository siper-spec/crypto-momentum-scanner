from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import List

import pandas as pd

from .market_data import CoinbaseScannerClient
from .models import PumpCandidate
from .portfolio import PortfolioManager
from .scoring import build_candidate
from .strategy import choose_best_candidate, decide_entry, decide_exit
from .telegram import TelegramNotifier
from .config import SETTINGS


def run_once(send_alerts: bool = False) -> None:
    client = CoinbaseScannerClient()
    portfolio = PortfolioManager()
    notifier = TelegramNotifier()
    state = portfolio.load_state()

    all_candidates: List[PumpCandidate] = []

    if state.position is None:
        products = client.list_products()
        for product_id in products:
            try:
                candles = client.fetch_candles(product_id)
                _, spread_pct = client.fetch_ticker_price(product_id)
                candidate = build_candidate(product_id, candles, spread_pct)
                if candidate is not None:
                    all_candidates.append(candidate)
            except Exception as exc:
                print(f"Skip {product_id}: {exc}")

        scan_path = Path(SETTINGS.scan_log_path)
        scan_path.parent.mkdir(parents=True, exist_ok=True)
        frame = pd.DataFrame(asdict(c) for c in all_candidates)
        if not frame.empty:
            frame.sort_values(by=["score"], ascending=[False], inplace=True)
        frame.to_csv(scan_path, index=False)

        best = choose_best_candidate(all_candidates)
        if best is None:
            print("HOLD | no qualified pump candidate")
            portfolio.append_equity(0, 0.0, state)
            portfolio.save_state(state)
            return

        decision = decide_entry(state, best, latest_time_ms=0)
        state, record = portfolio.execute_buy(
            state,
            product_id=decision.product_id or best.product_id,
            price=decision.price,
            timestamp_ms=0,
            reason=decision.reason,
        )
        portfolio.append_trade(record)
        print(
            f"BUY  | coin={best.product_id} | price={decision.price:.6f} | "
            f"score={best.score:.3f} | {best.reason}"
        )
        if send_alerts:
            notifier.send_scan_pick(best)
            notifier.send_decision(decision, state)

        portfolio.append_equity(0, decision.price, state)
        portfolio.save_state(state)
        print(
            f"State | cash={state.cash_eur:.2f}€ | equity={state.cash_eur + state.position.quantity * decision.price:.2f}€ | "
            f"realized={state.realized_pnl_eur:.2f}€ | wins={state.wins} | losses={state.losses}"
        )
        return

    position = state.position
    latest_price, _ = client.fetch_ticker_price(position.product_id)
    decision = decide_exit(state, latest_price, latest_time_ms=0)

    if decision.action == "SELL":
        state, record = portfolio.execute_sell(state, decision.price, 0, decision.reason)
        portfolio.append_trade(record)
        print(
            f"SELL | coin={record.product_id} | price={decision.price:.6f} | "
            f"pnl={record.pnl_eur:.2f}€ | {decision.reason}"
        )
        if send_alerts:
            notifier.send_decision(decision, state)
    else:
        print(
            f"HOLD | coin={position.product_id} | price={latest_price:.6f} | "
            f"entry={position.entry_price:.6f} | high={position.highest_price_seen:.6f} | {decision.reason}"
        )

    portfolio.append_equity(0, latest_price, state)
    portfolio.save_state(state)

    equity = state.cash_eur
    if state.position is not None:
        equity += state.position.quantity * latest_price

    print(
        f"State | cash={state.cash_eur:.2f}€ | equity={equity:.2f}€ | "
        f"realized={state.realized_pnl_eur:.2f}€ | wins={state.wins} | losses={state.losses}"
    )
