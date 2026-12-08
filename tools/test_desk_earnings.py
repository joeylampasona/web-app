"""Offline: stale Market Desk earnings dates are dropped, fresh ones kept.

    python tools/test_desk_earnings.py
"""
from __future__ import annotations

import datetime as dt
import pathlib
import sqlite3
import sys
from types import SimpleNamespace as NS

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from catalysts import events as ev          # noqa: E402
from data import marketdesk                  # noqa: E402

FAILED: list[str] = []


def check(label, got, want):
    ok = got == want
    print(f"  {'ok ' if ok else 'FAIL'} {label:<60} {got!r}" + ("" if ok else f"   want {want!r}"))
    if not ok:
        FAILED.append(label)


D = dt.date.fromisoformat
conn = sqlite3.connect(":memory:")
conn.row_factory = sqlite3.Row
conn.execute("CREATE TABLE desk_earnings (symbol TEXT PRIMARY KEY, report_date TEXT,"
             " hour TEXT, as_of TEXT)")
conn.execute("CREATE TABLE earnings_dates (symbol TEXT, date TEXT, confirmed TEXT,"
             " fetched_at TEXT, eps REAL, estimate REAL)")
conn.executemany("INSERT INTO desk_earnings VALUES (?,?,?,?)", [
    ("ADBE", "2026-12-09", "amc", "2026-12-06"),     # fresh, good
    ("OLD", "2026-12-15", "amc", "2026-11-20"),      # desk stopped sending it
    ("AI", "2026-12-09", "", "2026-12-06"),          # quarter already reported Dec 2
    ("ROLL", "2026-12-10", "bmo", "2026-12-06"),     # scrape already on next quarter
])
conn.execute("INSERT INTO earnings_dates VALUES ('AI','2026-12-02','confirmed','x',0.1,0.1)")

desk = marketdesk.earnings_dates(conn)
check("old desk row filtered by as_of", sorted(desk), ["ADBE", "AI", "ROLL"])

as_of = D("2026-12-07")
scrape = {"ROLL": [NS(date=D("2027-03-10"), confirmed="tentative")],
          "ADBE": [NS(date=D("2026-12-10"), confirmed="tentative")]}
kept = ev._credible_desk(desk, scrape, conn, ["ADBE", "AI", "ROLL"], as_of)
check("only the credible desk date survives", sorted(kept), ["ADBE"])
check("desk date wins over a near scrape", kept["ADBE"][0], D("2026-12-09"))

sys.exit(1 if FAILED else 0)
