"""Each company's latest regular cash dividend, for a yield that tracks price.

The yield on a page is the latest declared regular payout times how often it
is paid, over tonight's close. That is the "forward" yield most sites quote,
and it moves the night a company raises, cuts or skips, because the row is
refreshed on a schedule rather than written once by hand.

Polygon answers one ticker per request, so this keeps a budget a night and a
fortnight between refreshes: the first week fills the universe in, and after
that each night touches only what aged out. Special dividends are skipped; a
one-off payout is not a yield.
"""
from __future__ import annotations

import datetime as dt
import logging
import sqlite3
from typing import Iterable

log = logging.getLogger(__name__)

BUDGET = 400
FRESH_DAYS = 14
#: A dividend older than this, with nothing declared since, has stopped.
LAPSED_DAYS = 400
REGULAR = {"CD"}


def stale(conn: sqlite3.Connection, symbols: Iterable[str], today: dt.date,
          fresh_days: int = FRESH_DAYS) -> list[str]:
    cutoff = (today - dt.timedelta(days=fresh_days)).isoformat()
    have = {r["symbol"] for r in conn.execute(
        "SELECT symbol FROM dividends WHERE fetched_at >= ?", (cutoff,))}
    return [s for s in symbols if s not in have]


def _latest_regular(rows: list[dict]) -> dict | None:
    for row in sorted(rows, key=lambda r: r.get("ex_dividend_date") or "", reverse=True):
        if (row.get("dividend_type") or "CD") in REGULAR and row.get("cash_amount"):
            return row
    return None


#: A change declared longer ago than this is history, not news.
CHANGE_DAYS = 45
#: A regular payout has to move this much to be a raise or a cut.
CHANGE_PCT = 1.0


def change(rows: list[dict], today: dt.date, limit: int = 12) -> dict | None:
    """Whether the latest regular dividend is a raise, a cut or a first one:
    {"kind", "from", "to", "pct", "frequency", "declared", "ex_date"}, or
    None. Only a payout declared in the last CHANGE_DAYS counts, and only
    against the one before it at the same frequency: a company that moves
    from quarterly to monthly has not cut its dividend by two thirds."""
    regular = sorted((r for r in rows if (r.get("dividend_type") or "CD") in REGULAR
                      and r.get("cash_amount")),
                     key=lambda r: r.get("ex_dividend_date") or "", reverse=True)
    if not regular:
        return None
    latest = regular[0]
    declared = latest.get("declaration_date") or latest.get("ex_dividend_date") or ""
    try:
        if not 0 <= (today - dt.date.fromisoformat(declared)).days <= CHANGE_DAYS:
            return None
    except ValueError:
        return None
    base = {"to": float(latest["cash_amount"]), "frequency": int(latest.get("frequency") or 0),
            "declared": declared, "ex_date": latest.get("ex_dividend_date")}
    if len(regular) == 1:
        # The whole history came back and this is all of it.
        return dict(base, kind="dividend_start", pct=None, **{"from": None}) if len(rows) < limit else None
    before = regular[1]
    if int(before.get("frequency") or 0) != base["frequency"] or not before.get("cash_amount"):
        return None
    was = float(before["cash_amount"])
    pct = 100.0 * (base["to"] / was - 1.0)
    if abs(pct) < CHANGE_PCT:
        return None
    return dict(base, kind="dividend_raise" if pct > 0 else "dividend_cut", pct=round(pct, 1),
                **{"from": was})


def _note_change(conn: sqlite3.Connection, symbol: str, found: dict, today: dt.date) -> None:
    """Keep a change beside the filings (data/filings.py), dated the night it
    was seen. Never costs the refresh."""
    try:
        from data import filings                        # noqa: PLC0415
        detail = {k: found[k] for k in ("from", "to", "pct", "frequency", "declared", "ex_date")}
        filings.note_event(conn, f"div-{symbol}-{found['ex_date'] or found['declared']}",
                           found["kind"], symbol, today, detail, read_by="list")
    except Exception as exc:                            # noqa: BLE001
        log.warning("dividend change for %s not kept: %s", symbol, type(exc).__name__)


def refresh(conn: sqlite3.Connection, adapter, symbols: list[str], today: dt.date | None = None,
            budget: int = BUDGET, notice=None) -> dict:
    """Ask for the stalest names first, up to the budget. Never raises on one name."""
    today = today or dt.date.today()
    todo = stale(conn, symbols, today)
    asked = stored = refused = 0
    now = dt.datetime.utcnow().isoformat(timespec="seconds")
    for symbol in todo[:budget]:
        asked += 1
        try:
            payload = adapter._get("/v3/reference/dividends", {           # noqa: SLF001
                "ticker": symbol, "order": "desc", "sort": "ex_dividend_date", "limit": 12})
        except Exception as exc:                                         # noqa: BLE001
            refused += 1
            log.warning("dividend lookup failed for %s: %s", symbol, exc)
            continue
        row = _latest_regular(payload.get("results") or [])
        if row:
            stored += 1
        moved = change(payload.get("results") or [], today)
        if moved:
            _note_change(conn, symbol, moved, today)
        conn.execute(
            "INSERT INTO dividends(symbol, cash, frequency, ex_date, pay_date, fetched_at)"
            " VALUES (?,?,?,?,?,?) ON CONFLICT(symbol) DO UPDATE SET cash=excluded.cash,"
            " frequency=excluded.frequency, ex_date=excluded.ex_date,"
            " pay_date=excluded.pay_date, fetched_at=excluded.fetched_at",
            (symbol, float(row["cash_amount"]) if row else None,
             int(row.get("frequency") or 0) if row else None,
             row.get("ex_dividend_date") if row else None,
             row.get("pay_date") if row else None, now))
        if asked % 50 == 0:
            conn.commit()
            if notice:
                notice(f"  dividends {asked}/{min(len(todo), budget)} asked, {stored} paying")
    conn.commit()
    return {"asked": asked, "stored": stored, "refused": refused,
            "remaining": max(0, len(todo) - budget)}


def load(conn: sqlite3.Connection, today: dt.date | None = None) -> dict[str, dict]:
    """Symbol to its current regular dividend. Lapsed payers are left out."""
    today = today or dt.date.today()
    floor = (today - dt.timedelta(days=LAPSED_DAYS)).isoformat()
    out: dict[str, dict] = {}
    for r in conn.execute("SELECT * FROM dividends WHERE cash IS NOT NULL AND cash > 0"):
        freq = int(r["frequency"] or 0)
        if not r["ex_date"] or r["ex_date"] < floor or freq not in (1, 2, 4, 12):
            continue
        out[r["symbol"]] = {"cash": r["cash"], "frequency": freq,
                            "annual": round(r["cash"] * freq, 4), "ex_date": r["ex_date"],
                            "pay_date": r["pay_date"]}
    return out


def view(div: dict | None, close: float | None) -> dict | None:
    """The stock page's dividend block: the payout and the yield at tonight's close."""
    if not div or not close:
        return None
    return {**div, "yield_pct": round(div["annual"] / close * 100, 2)}
