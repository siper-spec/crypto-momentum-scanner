# Crypto Pump Scanner Bot (Paper Trading)

Paper-trading bot that scans a broad watchlist of coins, ranks momentum/volume breakouts, and paper-trades the top candidate with an imaginary starting balance.

## What it does
- scans many Coinbase-tradable products every loop
- ranks coins by short-term momentum + volume surge + breakout quality
- opens at most one paper position at a time
- uses stop loss, take profit, trailing stop, and time stop
- logs trades and equity over time
- can send Telegram alerts

## Important
- paper trading only
- no real orders
- no guarantee of profit
- intended for fast testing and iteration

## Run
python -m src.crypto_pump_scanner_bot.alert_bot

## Telegram
You can reuse the same Telegram bot token and chat ID.

## Railway
Start command:
python -m src.crypto_pump_scanner_bot.alert_bot
