"""The screener's picks, night by night.

Every named preset, and the gold stars, are recorded as runs: the night a
stock entered, its close that night, and the last night it was still in. A
run continues across weekends, holidays and a missed night (GAP_DAYS); a
stock out for longer than that and back starts a new run. Nothing here is
published yet: it is the record a later "what the picks did" page and the
trophies will be measured from, and it cannot be built backwards.
"""
from __future__ import annotations

import datetime as dt
import sqlite3

GAP_DAYS = 7


def record(conn: sqlite3.Connection, as_of: dt.date, picks: dict[str, dict[str, float | None]]) -> dict:
    """picks: preset -> {symbol: close}. Idempotent for a night run twice."""
    day = as_of.isoformat()
    since = (as_of - dt.timedelta(days=GAP_DAYS)).isoformat()
    opened = extended = 0
    for preset, names in picks.items():
        for symbol, close in names.items():
            run = conn.execute(
                "SELECT entered_on FROM preset_picks WHERE preset=? AND symbol=? AND last_on>=?"
                " ORDER BY entered_on DESC LIMIT 1", (preset, symbol, since)).fetchone()
            if run:
                conn.execute("UPDATE preset_picks SET last_on=?, last_close=? WHERE preset=? AND symbol=?"
                             " AND entered_on=? AND last_on<=?",
                             (day, close, preset, symbol, run[0], day))
                extended += 1
            else:
                conn.execute("INSERT INTO preset_picks(preset,symbol,entered_on,entry_close,last_on,last_close)"
                             " VALUES (?,?,?,?,?,?)", (preset, symbol, day, close, day, close))
                opened += 1
    conn.commit()
    return {"opened": opened, "extended": extended}


def current(conn: sqlite3.Connection, preset: str, as_of: dt.date) -> dict[str, tuple[str, float | None]]:
    """symbol -> (the night its current run began, the close that night), for
    the stocks in `preset` on `as_of`."""
    rows = conn.execute("SELECT symbol, entered_on, entry_close FROM preset_picks"
                        " WHERE preset=? AND last_on=?", (preset, as_of.isoformat())).fetchall()
    return {r[0]: (r[1], r[2]) for r in rows}
