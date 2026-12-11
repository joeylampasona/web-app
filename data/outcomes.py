"""What happened next: how a stock moved after each kind of event.

The screens keep a public record of what their breakouts went on to do. This
is the same for filings: for every event on file, the stock's move from the
close before the filing to the close five and twenty sessions after it, set
against the S&P 500 fund over the same days, and gathered by kind.

Two things it is careful about.

The clock starts at the close *before* the filing day, not after. A filing
can land before the open, during the session or after the close, and SEC's
timestamp is not reliable enough to say which; measuring from the close
before includes the reaction whichever it was.

It does not speak until it has something to say. A kind with fewer than
`MIN_EVENTS` settled events shows its count and no average. The trackers
began in December 2026, so for the first weeks most rows say "too early",
and that is the honest reading.

A median of what did happen, not a forecast of what will.
"""
from __future__ import annotations

import datetime as dt
import json
import sqlite3
import statistics
from typing import Iterable

from data import buybacks, filings

#: Sessions after the filing day at which the move is read.
HORIZONS = (5, 20)
#: Fewer settled events than this and a kind shows its count, not a figure.
MIN_EVENTS = 10
BENCHMARK = "SPY"

#: key -> label, in the order the page shows them.
KINDS = {
    "buyback": "Buyback announced",
    "activist": "New 13D holder",
    "insider_notice": "Insider notice of sale ($5M+)",
    "offering": "Company selling stock",
    "resale": "Holders registering stock for sale",
    "exec_out": "Chief executive or CFO leaving",
    "flag": "Red flag",
    "deal": "Tender offer, merger vote or proxy fight",
    "acquired": "Agreed to be bought",
    "index_add": "Added to the S&P 500",
    "dividend_cut": "Dividend cut",
}


def record_key(kind: str, detail: dict) -> str | None:
    """Which row of the record an event belongs to, or None when it is not
    kept there (a passive 13G, an appointment, a private sale)."""
    if kind in filings.URGENT or kind == "impairment":
        return "flag"
    if kind == "departure":
        return "exec_out" if detail.get("role") in ("CEO", "CFO") else None
    if kind == "offering":
        if detail.get("how") == "resale" or detail.get("seller") == "holders":
            return "resale"
        return None if detail.get("how") == "atm" else "offering"
    if kind == "stake":
        return "activist" if detail.get("form") == "13D" else None
    if kind in ("tender", "merger_vote", "proxy_fight"):
        return "deal"
    if kind == "to_be_acquired":
        return "acquired"
    if kind == "planned_sale":
        return "insider_notice"
    return kind if kind in ("index_add", "dividend_cut") else None


def _events(conn: sqlite3.Connection, universe: set[str]) -> list[tuple[str, str, str]]:
    """Every event on file as (key, symbol, filed)."""
    out = []
    for row in conn.execute("SELECT kind, symbol, filed, detail, quote FROM filing_events"):
        kind = filings.base_kind(row["kind"])
        try:
            detail = json.loads(row["detail"] or "{}")
        except ValueError:
            detail = {}
        if not isinstance(detail, dict) or not filings.sound(kind, detail, row["quote"] or ""):
            continue
        key = record_key(kind, detail)
        if key and row["symbol"] in universe:
            out.append((key, row["symbol"], row["filed"]))
    for row in conn.execute("SELECT symbol, filed, kind FROM buyback_events"):
        if row["kind"] in buybacks.NEWS and row["symbol"] in universe:
            out.append(("buyback", row["symbol"], row["filed"]))
    return out


def _closes(conn: sqlite3.Connection, symbols: Iterable[str], first: str) -> dict[str, list[tuple[str, float]]]:
    out: dict[str, list[tuple[str, float]]] = {}
    wanted = sorted(set(symbols))
    for start in range(0, len(wanted), 400):
        chunk = wanted[start:start + 400]
        marks = ",".join("?" for _ in chunk)
        for row in conn.execute(
                f"SELECT symbol, date, close FROM bars WHERE symbol IN ({marks}) AND date >= ?"
                " ORDER BY symbol, date", (*chunk, first)):
            out.setdefault(row["symbol"], []).append((row["date"], float(row["close"])))
    return out


def move(closes: list[tuple[str, float]], filed: str, sessions: int) -> float | None:
    """Per cent from the close before `filed` to the close `sessions`
    sessions on or after it. None while that session has not happened, or
    when there is no close before the filing to start from."""
    at = next((i for i, (day, _) in enumerate(closes) if day >= filed), None)
    if at is None or at == 0 or at + sessions - 1 >= len(closes):
        return None
    before, after = closes[at - 1][1], closes[at + sessions - 1][1]
    return 100.0 * (after / before - 1.0) if before > 0 else None


def record(conn: sqlite3.Connection, universe: Iterable[str], today: dt.date) -> dict:
    """The record, by kind. Never raises: a database without the tables
    gives an empty record."""
    try:
        events = _events(conn, {s.upper() for s in universe})
    except sqlite3.OperationalError:
        events = []
    rows = []
    since = min((filed for _, _, filed in events), default=None)
    closes: dict[str, list[tuple[str, float]]] = {}
    if events:
        first = (dt.date.fromisoformat(since) - dt.timedelta(days=10)).isoformat()
        closes = _closes(conn, {s for _, s, _ in events} | {BENCHMARK}, first)
    bench = closes.get(BENCHMARK) or []
    for key, label in KINDS.items():
        mine = [(symbol, filed) for k, symbol, filed in events if k == key]
        row: dict = {"key": key, "label": label, "events": len(mine)}
        for sessions in HORIZONS:
            moves = []
            for symbol, filed in mine:
                got = move(closes.get(symbol) or [], filed, sessions)
                if got is None:
                    continue
                against = move(bench, filed, sessions) if bench else None
                moves.append(got - against if against is not None else got)
            row[f"n{sessions}"] = len(moves)
            if len(moves) >= MIN_EVENTS:
                row[f"median{sessions}"] = round(statistics.median(moves), 2)
                row[f"up{sessions}"] = round(100.0 * sum(1 for m in moves if m > 0) / len(moves))
        rows.append(row)
    return {"as_of": today.isoformat(), "since": since, "benchmark": BENCHMARK if bench else None,
            "horizons": list(HORIZONS), "min_events": MIN_EVENTS, "rows": rows}
