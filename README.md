[![bounty](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)

[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/nidieys9-cell/btc-race-24h-20261201/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)

[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/nidieys9-cell/btc-race-24h-20261201/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)

# btc-race-24h-20261201-1800 — cbBTC trend bot

Long-only bot for the 24-hour cbBTC/USDC race on 1-minute bars. Starts with
1,000 USDC of paper money, one position at most, one order per reply at most.

## Why this shape

One-minute bars are mostly noise (per-bar stdev ~7 bps) while a full round
trip costs ~26 bps in fees, slippage and price impact, so frequent trading
loses. The baselines prove it on the dev window: ema-cross (-$107.37, 72
trades), adx-momentum (-$40.00, 28 trades) and rsi-bollinger (-$14.90,
13 trades) all lose; the winners are the ones that trade once and hold
(momentum +$29.67, buy-and-hold +$25.26). This bot trades rarely on purpose:
it waits for a confirmed up-move, buys once with all its cash, holds through
the chop, and only exits on a real reversal.

## Rules (`main.py`, Python 3.13, standard library + vendored kit SDK)

Entry — when flat, any one of the three fires:

- **D dip-and-stabilise:** close >= 80 bps below the trailing 120-bar high
  and the 15-bar return >= +10 bps (a dip that has stopped falling).
- **A momentum confirm:** 60-bar return >= +30 bps and close above EMA(60).
- **B slow grind:** 240-bar return >= +80 bps and close above EMA(120).

Exit — when long: close >= 200 bps below the highest close since entry
(trailing stop). After any exit, no new entry for 60 bars (whipsaw guard).

Every order carries `max_slippage_bps = 100` (1%). EMAs are seeded as the
mean of their first span of closes, then updated in fixed float64 order.
No clock, no environment, no randomness — two runs produce byte-identical
action logs.

## Dev-window result (grade-local, official harness)

| bot | net PnL (USDC) | trades | max drawdown | Sharpe |
| --- | --- | --- | --- | --- |
| **this bot (v1/v2)** | **+36.227001** | 1 | 1.94% | 0.04 |
| momentum (baseline) | +29.666935 | 1 | 1.94% | 0.03 |
| buy-and-hold (baseline) | +25.255323 | 1 | 1.94% | 0.02 |
| hold-cash (baseline) | 0.000000 | 0 | 0.00% | n/a |
| rsi-bollinger (baseline) | -14.902174 | 13 | 2.30% | -0.02 |
| adx-momentum (baseline) | -40.004756 | 28 | 5.25% | -0.04 |
| ema-cross (baseline) | -107.374074 | 72 | 11.43% | -0.12 |

Single trade on dev: bought at bar 121 (~$58,110) on the dip-and-stabilise
signal, held to the end. Guardrails met. Determinism: two grade-local runs
reproduce the same action log byte for byte (see `iteration-log.md`).

## Layout

- `main.py` — the bot (entrypoint).
- `vendor/makefun_bars.py` — byte-identical copy of the kit's Python SDK shim.
- `iteration-log.md` — iteration record with exact dev scores.
- `LICENSE` — MIT.
