"""Where the volume changed hands, by price: an approximation from daily bars.

A true volume profile counts every trade at the price it printed. This site
holds one bar a session, so it cannot. What it can do is spread each
session's volume evenly across that session's range, low to high, and add
the sessions up. Over a few months that lands close to the real thing where
it matters -- the prices where the stock spent weeks trading heavily stand
out either way -- and it is wrong in the detail: a day that did all its
volume at the open looks, here, as if it did it evenly. The page says so.

A shelf is a band of prices that took a clearly larger share of the volume
than its neighbours. Holders who bought there are sitting at break-even when
the price returns, which is the reason such bands tend to matter.

Where the volume was, not what the price will do there.
"""
from __future__ import annotations

from typing import Sequence

LOOKBACK = 120
BINS = 30
# A shelf's bin holds at least this many times an even share.
SHELF_TIMES = 1.6
MAX_SHELVES = 4
VALUE_AREA = 0.70


def profile(bars: Sequence, lookback: int = LOOKBACK, bins: int = BINS) -> dict | None:
    """{low, step, shares (per mille, one a bin, lowest first), poc,
    value_area [low, high], shelves [{low, high, share_pct, side}], sessions}
    or None without enough history or range."""
    rows = [b for b in bars if b.close and b.close > 0 and b.volume][-lookback:]
    if len(rows) < 40:
        return None
    floor = min((b.low or b.close) for b in rows)
    ceiling = max((b.high or b.close) for b in rows)
    if ceiling <= floor:
        return None
    step = (ceiling - floor) / bins
    held = [0.0] * bins
    for bar in rows:
        low, high = bar.low or bar.close, bar.high or bar.close
        first = min(bins - 1, int((low - floor) / step))
        last = min(bins - 1, int((high - floor) / step))
        if high <= low or first == last:
            held[first] += bar.volume
            continue
        span = high - low
        for index in range(first, last + 1):
            bottom = max(low, floor + index * step)
            top = min(high, floor + (index + 1) * step)
            if top > bottom:
                held[index] += bar.volume * (top - bottom) / span
    total = sum(held)
    if total <= 0:
        return None
    shares = [v / total for v in held]
    peak = max(range(bins), key=lambda i: shares[i])

    # The band around the busiest price that holds VALUE_AREA of the volume,
    # grown a bin at a time toward whichever side is heavier.
    lo = hi = peak
    inside = shares[peak]
    while inside < VALUE_AREA and (lo > 0 or hi < bins - 1):
        below = shares[lo - 1] if lo > 0 else -1.0
        above = shares[hi + 1] if hi < bins - 1 else -1.0
        if above >= below:
            hi += 1
            inside += shares[hi]
        else:
            lo -= 1
            inside += shares[lo]

    close = rows[-1].close
    even = 1.0 / bins
    # A shelf is a peak and the bins beside it that are nearly as heavy, three
    # at most: a band a reader can act on, not half the chart.
    runs: list[list[int]] = []
    taken: set[int] = set()
    for index in sorted(range(bins), key=lambda i: -shares[i]):
        if shares[index] < SHELF_TIMES * even or index in taken:
            continue
        if any(abs(index - other) <= 1 for other in taken):
            continue
        run = [index]
        for side in (-1, 1):
            beside = index + side
            if (0 <= beside < bins and len(run) < 3 and beside not in taken
                    and shares[beside] >= 0.85 * shares[index]):
                run.append(beside)
        run.sort()
        taken.update(run)
        runs.append(run)
    shelves = []
    for run in runs:
        bottom, top = floor + run[0] * step, floor + (run[-1] + 1) * step
        shelves.append({
            "low": round(bottom, 2), "high": round(top, 2),
            "share_pct": round(100 * sum(shares[i] for i in run), 1),
            "side": "below" if top < close else "above" if bottom > close else "at",
        })
    shelves.sort(key=lambda s: -s["share_pct"])
    shelves = sorted(shelves[:MAX_SHELVES], key=lambda s: s["low"])

    return {
        "low": round(floor, 4),
        "step": round(step, 4),
        "shares": [round(1000 * s) for s in shares],
        "poc": round(floor + (peak + 0.5) * step, 2),
        "value_area": [round(floor + lo * step, 2), round(floor + (hi + 1) * step, 2)],
        "shelves": shelves,
        "sessions": len(rows),
    }
