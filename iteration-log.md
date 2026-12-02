# Iteration log — btc-race-24h-20261201-1800

Dev window: 1,440 one-minute bars of CBBTC/USDC, 1,000 USDC paper capital.
All scores below are `grade-local` (official harness, `--driver process`)
unless marked "offline sim". Offline sim replicates the harness fill math
exactly (fee 4 bps, slippage 2 bps, constant-product impact on open depth)
and was validated against the official buy-and-hold grade: sim +$25.26 vs
official +$25.255323.

Baseline reference (official grade-local, same dev window):

| bot | net PnL (USDC) | trades | max drawdown | Sharpe |
| --- | --- | --- | --- | --- |
| buy-and-hold | +25.255323 | 1 | 1.9393424% | 0.0241 |
| hold-cash | 0.000000 | 0 | 0.0000000% | n/a |
| momentum | +29.666935 | 1 | 1.9393423% | 0.0284 |
| ema-cross | -107.374074 | 72 | 11.4291015% | -0.1173 |
| rsi-bollinger | -14.902174 | 13 | 2.2950808% | -0.0211 |
| adx-momentum | -40.004756 | 28 | 5.2450488% | -0.0441 |

Lesson from baselines: on this window every frequent trader loses to fees;
the winners trade once and hold. 1-minute return autocorrelation is +0.123
at lag 1, so short-horizon momentum exists, but a 26 bps round trip eats it
unless entries are selective.

## v1 — trend-confirm + dip-buy + 200 bps trailing stop

Logic: enter when flat on any of (D) dip >= 80 bps below the 120-bar high
with 15-bar return >= +10 bps, (A) 60-bar return >= +30 bps with close
above EMA(60), (B) 240-bar return >= +80 bps with close above EMA(120);
exit on close >= 200 bps below the trailing peak; 60-bar cooldown after
any exit; full cash per entry; max_slippage_bps 100.

Official grade-local (run 1):

- net PnL: **+36.227001 USDC** (return +3.6227001%)
- trades: 1 (buy at bar 121, ~$58,110, dip-and-stabilise signal; held to end)
- max drawdown: 0.019393423 (1.9393423%)
- Sharpe (per bar): 0.035266058
- fees: 0.814657 USDC; net PnL at 2x fees: +35.398967 USDC
- guardrails: met (trades ok, drawdown ok)
- action_log_sha256: f21ad2e933c6e172d0b52bb3fe44f69654bc706bd8412a559cef85fd4ce8e537
- L1 regrade: reproduced byte for byte

## v2 — parameter robustness + momentum-exit test (offline sim)

No threshold chasing: the v1 parameters sit on a broad plateau.

- D grid (dip 60/80/100 bps x stab 0/5/10/15/20 bps): net PnL +$33.22 to
  +$36.90, all 1 trade. Best single point (dip 60 / stab 15, +$36.90) is a
  one-bar entry difference, not a real edge — not adopted.
- Entry threshold A (25/30/35 bps) and window W (45/60/90/120 bars):
  +$28.65 to +$35.31, all 1 trade — plateau, not a spike.
- Trailing stop 200/220/250 bps: identical (+$36.16 sim); 180 bps whipsaws
  (3 trades, +$22.78); 150 bps whipsaws (3 trades, +$31.23). Kept 200 bps.
- Added momentum exit (sell when 60-bar return <= -50/-80/-120 bps):
  strictly worse — -50 bps exit gives 13 trades and +$2.65; -80 bps gives
  3 trades and +$35.10; -120 bps gives 3 trades and +$25.54. Not adopted.
- Cooldown 0/30/60/120 bars after exit: identical on dev (no exit fired);
  kept 60 bars as a race-day whipsaw guard.

Decision: v2 keeps the v1 logic unchanged (parameters already on the
plateau; every tested "improvement" was either noise or strictly worse).

## Determinism check

Final code graded twice with `grade-local --driver process`:

- Run 1: net PnL +36.227001 USDC, 1 trade, max drawdown 0.019393423,
  action_log_sha256 f21ad2e933c6e172d0b52bb3fe44f69654bc706bd8412a559cef85fd4ce8e537.
- Run 2: identical — net PnL +36.227001 USDC, 1 trade, max drawdown
  0.019393423, same action_log_sha256.
- Two executions inside each grade-local run also reproduced byte for byte
  (L1 regrade).

Note: this machine has no python3.13 or docker; local grading used a
`python3.13` shim pointing at the system python3.12 (the bot uses only
stdlib features identical in 3.12/3.13). The server grades with real
Python 3.13.17; no score difference is expected from this.
