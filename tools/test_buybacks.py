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

recent = {"form": ["8-K", "10-Q", "8-K", "8-K", "8-K"],
          "filingDate": ["2026-12-08", "2026-12-07", "2026-12-07", "2026-11-20", "2026-12-08"],
          "items": ["8.01,9.01", "", "5.02", "8.01", "2.02,9.01"],
          "accessionNumber": ["a-1", "a-2", "a-3", "a-4", "a-5"],
          "acceptanceDateTime": ["2026-12-08T12:00:00.000Z", "", "", "", "2026-12-08T21:05:00.000Z"],
          "primaryDocument": ["one.htm", "q.htm", "cfo.htm", "old.htm", "results.htm"]}
check("the 8-Ks that could carry one, newest first, and no older than the lookback",
      [f["accession"] for f in buybacks.candidates(recent, TODAY)], ["a-5", "a-1"])

files = [{"name": "one.htm", "size": "30000"}, {"name": "ex99-1.htm", "size": "60000"},
         {"name": "ex99-2.htm", "size": "9000000"}, {"name": "0001-index.htm", "size": "100"},
         {"name": "pic.jpg", "size": "5"}, {"name": "ex10-1.htm", "size": "100"}]
check("the 8-K and its release, not the deck or the contract",
      buybacks.pick_documents(files, "one.htm"), ["one.htm", "ex99-1.htm"])

# ------------------------------------------------------------------- the store
conn = sqlite3.connect(":memory:")
conn.row_factory = sqlite3.Row
conn.executescript((ROOT / "data" / "migrations" / "020_buybacks.sql").read_text())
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

print()
if FAILED:
    print(f"{len(FAILED)} failed: {', '.join(FAILED)}")
    sys.exit(1)
print("all passed")
