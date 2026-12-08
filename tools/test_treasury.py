"""Offline: the Treasury yield curve, read from fixed text.

    python tools/test_treasury.py
"""
from __future__ import annotations

import datetime as dt
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from data import treasury                         # noqa: E402

FAILED: list[str] = []


def check(label: str, got, want) -> None:
    ok = got == want
    print(f"  {'ok ' if ok else 'FAIL'} {label:<64} {got!r}"
          + ("" if ok else f"   want {want!r}"))
    if not ok:
        FAILED.append(label)


HEAD = 'Date,"1 Mo","1.5 Month","2 Mo","3 Mo","4 Mo","6 Mo","1 Yr","2 Yr","3 Yr","5 Yr","7 Yr","10 Yr","20 Yr","30 Yr"'


def file(year: int, days: int, two: float = 4.00, ten: float = 4.50, start: dt.date | None = None) -> str:
    """`days` business days ending on the year's last Friday-ish date, newest
    first as the Treasury writes it; the 10-year climbs a basis point a day."""
    day = start or dt.date(year, 12, 8)
    lines = []
    n = 0
    while n < days:
        if day.weekday() < 5:
            lines.append(f'{day:%m/%d/%Y},4.30,4.31,4.32,4.35,4.40,4.45,4.60,{two:.2f},4.10,4.20,4.35,'
                         f'{ten - n * 0.01:.2f},4.90,4.85')
            n += 1
        day -= dt.timedelta(days=1)
    return HEAD + "\n" + "\n".join(lines) + "\n"


print("reading the file")
rows = treasury.parse(file(2026, 100))
check("oldest first", rows[0][0] < rows[-1][0], True)
check("every drawn tenor, and not the six-week bill", sorted(rows[-1][1]), sorted(t for t, _ in treasury.TENORS))
check("a blank cell is skipped, not read as zero",
      "2 Mo" in treasury.parse(HEAD + "\n12/08/2026,4.3,,,4.35,4.4,4.45,4.6,4.0,4.1,4.2,4.35,4.5,4.9,4.85\n")[0][1], False)
check("a line that is not a date is skipped", treasury.parse(HEAD + "\nnonsense,1,2\n"), [])

print("\nthe page's file")
day = dt.date(2026, 12, 8)
got = treasury.reading(rows, day)
check("dated by its own latest row", (got["as_of"], got["stale"], got["available"]), ("2026-12-08", False, True))
ten = next(c for c in got["curve"] if c["tenor"] == "10 Yr")
check("the 10-year tonight", ten["yield"], 4.5)
check("its change over a week, in basis points", ten["w1"], 5)
check("and over a month", ten["m1"], 21)
check("2s10s is the 10-year less the 2-year", got["spreads"]["2s10s"]["now"], 0.5)
check("a spread's change is in basis points too", got["spreads"]["2s10s"]["w1"], 5)
check("3m10y", got["spreads"]["3m10y"]["now"], 0.15)
check("not inverted", got["inverted"], False)
check("history: date, 3-month, 2-year, 10-year, the spread", got["history"][-1], ["2026-12-08", 4.35, 4.0, 4.5, 0.5])
check("a year of it at most", len(got["history"]), 100)
check("inverted when the 2-year is above the 10-year",
      treasury.reading(treasury.parse(file(2026, 30, two=5.0)), day)["inverted"], True)

print("\nwhat it does on a bad night")
check("the Treasury a day behind: kept, and marked",
      (lambda r: (r["as_of"], r["stale"]))(treasury.reading(treasury.parse(file(2026, 30, start=dt.date(2026, 12, 7))), day)),
      ("2026-12-07", True))
check("a row from after the session is not used",
      treasury.reading(rows, dt.date(2026, 12, 4))["as_of"], "2026-12-04")
check("nothing on or before the session", treasury.reading(rows, dt.date(2020, 1, 1))["available"], False)


def down(year):
    raise OSError("no route")


check("the Treasury not answering does not raise", treasury.fetch(day, down)["available"], False)
asked: list[int] = []


def early(year):
    asked.append(year)
    return file(year, 20, start=dt.date(year, 1, 29)) if year == 2027 else file(year, 100, start=dt.date(year, 12, 31))


got = treasury.fetch(dt.date(2027, 1, 29), early)
check("early in a year, last year's file is read too", asked, [2027, 2026])
check("so a month's change exists in January", next(c for c in got["curve"] if c["tenor"] == "10 Yr")["m3"] is not None, True)
asked.clear()
treasury.fetch(day, lambda year: (asked.append(year), file(year, 200))[1])
check("late in a year, one file is enough", asked, [2026])

print()
if FAILED:
    print(f"{len(FAILED)} failed")
    sys.exit(1)
print("all passed")
