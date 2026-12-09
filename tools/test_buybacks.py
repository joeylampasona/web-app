"""Buybacks: the figures from a filing, the window, and reading an 8-K.

Run with: python tools/test_buybacks.py
"""
from __future__ import annotations

import datetime as dt
import pathlib
import sqlite3
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from data import buybacks  # noqa: E402

FAILED = []


def check(name: str, got, want) -> None:
    if got != want:
        FAILED.append(name)
        print(f"FAIL {name}\n   got  {got!r}\n   want {want!r}")
    else:
        print(f"ok   {name}")


def usd(rows):
    return {"units": {"USD": rows}}


def duration(start, end, val, filed):
    return {"start": start, "end": end, "val": val, "filed": filed, "form": "10-Q"}


def instant(end, val, filed):
    return {"end": end, "val": val, "filed": filed, "form": "10-Q"}


# ---------------------------------------------------------------- the figures
# A fiscal year of year-to-date cash-flow figures, as a 10-Q files them: three
# months, six, nine, then the year. Each quarter is the difference.
FACTS = {"us-gaap": {
    "PaymentsForRepurchaseOfCommonStock": usd([
        duration("2025-01-01", "2025-03-31", 100e6, "2025-05-01"),
        duration("2025-01-01", "2025-06-30", 250e6, "2025-08-01"),
        duration("2025-01-01", "2025-09-30", 250e6, "2025-11-01"),
        duration("2025-01-01", "2025-12-31", 600e6, "2026-02-15"),
        duration("2026-01-01", "2026-03-31", 400e6, "2026-05-01"),
        duration("2026-01-01", "2026-06-30", 900e6, "2026-08-01"),
        duration("2026-01-01", "2026-09-30", 1500e6, "2026-11-01"),
    ]),
    "StockRepurchaseProgramAuthorizedAmount1": usd([
        instant("2024-12-31", 2e9, "2025-02-15"),
        instant("2025-12-31", 5e9, "2026-02-15"),
        instant("2026-03-31", 5e9, "2026-05-01"),
        instant("2026-09-30", 5e9, "2026-11-01"),
    ]),
    "StockRepurchaseProgramRemainingAuthorizedRepurchaseAmount1": usd([
        instant("2026-09-30", 3.1e9, "2026-11-01"),
    ]),
}}
TODAY = dt.date(2026, 12, 9)
got = buybacks.facts(FACTS, TODAY)
check("quarters are the differences of year-to-date figures",
      [(q["end"], q["spent"]) for q in got["quarters"]],
      [("2025-03-31", 100e6), ("2025-06-30", 150e6), ("2025-09-30", 0), ("2025-12-31", 350e6),
       ("2026-03-31", 400e6), ("2026-06-30", 500e6), ("2026-09-30", 600e6)])
check("trailing twelve months", got["spent_ttm"], 1850e6)
check("no prior twelve months without four more quarters", got["spent_prior_ttm"], None)
check("the programme, with the date it was first stated at that size",
      got["authorized"], {"amount": 5e9, "as_of": "2026-09-30", "first_stated": "2025-12-31"})
check("what is left, with its date", got["remaining"], {"amount": 3.1e9, "as_of": "2026-09-30"})
check("last filed quarter", got["period_end"], "2026-09-30")

old = {"us-gaap": {"StockRepurchaseProgramRemainingAuthorizedRepurchaseAmount1": usd([
    instant("2023-03-31", 1e9, "2023-05-01")])}}
check("what was left three years ago is not what is left", buybacks.facts(old, TODAY), None)
check("a company with nothing says nothing", buybacks.facts({"us-gaap": {}}, TODAY), None)

# ------------------------------------------------------------------ the window
reports = [dt.date(2026, 6, 24), dt.date(2026, 9, 30)]


def w(day):
    return buybacks.window("2026-09-03", reports, "2026-12-18", dt.date.fromisoformat(day))


check("shut before the report", w("2026-09-25"),
      {"state": "closed", "since": "2026-08-20", "until": "2026-10-02", "basis": "reported"})
check("open two trading days after it", w("2026-10-02")["state"], "open")
check("still open the day before the next quarter's fortnight", w("2026-11-18")["state"], "open")
check("shut a fortnight before the quarter ends, until the report expected", w("2026-12-09"),
      {"state": "closed", "since": "2026-11-19", "until": "2026-12-22", "basis": "expected"})
check("a Friday report opens the window on the Tuesday",
      buybacks.window("2026-09-03", [], "2026-12-18", dt.date(2026, 12, 21))["state"], "closed")
check("no next date falls back to the usual lag",
      buybacks.window("2026-09-03", reports, None, dt.date(2026, 12, 9))["basis"], "typical")
check("nothing without a quarter to count from", buybacks.window(None, reports, None, TODAY), None)

# ---------------------------------------------------------------- reading an 8-K
NEW = ("Item 8.01 Other Events. On December 8, 2026, the Company announced that its Board of "
       "Directors has authorized a new share repurchase program of up to $2.5 billion of the "
       "Company's outstanding common stock. The program has no expiration date.")
ROUTINE = ("During the quarter, the Company repurchased 3.2 million shares of its common stock "
           "for $410 million under its share repurchase program. As of quarter end, $1.9 billion "
           "remained available under the share repurchase authorization.")
MORE = ("The Board of Directors approved an additional $750 million for the Company's existing "
        "stock repurchase program, bringing the total authorization to $2.0 billion.")
NOTHING = "The Company announced the appointment of a new Chief Financial Officer."

check("a filing that never mentions one has no passages", buybacks.passages(NOTHING), "")
check("the passages hold the sentence", "authorized a new share repurchase program" in buybacks.passages(NEW), True)

found = buybacks.read_by_pattern(NEW)
check("a new programme, by rule", (found["kind"], found["amount_usd"]), ("new", 2.5e9))
found = buybacks.read_by_pattern(MORE)
check("an addition, by rule", (found["kind"], found["amount_usd"]), ("increase", 750e6))
check("what was bought and what is left is not news", buybacks.read_by_pattern(ROUTINE)["kind"], "none")
check("nothing is nothing", buybacks.read_by_pattern(NOTHING)["kind"], "none")

good = {"kind": "new", "amount_usd": 2.5e9, "total_usd": None, "shares": None,
        "expires": None, "read_by": "model",
        "quote": "On December 8, 2026, the Company announced that its Board of Directors has "
                 "authorized a new share repurchase program of up to $2.5 billion of the "
                 "Company's outstanding common stock."}
kept = buybacks.checked(good, NEW)
check("a reading whose quote and figure are in the filing is kept", (kept["kind"], kept["amount_usd"]), ("new", 2.5e9))
check("a figure the filing does not contain is dropped, and with it the alert",
      buybacks.checked({**good, "amount_usd": 9e9}, NEW)["kind"], "none")
check("a quote the filing does not contain is not a reading of it",
      buybacks.checked({**good, "quote": "The board has approved a vast buyback."}, NEW)["kind"], "none")
check("a date that is not a date is dropped",
      buybacks.checked({**good, "expires": "end of 2027"}, NEW)["expires"], None)
check("a real date is kept",
      buybacks.checked({**good, "expires": "2027-12-31"}, NEW)["expires"], "2027-12-31")
check("the model saying none is none",
      buybacks.checked({"kind": "none", "quote": "", "amount_usd": None}, ROUTINE)["kind"], "none")

check("an 8-K under other events could carry one",
      buybacks.wanted({"form": "8-K", "items": "8.01,9.01"}), True)
check("one about a director could not",
      buybacks.wanted({"form": "8-K", "items": "5.02"}), False)
check("and a prospectus is not an 8-K",
      buybacks.wanted({"form": "424B5", "items": ""}), False)

# ------------------------------------------------------------------- the store
conn = sqlite3.connect(":memory:")
conn.row_factory = sqlite3.Row
conn.executescript((ROOT / "data" / "migrations" / "020_buybacks.sql").read_text())
conn.executescript((ROOT / "data" / "migrations" / "021_filings.sql").read_text())


class Reply:
    def __init__(self, status, body):
        self.status_code, self._body = status, body
        self.text = body if isinstance(body, str) else ""

    def json(self):
        return self._body


class Session:
    """SEC's archive, for one filing: its folder listing and its two files."""
    def __init__(self):
        self.asked = []

    def get(self, url, headers=None, timeout=None):
        self.asked.append(url)
        if url.endswith("/index.json"):
            return Reply(200, {"directory": {"item": [
                {"name": "one.htm", "size": "3000"}, {"name": "ex99-1.htm", "size": "9000"}]}})
        if url.endswith("/one.htm"):
            return Reply(200, "<html><body><p>Item 8.01 Other Events.</p></body></html>")
        if url.endswith("/ex99-1.htm"):
            return Reply(200, f"<html><body><p>{NEW}</p></body></html>")
        return Reply(404, "")


conn.execute("INSERT INTO filing_log(accession, symbol, cik, form, filed, accepted, items, primary_doc)"
             " VALUES ('0001-26-000001', 'MU', 'CIK0000723125', '8-K', '2026-12-08',"
             " '2026-12-08T12:00:00.000Z', '8.01,9.01', 'one.htm')")
conn.execute("INSERT INTO filing_log(accession, symbol, cik, form, filed, accepted, items, primary_doc)"
             " VALUES ('0001-26-000002', 'MU', 'CIK0000723125', '8-K', '2026-12-08',"
             " '2026-12-08T13:00:00.000Z', '5.02', 'cfo.htm')")
web = Session()
got = buybacks.read_new(conn, {"MU": "Micron"}, TODAY, session=web, sleep=lambda s: None)
check("the logged 8-K that could carry one is opened, read and kept",
      (got["filings"], got["mentions"], got["events"], got["status"]), (1, 1, 1, "ok"))
row = conn.execute("SELECT * FROM buyback_events WHERE accession = '0001-26-000001'").fetchone()
check("with its size, and the filing's own page to link",
      (row["kind"], row["amount"], row["read_by"], row["url"]),
      ("new", 2.5e9, "pattern",
       "https://www.sec.gov/Archives/edgar/data/723125/000126000001/0001-26-000001-index.htm"))
web = Session()
again = buybacks.read_new(conn, {"MU": "Micron"}, TODAY, session=web, sleep=lambda s: None)
check("and not opened a second time", (again["filings"], web.asked), (0, []))
conn.execute("DELETE FROM buyback_events")
conn.execute("INSERT INTO buyback_events(accession, symbol, filed, accepted, kind, amount, quote, url, read_by)"
             " VALUES ('a-1', 'MU', '2026-12-08', '2026-12-08T12:00:00.000Z', 'new', 2.5e9, 'q', 'u', 'model')")
conn.execute("INSERT INTO buyback_events(accession, symbol, filed, accepted, kind, amount)"
             " VALUES ('a-9', 'ZZZZ', '2026-12-08', '2026-12-08T21:00:00.000Z', 'new', 1e9)")
check("events are for the universe", [e["symbol"] for e in buybacks.events(conn, ["MU"], TODAY)], ["MU"])
check("not yet posted", [e["accession"] for e in buybacks.unposted(conn, TODAY)], ["a-1", "a-9"])
buybacks.mark_posted(conn, ["a-1"])
check("posted once", [e["accession"] for e in buybacks.unposted(conn, TODAY)], ["a-9"])

# -------------------------------------------------------------------- the page
from publish import buybacks as page, gated  # noqa: E402

big = {"period_end": "2026-09-30", "quarters": [{"end": "2026-09-30", "spent": 600e6}],
       "spent_ttm": 2e9, "spent_prior_ttm": 1e9, "authorized": None,
       "remaining": {"amount": 3e9, "as_of": "2026-09-30"}}
small = {"period_end": "2026-10-31", "quarters": [{"end": "2026-10-31", "spent": 90e6}],
         "spent_ttm": 400e6, "spent_prior_ttm": None, "authorized": None, "remaining": None}
tiny = {"period_end": "2026-09-30", "quarters": [], "spent_ttm": 1e6, "spent_prior_ttm": None,
        "authorized": None, "remaining": None}
facts_by = {"BIG": big, "SML": small, "TNY": tiny, "GONE": big}
caps = {"BIG": 200e9, "SML": 4e9, "TNY": 1e9, "NEWS": 10e9}
names = {"BIG": "Big Co", "SML": "Small Co", "TNY": "Tiny Co", "NEWS": "News Co"}
happened = [{"symbol": "NEWS", "filed": "2026-12-08", "accepted": "", "kind": "new",
             "amount": 1e9, "total": None, "shares": None, "expires": "2028-12-31",
             "quote": "The Board authorized a new $1.0 billion share repurchase program.",
             "url": "https://example.test/x", "read_by": "model", "accession": "n-1"},
            {"symbol": "OUT", "filed": "2026-12-08", "accepted": "", "kind": "new", "amount": 5e9,
             "total": None, "shares": None, "expires": None, "quote": "", "url": "", "read_by": "model",
             "accession": "o-1"}]
universe = {"BIG", "SML", "TNY", "NEWS"}
# SML's quarter ended Oct 31 and it reports Dec 10: its window opens Dec 14.
whole, blocks = page.build(facts_by, happened, caps, names, universe,
                           {"BIG": [dt.date(2026, 10, 28)]}, {"SML": "2026-12-10"}, TODAY)
check("a block for each company with figures or news, and none outside the universe",
      sorted(blocks), ["BIG", "NEWS", "SML", "TNY"])
check("buying most is by dollars", [r["symbol"] for r in whole["lists"]["spenders"]["rows"]], ["BIG", "SML"])
check("against its size is by share of market value",
      [(r["symbol"], r["pct_cap"]) for r in whole["lists"]["by_size"]["rows"]], [("SML", 10.0), ("BIG", 1.0)])
check("a million dollars is not a buyer", whole["counts"]["buying"], 2)
check("the announcement, against its market value",
      [(r["symbol"], r["pct_cap"], r["expires"]) for r in whole["lists"]["announced"]["rows"]],
      [("NEWS", 10.0, "2028-12-31")])
check("a window opening in days is listed", [r["symbol"] for r in whole["lists"]["opening"]["rows"]], ["SML"])
check("its stock block carries the announcement", blocks["NEWS"]["announced"][0]["amount"], 1e9)
check("and the window", blocks["SML"]["window"],
      {"state": "closed", "since": "2026-10-17", "until": "2026-12-14", "basis": "expected"})

many = dict(whole, lists={k: {"total": 9, "rows": [{"symbol": f"S{i}"} for i in range(9)]}
                          for k in whole["lists"]})
public, kept = gated.split_buybacks(many)
check("the public file is the first rows of each list",
      {k: len(v["rows"]) for k, v in public["lists"].items()},
      {k: gated.FREE_BUYBACK_ROWS for k in many["lists"]})
check("and says how many there are", public["lists"]["spenders"]["total"], 9)
check("and that it is a sample", (public["gated"], public["free_rows"]), (True, gated.FREE_BUYBACK_ROWS))
check("the subscriber's copy is whole", len(kept["lists"]["spenders"]["rows"]), 9)

stock = {"symbol": "SML", "buyback": blocks["SML"], "levels": {"x": 1}}
pub, doc = gated.split_stock(stock, set(), TODAY)
check("a stock's buyback block is in its paid half", ("buyback" in pub, pub["buyback_gated"], "buyback" in doc.payload),
      (False, True, True))
pub, doc = gated.split_stock(stock, {"SML"}, TODAY)
check("unless its page is one of the open ones", (pub["buyback_gated"], "buyback" in pub, doc), (False, True, None))
pub, doc = gated.split_stock({"symbol": "NOPE", "buyback": None}, set(), TODAY)
check("no block, nothing gated", (pub["buyback_gated"], doc), (False, None))

text = page.message(happened[:1], names, caps, "https://thetape.cc")
check("the room is told once, with the size against the company",
      text, "**Buyback announced**\n- **NEWS** News Co: new programme, $1.0B (10.0% of its market value) "
            "through 2028-12-31 · filed 2026-12-08\n<https://thetape.cc/stocks/flows/buybacks>")
check("nothing to say is nothing said", page.message([], names, caps, "x"), None)

# ----------------------------------------- two shapes of year that left a hole
# A 52-week year with a sixteen-week first quarter (a grocer). The first
# quarter is 111 days, which used to be thrown out as "not a quarter".
GROCER = {"us-gaap": {
    "PaymentsForRepurchaseOfCommonStock": usd([
        duration("2025-02-02", "2025-05-24", 181e6, "2025-06-27"),
        duration("2025-02-02", "2025-08-16", 203e6, "2025-09-19"),
        duration("2025-02-02", "2025-11-08", 941e6, "2025-12-12"),
        duration("2025-02-02", "2026-01-31", 2699e6, "2026-03-31"),
        duration("2026-02-01", "2026-05-23", 213e6, "2026-06-26"),
        duration("2026-02-01", "2026-08-15", 1271e6, "2026-09-18"),
    ])}}
got = buybacks.facts(GROCER, TODAY)
check("a sixteen-week first quarter is a quarter, so the year has no hole",
      ([q["spent"] for q in got["quarters"]][-4:], got["spent_ttm"]),
      ([738000000, 1758000000, 213000000, 1058000000], 3767000000))

# A company that bought nothing last year and started this year. Last year's
# annual report has no repurchase line, so there is no yearly figure and no
# fourth quarter; this year's 10-Qs show last year's first three as zeros.
STARTED = {"us-gaap": {
    "NetIncomeLoss": usd([duration("2025-02-01", "2026-01-31", 5e8, "2026-03-05"),
                          duration("2024-02-01", "2025-01-31", 4e8, "2025-03-05")]),
    "PaymentsForRepurchaseOfCommonStock": usd([
        duration("2025-02-01", "2025-04-30", 0, "2026-06-04"),
        duration("2025-02-01", "2025-07-31", 0, "2026-08-27"),
        duration("2025-02-01", "2025-10-31", 0, "2026-11-23"),
        duration("2026-02-01", "2026-04-30", 175e6, "2026-06-04"),
        duration("2026-02-01", "2026-07-31", 175e6, "2026-08-27"),
        duration("2026-02-01", "2026-10-31", 175e6, "2026-11-23"),
    ])}}
got = buybacks.facts(STARTED, TODAY)
check("a year with nothing bought has a fourth quarter of nothing, and the four add up",
      ([(q["end"], q["spent"]) for q in got["quarters"]][-4:], got["spent_ttm"]),
      ([("2026-01-31", 0), ("2026-04-30", 175000000), ("2026-07-31", 0), ("2026-10-31", 0)], 175000000))
SPENT = {"us-gaap": dict(STARTED["us-gaap"], PaymentsForRepurchaseOfCommonStock=usd([
    duration("2025-02-01", "2025-04-30", 50e6, "2026-06-04"),
    duration("2025-02-01", "2025-07-31", 50e6, "2026-08-27"),
    duration("2025-02-01", "2025-10-31", 50e6, "2026-11-23"),
    duration("2026-02-01", "2026-04-30", 175e6, "2026-06-04"),
    duration("2026-02-01", "2026-07-31", 175e6, "2026-08-27"),
    duration("2026-02-01", "2026-10-31", 175e6, "2026-11-23"),
]))}
check("but a year with any spend in it and a missing quarter stays a gap",
      buybacks.facts(SPENT, TODAY)["spent_ttm"], None)
NO_YEAR = {"us-gaap": {"PaymentsForRepurchaseOfCommonStock": STARTED["us-gaap"]["PaymentsForRepurchaseOfCommonStock"]}}
check("and nothing is filled in for a year the company has not reported in full",
      buybacks.facts(NO_YEAR, TODAY)["spent_ttm"], None)

# ------------------------------------------------- is the count actually falling
def shares(rows):
    return {"units": {"shares": rows}}


# A company that split four for one in mid 2026. The 10-Q a year later states
# last year's quarter again, restated; the original filing's figure is the
# unsplit one and must lose to it.
SPLIT = {"us-gaap": {"WeightedAverageNumberOfDilutedSharesOutstanding": shares([
    duration("2025-08-01", "2025-10-31", 251e6, "2025-12-03"),
    duration("2025-08-01", "2025-10-31", 1005e6, "2026-11-23"),
    duration("2025-02-01", "2026-01-31", 250e6, "2026-03-05"),
    duration("2026-02-01", "2026-10-31", 1042e6, "2026-11-23"),
    duration("2026-08-01", "2026-10-31", 1052e6, "2026-11-23"),
])}}
got = buybacks.share_count(SPLIT, TODAY)
check("the quarter against the same quarter a year before, restated for the split",
      (got["shares"], got["year_ago"], got["change_pct"], got["period"], got["as_of"]),
      (1052000000, 1005000000, 4.68, "quarter", "2026-10-31"))
# A company whose last filing was its annual report: the year against the year.
ANNUAL = {"us-gaap": {"WeightedAverageNumberOfDilutedSharesOutstanding": shares([
    duration("2024-09-29", "2025-09-27", 15004.7e6, "2026-11-03"),
    duration("2026-03-29", "2026-06-27", 14714.7e6, "2026-07-31"),
    duration("2025-03-30", "2025-06-28", 14948.2e6, "2026-07-31"),
    duration("2025-09-28", "2026-09-26", 14720.3e6, "2026-11-03"),
])}}
got = buybacks.share_count(ANNUAL, TODAY)
check("after an annual report, the year against the year before",
      (got["period"], got["as_of"], got["change_pct"]), ("year", "2026-09-26", -1.9))
check("a sixteen-week first quarter is still a quarter",
      buybacks.share_count({"us-gaap": {"WeightedAverageNumberOfDilutedSharesOutstanding": shares([
          duration("2025-02-02", "2025-05-24", 665e6, "2026-06-26"),
          duration("2026-02-01", "2026-05-23", 615e6, "2026-06-26")])}}, TODAY)["change_pct"], -7.52)
check("an unrestated split is left out, not shown as a 300% rise",
      buybacks.share_count({"us-gaap": {"WeightedAverageNumberOfDilutedSharesOutstanding": shares([
          duration("2025-08-01", "2025-10-31", 251e6, "2025-12-03"),
          duration("2026-08-01", "2026-10-31", 1052e6, "2026-11-23")])}}, TODAY), None)
check("nothing a year apart is nothing to compare",
      buybacks.share_count({"us-gaap": {"WeightedAverageNumberOfDilutedSharesOutstanding": shares([
          duration("2026-08-01", "2026-10-31", 1052e6, "2026-11-23")])}}, TODAY), None)
check("a company that buys nothing still has its count kept",
      (buybacks.facts(SPLIT, TODAY)["shares"]["change_pct"], buybacks.facts(SPLIT, TODAY)["spent_ttm"]), (4.68, None))

count = lambda pct: {"shares": 1e9, "as_of": "2026-09-30", "period": "quarter", "year_ago": 1e9,  # noqa: E731
                     "year_ago_as_of": "2025-09-30", "change_pct": pct}
facts_c = {"BIG": dict(facts_by["BIG"], shares=count(0.4)), "SML": dict(facts_by["SML"], shares=count(-6.0)),
           "DIL": {"quarters": [], "spent_ttm": None, "spent_prior_ttm": None, "authorized": None,
                   "remaining": None, "period_end": None, "last_quarter": None, "shares": count(9.5)},
           "FLAT": {"quarters": [], "spent_ttm": None, "spent_prior_ttm": None, "authorized": None,
                    "remaining": None, "period_end": None, "last_quarter": None, "shares": count(0.2)}}
whole_c, blocks_c = page.build(facts_c, [], caps, names, {"BIG", "SML", "DIL", "FLAT"}, {}, {}, TODAY)
check("falling most first, rising most first",
      ([r["symbol"] for r in whole_c["lists"]["shrinking"]["rows"]],
       [r["symbol"] for r in whole_c["lists"]["diluting"]["rows"]]), (["SML"], ["DIL"]))
check("buying, and the count did not fall", whole_c["counts"]["buying_not_shrinking"], 1)
check("a diluter has a block; a company doing neither has nothing to say",
      ("DIL" in blocks_c, "FLAT" in blocks_c, blocks_c["DIL"]["window"]), (True, False, None))
check("the count rides on the spending rows", whole_c["lists"]["spenders"]["rows"][0]["shares"]["change_pct"], 0.4)

print()
if FAILED:
    print(f"{len(FAILED)} failed: {', '.join(FAILED)}")
    sys.exit(1)
print("all passed")
