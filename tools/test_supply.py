"""Dates a company's share supply is expected to change: lock-ups ending,
buyback windows opening and shutting, programmes running out.

Run with: python tools/test_supply.py
"""
from __future__ import annotations

import datetime as dt
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from publish import supply  # noqa: E402

FAILED = []
TODAY = dt.date(2026, 12, 9)


def check(name: str, got, want) -> None:
    if got != want:
        FAILED.append(name)
        print(f"FAIL {name}\n   got  {got!r}\n   want {want!r}")
    else:
        print(f"ok   {name}")


UNIVERSE = {"NEWC", "OLDC", "BUYS", "IDLE"}
listed = {"NEWC": dt.date(2026, 10, 1), "OLDC": dt.date(2020, 1, 2), "GONE": dt.date(2026, 11, 1)}
got = supply.lockup_events(listed, None, UNIVERSE, TODAY)
check("a recent listing's lock-up, 180 days on, however far ahead",
      [(e["ticker"], e["date"], e["type"]) for e in got], [("NEWC", "2027-03-30", "lockup_end")])
check("and it is called an estimate", (got[0]["confirmed"], "can differ" in got[0]["details"]),
      ("tentative", True))
ipos = [{"symbol": "NEWC", "status": "priced", "date": "2026-11-10"},
        {"symbol": "SOON", "status": "upcoming", "date": "2026-12-15"}]
check("the IPO calendar's pricing date is the clock when there is one",
      [(e["ticker"], e["date"]) for e in supply.lockup_events(listed, ipos, UNIVERSE, TODAY)],
      [("NEWC", "2027-05-09")])

# A company whose last filed quarter ended Sep 30 and which reports Jan 28.
facts = {"period_end": "2026-09-30", "quarters": [{"end": "2026-09-30", "spent": 5e8}]}
windows = supply.window_events(facts, [dt.date(2026, 10, 28)], "2027-01-28", "BUYS", TODAY, 2e9)
check("the next four changes of its window, in order",
      [(e["date"], e["title"].split()[-1]) for e in windows],
      [("2026-12-16", "shuts"), ("2027-02-01", "opens"), ("2027-03-17", "shuts"), ("2027-05-07", "opens")])
check("each a date after the one before", [e["date"] for e in windows],
      sorted(e["date"] for e in windows))
check("all of them estimates", {e["confirmed"] for e in windows}, {"tentative"})
check("a company that does not buy has no window to watch",
      supply.window_events(facts, [], None, "IDLE", TODAY, 1e5), [])
check("nor one with no quarters filed", supply.window_events({}, [], None, "IDLE", TODAY, 2e9), [])

announced = [{"filed": "2026-12-09", "expires": "2028-12-31", "amount": 2e9},
             {"filed": "2024-11-20", "expires": "2025-11-20", "amount": 5e9},
             {"filed": "2026-06-01", "expires": None, "amount": 1e9},
             {"filed": "2026-12-09", "expires": "2028-12-31", "amount": 2e9}]
ends = supply.expiry_events(announced, "BUYS", TODAY)
check("a programme's own end date, two years off, once",
      [(e["date"], e["confirmed"]) for e in ends], [("2028-12-31", "confirmed")])
check("with its size and when it was announced",
      ("$2.0B" in ends[0]["details"] or "$2B" in ends[0]["details"], "2026-12-09" in ends[0]["details"]),
      (True, True))

blocks = {"BUYS": {"spent_ttm": 2e9, "announced": announced}, "IDLE": {"spent_ttm": 0, "announced": []}}
whole, by_symbol = supply.build({"BUYS": facts}, blocks, {"BUYS": [dt.date(2026, 10, 28)]},
                                {"BUYS": "2027-01-28"}, listed, None, UNIVERSE, TODAY)
check("everything, soonest first", [e["date"] for e in whole["events"]],
      sorted(e["date"] for e in whole["events"]))
check("counted by kind", whole["counts"],
      {"buyback_window": 4, "lockup_end": 1, "buyback_expires": 1})
check("each stock has its own", {s: len(rows) for s, rows in by_symbol.items()}, {"BUYS": 5, "NEWC": 1})
check("in the shape the calendar already draws",
      sorted(whole["events"][0]), ["confirmed", "date", "days_until", "details", "readthrough",
                                   "ticker", "title", "type", "type_label"])
public, kept = supply.split(whole)
check("the public calendar has the counts and a first few",
      (public["count"], len(public["events"]), public["gated"]), (6, supply.FREE_ROWS, True))
check("the subscriber's has them all", len(kept["events"]), 6)
empty, none = supply.build({}, {}, {}, {}, {}, None, UNIVERSE, TODAY)
check("nothing ahead is an empty file, not an error", (empty["count"], none), (0, {}))

print()
if FAILED:
    print(f"{len(FAILED)} failed: {', '.join(FAILED)}")
    sys.exit(1)
print("all passed")
