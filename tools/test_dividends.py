"""Offline: dividends and listing dates are stored, loaded and shown right.

    python tools/test_dividends.py
"""
from __future__ import annotations

import datetime as dt
import pathlib
import sys
from types import SimpleNamespace as NS

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from data import dividends, listdates, store   # noqa: E402

FAILED: list[str] = []


def check(label, got, want):
    ok = got == want
    print(f"  {'ok ' if ok else 'FAIL'} {label:<58} {got!r}" + ("" if ok else f"   want {want!r}"))
    if not ok:
        FAILED.append(label)


conn = store.connect(pathlib.Path(":memory:"))
store.migrate(conn)
today = dt.date(2026, 12, 8)


class Fake:
    name = "fake"
    calls = 0

    def _get(self, path, params=None):
        Fake.calls += 1
        t = params["ticker"]
        if t == "KO":
            return {"results": [
                {"ex_dividend_date": "2026-12-01", "cash_amount": 1.0, "frequency": 0, "dividend_type": "SC"},
                {"ex_dividend_date": "2026-11-28", "cash_amount": 0.53, "frequency": 4, "dividend_type": "CD", "pay_date": "2026-12-15"}]}
        if t == "O":
            return {"results": [{"ex_dividend_date": "2026-11-30", "cash_amount": 0.2715, "frequency": 12, "dividend_type": "CD"}]}
        if t == "OLD":
            return {"results": [{"ex_dividend_date": "2024-01-02", "cash_amount": 0.5, "frequency": 4, "dividend_type": "CD"}]}
        return {"results": []}

    def get_reference(self, symbol):
        return NS(list_date=dt.date(2026, 11, 19)) if symbol == "NEW" else NS(list_date=None)


res = dividends.refresh(conn, Fake(), ["KO", "O", "TSLA", "OLD"], today)
check("asked all four", res["asked"], 4)
check("three had a regular dividend", res["stored"], 3)
paid = dividends.load(conn, today)
check("special dividend skipped, regular kept", paid["KO"]["cash"], 0.53)
check("annual = cash x frequency", paid["O"]["annual"], 3.258)
check("non-payer and lapsed payer left out", sorted(paid), ["KO", "O"])
check("yield at the close", dividends.view(paid["KO"], 96.34)["yield_pct"], 2.2)
before = Fake.calls
dividends.refresh(conn, Fake(), ["KO", "O", "TSLA", "OLD"], today)
check("fresh rows are not asked again", Fake.calls, before)

for sym, first in (("OLDCO", "2026-03-20"), ("MID", "2026-03-20"), ("NEW", "2026-11-19"), ("NODATE", "2026-10-01")):
    conn.execute("INSERT INTO tickers(symbol, name) VALUES (?, ?)", (sym, sym))
    conn.execute("INSERT INTO universe(symbol, as_of, price, adv20, industry, passed) VALUES (?, '2026-12-08', 10, 1e7, 'x', 1)", (sym,))
    conn.execute("INSERT INTO bars(symbol, date, open, high, low, close, volume) VALUES (?, ?, 1, 1, 1, 1, 1)", (sym, first))
check("only late starters are candidates", sorted(listdates.candidates(conn)), ["NEW", "NODATE"])
got = listdates.refresh(conn, Fake())
check("one date found", got["found"], 1)
check("date stored", conn.execute("SELECT list_date FROM tickers WHERE symbol='NEW'").fetchone()[0], "2026-11-19")
check("asked names are not asked again", listdates.candidates(conn), [])
sys.exit(1 if FAILED else 0)
