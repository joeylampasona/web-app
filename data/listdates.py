"""Listing dates for the names that started trading recently.

Polygon's ticker list carries no listing date; only the one-ticker lookup
does. So every stock page said list_date: null and the site could not tell an
IPO from a company it has simply followed for a while. A night's new names are
few, so this asks only about stocks whose stored history starts after the rest
of the universe's, and remembers each one it asked about.
"""
from __future__ import annotations

import datetime as dt
import logging
import sqlite3

from data import store

log = logging.getLogger(__name__)

BUDGET = 120
#: Names whose first stored bar is this many days after the universe's
#: earliest common one count as new.
GRACE_DAYS = 7


def candidates(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute(
        "SELECT b.symbol, MIN(b.date) AS first FROM bars b JOIN universe u ON u.symbol = b.symbol"
        " JOIN tickers t ON t.symbol = b.symbol WHERE t.list_date IS NULL GROUP BY b.symbol").fetchall()
    if not rows:
        return []
    counts: dict[str, int] = {}
    for r in rows:
        counts[r["first"]] = counts.get(r["first"], 0) + 1
    common = max(counts, key=lambda d: (counts[d], -int(d.replace("-", ""))))   # most names share it
    floor = (dt.date.fromisoformat(common) + dt.timedelta(days=GRACE_DAYS)).isoformat()
    asked = {r["symbol"] for r in conn.execute("SELECT symbol FROM list_date_checked")}
    return [r["symbol"] for r in rows if r["first"] > floor and r["symbol"] not in asked]


def refresh(conn: sqlite3.Connection, adapter, budget: int = BUDGET, notice=None) -> dict:
    todo = candidates(conn)
    found = 0
    now = dt.datetime.utcnow().isoformat(timespec="seconds")
    lookup = getattr(adapter, "get_reference", None)
    if lookup is None:
        return {"asked": 0, "found": 0}
    for symbol in todo[:budget]:
        ref = lookup(symbol)
        if ref and ref.list_date:
            conn.execute("UPDATE tickers SET list_date = ? WHERE symbol = ?",
                         (ref.list_date.isoformat(), symbol))
            found += 1
        conn.execute("INSERT OR REPLACE INTO list_date_checked(symbol, checked_at) VALUES (?, ?)",
                     (symbol, now))
    conn.commit()
    return {"asked": min(len(todo), budget), "found": found}
