"""Three-touch support and resistance: prices the market has tested repeatedly.

Ported from Market Desk's scanners/levels.py, which draws the same levels on
its pick cards; here they are computed for every stock in the universe.

A level is a cluster of pivot highs and lows -- a session whose high or low is
the extreme of the five around it -- over the last LOOKBACK sessions, grouped
when they sit within TOL_PCT of the price or half an average true range,
whichever is wider, and kept when the cluster has MIN_TOUCHES or more.
Support is the nearest level below the close, resistance the nearest above.

Where the levels sit, not where price will go. Market Desk also derives an
entry, target and stop from them; that is a trade plan, and this site does
not publish trade plans.
"""
from __future__ import annotations

from typing import Sequence

from patterns import gaps as gaps_mod, reclaim, shelves as shelves_mod

LOOKBACK = 120
TOL_PCT = 0.75
MIN_TOUCHES = 3
# Levels further than this from the close are history, not context.
SHOWN_WITHIN_PCT = 25.0
MAX_SHOWN = 8
# "At a level tonight": the session's range came within this much of an
# ordinary day's range of the level, and the close is on the right side of
# it and no further than AT_CLOSE_ATR away. The first night on real prices
# listed 819 of 2,608 stocks under looser numbers (0.25 and 0.75): a stock
# has five such levels on average, so most are near one most nights.
AT_TOUCH_ATR = 0.10
AT_CLOSE_ATR = 0.5
# And it has to have come to the level: a close at least ARRIVED_ATR of an
# ordinary day's range away from it, on the same side, within the last
# ARRIVED_SESSIONS, and no touch of it yesterday. A stock sitting on a level
# for a week is at it every night and news on none of them.
ARRIVED_SESSIONS = 5
ARRIVED_ATR = 1.0


def atr(highs: Sequence[float], lows: Sequence[float], closes: Sequence[float],
        n: int = 14) -> float | None:
    trs = [max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]), abs(lows[i] - closes[i - 1]))
           for i in range(1, len(closes))][-n:]
    return sum(trs) / len(trs) if trs else None


def levels(highs: Sequence[float], lows: Sequence[float], closes: Sequence[float],
           lookback: int = LOOKBACK, tol_pct: float = TOL_PCT,
           min_touches: int = MIN_TOUCHES) -> list[dict]:
    """[{price, touches, sessions_ago}] sorted by price, over the last `lookback` bars."""
    h, l, c = list(highs[-lookback:]), list(lows[-lookback:]), list(closes[-lookback:])
    n = len(c)
    if n < 12:
        return []
    tol = max(tol_pct / 100 * c[-1], 0.5 * (atr(h, l, c) or 0.0))
    pivots: list[tuple[float, int]] = []
    # Strictly beyond the two bars before and at least level with the two
    # after, so a flat run yields no pivots at all.
    for i in range(2, n - 2):
        if h[i] > max(h[i - 2:i]) and h[i] >= max(h[i + 1:i + 3]):
            pivots.append((h[i], i))
        if l[i] < min(l[i - 2:i]) and l[i] <= min(l[i + 1:i + 3]):
            pivots.append((l[i], i))
    pivots.sort()
    clusters: list[list[tuple[float, int]]] = []
    current: list[tuple[float, int]] = []
    for price, i in pivots:
        if current and price - sum(p for p, _ in current) / len(current) > tol:
            clusters.append(current)
            current = []
        current.append((price, i))
    if current:
        clusters.append(current)
    found = [{"price": round(sum(p for p, _ in cl) / len(cl), 2),
              "touches": len(cl),
              "sessions_ago": n - 1 - max(i for _, i in cl)}
             for cl in clusters if len(cl) >= min_touches]
    return sorted(found, key=lambda x: x["price"])


def tonight(found: list[dict], high: float, low: float, close: float,
            a: float | None, prior: float | None = None,
            before: Sequence[tuple[float, float, float]] | None = None) -> list[dict]:
    """The level the last session came to, if any: [{kind, price, touches,
    sessions_ago, away_pct}], one row at most.

    On support: the low reached the level (or within a tenth of an ordinary
    day's range of it) and the close is at or above it, no more than half a
    day's range away. Testing resistance is the mirror. A close through a
    level is neither: a stock that closed above it yesterday and under it
    tonight has lost the level, not tested it, so yesterday's close (`prior`)
    has to be on the same side.

    `before` is the sessions before tonight as (high, low, close), oldest
    first. With it, the stock must also have arrived: it closed a day's
    range clear of the level within the last few sessions, and was not
    already touching it yesterday.
    """
    if not a:
        return []
    recent = list(before or [])[-ARRIVED_SESSIONS:]
    out = []
    for level in found:
        price = level["price"]
        # The level's own count includes tonight's touch when tonight made a
        # pivot there, which it cannot have yet: a pivot needs two later bars.
        was = close if prior is None else prior
        if (low <= price + AT_TOUCH_ATR * a and close >= price and was >= price
                and close - price <= AT_CLOSE_ATR * a):
            kind = "support"
        elif (high >= price - AT_TOUCH_ATR * a and close <= price and was <= price
              and price - close <= AT_CLOSE_ATR * a):
            kind = "resistance"
        else:
            continue
        if recent:
            day_high, day_low, _ = recent[-1]
            if kind == "support":
                there = day_low <= price + AT_TOUCH_ATR * a
                came = any(c - price >= ARRIVED_ATR * a for _, _, c in recent)
            else:
                there = day_high >= price - AT_TOUCH_ATR * a
                came = any(price - c >= ARRIVED_ATR * a for _, _, c in recent)
            if there or not came:
                continue
        out.append({"kind": kind, "price": price, "touches": level["touches"],
                    "sessions_ago": level["sessions_ago"],
                    "away_pct": round((price / close - 1) * 100, 2)})
    # One reading a stock. A wide session can reach a level on each side; the
    # one the close finished nearer is the one it is at.
    out.sort(key=lambda row: abs(row["away_pct"]))
    return out[:1]


def summary(bars, reported=None) -> dict | None:
    """Support, resistance and the levels near the price, for one stock's bars."""
    history = [b for b in bars if b.close and b.close > 0]
    rows = history[-LOOKBACK:]
    if len(rows) < 30:
        return None
    highs = [b.high or b.close for b in rows]
    lows = [b.low or b.close for b in rows]
    closes = [b.close for b in rows]
    close = closes[-1]
    found = levels(highs, lows, closes)
    below = [x for x in found if x["price"] < close * 0.995]
    above = [x for x in found if x["price"] > close * 1.005]
    near = [x for x in found if abs(x["price"] / close - 1) * 100 <= SHOWN_WITHIN_PCT]
    near.sort(key=lambda x: abs(x["price"] - close))
    a = atr(highs, lows, closes)
    return {
        "close": round(close, 2),
        "atr": None if a is None else round(a, 2),
        # The same range as a share of the price: what an ordinary session
        # covers, top to bottom, gaps included. A stop closer than this is
        # inside one normal day.
        "atr_pct": None if a is None else round(100.0 * a / close, 2),
        # Last calendar week's high and low. Not three-touch levels: two
        # prices everybody looking at a weekly chart can see.
        "prior_week": reclaim.prior_week(rows),
        "support": below[-1] if below else None,
        "resistance": above[0] if above else None,
        "levels": sorted(near[:MAX_SHOWN], key=lambda x: x["price"]),
        "lookback": LOOKBACK,
        # Which of them the last session came to, if any.
        "tonight": tonight(found, highs[-1], lows[-1], close, a,
                           closes[-2] if len(closes) > 1 else None,
                           before=list(zip(highs[:-1], lows[:-1], closes[:-1]))),
        # Gaps the price has not been back to, over about a year, and the
        # ones tonight's session traded into (patterns/gaps.py).
        "gaps": gaps_mod.unfilled(history, reported),
        "gaps_entered": gaps_mod.entered_today(history, reported),
        # Where the volume changed hands by price, approximated from daily
        # bars (patterns/shelves.py).
        "volume_profile": shelves_mod.profile(history),
    }
