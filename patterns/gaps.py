"""Gaps the price has not been back to.

A gap is a session whose whole range sits clear of the one before it: its low
above yesterday's high, or its high below yesterday's low. Nobody traded in
between, which is why the range gets watched afterwards: a stock coming back
to it is coming back to prices where nothing has changed hands.

What is kept is the part still untouched. A gap up from 100 to 106 whose
later sessions dipped to 104 is a gap from 100 to 104 now; once a low reaches
100 it is filled and gone. An unfilled gap up always sits under the price and
an unfilled gap down always over it, by construction, so the first reads as
support and the second as resistance.

Small gaps are left out. A stock that moves 4% on a quiet day gaps half a
percent most mornings, and a chart with thirty boxes on it says nothing. A
gap counts when it was at least MIN_PCT of the prior close and at least
MIN_ATR of an ordinary day's range at the time.

Where the gaps are, not what the price will do at them.
"""
from __future__ import annotations

import datetime as dt
from typing import Iterable, Sequence

LOOKBACK = 250
MIN_PCT = 1.0
MIN_ATR = 0.5
MAX_SHOWN = 6
# What is left of a gap has to be worth drawing.
MIN_LEFT_PCT = 0.2

# An earnings gap worth a list: this much at the open, on this much volume
# against the fifty sessions before, in the last this-many sessions.
EARNINGS_GAP_PCT = 4.0
EARNINGS_VOLUME = 1.5
EARNINGS_WITHIN = 40


def _atr_before(bars: Sequence, i: int, n: int = 14) -> float | None:
    trs = [max(bars[j].high - bars[j].low, abs(bars[j].high - bars[j - 1].close),
               abs(bars[j].low - bars[j - 1].close))
           for j in range(max(1, i - n), i)]
    return sum(trs) / len(trs) if trs else None


def _found(bars: Sequence, lookback: int) -> list[dict]:
    """Every gap in the window that counts, with what is left of it at the
    last bar. Filled ones included, marked."""
    rows = [b for b in bars if b.close and b.close > 0 and b.high and b.low][-lookback:]
    out: list[dict] = []
    for i in range(1, len(rows)):
        prev, bar = rows[i - 1], rows[i]
        if bar.low > prev.high:
            way, bottom, top = "up", prev.high, bar.low
        elif bar.high < prev.low:
            way, bottom, top = "down", bar.high, prev.low
        else:
            continue
        size = top - bottom
        atr = _atr_before(rows, i)
        if size < MIN_PCT / 100 * prev.close or (atr and size < MIN_ATR * atr):
            continue
        later = rows[i + 1:]
        if way == "up":
            left_top = min([top] + [b.low for b in later])
            left_bottom = bottom
        else:
            left_bottom = max([bottom] + [b.high for b in later])
            left_top = top
        out.append({"index": i, "date": bar.date, "direction": way,
                    "top": top, "bottom": bottom,
                    "left_top": left_top, "left_bottom": left_bottom,
                    "open_pct": round((bar.open / prev.close - 1) * 100, 2) if prev.close else None,
                    "rows": rows})
    return out


def unfilled(bars: Sequence, reported: Iterable | None = None,
             lookback: int = LOOKBACK) -> list[dict]:
    """[{date, direction, top, bottom, away_pct, filled_pct, sessions_ago,
    earnings}] for the gaps still open at the last bar, nearest the close
    first, at most MAX_SHOWN."""
    found = _found(bars, lookback)
    if not found:
        return []
    rows = found[0]["rows"]
    close = rows[-1].close
    report_days = _report_sessions(rows, reported)
    out = []
    for gap in found:
        left = gap["left_top"] - gap["left_bottom"]
        if left <= 0 or left < MIN_LEFT_PCT / 100 * close:
            continue
        whole = gap["top"] - gap["bottom"]
        near = gap["left_top"] if gap["direction"] == "up" else gap["left_bottom"]
        out.append({
            "date": gap["date"].isoformat(),
            "direction": gap["direction"],
            "top": round(gap["left_top"], 2),
            "bottom": round(gap["left_bottom"], 2),
            # The nearer edge against the close: negative is below the price.
            "away_pct": round((near / close - 1) * 100, 2),
            "filled_pct": round(100 * (1 - left / whole)) if whole else 0,
            "sessions_ago": len(rows) - 1 - gap["index"],
            "earnings": gap["date"] in report_days,
        })
    out.sort(key=lambda g: abs(g["away_pct"]))
    return out[:MAX_SHOWN]


def entered_today(bars: Sequence, reported: Iterable | None = None,
                  lookback: int = LOOKBACK) -> list[dict]:
    """The gaps that were open at yesterday's close and that today's session
    traded into: [{date, direction, top, bottom, closed (bool: filled to the
    far edge today), sessions_ago, earnings}]."""
    rows = [b for b in bars if b.close and b.close > 0 and b.high and b.low]
    if len(rows) < 3:
        return []
    today = rows[-1]
    before = unfilled(rows[:-1], reported, lookback)
    out = []
    for gap in before:
        if gap["direction"] == "up" and today.low < gap["top"]:
            done = today.low <= gap["bottom"]
        elif gap["direction"] == "down" and today.high > gap["bottom"]:
            done = today.high >= gap["top"]
        else:
            continue
        out.append({"date": gap["date"], "direction": gap["direction"],
                    "top": gap["top"], "bottom": gap["bottom"], "closed": done,
                    "sessions_ago": gap["sessions_ago"] + 1,
                    "earnings": gap["earnings"]})
    return out


def _report_sessions(rows: Sequence, reported: Iterable | None) -> set[dt.date]:
    """The sessions that carried a report: the report day's own and the one
    after it, since the source does not say before the open or after the
    close and the gap is on whichever came first with the news."""
    days = [b.date for b in rows]
    out: set[dt.date] = set()
    for day in reported or []:
        if isinstance(day, str):
            try:
                day = dt.date.fromisoformat(day)
            except ValueError:
                continue
        later = [d for d in days if d >= day][:2]
        out.update(later)
    return out


def earnings_gap(bars: Sequence, reported: Iterable | None,
                 within: int = EARNINGS_WITHIN) -> dict | None:
    """The latest report the stock gapped up on, and whether it has held.

    A gap up on results that the stock has not closed back under is the one
    kind of gap traders buy rather than fade: the report changed what people
    will pay, and the low of that day is where they stopped selling it. Held
    means no close since has been under the gap day's low.

    {date, gap_pct, volume_x, day_low, day_high, close_vs_low_pct,
    sessions_since, held, gap_filled} or None when the last report inside
    the window did not open EARNINGS_GAP_PCT higher on EARNINGS_VOLUME times
    its usual volume.
    """
    rows = [b for b in bars if b.close and b.close > 0 and b.high and b.low]
    if len(rows) < 60 or not reported:
        return None
    days = [b.date for b in rows]
    best = None
    for day in sorted({d if isinstance(d, dt.date) else dt.date.fromisoformat(str(d))
                       for d in reported}, reverse=True):
        candidates = [i for i, d in enumerate(days) if d >= day][:2]
        hit = None
        for i in candidates:
            if i < 51 or len(rows) - 1 - i > within:
                continue
            prev = rows[i - 1]
            gap = (rows[i].open / prev.close - 1) * 100
            usual = sum(b.volume for b in rows[i - 50:i]) / 50
            times = rows[i].volume / usual if usual else 0
            if gap >= EARNINGS_GAP_PCT and rows[i].low > prev.high and times >= EARNINGS_VOLUME:
                hit = (i, gap, times)
                break
        if hit or (candidates and len(rows) - 1 - candidates[0] <= within):
            # Only the latest report inside the window counts: an older gap
            # that a newer report undid is not the stock's story any more.
            best = hit
            break
        if candidates and len(rows) - 1 - candidates[0] > within:
            break
    if not best:
        return None
    i, gap, times = best
    day, prev = rows[i], rows[i - 1]
    since = rows[i + 1:]
    held = all(b.close >= day.low for b in since)
    lowest = min([day.low] + [b.low for b in since])
    close = rows[-1].close
    return {
        "date": day.date.isoformat(),
        "gap_pct": round(gap, 1),
        "volume_x": round(times, 1),
        "day_low": round(day.low, 2),
        "day_high": round(day.high, 2),
        "gap_bottom": round(prev.high, 2),
        "close_vs_low_pct": round((close / day.low - 1) * 100, 1),
        "close_vs_high_pct": round((close / day.high - 1) * 100, 1),
        "sessions_since": len(since),
        "held": held,
        "gap_filled": lowest <= prev.high,
    }
