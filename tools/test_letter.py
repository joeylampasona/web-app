"""The Sunday letter: the week laid out a day at a time, what companies
filed, where prices stood against their own charts, and the redesigned
email that carries them.

Run with: python tools/test_letter.py
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from digest import compose, render  # noqa: E402

FAILED = []


def check(name: str, got, want) -> None:
    if got != want:
        FAILED.append(name)
        print(f"FAIL {name}\n   got  {got!r}\n   want {want!r}")
    else:
        print(f"ok   {name}")


def tree(files: dict) -> pathlib.Path:
    out = pathlib.Path(tempfile.mkdtemp())
    for name, payload in files.items():
        path = out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload))
    return out


FRIDAY = dt.date(2026, 12, 11)
check("the week after a Friday close is Monday to Friday",
      [d.isoformat() for d in compose.coming_week(FRIDAY)],
      ["2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18"])
check("and the same from the Sunday the letter is sent",
      compose.coming_week(dt.date(2026, 12, 13))[0].isoformat(), "2026-12-14")

FILES = {
    "meta.json": {"as_of": "2026-12-11", "screens": [{"key": "vcp", "name": "VCP", "total": 2}]},
    "screens/vcp.json": {"setups": {"fresh_breakout": [
        {"symbol": "AAA", "name": "A", "stage": "fresh_breakout", "rs_rating": 90, "pivot": 10, "close": 11}],
        "forming": []}},
    "breadth.json": {"cards": [{"key": "above_50ma", "value": 60}, {"key": "confirmed_uptrend", "value": 45},
                               {"key": "breakouts", "value": 20}, {"key": "failed_pokes", "value": 5}]},
    "indexes.json": {"regime": {"above": True, "symbol": "SPY", "vs_200_pct": 5.0,
                                "note": "SPY is 5.0% above its 200-day average."},
                     "rows": [{"symbol": "SPY", "close": 600.0, "above_200": True, "vs_200_pct": 5.0}]},
    "catalysts/releases.json": {
        "releases": [{"date": "2026-12-15", "name": "Consumer prices", "notable": True, "days_until": 4},
                     {"date": "2026-12-16", "name": "A minor survey", "notable": False, "days_until": 5}],
        "fomc": {"meetings": [{"date": "2026-12-16", "label": "FOMC decision", "days_until": 5}]}},
    "catalysts/upcoming.json": {"events": [
        {"ticker": "MU", "type": "earnings", "date": "2026-12-16", "priced_move_pct": 9.2, "days_until": 5},
        {"ticker": "KMX", "type": "earnings", "date": "2026-12-16", "priced_move_pct": 11.0, "days_until": 5},
        {"ticker": "GIS", "type": "earnings", "date": "2026-12-16", "days_until": 5},
        {"ticker": "PEER", "type": "earnings", "date": "2026-12-16", "readthrough": {"from": "MU"}},
        {"ticker": "LATE", "type": "earnings", "date": "2026-12-22", "priced_move_pct": 5.0},
        {"ticker": "DIV", "type": "dividend_ex_date", "date": "2026-12-15"}]},
    "market/filings.json": {
        "as_of": "2026-12-11",
        "week_counts": {"flags": 3, "executives": 12, "offerings": 5, "deals": 2, "stakes": 4},
        "lists": {
            "lined_up": {"total": 9, "rows": [
                {"symbol": "ZZZ", "what": "The company is buying its stock while its insiders sell theirs"}]},
            "lockups": {"total": 2, "rows": [
                {"symbol": "NEWC", "effective": "2026-12-17"}, {"symbol": "FAR", "effective": "2027-01-20"}]},
            "ipos": {"total": 2, "rows": [
                {"symbol": "ACME", "name": "Acme Robotics", "kind": "ipo_upcoming", "filed": "2026-12-18"},
                {"symbol": "DONE", "name": "Done Inc", "kind": "ipo_priced", "filed": "2026-12-15"}]}}},
    "market/buybacks.json": {
        "as_of": "2026-12-11", "counts": {"announced_week": 6},
        "lists": {
            "announced": {"total": 20, "rows": [
                {"symbol": "LULU", "filed": "2026-12-09", "kind": "increase", "amount": 1.0e9},
                {"symbol": "SWIM", "filed": "2026-12-08", "kind": "new", "amount": 1.0e8},
                {"symbol": "OLD", "filed": "2026-11-01", "kind": "new", "amount": 5.0e8}]},
            "opening": {"total": 1, "rows": [
                {"symbol": "AAPL", "window": {"state": "closed", "until": "2026-12-14"}}]}}},
    "market/levels.json": {"lists": {
        "support": {"total": 40, "rows": [{"symbol": s} for s in ("S1", "S2", "S3", "S4", "S5")]},
        "resistance": {"total": 30, "rows": [{"symbol": "R1"}]},
        "rs_lead": {"total": 12, "rows": [{"symbol": "NVDA"}]},
        "earnings": {"total": 0, "rows": []}}},
    "market/analysts.json": {"days": 14, "lists": {
        "upgrades": {"total": 7, "rows": [
            {"symbol": "MU", "firm": "Morgan Stanley", "from_grade": "Equal-Weight", "to_grade": "Overweight"}]},
        "downgrades": {"total": 4, "rows": [
            {"symbol": "AMD", "firm": "Citi", "from_grade": "Buy", "to_grade": "Neutral"}]}}},
}
out = tree(FILES)
d = compose.build(out)

by_day = {day["date"]: [(i["kind"], i["text"]) for i in day["items"]] for day in d.week}
check("five days, each present", list(by_day), [x.isoformat() for x in compose.coming_week(FRIDAY)])
check("a buyback window reopening lands on its day",
      by_day["2026-12-14"], [("Buyback", "AAPL: its window to buy likely reopens")])
check("a notable release, and not the dividend", by_day["2026-12-15"], [("Macro", "Consumer prices")])
check("the Fed, then who reports by the move priced, read-throughs left out",
      by_day["2026-12-16"],
      [("Fed", "FOMC decision"), ("Earnings", "KMX ±11%, MU ±9%, GIS")])
check("a lock-up ending", by_day["2026-12-17"],
      [("Lock-up", "NEWC: insiders' shares come free about now")])
check("an IPO expected, and not one already priced",
      by_day["2026-12-18"], [("IPO", "Acme Robotics (ACME) expected to price")])

check("the week's filings counted, four tiles at most",
      [(t["label"], t["value"]) for t in d.filed],
      [("Buybacks announced", 6), ("Red flags", 3), ("Executive changes", 12), ("Stock offerings", 5)])
check("buybacks of the week, not last month's",
      d.buybacks, [{"symbol": "LULU", "text": "$1B added to its buyback"},
                   {"symbol": "SWIM", "text": "$100M buyback authorised"}])
check("where two things landed together", [r["symbol"] for r in d.lined_up], ["ZZZ"])
check("at a level: a count and a few names each",
      [(r["label"], r["value"], len(r["names"])) for r in d.levels],
      [("On support", 40, 5), ("At resistance", 30, 1), ("RS line leading", 12, 1),
       ("Earnings gaps holding", 0, 0)])
check("analysts counted, with a row each way",
      (d.analysts["upgrades"], d.analysts["downgrades"], d.analysts["up_rows"][0]),
      (7, 4, {"symbol": "MU", "text": "Morgan Stanley: Equal-Weight to Overweight"}))
check("not a quiet week", d.quiet, False)

html = render.html(d, "https://example.test", "https://example.test/unsubscribe?t=x")
for needle, name in (("The week, day by day", "the week"), ("What companies filed", "filings"),
                     ("At a level", "levels"), ("KMX ±11%", "a priced reporter"),
                     ("Acme Robotics (ACME) expected to price", "the IPO"),
                     ("https://example.test/stocks/levels", "a link to the lists"),
                     ("Stop these emails", "the way out")):
    check(f"the letter carries {name}", needle in html, True)
check("the day-by-day replaces the two older departments",
      ("Dated this week" in html, "Priced for the biggest moves" in html), (False, False))
check("nothing is four cells across", 'width="25%"' in html, False)
check("an ampersand in a name cannot break the markup",
      "&amp;" in render.html(compose.Digest(as_of="2026-12-11", verdict="Mixed", verdict_blurb="x",
                                            lined_up=[{"symbol": "T", "text": "AT&T did a thing"}]),
                             "https://example.test", "u"), True)

text = render.text(d, "https://example.test", "https://example.test/unsubscribe?t=x")
check("the plain-text part has the same departments",
      all(part in text for part in ("THE WEEK, DAY BY DAY", "WHAT COMPANIES FILED",
                                    "AT A LEVEL ON THE CLOSE", "Fed: FOMC decision")), True)

# A tree from before any of this was published still makes a letter.
bare = tree({k: v for k, v in FILES.items() if not k.startswith("market/")})
old = compose.build(bare)
check("without the new files the new departments are simply absent",
      (old.filed, old.levels, old.analysts, old.buybacks), ([], [], None, []))
check("and the letter still renders", "The week, day by day" in render.html(old, "s", "u"), True)

check("the way onto a phone's home screen, in both halves",
      ('href="https://example.test/app"' in html, "https://example.test/app" in text), (True, True))

empty = compose.build(tree({"meta.json": {"as_of": "2026-12-11", "screens": []}}))
check("nothing published at all is a quiet week", empty.quiet, True)
check("which falls back to saying so", "A quiet week" in render.html(empty, "s", "u"), True)

print()
if FAILED:
    print(f"{len(FAILED)} failed: {', '.join(FAILED)}")
    sys.exit(1)
print("all passed")
