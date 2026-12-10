"""Unfilled gaps, volume by price, the relative strength line, "at a level
tonight" and the board that lists them.

Run with: python tools/test_levels_board.py
"""
from __future__ import annotations

import datetime as dt
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from data.types import Bar  # noqa: E402
from patterns import gaps, levels, rsline, shelves  # noqa: E402
from publish import board, gated  # noqa: E402

FAILED = []


def check(name: str, got, want) -> None:
    if got != want:
        FAILED.append(name)
        print(f"FAIL {name}\n   got  {got!r}\n   want {want!r}")
    else:
        print(f"ok   {name}")


def sessions(n: int, end: dt.date = dt.date(2026, 12, 9)) -> list[dt.date]:
    out, day = [], end
    while len(out) < n:
        if day.weekday() < 5:
            out.append(day)
        day -= dt.timedelta(days=1)
    return out[::-1]


def flat(n: int, price: float = 100.0, spread: float = 1.0, volume: float = 1e6,
         symbol: str = "AAA") -> list[Bar]:
    """A stock that does nothing: every session a point either side of `price`."""
    return [Bar(symbol, day, price, price + spread, price - spread, price, volume)
            for day in sessions(n)]


def shift(bars: list[Bar], start: int, by: float) -> list[Bar]:
    """Every bar from `start` on moved by `by`."""
    return [b if i < start else Bar(b.symbol, b.date, b.open + by, b.high + by, b.low + by,
                                    b.close + by, b.volume)
            for i, b in enumerate(bars)]


# ---------------------------------------------------------------- gaps
quiet = flat(120)
check("no gaps in a stock that never jumps", gaps.unfilled(quiet), [])

# Sixty sessions at 100, then a jump to 110 that holds: lows of 109 over a
# prior high of 101.
up = shift(flat(120), 60, 10.0)
found = gaps.unfilled(up)
check("one gap up, from the old high to the new low",
      [(g["direction"], g["bottom"], g["top"], g["filled_pct"]) for g in found],
      [("up", 101.0, 109.0, 0)])
check("it sits under the price", found[0]["away_pct"] < 0, True)
check("and says when", (found[0]["date"], found[0]["sessions_ago"]),
      (up[60].date.isoformat(), 59))

# A later dip to 105 fills half of it.
dipped = list(up)
b = dipped[100]
dipped[100] = Bar(b.symbol, b.date, b.open, b.high, 105.0, b.close, b.volume)
found = gaps.unfilled(dipped)
check("a dip into it leaves what was not reached",
      [(g["bottom"], g["top"], g["filled_pct"]) for g in found], [(101.0, 105.0, 50)])

# A low back at the old high fills it, and it is gone.
filled = list(up)
b = filled[100]
filled[100] = Bar(b.symbol, b.date, b.open, b.high, 100.5, b.close, b.volume)
check("a gap that was filled is not listed", gaps.unfilled(filled), [])

down = shift(flat(120), 60, -10.0)
found = gaps.unfilled(down)
check("a gap down sits over the price",
      [(g["direction"], g["bottom"], g["top"], g["away_pct"] > 0) for g in found],
      [("down", 91.0, 99.0, True)])

# A half-percent hop is noise.
small = shift(flat(120, spread=0.2), 60, 0.9)
check("a small gap is left out", gaps.unfilled(small), [])

check("a gap on a report day says so",
      gaps.unfilled(up, reported=[up[60].date])[0]["earnings"], True)
check("and one a session after the report does too (reported after the close)",
      gaps.unfilled(up, reported=[up[59].date])[0]["earnings"], True)
check("but not one a week from any report",
      gaps.unfilled(up, reported=[up[50].date])[0]["earnings"], False)

# Tonight's session trades down into the gap.
tonight = list(up)
b = tonight[-1]
tonight[-1] = Bar(b.symbol, b.date, b.open, b.high, 106.0, 108.0, b.volume)
entered = gaps.entered_today(tonight)
check("tonight's low went into the open gap",
      [(g["direction"], g["bottom"], g["top"], g["closed"]) for g in entered],
      [("up", 101.0, 109.0, False)])
through = list(up)
through[-1] = Bar(b.symbol, b.date, b.open, b.high, 100.0, 104.0, b.volume)
check("and a low at the far side closes it",
      [g["closed"] for g in gaps.entered_today(through)], [True])
check("a session that stays clear enters nothing", gaps.entered_today(up), [])

# ------------------------------------------------------- earnings gaps
rows = flat(120)
report = rows[100].date
gapped = []
for i, bar in enumerate(rows):
    if i < 100:
        gapped.append(bar)
    elif i == 100:      # opens 8% up on three times the volume, low 106
        gapped.append(Bar("AAA", bar.date, 108.0, 112.0, 106.0, 110.0, 3e6))
    else:
        gapped.append(Bar("AAA", bar.date, 110.0, 111.0, 109.0, 110.0, 1e6))
got = gaps.earnings_gap(gapped, [report])
check("a gap up on the report that has held",
      (got["date"], got["gap_pct"], got["volume_x"], got["day_low"], got["held"],
       got["sessions_since"], got["gap_filled"]),
      (report.isoformat(), 8.0, 3.0, 106.0, True, 19, False))
check("the close against the low of the day", got["close_vs_low_pct"], 3.8)

lost = list(gapped)
b = lost[110]
lost[110] = Bar("AAA", b.date, 106.0, 107.0, 104.0, 105.0, b.volume)
check("a close under the gap day's low ends it", gaps.earnings_gap(lost, [report])["held"], False)

thin = list(gapped)
b = thin[100]
thin[100] = Bar("AAA", b.date, b.open, b.high, b.low, b.close, 1.2e6)
check("a gap on ordinary volume does not count", gaps.earnings_gap(thin, [report]), None)
check("nor a stock with no report in the window", gaps.earnings_gap(gapped, [rows[20].date]), None)
check("nor a gap that was not on a report", gaps.earnings_gap(gapped, [rows[90].date]), None)
later = rows[110].date
check("a newer report that did not gap takes its place",
      gaps.earnings_gap(gapped, [report, later]), None)

# ------------------------------------------------------ volume by price
# Ninety sessions between 99 and 101 on a million shares, thirty between 119
# and 121 on a tenth of that: the shelf is at 100.
busy = flat(90) + [Bar("AAA", b.date, 120, 121, 119, 120, 1e5) for b in flat(30)]
busy = [Bar("AAA", day, b.open, b.high, b.low, b.close, b.volume)
        for day, b in zip(sessions(120), busy)]
prof = shelves.profile(busy)
check("the busiest price is where the volume was", 99 <= prof["poc"] <= 101, True)
check("the shares add up to the whole", abs(sum(prof["shares"]) - 1000) <= len(prof["shares"]), True)
check("one bin a step, lowest first", (len(prof["shares"]), prof["low"]), (30, 99.0))
check("a shelf at 100, under a close of 120",
      [(s["side"], s["low"] <= 100 <= s["high"]) for s in prof["shelves"]][:1], [("below", True)])
check("the value area holds the shelf", prof["value_area"][0] <= 100 <= prof["value_area"][1], True)
check("too little history gives no profile", shelves.profile(flat(20)), None)
check("no shelf is wider than three bins",
      all(round((s["high"] - s["low"]) / prof["step"]) <= 3 for s in prof["shelves"]), True)

# ------------------------------------------------------- the RS line
days = sessions(260)
index = [Bar("SPY", d, 400, 401, 399, 400, 1e7) for d in days]
# The stock rises a little every session while the index stands still.
rising = [Bar("AAA", d, 100 + i * 0.1, 100 + i * 0.1 + 1, 100 + i * 0.1 - 1, 100 + i * 0.1, 1e6)
          for i, d in enumerate(days)]
series = rsline.line(rising, index, 180)
check("one value a bar, starting at 100", (len(series), series[0]), (180, 100.0))
check("and it rises when the stock beats the index", series[-1] > series[0], True)
read = rsline.reading(rising, index)
check("a line at a year's high says so", (read["new_high"], read["high_sessions_ago"]), (True, 0))
check("at a high with the price at its own high is not 'before price'", read["before_price"], False)

# The index falls 20% over the last forty sessions; the stock falls 5%. The
# line makes a new high while the price is off its own.
falling_index = [Bar("SPY", d, 400, 401, 399, 400 * (1 - 0.2 * max(0, i - 219) / 40), 1e7)
                 for i, d in enumerate(days)]
held_up = []
for i, d in enumerate(days):
    price = 100.0 * (1 - 0.05 * max(0, i - 219) / 40)
    held_up.append(Bar("AAA", d, price, price + 0.5, price - 0.5, price, 1e6))
read = rsline.reading(held_up, falling_index)
check("held up in a falling market: the line leads the price",
      (read["new_high"], read["before_price"], read["price_off_high_pct"] < -1), (True, True, True))
marks = rsline.new_high_marks(held_up, falling_index, 180)
check("the last session is one of the line's new highs", marks[-1], days[-1].isoformat())
check("a short history has no reading", rsline.reading(rising[-100:], index), None)
check("a session the index has no bar for is a hole, not a guess",
      rsline.line(rising, index[:-1], 3)[-1], None)

# ------------------------------------------------- at a level tonight
found = [{"price": 100.0, "touches": 4, "sessions_ago": 10},
         {"price": 110.0, "touches": 3, "sessions_ago": 30}]
check("the low came to support and the close held",
      [(t["kind"], t["price"]) for t in levels.tonight(found, 103.0, 100.2, 101.0, 4.0)],
      [("support", 100.0)])
check("the high came to resistance and the close stayed under",
      [(t["kind"], t["price"]) for t in levels.tonight(found, 109.7, 107.0, 108.5, 4.0)],
      [("resistance", 110.0)])
check("between the two, at neither", levels.tonight(found, 106.0, 104.0, 105.0, 4.0), [])
check("a close through the level is not holding it",
      levels.tonight(found, 101.0, 98.0, 99.0, 4.0, prior=100.8), [])
check("but one that was already under it is testing it from below",
      [t["kind"] for t in levels.tonight(found, 100.2, 98.0, 99.0, 4.0, prior=98.5)], ["resistance"])
check("a low at the level but a close a long way off is not at it",
      levels.tonight(found, 106.0, 100.0, 105.5, 4.0), [])
check("one reading a stock, the nearer one",
      [(t["kind"]) for t in levels.tonight(found, 110.0, 100.0, 108.0, 20.0)], ["resistance"])
check("a low that only came near the level did not come to it",
      levels.tonight(found, 103.0, 100.8, 101.0, 4.0), [])
check("a close more than half a day's range off has left it",
      levels.tonight(found, 104.0, 100.2, 102.5, 4.0), [])
# Arriving: (high, low, close) for the sessions before, oldest first.
fell_to_it = [(108.0, 106.0, 107.0), (107.0, 104.0, 104.5), (105.0, 102.0, 102.5)]
check("a stock that fell to support from a day's range above has arrived",
      [(t["kind"]) for t in levels.tonight(found, 103.0, 100.2, 101.0, 4.0, before=fell_to_it)],
      ["support"])
sat_on_it = [(102.0, 100.1, 101.0), (102.5, 100.3, 101.5), (102.0, 100.2, 101.2)]
check("one that has sat on it all week has not",
      levels.tonight(found, 103.0, 100.2, 101.0, 4.0, before=sat_on_it), [])
there_yesterday = [(108.0, 106.0, 107.0), (107.0, 104.0, 104.5), (103.0, 100.3, 102.5)]
check("and one that was already at it yesterday is yesterday's news",
      levels.tonight(found, 103.0, 100.2, 101.0, 4.0, before=there_yesterday), [])
rose_to_it = [(103.0, 101.0, 102.0), (106.0, 103.0, 105.5), (108.0, 105.0, 107.5)]
check("resistance is the mirror: up to it from a day's range below",
      [(t["kind"]) for t in levels.tonight(found, 109.8, 107.0, 108.5, 4.0, before=rose_to_it)],
      ["resistance"])
summary = levels.summary(up)
check("the summary carries the gaps and the profile",
      (len(summary["gaps"]), summary["volume_profile"] is not None, summary["gaps_entered"]),
      (1, True, []))

# ------------------------------------------------------------ the board
def page(symbol, cap, **more):
    base = {"symbol": symbol, "name": f"{symbol} Corp", "industry": "Software",
            "bars": [[0, 99, 101, 98, 100, 1], [1, 100, 103, 100, 102, 1]],
            "rs_rating": 80, "market_cap": cap, "levels": None,
            "rs_line_read": None, "earnings_gap": None}
    base.update(more)
    return base


def touch(kind, price, touches):
    return {"tonight": [{"kind": kind, "price": price, "touches": touches,
                         "sessions_ago": 5, "away_pct": -1.0}], "atr_pct": 2.0,
            "gaps_entered": []}


pages = [
    page("AAA", 5e9, levels=touch("support", 101.0, 3)),
    page("BBB", 9e9, levels=touch("support", 101.0, 6)),
    page("CCC", 1e9, levels=touch("resistance", 103.0, 4)),
    page("DDD", 2e9, levels={"tonight": [], "atr_pct": 2.0, "gaps_entered": [
        {"date": "2026-10-01", "direction": "up", "top": 101.5, "bottom": 99.0,
         "closed": False, "sessions_ago": 40, "earnings": True}]}),
    page("EEE", 3e9, rs_rating=97, rs_line_read={
        "new_high": True, "before_price": True, "price_off_high_pct": -6.0,
        "change_3m_pct": 12.0, "high_sessions_ago": 0}),
    page("FFF", 3e9, rs_line_read={
        "new_high": True, "before_price": False, "price_off_high_pct": 0.0,
        "change_3m_pct": 12.0, "high_sessions_ago": 0}),
    page("GGG", 4e9, earnings_gap={
        "date": "2026-11-20", "gap_pct": 9.0, "volume_x": 3.0, "day_low": 95.0,
        "day_high": 101.0, "close_vs_low_pct": 7.4, "close_vs_high_pct": 1.0,
        "sessions_since": 12, "held": True, "gap_filled": False}),
    page("HHH", 4e9, earnings_gap={
        "date": "2026-11-20", "gap_pct": 9.0, "volume_x": 3.0, "day_low": 95.0,
        "day_high": 101.0, "close_vs_low_pct": -2.0, "close_vs_high_pct": -8.0,
        "sessions_since": 12, "held": False, "gap_filled": True}),
    page("III", 4e9),
]
built = board.build(pages, dt.date(2026, 12, 9))
names = {key: [row["symbol"] for row in entry["rows"]] for key, entry in built["lists"].items()}
check("each stock lands in the list its chart puts it in",
      names, {"support": ["BBB", "AAA"], "resistance": ["CCC"], "gaps": ["DDD"],
              "rs_lead": ["EEE"], "earnings": ["GGG"]})
row = built["lists"]["support"]["rows"][0]
check("a row carries the close, the day's change and the level",
      (row["close"], row["change_pct"], row["level"], row["touches"]), (102, 2.0, 101.0, 6))
check("every list says what it is",
      all(entry["title"] and entry["note"] for entry in built["lists"].values()), True)

still = touch("support", 101.0, 27)
still["atr_pct"] = 0.6
check("a stock that barely moves is pinned, not at a level",
      board.build([page("PIN", 5e9, levels=still)], dt.date(2026, 12, 9))["lists"]["support"]["total"], 0)

many = [page(f"S{i:02d}", 1e9 + i, levels=touch("support", 101.0, 3)) for i in range(12)]
public, whole = gated.split_board(board.build(many, dt.date(2026, 12, 9)))
check("the public file keeps the count and a first few rows",
      (public["lists"]["support"]["total"], len(public["lists"]["support"]["rows"]),
       public["gated"], public["free_rows"]), (12, gated.FREE_BOARD_ROWS, True, 5))
check("the subscriber's has them all", len(whole["lists"]["support"]["rows"]), 12)

print()
if FAILED:
    print(f"{len(FAILED)} failed: {', '.join(FAILED)}")
    sys.exit(1)
print("all passed")
