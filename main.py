"""btc-race-24h-20261201-1800: long-only cbBTC trend bot (v1).

Idea: one-minute bars are mostly noise (per-bar stdev ~7 bps) while a full
round trip costs ~26 bps, so frequent trading loses. This bot trades rarely:
it waits for a confirmed up-move, buys once with all its cash, holds through
the chop, and only exits on a real reversal (2% off the trailing peak). It
re-enters only when a fresh up-move confirms.

Entry (when flat, any one of the three fires):
  D dip-and-stabilise: close >= 80 bps below the trailing 120-bar high and the
    15-bar return >= +10 bps (a dip that has stopped falling).
  A momentum confirm: 60-bar return >= +30 bps and close above EMA(60).
  B slow grind: 240-bar return >= +80 bps and close above EMA(120).
Exit (when long): close >= 200 bps below the highest close since entry
  (trailing stop). After any exit, no new entry for 60 bars (whipsaw guard).

Everything is deterministic: float64 EMA updates in fixed order, no clock,
no environment, no randomness. One symbol, one position, at most one order
per reply. max_slippage_bps is 100 (1%) on every order.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
MAX_SLIPPAGE_BPS = 100

# Entry thresholds (basis points).
DIP_BPS = 80          # D: how far below the 120-bar high a dip must be
STAB_BPS = 10         # D: 15-bar return that says the dip stopped falling
MOM_W = 60            # A: momentum window (bars)
MOM_BPS = 30          # A: 60-bar return that confirms an up-move
GRIND_W = 240         # B: slow-grind window (bars)
GRIND_BPS = 80        # B: 240-bar return that confirms a slow grind
EMA_FAST = 60
EMA_SLOW = 120
DIP_W = 120           # D: window for the trailing high
STAB_W = 15           # D: stabilisation window (bars)
TRAIL_BPS = 200       # exit: bps below the trailing peak close
COOLDOWN_BARS = 60    # bars with no entry after any exit


class Ema:
    """EMA seeded as the mean of its first span of closes."""

    def __init__(self, span):
        self.span = span
        self.warm = []
        self.value = None

    def push(self, close):
        if self.value is not None:
            self.value += (2.0 / (self.span + 1)) * (close - self.value)
            return
        self.warm.append(close)
        if len(self.warm) == self.span:
            self.value = sum(self.warm) / self.span


class Bot:
    def __init__(self):
        self.closes = []          # closes seen, oldest first
        self.ema_fast = Ema(EMA_FAST)
        self.ema_slow = Ema(EMA_SLOW)
        self.peak = None          # highest close since entry
        self.last_exit_bar = -10 ** 9
        self.bar_count = 0

    def on_batch(self, state, batch):
        fresh = False
        for bar in batch["bars"]:
            if bar["symbol"] != SYMBOL:
                continue
            fresh = True
            close = int(bar["c"])
            self.closes.append(close)
            self.ema_fast.push(close)
            self.ema_slow.push(close)
            self.bar_count += 1
        if state.warming_up:
            return []
        if not fresh or not self.closes:
            return []

        close = self.closes[-1]
        n = len(self.closes)
        held = state.positions.get(SYMBOL)

        if held is not None:
            if self.peak is None or close > self.peak:
                self.peak = close
            drop_bps = (self.peak - close) * 10000 // self.peak if self.peak else 0
            if drop_bps >= TRAIL_BPS:
                self.last_exit_bar = self.bar_count
                self.peak = None
                return [{"side": "sell", "symbol": SYMBOL, "qty": held.qty,
                         "max_slippage_bps": MAX_SLIPPAGE_BPS}]
            return []

        # Flat: maybe enter.
        if self.bar_count - self.last_exit_bar < COOLDOWN_BARS:
            return []
        if state.cash < int(state.hello["fees"]["min_notional_quote_units"]):
            return []

        enter = False
        # D: dip-and-stabilise.
        if n > DIP_W and n > STAB_W:
            high = max(self.closes[-DIP_W:])
            dip_bps = (high - close) * 10000 // high if high else 0
            prev = self.closes[-STAB_W - 1]
            stab_bps = (close - prev) * 10000 // prev if prev else 0
            if dip_bps >= DIP_BPS and stab_bps >= STAB_BPS:
                enter = True
        # A: momentum confirm.
        if not enter and n > MOM_W and self.ema_fast.value is not None:
            prev = self.closes[-MOM_W - 1]
            mom_bps = (close - prev) * 10000 // prev if prev else 0
            if mom_bps >= MOM_BPS and close > self.ema_fast.value:
                enter = True
        # B: slow grind.
        if not enter and n > GRIND_W and self.ema_slow.value is not None:
            prev = self.closes[-GRIND_W - 1]
            grind_bps = (close - prev) * 10000 // prev if prev else 0
            if grind_bps >= GRIND_BPS and close > self.ema_slow.value:
                enter = True

        if enter:
            self.peak = close
            return [{"side": "buy", "symbol": SYMBOL,
                     "notional_quote_units": state.cash,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
        return []


def main():
    bot = Bot()
    makefun_bars.run(bot.on_batch)


if __name__ == "__main__":
    main()
