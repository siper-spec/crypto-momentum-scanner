from __future__ import annotations

import requests

from .config import SETTINGS
from .models import Decision, PortfolioState, PumpCandidate


class TelegramNotifier:
    def __init__(self) -> None:
        self.enabled = bool(
            SETTINGS.enable_telegram and SETTINGS.telegram_bot_token and SETTINGS.telegram_chat_id
        )

    def _send_text(self, text: str) -> bool:
        if not self.enabled:
            return False
        url = f"https://api.telegram.org/bot{SETTINGS.telegram_bot_token}/sendMessage"
        response = requests.post(
            url,
            json={"chat_id": SETTINGS.telegram_chat_id, "text": text},
            timeout=15,
        )
        response.raise_for_status()
        return True

    def send_scan_pick(self, candidate: PumpCandidate) -> bool:
        return self._send_text(
            "🚀 Pump scanner candidate\n"
            f"Coin: {candidate.product_id}\n"
            f"Price: {candidate.last_price:.6f}\n"
            f"Score: {candidate.score:.3f}\n"
            f"5m: {candidate.price_change_5m:.3%}\n"
            f"15m: {candidate.price_change_15m:.3%}\n"
            f"Vol ratio: {candidate.volume_ratio:.2f}\n"
            f"Breakout: {candidate.breakout_pct:.3%}\n"
            f"Spread: {candidate.spread_pct if candidate.spread_pct is not None else 'n/a'}\n"
            f"Why: {candidate.reason}"
        )

    def send_decision(self, decision: Decision, state: PortfolioState) -> bool:
        return self._send_text(
            "📈 Crypto pump paper trade\n"
            f"Action: {decision.action}\n"
            f"Coin: {decision.product_id}\n"
            f"Price: {decision.price:.6f}\n"
            f"Reason: {decision.reason}\n"
            f"Score: {decision.candidate_score}\n"
            f"Cash: {state.cash_eur:.2f}€\n"
            f"Realized: {state.realized_pnl_eur:.2f}€\n"
            f"Wins/Losses: {state.wins}/{state.losses}"
        )
