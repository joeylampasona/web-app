"""A company agreeing to be bought, read from the merger agreement on its own
8-K: the target is kept, the buyer's filing of the same agreement is not,
and the page, the room and the record treat it as a deal.

Run with: python tools/test_takeovers.py
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import sqlite3
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.pop("ANTHROPIC_API_KEY", None)
os.environ.pop("FILINGS_BACKFILL_DAYS", None)

from data import edgar, filings, outcomes, takeovers  # noqa: E402
from publish import filings as page  # noqa: E402

FAILED = []
TODAY = dt.date(2026, 12, 3)


def check(name: str, got, want) -> None:
    if got != want:
        FAILED.append(name)
        print(f"FAIL {name}\n   got  {got!r}\n   want {want!r}")
    else:
        print(f"ok   {name}")


TARGET = (
    "Item 1.01 Entry into a Material Definitive Agreement. On November 30, 2026, Ashland Inc., a "
    "Delaware corporation (the “Company”), entered into an Agreement and Plan of Merger "
    "(the “Merger Agreement”) with Clariant AG, a Swiss corporation (“Parent”), and "
    "Cedar Merger Sub Inc. (“Merger Sub”). Upon the terms and subject to the conditions of "
    "the Merger Agreement, Merger Sub will merge with and into the Company, with the Company "
    "surviving as a wholly owned subsidiary of Parent. At the effective time, each share of common "
    "stock of the Company issued and outstanding will be converted into the right to receive $102.50 "
    "per share in cash, without interest. The transaction values the Company at approximately $4.7 "
    "billion. The Merger Agreement contains customary representations.")
BUYER = (
    "Item 1.01 Entry into a Material Definitive Agreement. On November 30, 2026, Brookfield "
    "Corporation (the “Company” or “Parent”) entered into an Agreement and Plan of "
    "Merger with Glassco Inc. (“Target”) and Pine Merger Sub. Merger Sub will merge with and "
    "into Target, with Target surviving as a wholly owned subsidiary of the Company. Each share of "
    "Target common stock will be converted into the right to receive $40.00 in cash.")
CREDIT = ("Item 1.01 Entry into a Material Definitive Agreement. On December 1, 2026, the Company "
          "entered into a Credit Agreement with a syndicate of lenders providing a $500 million "
          "revolving credit facility.")

# ---------------------------------------------------------- the rule
read = takeovers.by_pattern(TARGET, "Ashland Inc.")
check("the company the agreement buys is the one that filed it",
      (read["role"], read["buyer"], read["price_per_share"], read["paid_in"]),
      ("target", "Clariant AG", 102.5, "cash"))
check("and the sentence that says so is kept",
      read["quote"].startswith("Upon the terms and subject to the conditions of the Merger Agreement, "
                               "Merger Sub will merge with and into the Company"), True)
check("the buyer's 8-K of the same kind of agreement is the buyer's",
      takeovers.by_pattern(BUYER, "Brookfield Corporation")["role"], "buyer")
check("an agreement under the same item that is not a merger is nothing",
      takeovers.by_pattern(CREDIT, "Ashland Inc.")["role"], "not_a_merger")
check("an agreement that buys a party nothing ties to the filer is not kept for it",
      takeovers.by_pattern(TARGET, "Clariant AG")["role"] == "target", False)

# ---------------------------------------------------------- the first real night
KOREA = (
    "Item 1.01. On December 9, 2026, Modexus Solutions, Inc., a Wisconsin corporation (the "
    "\u201cCompany\u201d), entered into an Agreement and Plan of Merger with Samsung Electronics Co., "
    "Ltd., a corporation formed and existing under the laws of the Republic of Korea "
    "(\u201cParent\u201d), and Coolant Merger Sub, Inc. (\u201cMerger Sub\u201d). Merger Sub will merge "
    "with and into the Company, with the Company surviving as a wholly owned subsidiary of Parent. "
    "Each share will be converted into the right to receive $267.35 in cash.")
read_kr = takeovers.by_pattern(KOREA, "Modexus Solutions, Inc.")
check("a buyer described at length is named by its name",
      (read_kr["role"], read_kr["buyer"], read_kr["price_per_share"]),
      ("target", "Samsung Electronics Co., Ltd.", 267.35))
check("names are cut from the words around them", [takeovers.clean_name(t) for t in (
    "with Samsung Electronics Co., Ltd., a corporation formed and existing under the laws of the Republic of Korea",
    "On December 9, 2026, Modexus Solutions, Inc.",
    "the Merger Agreement. Clariant AG, a Swiss corporation",
    "among Parent, Merger Sub and Ashland Inc.")],
      ["Samsung Electronics Co., Ltd.", "Modexus Solutions, Inc.", "Clariant AG",
       "Parent, Merger Sub and Ashland Inc."])
check("the line the first night posted, with the tail of a description for a buyer, drops it",
      takeovers.describe({"buyer": "Co., Ltd., a corporation formed and existing under the laws of "
                                   "the Republic of K", "price_per_share": 267.35, "paid_in": "cash",
                          "value_usd": None}),
      "Agreed to be bought for $267.35 a share in cash")
check("the schema asks for no null inside an enum, which the API refuses",
      [k for k, v in takeovers.SCHEMA["properties"].items()
       if None in (v.get("enum") or [])], [])

# ---------------------------------------------------------- what may be trusted
good = takeovers.checked(read, TARGET)
check("a reading with its quote in the filing is kept",
      (good["buyer"], good["price_per_share"], good["paid_in"]), ("Clariant AG", 102.5, "cash"))
check("a buyer's reading is not",
      takeovers.checked(dict(read, role="buyer"), TARGET), None)
check("a quote the filing does not contain is not",
      takeovers.checked(dict(read, quote="Ashland agrees to sell itself to Clariant."), TARGET), None)
check("a price the filing does not state is dropped, the deal kept",
      takeovers.checked(dict(read, price_per_share=99.0), TARGET)["price_per_share"], None)
check("and a buyer it does not name, likewise",
      takeovers.checked(dict(read, buyer="Dow Inc."), TARGET)["buyer"], "")

# ---------------------------------------------------------- in words
check("the line names the buyer, the price and the total",
      takeovers.describe({"buyer": "Clariant AG", "price_per_share": 102.5, "paid_in": "cash",
                          "value_usd": 4.7e9}),
      "Agreed to be bought by Clariant AG for $102.50 a share in cash, about $4.7B in all")
check("and says only what it knows",
      takeovers.describe({"buyer": "", "price_per_share": None, "paid_in": "stock", "value_usd": None}),
      "Agreed to be bought, paid in stock")

# ---------------------------------------------------------- reading the log
conn = sqlite3.connect(":memory:")
conn.row_factory = sqlite3.Row
conn.executescript((ROOT / "data" / "migrations" / "021_filings.sql").read_text())


class Reply:
    def __init__(self, status, body):
        self.status_code, self._body = status, body
        self.text = body if isinstance(body, str) else ""

    def json(self):
        return self._body


class Sec:
    def __init__(self, pages):
        self.pages, self.asked = pages, []

    def get(self, url, headers=None, timeout=None):
        self.asked.append(url)
        if url.endswith("/index.json"):
            return Reply(200, {"directory": {"item": [{"name": "d.htm", "size": "4000"}]}})
        for key, text in self.pages.items():
            if key in url:
                return Reply(200, f"<html><body><p>{text}</p></body></html>")
        return Reply(404, "")


def log(accession: str, symbol: str, cik: str, items: str, filed: str = "2026-12-01") -> None:
    conn.execute("INSERT INTO filing_log(accession, symbol, cik, form, filed, accepted, items,"
                 " primary_doc) VALUES (?,?,?,?,?,?,?,?)",
                 (accession, symbol, cik, "8-K", filed, f"{filed}T21:00:00.000Z", items, "d.htm"))


log("0000000001-26-000001", "ASH", "1", "1.01,7.01,9.01")
log("0000000002-26-000002", "BN", "2", "1.01,9.01")
log("0000000003-26-000003", "XYZ", "3", "1.01")
log("0000000004-26-000004", "ASH", "1", "5.02", "2026-12-02")
conn.commit()
pages = {"/1/": TARGET, "/2/": BUYER, "/3/": CREDIT}
names = {"ASH": "Ashland Inc.", "BN": "Brookfield Corporation", "XYZ": "XYZ Corp."}
said: list[str] = []
sec = Sec(pages)
got = takeovers.read_new(conn, names, TODAY, notice=said.append, session=sec, sleep=lambda s: None)
check("item 1.01 filings are opened, the rest only marked",
      (got["filings"], got["opened"], got["agreements"], got["events"], got["status"]),
      (3, 3, 2, 1, "ok"))
check("the night's log names the company, the buyer and the price", said,
      ["takeovers: ASH agreed to be bought by Clariant AG at $102.50"])
kept = filings.events(conn, set(names), TODAY)
check("it is a deal on the page", [(e["symbol"], e["kind"], e["group"]) for e in kept],
      [("ASH", "to_be_acquired", "deals")])
check("nothing is opened twice",
      takeovers.read_new(conn, names, TODAY, session=Sec(pages), sleep=lambda s: None)["filings"], 0)

event = kept[0]
check("the page says it in a line", page.describe(event),
      "Agreed to be bought by Clariant AG for $102.50 a share in cash, about $4.7B in all"
      if event["detail"].get("value_usd") else
      "Agreed to be bought by Clariant AG for $102.50 a share in cash")
row = page._row(event, names, {})
check("the row carries the buyer and the price", (row["buyer"], row["price"], row["form"]),
      ("Clariant AG", 102.5, "8-K"))
check("the room is told", page.worth_posting(event), True)
check("a holder who starred it is emailed", page.worth_alerting(event), True)
check("it has its own row in the record", outcomes.record_key("to_be_acquired", event["detail"]),
      "acquired")


# ---------------------------------------------------------- the model, when there is a key
class Client:
    def __init__(self, answer):
        self.answer, self.asked = answer, 0
        self.messages = self

    def create(self, **kw):
        self.asked += 1

        class Block:
            type = "text"
            text = json.dumps(self.answer)

        class Response:
            stop_reason = "end_turn"
            content = [Block()]
        return Response()


conn.execute("DELETE FROM filing_reads")
conn.execute("DELETE FROM filing_events")
conn.commit()
answer = {"role": "target", "buyer": "Clariant AG", "price_per_share": 102.5, "paid_in": "cash",
          "value_usd": 4.7e9, "quote": "The transaction values the Company at approximately $4.7 billion."}
client = Client(answer)
got = takeovers.read_new(conn, names, TODAY, session=Sec(pages), sleep=lambda s: None, client=client)
check("the model is asked about each agreement, and its answer is checked against each filing: "
      "the quote it gave is only in the target's",
      (client.asked, got["events"]), (2, 1))
both = {e["symbol"]: e for e in filings.events(conn, set(names), TODAY)}
check("the target's total comes from the model", both["ASH"]["detail"]["value_usd"], 4.7e9)

conn.execute("DELETE FROM filing_reads")
conn.execute("DELETE FROM filing_events")
conn.commit()
client = Client(dict(answer, paid_in="not_stated"))
takeovers.read_new(conn, names, TODAY, session=Sec(pages), sleep=lambda s: None, client=client)
conn.execute("DELETE FROM filing_reads")
conn.execute("UPDATE filing_events SET posted_at = '2026-12-12 03:00:00'")
conn.commit()
client = Client(dict(answer, buyer="Clariant AG", paid_in="cash", value_usd=5.0e9))
takeovers.read_new(conn, names, TODAY, session=Sec(pages), sleep=lambda s: None, client=client)
again = [e for e in filings.events(conn, set(names), TODAY) if e["symbol"] == "ASH"]
check("and keeps that the room was told of the first",
      conn.execute("SELECT posted_at FROM filing_events WHERE kind = 'to_be_acquired'").fetchone()[0],
      "2026-12-12 03:00:00")
check("a second reading of the same filing replaces the first",
      [(e["detail"]["paid_in"], e["detail"]["value_usd"]) for e in again], [("cash", 5.0e9)])
conn.execute("DELETE FROM filing_reads")
conn.execute("DELETE FROM filing_events")
conn.commit()
client = Client(dict(answer, role="buyer"))
got = takeovers.read_new(conn, names, TODAY, session=Sec(pages), sleep=lambda s: None, client=client)
check("a model that says the filer is the buyer keeps nothing", got["events"], 0)

# ---------------------------------------------------------- the buyer's own filing
conn.execute("DELETE FROM filing_events")
conn.commit()
filings.note_event(conn, "0000000010-26-000010", "to_be_acquired", "EROK", dt.date(2026, 12, 1),
                   {"buyer": "Texas Pacific Land Corporation", "price_per_share": None,
                    "paid_in": "stock", "value_usd": 3e9})
filings.note_event(conn, "0000000011-26-000011", "to_be_acquired", "TPL", dt.date(2026, 12, 1),
                   {"buyer": "", "price_per_share": None, "paid_in": None, "value_usd": None})
filings.note_event(conn, "0000000012-26-000012", "to_be_acquired", "ASH", dt.date(2026, 11, 30),
                   {"buyer": "Clariant AG", "price_per_share": 74.0, "paid_in": "cash", "value_usd": None})
conn.commit()
heard: list[str] = []
gone = takeovers.reconcile(conn, {"EROK": "EagleRock Land, LLC", "TPL": "Texas Pacific Land Corporation",
                                  "ASH": "Ashland Inc."}, heard.append)
check("the company another row names as its buyer is set aside, the rest kept",
      (gone, sorted(r[0] for r in conn.execute(
          "SELECT symbol FROM filing_events WHERE kind = 'to_be_acquired'"))), (1, ["ASH", "EROK"]))
check("and the night's log says why", heard,
      ["takeovers: TPL set aside, it is the buyer in EROK's row"])

print()
if FAILED:
    print(f"{len(FAILED)} failed: {', '.join(FAILED)}")
    sys.exit(1)
print("all passed")
