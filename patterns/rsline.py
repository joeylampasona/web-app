"""The relative strength line: the stock's price divided by the S&P 500's.

Not the RS rating. The rating ranks a stock against every other stock on one
number from 1 to 99. The line is the stock against the index, session by
session, drawn under its chart: rising when the stock is beating the market,
falling when it is lagging, whatever the price itself is doing.

The reading traders look for is the line at a new high while the price is
not. The stock has fallen less than the market on the way down, or risen
more on the way up, and the line has got to new ground first. It is the same
arithmetic as "held up in the correction", read off a chart.

Measured, not forecast. A line at a new high says the stock has been
stronger than the index, and nothing about tomorrow.
"""
from __future__ import annotations

from typing import Sequence

LOOKBACK = 252
MIN_SESSIONS = 200
# "Today" is generous by a few sessions: a line that made its high on Monday
# and has gone sideways since is still the reading.
RECENT = 3
# The price has to be visibly short of its own high for "before price" to
# mean anything.
PRICE_SHORT_PCT = 1.0


def _paired(bars: Sequence, bench: Sequence) -> list[tuple]:
    """(date, close, high, ratio) for the sessions both have, oldest first."""
    by_day = {b.date: b.close for b in bench if b.close}
    return [(b.date, b.close, b.high or b.close, b.close / by_day[b.date])
            for b in bars if b.close and b.close > 0 and by_day.get(b.date)]


def line(bars: Sequence, bench: Sequence, n: int) -> list[float | None]:
    """The ratio for the last `n` bars, one a bar, set to 100 at the first of
    them the benchmark has a close for. None where it has none."""
    by_day = {b.date: b.close for b in bench if b.close}
    tail = list(bars)[-n:]
    base = None
    out: list[float | None] = []
    for bar in tail:
        level = by_day.get(bar.date)
        if not level or not bar.close:
            out.append(None)
            continue
        ratio = bar.close / level
        if base is None:
            base = ratio
        out.append(round(100 * ratio / base, 2))
    return out


def reading(bars: Sequence, bench: Sequence, lookback: int = LOOKBACK) -> dict | None:
    """{new_high, high_sessions_ago, off_high_pct, price_off_high_pct,
    before_price, change_3m_pct, sessions} or None on a short history."""
    rows = _paired(bars, bench)[-lookback:]
    if len(rows) < MIN_SESSIONS:
        return None
    ratios = [r[3] for r in rows]
    top = max(ratios)
    at = max(i for i, v in enumerate(ratios) if v == top)
    ago = len(rows) - 1 - at
    price_high = max(r[2] for r in rows)
    close = rows[-1][1]
    price_off = round((close / price_high - 1) * 100, 1)
    new_high = ago <= RECENT
    back = ratios[-64] if len(ratios) >= 64 else ratios[0]
    return {
        "new_high": new_high,
        "high_sessions_ago": ago,
        "off_high_pct": round((ratios[-1] / top - 1) * 100, 1),
        "price_off_high_pct": price_off,
        "before_price": bool(new_high and price_off <= -PRICE_SHORT_PCT),
        # The line's own change over about three months: the stock's return
        # less the index's, near enough.
        "change_3m_pct": round((ratios[-1] / back - 1) * 100, 1) if back else None,
        "sessions": len(rows),
    }


def new_high_marks(bars: Sequence, bench: Sequence, n: int,
                   lookback: int = LOOKBACK) -> list[str]:
    """The dates, among the last `n` bars, on which the line closed at its
    highest in `lookback` sessions. For the dots on the chart."""
    rows = _paired(bars, bench)
    out = []
    start = max(len(rows) - n, 1)
    for i in range(start, len(rows)):
        window = rows[max(0, i - lookback + 1):i + 1]
        if len(window) >= MIN_SESSIONS and rows[i][3] >= max(r[3] for r in window):
            out.append(rows[i][0].isoformat())
    return out
