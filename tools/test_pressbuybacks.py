"""Buybacks announced by press release and filed for nowhere: taken from the
headlines when they name the company and give a size, two days on, when no
filing has one; marked as a press report; dropped once a filing covers it.

Run with: python tools/test_pressbuybacks.py
"""
from __future__ import annotations

import datetime as dt
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from data import buybacks, pressbuybacks, store  # noqa: E402
from publish import buybacks as page  # noqa: E402

FAILED = []
TODAY = dt.date(2026, 12, 11)


def check(name: str, got, want) -> None:
    if got != want:
        FAILED.append(name)
        print(f"FAIL {name}\n   got  {got!r}\n   want {want!r}")
    else:
        print(f"ok   {name}")


def read(title: str, symbol: str, name: str):
    return pressbuybacks.reading(title, symbol, name)


# ---------------------------------------------------------- which headlines
check("a new programme with its size",
      read("KOP Announces a New $100M Share Repurchase Program", "KOP", "Koppers Holdings Inc."),
      {"kind": "new", "amount": 100e6})
check("the size nearest the buyback, not the dividend's",
      read("Mastercard Boosts Shareholder Returns With Dividend Hike, $16B Buyback", "MA",
           "Mastercard Incorporated"), {"kind": "new", "amount": 16e9})
check("an enlarged one",
      read("Karat Packaging Board Increases Share Repurchase Program to $30 Million", "KRT",
           "Karat Packaging Inc."), {"kind": "increase", "amount": 30e6})
check("US dollars written out",
      read("Hesai Group Announces US$100 Million Share Repurchase Program", "HSAI", "Hesai Group"),
      {"kind": "new", "amount": 100e6})
check("a commentary headline, up to its question",
      read("PRI Raises the Buyback Bar to $500M: A Show of Capital Confidence?", "PRI",
           "Primerica, Inc."), {"kind": "new", "amount": 500e6})
check("no size, nothing kept",
      read("Helios Approves Additional Share Buyback Program, Affirms Dividend Payment", "HLIO",
           "Helios Technologies, Inc."), None)
check("a size in euros is not a size in dollars",
      read("Lakefront Initiates New €50 Million Share Repurchase Program", "LKFT", "Lakefront AB"), None)
check("another company's buyback in an article tagged with this one is not this one's",
      read("Eli Lilly Raised Its Dividend 15% and Announced a $30 Billion Buyback", "NVO",
           "Novo Nordisk A/S"), None)
check("a weekly report of shares bought is not an announcement",
      read("ASML reports transactions under its current share buyback program", "ASML", "ASML Holding N.V."),
      None)
check("a question is not a statement",
      read("Can Adobe's Cash Flow Support a $10B Buyback?", "ADBE", "Adobe Inc."), None)

# ---------------------------------------------------------- against the filings
tmp = pathlib.Path(tempfile.mkdtemp()) / "t.db"
conn = store.open_db(tmp)
NAMES = {"KOP": "Koppers Holdings Inc.", "MA": "Mastercard Incorporated",
         "HRTG": "Heritage Insurance Holdings, Inc.", "MU": "Micron Technology, Inc.",
         "KRT": "Karat Packaging Inc."}


def headline(n: int, symbol: str, day: str, title: str, publisher: str = "Zacks Investment Research"):
    conn.execute("INSERT INTO news(article_id, symbol, published_at, title, publisher, url, fetched_at)"
                 " VALUES (?,?,?,?,?,?,?)",
                 (f"a{n}", symbol, f"{day}T13:00:00Z", title, publisher, f"https://example.com/{n}", "x"))


headline(1, "KOP", "2026-12-08", "KOP Announces a New $100M Share Repurchase Program")
headline(2, "MA", "2026-12-02", "Mastercard Boosts Shareholder Returns With Dividend Hike, $16B Buyback")
headline(3, "HRTG", "2026-12-01", "HRTG Sets $50 Million Buyback for 2027 as Capital Allocation Matters")
headline(4, "MU", "2026-12-10", "Micron Announces $40 Billion Share Repurchase Program", "GlobeNewswire Inc.")
headline(5, "MA", "2026-12-03", "Mastercard Unveils $16 Billion Buyback Plan", "The Motley Fool")
# Heritage's programme was read from its 8-K a month before the article.
conn.execute("INSERT INTO buyback_events(accession, symbol, filed, accepted, kind, amount, quote, url,"
             " read_by) VALUES (?,?,?,?,?,?,?,?,?)",
             ("0001-26-1", "HRTG", "2026-11-03", "2026-11-03T21:00:00Z", "new", 50e6,
              "The Board authorized a $50 million repurchase program.", "https://sec.gov/x", "model"))
conn.commit()

said: list[str] = []
got = pressbuybacks.read_new(conn, NAMES, TODAY, notice=said.append)
check("headlines naming a sized programme are counted, one a filing has is not kept",
      (got["stated"], got["kept"], got["status"]), (4, 2, "ok"))
kept = {r["symbol"]: dict(r) for r in conn.execute(
    "SELECT * FROM buyback_events WHERE read_by LIKE 'headline%'")}
check("Koppers and Mastercard, each once", sorted(kept), ["KOP", "MA"])
check("dated the day reported, with the headline, the link and who reported it",
      (kept["MA"]["filed"], kept["MA"]["amount"], kept["MA"]["url"], kept["MA"]["read_by"]),
      ("2026-12-02", 16e9, "https://example.com/2", "headline:Zacks Investment Research"))
check("yesterday's waits for its filing", "MU" in kept, False)
check("the night's log says what was kept",
      said[0], "buybacks from the press: MA new $16.00B (Zacks Investment Research)")
check("read again, nothing is kept twice", pressbuybacks.read_new(conn, NAMES, TODAY)["kept"], 0)

# ---------------------------------------------------------- shown, and superseded
events = buybacks.events(conn, set(NAMES), TODAY)
check("both are on the page beside the filed one",
      sorted(e["symbol"] for e in events), ["HRTG", "KOP", "MA"])
check("marked as a press report", [page._reported(e) for e in events if e["symbol"] == "KOP"],
      [{"reported_by": "Zacks Investment Research"}])
check("and a filed one is not", [page._reported(e) for e in events if e["symbol"] == "HRTG"], [{}])
text = page.message([e for e in events if e["symbol"] == "KOP"], NAMES, {}, "https://site")
check("the room is told it was reported, not filed",
      "· reported 2026-12-08 by Zacks Investment Research; no SEC filing for it" in text, True)
check("it reaches the room although reported more than five days ago",
      sorted(e["symbol"] for e in buybacks.unposted(conn, TODAY)), ["KOP", "MA"])

# Koppers files its 8-K after all: the filing is the record.
conn.execute("INSERT INTO buyback_events(accession, symbol, filed, accepted, kind, amount, quote, url,"
             " read_by) VALUES (?,?,?,?,?,?,?,?,?)",
             ("0002-26-2", "KOP", "2026-12-11", "2026-12-11T21:00:00Z", "new", 100e6,
              "authorized up to $100 million", "https://sec.gov/y", "model"))
conn.commit()
check("once a filing covers it, the report is dropped from the page",
      sorted((e["symbol"], pressbuybacks.publisher(e["read_by"]) is None)
             for e in buybacks.events(conn, set(NAMES), TODAY)),
      [("HRTG", True), ("KOP", True), ("MA", False)])
check("and from the room", sorted((e["symbol"], e["accession"]) for e in buybacks.unposted(conn, TODAY)),
      [("KOP", "0002-26-2"), ("MA", "news-a2")])
check("who reported it, read back",
      (pressbuybacks.publisher("headline:The Motley Fool"), pressbuybacks.publisher("model"),
       pressbuybacks.publisher("headline")), ("The Motley Fool", None, "a news report"))

print()
if FAILED:
    print(f"{len(FAILED)} failed: {', '.join(FAILED)}")
    sys.exit(1)
print("all passed")
