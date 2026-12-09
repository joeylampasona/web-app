"""A stock's own calendar: what each month has done, and how it has run into
its reports.

Two readings from the daily bars on file, which go back a little over three
years.

**Month by month.** Each calendar month's change, close to close, for every
year on file, laid out as a grid. Three years is three Decembers. That is not
enough to average and call a seasonal pattern, and the page does not: it
shows the three and lets a reader see whether they agree.

**The run into earnings.** The stock's change over the ten sessions before
each of its past reports, from the close eleven sessions before the report to
the close the session before it. A dozen reports is enough to say how often
it has run up into one, and no more than that.

What it did, not what it will do.
"""
from __future__ import annotations

import datetime as dt
import statistics
from typing import Any, Iterable

#: Sessions before a report over which the run is measured.
RUN_SESSIONS = 10
#: Reports kept, newest last.
RUNS_KEPT = 14
#: Fewer runs than this and no median is given.
MIN_RUNS = 4


def months(bars: list, as_of: dt.date) -> list[dict]:
    """Each calendar month's change, oldest first: {"year", "month", "pct",
    "partial"}. A month is measured from the last close of the month before,
    so the first month on file is left out. `partial` marks the month still
    in progress."""
    last: dict[tuple[int, int], float] = {}
    for bar in bars:
        last[(bar.date.year, bar.date.month)] = bar.close
    keys = sorted(last)
    out = []
    for before, key in zip(keys, keys[1:]):
        # Consecutive months only: a gap in the bars is not a two-month move.
        if (key[0] * 12 + key[1]) - (before[0] * 12 + before[1]) != 1 or last[before] <= 0:
            continue
        out.append({"year": key[0], "month": key[1],
                    "pct": round(100.0 * (last[key] / last[before] - 1.0), 1),
                    "partial": key == (as_of.year, as_of.month)})
    return out


def runs(bars: list, reported: Iterable, sessions: int = RUN_SESSIONS) -> dict | None:
    """The change over the `sessions` sessions before each report:
    {"sessions", "rows": [{"date", "pct"}], "median", "up", "of"}; None when
    no report has enough history before it."""
    days = [bar.date for bar in bars]
    rows = []
    for day in sorted({d if isinstance(d, dt.date) else dt.date.fromisoformat(str(d))
                       for d in reported or []}):
        # The first session on or after the report: a report after the close
        # is acted on the next day, and either way the run ends the close before.
        at = next((i for i, d in enumerate(days) if d >= day), None)
        if at is None or at - 1 - sessions < 0:
            continue
        start, end = bars[at - 1 - sessions].close, bars[at - 1].close
        if start > 0:
            rows.append({"date": day.isoformat(), "pct": round(100.0 * (end / start - 1.0), 1)})
    rows = rows[-RUNS_KEPT:]
    if not rows:
        return None
    moves = [row["pct"] for row in rows]
    return {"sessions": sessions, "rows": rows,
            "median": round(statistics.median(moves), 1) if len(moves) >= MIN_RUNS else None,
            "up": sum(1 for m in moves if m > 0), "of": len(moves)}


def block(bars: list, reported: Iterable | None, as_of: dt.date) -> dict[str, Any] | None:
    """A stock's history block for its page, or None when there is under a
    year of bars to read."""
    if len(bars) < 252:
        return None
    grid = months(bars, as_of)
    if not grid:
        return None
    return {"months": grid, "runs": runs(bars, reported or []),
            "from": bars[0].date.isoformat()}
