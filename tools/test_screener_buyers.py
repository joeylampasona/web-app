"""The five who-is-buying screener columns, read from the shapes the nightly
actually holds (copied from real stock pages, Dec 2026)."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from publish import screener  # noqa: E402

INSIDERS = {"INTC": {"window_days": 180, "buys": 1, "buy_value": 9999985.0},
            "NVDA": {"window_days": 180, "buys": 0, "buy_value": 0.0}}
BUYBACKS = {"NVDA": {"spent_ttm": 64981000000, "pct_cap": 2.11, "shares": {"change_pct": -1.21}},
            "MU": {"spent_ttm": None, "pct_cap": None}}
HOLDERS = {"NVDA": {"n": 16, "new": 2, "added": 9}, "INTC": {"n": 11, "new": 2, "added": 8}}
SHORT = {"NVDA": {"days_to_cover": 1.0}}


def check(sym, want):
    got = screener.buyers(sym, INSIDERS, BUYBACKS, HOLDERS, SHORT)
    assert got == want, (sym, got, want)


check("NVDA", [0, 2.11, -1.21, 11, 1.0])
check("INTC", [9999985, None, None, 10, None])
# No buyback figure is null, never zero; nothing on file at all is all null.
check("MU", [None, None, None, None, None])
assert screener.buyers("X", None, None, None, None) == [None] * 5
print("ok")
