"""Treasury yields: the curve tonight, and how it has moved.

The Treasury publishes its daily par yield curve as a CSV, one row a business
day, a little after the close. This reads the current year's file (and last
year's too, early in a year, so the changes have something to look back on)
once a night from the nightly's machine.

It is the one macro series the site had no source for: the VIX and put/call
come from the Market Desk, positioning from the CFTC. Rates are what the
other three react to.

A night the Treasury does not answer gives `available: false` and no curve.
A night its latest row is older than the session being published keeps the
curve and says its date: a yield a day old with its date printed is still a
yield, which an index level a day old is not.

`fetch` takes the download function as an argument so the tests can hand it
fixed text and never reach the network.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import logging
from typing import Any, Callable

log = logging.getLogger(__name__)

URL = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
       "daily-treasury-rates.csv/{year}/all?type=daily_treasury_yield_curve"
       "&field_tdr_date_value={year}&page&_format=csv")

# The file's column heads, and each one's length in months. "1.5 Month" is the
# six-week bill the Treasury added in 2025; it is read and not drawn, because
# a point between one month and two adds nothing to a curve this long.
TENORS = [("1 Mo", 1), ("2 Mo", 2), ("3 Mo", 3), ("4 Mo", 4), ("6 Mo", 6), ("1 Yr", 12), ("2 Yr", 24),
          ("3 Yr", 36), ("5 Yr", 60), ("7 Yr", 84), ("10 Yr", 120), ("20 Yr", 240), ("30 Yr", 360)]
SPREADS = {"2s10s": ("2 Yr", "10 Yr", "10-year minus 2-year"),
           "3m10y": ("3 Mo", "10 Yr", "10-year minus 3-month")}
WINDOWS = {"w1": 5, "m1": 21, "m3": 63}
HISTORY = 252
# Fewer rows than this in the current year's file, and last year's is read too.
THIN = 70


def parse(text: str) -> list[tuple[dt.date, dict[str, float]]]:
    """[(date, {tenor: yield})], oldest first. Rows that do not parse are
    skipped; a blank cell is a tenor that was not auctioned that day."""
    rows = []
    for row in csv.DictReader(io.StringIO(text)):
        try:
            day = dt.datetime.strptime((row.get("Date") or "").strip(), "%m/%d/%Y").date()
        except ValueError:
            continue
        yields = {}
        for tenor, _ in TENORS:
            cell = (row.get(tenor) or "").strip()
            try:
                yields[tenor] = float(cell)
            except ValueError:
                continue
        if yields:
            rows.append((day, yields))
    rows.sort(key=lambda pair: pair[0])
    return rows


def _bp(now: float | None, then: float | None) -> int | None:
    """A change in yield, in basis points: hundredths of a percentage point."""
    if now is None or then is None:
        return None
    return round((now - then) * 100)


def reading(rows: list[tuple[dt.date, dict[str, float]]], as_of: dt.date) -> dict[str, Any]:
    """The page's file from dated curves, oldest first."""
    # A row dated after the session being published belongs to the next one.
    rows = [(d, y) for d, y in rows if d <= as_of]
    if not rows:
        return {"as_of": as_of.isoformat(), "available": False,
                "why": "the Treasury's file had no row for this session or before it"}
    day, latest = rows[-1]

    def back(n: int) -> dict[str, float]:
        return rows[-1 - n][1] if len(rows) > n else {}

    curve = []
    for tenor, months in TENORS:
        now = latest.get(tenor)
        if now is None:
            continue
        curve.append({"tenor": tenor, "months": months, "yield": now,
                      **{key: _bp(now, back(n).get(tenor)) for key, n in WINDOWS.items()}})

    def spread(yields: dict[str, float], short: str, long: str) -> float | None:
        if short not in yields or long not in yields:
            return None
        return round(yields[long] - yields[short], 2)

    spreads = {}
    for key, (short, long, label) in SPREADS.items():
        now = spread(latest, short, long)
        spreads[key] = {"label": label, "now": now,
                        **{w: _bp(now, spread(back(n), short, long)) for w, n in WINDOWS.items()}}

    history = [[d.isoformat(), y.get("3 Mo"), y.get("2 Yr"), y.get("10 Yr"), spread(y, "2 Yr", "10 Yr")]
               for d, y in rows[-HISTORY:]]
    two_ten = spreads["2s10s"]["now"]
    return {
        "as_of": day.isoformat(), "session": as_of.isoformat(), "available": True,
        # Older than the session shown: the page says the date rather than
        # letting yesterday's curve read as tonight's.
        "stale": day < as_of,
        "curve": curve, "spreads": spreads,
        "inverted": two_ten is not None and two_ten < 0,
        "history_cols": ["date", "3 Mo", "2 Yr", "10 Yr", "2s10s"], "history": history,
        "source": "U.S. Treasury, daily par yield curve rates",
    }


def _download(year: int) -> str:
    import requests
    reply = requests.get(URL.format(year=year), headers={"User-Agent": "tape-research"}, timeout=30)
    reply.raise_for_status()
    return reply.text


def fetch(as_of: dt.date, download: Callable[[int], str] | None = None) -> dict[str, Any]:
    """The rates file for a session, never raising."""
    get = download or _download
    try:
        rows = parse(get(as_of.year))
        if len(rows) < THIN:
            earlier = parse(get(as_of.year - 1))
            seen = {d for d, _ in rows}
            rows = sorted([r for r in earlier if r[0] not in seen] + rows, key=lambda pair: pair[0])
    except Exception as exc:                        # noqa: BLE001 - a source, not the run
        log.warning("treasury yields unavailable: %s", exc)
        return {"as_of": as_of.isoformat(), "available": False,
                "why": "the Treasury did not answer tonight"}
    return reading(rows, as_of)
