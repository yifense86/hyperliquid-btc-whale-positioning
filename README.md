# Hyperliquid BTC Whale Positioning

[Live dashboard](https://ballerrr.com) · [TradingView Lightweight Charts](https://www.tradingview.com/lightweight-charts/)

This independent dashboard compares the signed BTC perpetual positions of two groups of 100 Hyperliquid leaderboard wallets. The original group is fixed at first collection. The rolling group is selected daily (UTC) by reported account value, not by BTC position size. Positive net BTC means the group is net long; negative means net short. The groups may overlap and are not a measure of the whole market.

## Inspect or run

On Linux with Python 3.11+, run `python3 -m unittest discover` for the local tests. `python3 quarter.py` collects a quarter-hour snapshot from public Hyperliquid endpoints and creates local wallet records. A fresh install starts its own original cohort; it does not reproduce the production wallet list. `python3 candles.py` refreshes BTC candles, and `python3 quarter_page.py` builds the dashboard from local records. For ongoing measurements, schedule collection every 15 minutes. No wallet connection or trading key is required.

## What is public

This repository contains the collector, indicator calculations, chart renderer and tests, not the production wallet lists, raw snapshots, or server setup. The chart uses TradingView Lightweight Charts™ v5.0.9; its upstream license is in `vendor/LICENSE`. This is a standalone web dashboard, not a TradingView Pine Script or an official TradingView product.
