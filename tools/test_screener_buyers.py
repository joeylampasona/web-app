"""The five who-is-buying screener columns, read from the shapes the nightly
actually holds (copied from real stock pages, Dec 2026), and the two
balance-sheet columns beside them."""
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


def fund(cash=50.0, debt=80.0, equity=200.0, fcf=10.0, interest=0.0):
    return {"equity": equity, "fcf_ttm": fcf,
            "quarters": [{"cash": 1.0, "debt": 999.0, "interest": interest}] * 3
            + [{"cash": cash, "debt": debt, "interest": interest}]}


def sheet(label, got, want):
    assert got == want, (label, got, want)


sheet("net debt against equity, from the latest quarter", screener.balance(fund()), [15, 0])
sheet("more cash than debt is negative", screener.balance(fund(cash=120.0)), [-20, 0])
sheet("no debt line and no interest: no debt", screener.balance(fund(debt=None)), [-25, 0])
# A revolver or a convertible under a name we do not read.
sheet("no debt line but interest paid: unknown, not debt-free",
      screener.balance(fund(debt=None, interest=2.0)), [None, 0])
sheet("a debt line that is there is believed", screener.balance(fund(interest=2.0)), [15, 0])
sheet("equity at or below zero has no ratio", screener.balance(fund(equity=-5.0)), [None, 0])
sheet("no cash on file", screener.balance(fund(cash=None)), [None, None])
sheet("under two years of cash", screener.balance(fund(fcf=-30.0)), [15, 1])
sheet("two years and more", screener.balance(fund(fcf=-25.0)), [15, 0])
sheet("cash flow not on file", screener.balance(fund(fcf=None)), [15, None])
sheet("nothing filed", screener.balance(None), [None, None])
print("ok")
