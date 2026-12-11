"""Headlines set against what the filing readers found: which headlines
count, whose news each is, what answers it, and what operations is told.

Run with: python tools/test_newscheck.py
"""
from __future__ import annotations

import datetime as dt
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from data import filings, newscheck, store  # noqa: E402

FAILED = []
TODAY = dt.date(2026, 12, 10)


def check(name: str, got, want) -> None:
    if got != want:
        FAILED.append(name)
        print(f"FAIL {name}\n   got  {got!r}\n   want {want!r}")
    else:
        print(f"ok   {name}")


def said(title: str) -> list[str]:
    return [topic for topic, _ in newscheck.subjects(title)]


# ---------------------------------------------------------- what a headline is called
check("a company is called by its first word",
      newscheck.calls_it("Ormat Technologies, Inc."), "ormat")
check("or two, when the first is anybody's",
      newscheck.calls_it("First Advantage Corporation Common Stock"), "first advantage")
check("a short first word takes the next", newscheck.calls_it("Eli Lilly and Company"), "eli lilly")
check("and a name that is all suffix gives nothing", newscheck.calls_it("Holdings Inc."), "")

# ---------------------------------------------------------- whose news it is
ORMAT = "Ormat Announces Pricing of Upsized Public Offering of Common Stock"
check("the company in the headline is named", newscheck.named_at(ORMAT, "ORA", "Ormat Technologies, Inc."), 0)
check("the underwriter tagged beside it is not",
      newscheck.named_at(ORMAT, "C", "Citigroup Inc."), None)
check("a ticker as a word of its own names it",
      newscheck.named_at("KOP Announces a New $100M Share Repurchase Program", "KOP", "Koppers Holdings Inc."), 0)
check("but not inside another word",
      newscheck.named_at("SKOPE Announces a Buyback", "KOP", "Koppers Holdings Inc."), None)
check("and a headline in capitals names nobody by ticker",
      newscheck.named_at("DEEP SEA MINERALS ANNOUNCES AMENDED TERMS ON ALL SHARES", "ALL", "Allstate Corp"), None)

# ---------------------------------------------------------- what counts as a statement
check("a law firm's notice states nothing", newscheck.statement(
    "EQUITY ALERT - The M&A Class Action Firm Is Investigating the Merger – TPL, INSM"), "")
check("nor does a question", newscheck.statement("Can Clorox's GOJO Acquisition Unlock New Growth?"), "")
check("nor a piece about funds", newscheck.statement("3 Dividend ETFs That Announced Buybacks"), "")
check("a commentary headline states what is before its colon", newscheck.statement(
    "BKU Expands Buyback Plan: Can It Sustain Strong Capital Returns?"), "BKU Expands Buyback Plan")

# ---------------------------------------------------------- the subjects
check("a programme announced", said("Hesai Group Announces US$100 Million Share Repurchase Program"), ["buyback"])
check("one enlarged", said("Karat Packaging Board of Directors Increases Share Repurchase Program"), ["buyback"])
check("one given by its size", said("COLB's $1.2B Buyback Plan Highlights Strong Capital Returns After Q3"), ["buyback"])
check("a weekly report of shares bought is not an announcement",
      said("ASML reports transactions under its current share buyback program"), [])
check("nor is a hope", said("Adobe's Cash Flow Strengthens: Can It Support Bigger Share Buybacks?"), [])
check("stock priced, with a figure that has a point in it",
      said("SELLAS Life Sciences Announces Pricing of $150.0 Million Underwritten Public Offering"), ["offering"])
check("an offering with a repurchase beside it is an offering", said(
    "Jefferson Capital Announces Pricing of Secondary Public Offering and Concurrent Share Repurchase"),
    ["offering"])
check("notes are not stock", said("KBR Announces Pricing of Trinzic's Senior Notes Offering"), [])
check("nor is a convertible", said(
    "KANZHUN LIMITED Announces Proposed Offering of Approximately US$480 Million Convertible Senior Notes"), [])
check("a product is not an offering", said("HealthEquity Broadens Benefits Offering With New GLP-1 HRA Solution"), [])
check("a finance chief named", said("Daktronics Appoints Vandana Sriram as Chief Financial Officer"), ["executive"])
check("one on the way out", said("Columbia Financial, Inc. Announces CFO Transition"), ["executive"])
check("a chief executive quoted is not one changing",
      said("Broadcom CEO Hock Tan Just Delivered Great News for AI Investors"), [])
check("a company agreeing to be bought", said("Ashland Agrees to Be Acquired by Clariant for $4.7 Billion"), ["acquired"])
check("a deal called off is not one", said("Tesla and SpaceX Call Off Plan to Merge With Each Other"), [])
check("a buyer's purchase is not the buyer being bought",
      said("Merit Medical to Acquire Boston Scientific's Embolization Coil Assets"), [])
check("a dividend cut", said("Blackstone Mortgage Trust Cuts Quarterly Dividend to $0.30"), ["dividend_cut"])
check("a dividend raised for the 54th year is not asked about",
      said("PepsiCo Has Raised Its Dividend for 54 Straight Years"), [])
check("a move into the index", said("Rocket Companies to Join S&P 500: Can It Fuel Stock Recovery?"), ["index"])
check("a stock that beat the index is not in it for that",
      said("Snowflake Stock Is on Track to Crush the S&P 500 in 2026"), [])
check("a restatement", said("Acme to Restate Previously Issued Financial Statements"), ["flag"])
check("a listing regained is good news", said("Acme Regains Compliance After Delisting Notice From Nasdaq"), [])

# ---------------------------------------------------------- against the readers
tmp = pathlib.Path(tempfile.mkdtemp()) / "t.db"
conn = store.open_db(tmp)
NAMES = {"KOP": "Koppers Holdings Inc.", "ORA": "Ormat Technologies, Inc.", "C": "Citigroup Inc.",
         "ASH": "Ashland Inc.", "CLRT": "Clariant AG", "KRT": "Karat Packaging Inc.",
         "MU": "Micron Technology, Inc.", "RKT": "Rocket Companies, Inc.",
         "DAKT": "Daktronics, Inc.", "HSAI": "Hesai Group"}


def headline(n: int, symbols: list[str], day: str, title: str, publisher: str = "GlobeNewswire Inc.") -> None:
    for symbol in symbols:
        conn.execute(
            "INSERT INTO news(article_id, symbol, published_at, title, publisher, url, fetched_at)"
            " VALUES (?,?,?,?,?,?,?)",
            (f"a{n}", symbol, f"{day}T13:00:00Z", title, publisher, f"https://example.com/{n}", "x"))


headline(1, ["KOP", "ORA"], "2026-12-08", "KOP Announces a New $100M Share Repurchase Program",
         "Zacks Investment Research")
headline(2, ["C", "ORA"], "2026-12-04", "Ormat Announces Pricing of Upsized Public Offering of Common Stock")
headline(3, ["ASH", "CLRT"], "2026-12-01", "Ashland Agrees to Be Acquired by Clariant for $4.7 Billion")
headline(4, ["KRT"], "2026-12-02", "Karat Packaging Board of Directors Increases Share Repurchase Program")
headline(5, ["MU"], "2026-12-09", "Micron Announces $40 Billion Share Repurchase Program")
headline(6, ["RKT"], "2026-12-02", "Rocket Companies to Join S&P 500: Can It Fuel Stock Recovery?")
headline(7, ["DAKT"], "2026-11-20", "Daktronics Appoints Vandana Sriram as Chief Financial Officer")
headline(8, ["HSAI"], "2026-12-03", "Hesai Group Announces US$100 Million Share Repurchase Program")
headline(9, ["KRT"], "2026-12-05", "Karat Packaging Expands Buyback: What It Means")

# What the readers have: Karat's programme, Ormat's offering, Rocket in the index.
conn.execute("INSERT INTO buyback_events(accession, symbol, filed, kind, amount) VALUES (?,?,?,?,?)",
             ("0001-26-1", "KRT", "2026-11-30", "increase", 15e6))
filings.note_event(conn, "0002-26-1", "offering", "ORA", dt.date(2026, 12, 4), {"amount": 6e8})
filings.note_event(conn, "sp500-2026-12-07-RKT", "index_add", "RKT", dt.date(2026, 12, 7), {"index": "S&P 500"})
# Koppers filed an 8-K the reader opened and read as nothing; Hesai files no 8-K.
conn.execute("INSERT INTO filing_log(accession, symbol, cik, form, filed, items) VALUES (?,?,?,?,?,?)",
             ("0003-26-1", "KOP", "1", "8-K", "2026-12-07", "8.01,9.01"))
conn.execute("INSERT INTO buyback_filings(accession, symbol, filed, mention, read_at) VALUES (?,?,?,?,?)",
             ("0003-26-1", "KOP", "2026-12-07", 0, "x"))
conn.execute("INSERT INTO filing_log(accession, symbol, cik, form, filed, items) VALUES (?,?,?,?,?,?)",
             ("0004-26-1", "ASH", "2", "8-K", "2026-12-01", "1.01,8.01"))
conn.commit()

found = newscheck.find(conn, NAMES, TODAY)
open_now = {(f["symbol"], f["topic"]) for f in found["open"]}
check("a headline with nothing beside it is open, and one with something is not",
      open_now, {("KOP", "buyback"), ("ASH", "acquired"), ("HSAI", "buyback")})
check("the buyer is not asked about being bought", ("CLRT", "acquired") in open_now, False)
check("yesterday's headline waits a night", ("MU", "buyback") in open_now, False)
check("a headline older than the window is not looked at", ("DAKT", "executive") in open_now, False)

# Commentary a month after the filing is still that filing's news.
conn.execute("INSERT INTO buyback_events(accession, symbol, filed, kind, amount) VALUES (?,?,?,?,?)",
             ("0009-26-1", "RKT", "2026-10-30", "new", 5e7))
headline(10, ["RKT"], "2026-12-01", "Rocket Companies Sets $50 Million Buyback for 2027",
         "Zacks Investment Research")
conn.commit()
check("a buyback read a month before a columnist wrote about it is on file",
      ("RKT", "buyback") in {(f["symbol"], f["topic"]) for f in newscheck.find(conn, NAMES, TODAY)["open"]},
      False)
conn.execute("DELETE FROM news WHERE article_id = 'a10'")
conn.execute("DELETE FROM buyback_events WHERE accession = '0009-26-1'")
conn.commit()
check("the count is of company and subject, once each",
      (found["stated"], found["answered"]), (6, 3))
by_key = {(f["symbol"], f["topic"]): f for f in found["open"]}
check("a filing opened and read as nothing says so", by_key[("KOP", "buyback")]["near"],
      "8-K filed Dec 7 (items 8.01,9.01) was opened and read as not mentioning one.")
check("no filing at all says that instead", by_key[("HSAI", "buyback")]["near"],
      "No 8-K on the filings log within a week of it.")
check("a filing on the log for another subject is named", by_key[("ASH", "acquired")]["near"],
      "8-K filed Dec 1 (items 1.01,8.01): on the log, nothing read from it on this.")

# An 8-K about something else is not the buyback reader's to open.
conn.execute("INSERT INTO filing_log(accession, symbol, cik, form, filed, items) VALUES (?,?,?,?,?,?)",
             ("0005-26-1", "MU", "3", "8-K", "2026-12-08", "5.02"))
check("an 8-K of another kind is said to be that",
      newscheck.near(conn, "MU", dt.date(2026, 12, 9), "buyback"),
      "The one 8-K on the log near it was of a kind the buyback reader opens "
      "(newest: 8-K filed Dec 8 (items 5.02)).".replace("was of", "was not of"))
# And of two, the one it opened is the one that is named.
conn.execute("INSERT INTO filing_log(accession, symbol, cik, form, filed, items) VALUES (?,?,?,?,?,?)",
             ("0006-26-1", "KOP", "1", "8-K", "2026-12-09", "5.02"))
check("of two 8-Ks, the one the reader opened is the one named",
      newscheck.near(conn, "KOP", dt.date(2026, 12, 8), "buyback"),
      "8-K filed Dec 7 (items 8.01,9.01) was opened and read as not mentioning one.")
conn.execute("DELETE FROM filing_log WHERE accession IN ('0005-26-1', '0006-26-1')")
conn.commit()

# A filing that mentions a buyback with no programme read from it.
conn.execute("UPDATE buyback_filings SET mention = 1 WHERE accession = '0003-26-1'")
check("a mention with nothing read is the reader's own miss",
      newscheck.near(conn, "KOP", dt.date(2026, 12, 8), "buyback"),
      "8-K filed Dec 7 (items 8.01,9.01) was opened and mentions a buyback, "
      "but no programme was read from it.")

# ---------------------------------------------------------- told once
said_tonight: list[str] = []
first = newscheck.run(conn, NAMES, TODAY, session=dt.date(2026, 12, 9), notice=said_tonight.append)
check("the first night lists all three", sorted(f["symbol"] for f in first["new"]), ["ASH", "HSAI", "KOP"])
check("and says so in the log", said_tonight[0],
      "headline check: 7 headlines read, 6 state something a reader looks for, "
      "3 of those are on file, 3 unanswered and not yet told.")
check("the result is kept for that session's message",
      len(newscheck.latest(conn, "2026-12-09")["new"]), 3)
check("and is nobody else's", newscheck.latest(conn, "2026-12-08"), None)
message = newscheck.lines(newscheck.latest(conn, "2026-12-09"))
check("the message opens by saying how many were answered", message[0],
      "🔎 In the headlines, with nothing beside it from the filing readers "
      "(3 of 6 such headlines were on file):")
check("and has a line for each", len(message), 4)
check("with the headline, who published it and what the log has", message[1],
      "  KOP, buyback: \"KOP Announces a New $100M Share Repurchase Program\" "
      "(Zacks Investment Research, Dec 8). 8-K filed Dec 7 (items 8.01,9.01) was opened and "
      "mentions a buyback, but no programme was read from it.")

again = newscheck.run(conn, NAMES, TODAY, session=dt.date(2026, 12, 9))
check("a rerun that told nobody still has all three to tell", len(again["new"]), 3)
newscheck.told(conn, again["new"], TODAY)
second = newscheck.run(conn, NAMES, TODAY + dt.timedelta(days=1), session=TODAY)
check("once told, the next night lists only what is new: Micron, a night later",
      [f["symbol"] for f in second["new"]], ["MU"])
check("and counts the rest as still open", second["open"], 4)
newscheck.told(conn, second["new"], TODAY + dt.timedelta(days=1))
third = newscheck.run(conn, NAMES, TODAY + dt.timedelta(days=2), session=TODAY + dt.timedelta(days=1))
check("a night with nothing new says nothing", newscheck.lines(third), [])
looked = newscheck.run(conn, {**NAMES}, TODAY + dt.timedelta(days=40), keep=False)
check("a look by hand remembers nothing",
      newscheck.latest(conn)["session"], (TODAY + dt.timedelta(days=1)).isoformat())
check("long lists are cut, with the rest left to the log", len(newscheck.lines(
    {"answered": 0, "stated": 9, "new": [by_key[("KOP", "buyback")]] * 9})), 7)

# ---------------------------------------------------------- the feed itself
from catalysts import news  # noqa: E402


class Failed(RuntimeError):
    def __init__(self, status):
        super().__init__(str(status))
        self.status = status


class Feed:
    def __init__(self, failures):
        self.failures, self.calls = list(failures), 0

    def _get(self, path, params):
        self.calls += 1
        if self.failures:
            raise Failed(self.failures.pop(0))
        return {"results": []}


waits: list[int] = []
feed = Feed([502, 503])
check("a server error is asked about again, a little later each time",
      (news._asked(feed, "/x", None, waits.append), feed.calls, waits), ({"results": []}, 3, [8, 16]))
feed = Feed([401])
try:
    news._asked(feed, "/x", None, waits.append)
    refused = "answered"
except Failed:
    refused = "raised"
check("a refusal is not asked about again", (refused, feed.calls), ("raised", 1))
feed = Feed([502] * 9)
try:
    news._asked(feed, "/x", None, lambda s: None)
    gave_up = "answered"
except Failed:
    gave_up = "raised"
check("and a server that stays down is given up on", (gave_up, feed.calls), ("raised", 4))

# A database with no news table at all must not cost the night.
bare = store.connect(pathlib.Path(tempfile.mkdtemp()) / "bare.db")
check("a database without the tables is a quiet night",
      newscheck.run(bare, NAMES, TODAY)["new"], [])

print()
if FAILED:
    print(f"{len(FAILED)} failed: {', '.join(FAILED)}")
    sys.exit(1)
print("all passed")
