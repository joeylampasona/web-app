"""What changed for each watched stock: read from tonight's published tree,
shown on the watchlist page, and emailed once.

Run with: python tools/test_watch_changes.py
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from data import store  # noqa: E402
from digest import filing_alerts, watch_changes as wc  # noqa: E402

FAILED = []
AS_OF = "2026-12-11"
TODAY = dt.date(2026, 12, 12)


def check(name: str, got, want) -> None:
    if got != want:
        FAILED.append(name)
        print(f"FAIL {name}\n   got  {got!r}\n   want {want!r}")
    else:
        print(f"ok   {name}")


root = pathlib.Path(tempfile.mkdtemp())
out, gated = root / "out", root / "gated"


def write(base: pathlib.Path, path: str, payload, wrapped: bool = False) -> None:
    target = base / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps({"path": path, "payload": payload, "as_of": AS_OF} if wrapped else payload))


write(out, "market/insiders.json", {"days": [{"date": "2026-12-11", "rows": [
    {"symbol": "MU", "owner": "Jane Doe", "role": "Director", "code": "P", "value": 250000, "traded_at": "2026-12-11"},
    {"symbol": "MU", "owner": "Big Holder LP", "role": "10% owner", "code": "S", "value": 400000, "traded_at": "2026-12-11"},
    {"symbol": "NVDA", "owner": "CEO", "role": "CEO", "code": "S", "value": 5_000_000, "traded_at": "2026-12-11"},
    {"symbol": "XYZ", "owner": "Someone", "role": "CFO", "code": "P", "value": 9000, "traded_at": "2026-12-11"}]}]})
write(out, "market/congress.json", {"rows": [
    {"symbol": "MU", "member": "A Member", "district": "OH02", "type": "buy", "traded": "2026-12-01",
     "filed": "2026-12-10", "amount": "$1,001 - $15,000", "url": "https://clerk.example/1"},
    {"symbol": "MU", "member": "Old News", "district": "CA01", "type": "sell", "traded": "2026-10-01",
     "filed": "2026-11-01", "amount": "$15,001 - $50,000", "url": ""}]})
write(gated, "market/analysts.json", {"lists": {
    "upgrades": {"rows": [{"symbol": "MU", "day": "2026-12-10", "firm": "Morgan Stanley", "action": "up",
                           "to_grade": "Overweight", "target": 950, "prior_target": 800}]},
    "targets": {"rows": [{"symbol": "MU", "day": "2026-12-10", "firm": "Morgan Stanley", "action": "up",
                          "to_grade": "Overweight", "target": 950}]}}}, wrapped=True)
write(out, "catalysts/upcoming.json", {"events": [
    {"ticker": "MU", "type": "earnings", "date": "2026-12-17", "days_until": 6, "confirmed": "confirmed"},
    {"ticker": "NVDA", "type": "earnings", "date": "2026-12-14", "days_until": 3, "confirmed": "confirmed",
     "priced_move_pct": 8.4},
    {"ticker": "NVDA", "type": "earnings", "date": "2026-12-14", "days_until": 3, "readthrough": True}]})
write(gated, "market/levels.json", {"lists": {
    "support": {"rows": [{"symbol": "NVDA", "level": 120.5, "touches": 6}]},
    "gaps": {"rows": [{"symbol": "MU", "gap_date": "2026-11-20", "bottom": 700, "top": 720, "filled": True}]}}},
    wrapped=True)
write(gated, "screens/vcp.json", {"name": "VCP", "setups": {
    "forming": [{"symbol": "MU", "pivot": 760, "now_vs_pivot_pct": -2.4}],
    "played_out": [{"symbol": "NVDA", "pivot": 130}]}}, wrapped=True)
write(gated, "stocks/holders/mu.json", {"n": 7, "new": 2, "added": 3, "trimmed": 1, "sold": 0,
                                        "period": "2026-09-30"}, wrapped=True)

items = wc.collect(out, gated, ["MU", "NVDA"], AS_OF, TODAY)
lines = {(i["symbol"], i["kind"]): i["line"] for i in items}
check("a purchase is kept and a small sale is not",
      lines.get(("MU", "insider")), "Insiders bought $250K of stock: Jane Doe (Director)")
check("a large sale is", lines.get(("NVDA", "insider")), "Insiders sold $5.0M of stock: CEO (CEO)")
check("a stock nobody watches is not read", any(i["symbol"] == "XYZ" for i in items), False)
check("a House trade filed lately, and not an old one",
      [i["line"] for i in items if i["kind"] == "congress"],
      ["A Member (OH02) bought $1,001 - $15,000, traded Dec 1"])
check("an analyst's change, once though it is on two lists",
      [i["line"] for i in items if i["kind"] == "rating"],
      ["Morgan Stanley upgraded it to Overweight, target $950.00 from $800.00"])
check("a report within five days, with what options price, and not a peer's",
      [i["line"] for i in items if i["kind"] == "earnings"],
      ["Reports Dec 14 (in 3 days); options price a move of about 8.4% either way"])
check("levels and gaps tonight",
      sorted(i["line"] for i in items if i["kind"] == "level"),
      ["Came down to support at $120.50, a price tested 6 times",
       "Traded into an open gap from Nov 20 ($700.00 to $720.00), and filled it"])
check("a screen it is forming on, and not one played out",
      [i["line"] for i in items if i["kind"] == "screen"],
      ["Forming on VCP, pivot $760.00 (-2.4% from it)"])
check("the quarter's fund moves only when asked for",
      ([i for i in items if i["kind"] == "funds"],
       [i["line"] for i in wc.collect(out, gated, ["MU"], AS_OF, TODAY, with_funds=True) if i["kind"] == "funds"]),
      ([], ["Tracked hedge funds in the quarter to Sep 30: 2 new, 3 added to it, 1 trimmed (7 hold it)"]))
check("newest first", [i["date"] for i in items] == sorted((i["date"] for i in items), reverse=True), True)
page = wc.by_symbol(items)
check("grouped a stock, as the page reads them", sorted(page), ["MU", "NVDA"])

# ---------------------------------------------------------- emailed once
conn = store.open_db(pathlib.Path(tempfile.mkdtemp()) / "t.db")
first = filing_alerts.more(conn, out, gated, ["MU", "NVDA"], AS_OF, TODAY)
check("the first night has everything not yet sent", len(first) > 6, True)
watchers = {"p1": {"email": "x@example.com", "symbols": {"MU"}, "token": "t"}}
filing_alerts.run(conn, first, send=False, notice=lambda m: None, watchers=watchers)
check("a dry run marks nothing", len(filing_alerts.more(conn, out, gated, ["MU", "NVDA"], AS_OF, TODAY)), len(first))
filing_alerts.mark(conn, [i for i in first if i["symbol"] == "MU"])
again = filing_alerts.more(conn, out, gated, ["MU", "NVDA"], AS_OF, TODAY)
check("once sent, a watched stock's items are not sent again", {i["symbol"] for i in again}, {"NVDA"})
check("the subject says what it is",
      filing_alerts.subject([dict(first[0], symbol=s) for s in ("MU", "NVDA", "AAPL", "TSLA")]),
      "What changed on your watchlist: MU, NVDA, AAPL and 1 more")

many = [dict(first[0], symbol=f"S{n}", kind="screen") for n in range(50)] + [dict(first[0], symbol="F", kind="filing")]
shown, more = filing_alerts.trim(many)
check("a long email is cut to forty lines, what was filed kept first",
      (len(shown), more, any(i["kind"] == "filing" for i in shown)), (40, 11, True))
html, text = filing_alerts.render(shown, "https://site", "https://site/u", more)
check("and says how many more are on the page", "And 11 more on your watchlist page" in text, True)

print()
if FAILED:
    print(f"{len(FAILED)} failed: {', '.join(FAILED)}")
    sys.exit(1)
print("all passed")
