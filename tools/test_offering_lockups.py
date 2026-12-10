"""The lock-up that comes with an offering: read from the filing's own
sentence, dated, and put with the IPO lock-ups on the list, the calendar and
the heads-up.

Run with: python tools/test_offering_lockups.py
"""
from __future__ import annotations

import datetime as dt
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from data import offerings  # noqa: E402
from publish import filings as page, supply  # noqa: E402

FAILED = []
TODAY = dt.date(2026, 12, 9)


def check(name: str, got, want) -> None:
    if got != want:
        FAILED.append(name)
        print(f"FAIL {name}\n   got  {got!r}\n   want {want!r}")
    else:
        print(f"ok   {name}")


def days(text: str):
    found = offerings.lockup(text)
    return found["days"] if found else None


OPTION = ("We have granted the underwriters an option to purchase up to 1,500,000 additional "
          "shares of common stock for a period of 30 days from the date of this prospectus supplement.")
check("the usual sentence",
      days("We, our executive officers and directors have agreed, subject to certain exceptions, not to "
           "sell or transfer any common stock for 90 days after the date of this prospectus supplement "
           "without first obtaining the written consent of the representatives."), 90)
check("a period ending so many days after",
      days("During the period ending 60 days after the date of this prospectus supplement, we will not "
           "offer, pledge, sell or otherwise dispose of any shares of our common stock."), 60)
check("spelled out with the figure in brackets",
      days("Our directors and officers have entered into lock-up agreements for a period of ninety (90) "
           "days from the date of this prospectus."), 90)
check("an IPO-length term after the final prospectus",
      days("The selling stockholders have agreed not to dispose of any shares for a period of 180 days "
           "after the date of the final prospectus supplement."), 180)
check("the underwriters' option to buy more is not a lock-up", days(OPTION), None)
check("nor is it when it sits beside one",
      days(OPTION + " We have agreed not to offer or sell any common stock for 45 days after the date of "
           "this prospectus supplement."), 45)
check("the longest term stated, when the company and its insiders differ",
      days("We have agreed not to sell any shares for 60 days after the date of this prospectus supplement. "
           "Our directors and executive officers have agreed not to sell any shares for 90 days after the "
           "date of this prospectus supplement."), 90)
check("a term with no restriction on selling in the sentence is left alone",
      days("Delivery of the shares is expected within 30 days after the date of this prospectus supplement."), None)
check("a term too short or too long to be one",
      (days("We agreed not to sell shares for 10 days after the date of this prospectus."),
       days("We agreed not to sell shares for 900 days after the date of this prospectus.")), (None, None))
check("no term, no reading", days("We are offering 5,000,000 shares of our common stock."), None)

# The shapes real prospectuses use, which the first rule could not read: the
# sentence names the underwriters, and a full stop inside a name cut it short.
REAL = ("We, our executive officers and directors and the selling stockholders have agreed that, for a "
        "period of 60 days from the date of this prospectus supplement, we and they will not, without the "
        "prior written consent of Goldman Sachs & Co. LLC and J.P. Morgan Securities LLC, dispose of or "
        "hedge any shares or any securities convertible into or exchangeable for our common stock.")
check("a term in a sentence that names the underwriters", days(REAL), 60)
check("and with the option described just before it",
      days("The underwriters have an option to purchase up to 435,000 additional shares from us, exercisable "
           "for 30 days from the date of this prospectus supplement. No Sales of Similar Securities. " + REAL), 60)
check("the restricted period, named",
      days("Each of our directors and officers has entered into a lock-up agreement with Morgan Stanley & Co. "
           "LLC. The restrictions apply during the period ending 45 days after the date of this prospectus "
           "supplement (the \"restricted period\")."), 45)
check("a named lock-up period with no prospectus date in the sentence",
      days("BofA Securities, Inc. may release any of the securities subject to these agreements at any time "
           "during the 90-day lock-up period."), 90)
check("counted from the underwriting agreement",
      days("The Company has agreed with Jefferies LLC that it will not issue or sell any Common Shares for a "
           "period of 75 days from the date of the underwriting agreement."), 75)
check("an option alone, in the same real shape, is still not one",
      days("We have granted the underwriters an option, exercisable for 30 days from the date of this "
           "prospectus supplement, to purchase up to 1,125,000 additional shares from us at the public "
           "offering price, less the underwriting discount. Goldman Sachs & Co. LLC is acting as the "
           "representative."), None)
check("a refusal that is not about selling is not a lock-up",
      days("We will not receive any proceeds from the sale. Settlement is expected within 30 days from the "
           "date of this prospectus supplement."), None)
check("the quote is the passage around the term",
      "60 days from the date of this prospectus supplement" in offerings.lockup(REAL)["quote"], True)
check("a miss shows the passage that looked most like a term",
      "30 days" in offerings.lockup_miss("Delivery of the shares is expected within 30 days after the date "
                                         "of this prospectus supplement."), True)
check("and nothing when the document has none", offerings.lockup_miss("We are offering shares."), "")
check("the passage is kept as the quote",
      "agreed not to sell any shares for 60 days" in offerings.lockup(
          "Intro. We have agreed not to sell any shares for 60 days after the date of this "
          "prospectus supplement. Outro.")["quote"], True)


def offering(symbol, filed, lockup_days=None, **more):
    detail = {"security": "common_equity", "how": "underwritten", "seller": "company",
              "preliminary": False, "amount": 3e8, "shares": 1e7, "price": 30.0, "form": "424B5"}
    if lockup_days:
        detail.update({"lockup_days": lockup_days, "lockup_quote": "We have agreed not to sell."})
    detail.update(more)
    return {"symbol": symbol, "filed": filed, "accepted": filed + "T17:00:00", "kind": "offering",
            "group": "offerings", "detail": detail, "quote": "We are offering shares.",
            "url": "https://sec.example/x", "read_by": "pattern", "accession": f"a-{symbol}-{filed}",
            "key": "offering"}


events = [offering("NEAR", "2026-10-05", 90),      # ends Jan 3: inside the list's window
          offering("NEAR", "2026-10-06", 90),      # the same sale filed again a day later
          offering("FAR", "2026-12-01", 180),      # ends May 30: too far for the list, on the calendar
          offering("DONE", "2026-08-28", 90),      # ended Nov 26: just past
          offering("GONE", "2026-03-01", 60),      # ended long ago
          offering("NONE", "2026-12-01")]          # no term read
UNIVERSE = {"NEAR", "FAR", "DONE", "GONE", "NONE", "IPOC"}
rows = page.offering_lockups(events, {"NEAR": "Near Inc"}, UNIVERSE, TODAY)
check("the ones near their end, and the one just past",
      [(r["symbol"], r["effective"], r["days_left"]) for r in rows],
      [("FAR", "2027-05-30", 172), ("NEAR", "2027-01-04", 26), ("DONE", "2026-11-26", -13)][1:])
check("said in the filing's terms, from the later of the two filings",
      rows[0]["what"], "The lock-up from its Oct 6 offering ends about Jan 4, 90 days after it, "
                       "by the filing's own terms")
both = page.lockup_rows(events, {"IPOC": dt.date(2026, 7, 1)}, None, {}, UNIVERSE, TODAY)
check("with the IPO lock-ups in one list, soonest first, the past ones after",
      [(r["symbol"], r.get("after")) for r in both],
      [("IPOC", None), ("NEAR", "offering"), ("DONE", "offering")])

built, blocks = page.build(events, {}, UNIVERSE, TODAY, listed={"IPOC": dt.date(2026, 7, 1)})
check("the Lock-ups list carries them", built["counts"]["lockups"], 3)
row = next(r for r in built["lists"]["offerings"]["rows"] if r["symbol"] == "FAR")
check("and the offering's own row says how long the sellers are held",
      (row["lockup_days"], row["lockup_ends"]), (180, "2027-05-30"))
check("an offering with no term read says nothing of one",
      "lockup_days" in next(r for r in built["lists"]["offerings"]["rows"] if r["symbol"] == "NONE"), False)

ahead = supply.lockup_events({"IPOC": dt.date(2026, 7, 1)}, None, UNIVERSE, TODAY, events)
check("the calendar has every one still ahead, however far",
      sorted((e["ticker"], e["date"], e["confirmed"]) for e in ahead),
      [("FAR", "2027-05-30", "confirmed"), ("IPOC", "2026-12-28", "tentative"),
       ("NEAR", "2027-01-04", "confirmed")])
check("and says the underwriters can let holders out early",
      "release holders sooner" in next(e for e in ahead if e["ticker"] == "FAR")["details"], True)

# ------------------------------------------------- the readers, whole
import json      # noqa: E402
import os        # noqa: E402
import sqlite3   # noqa: E402

from data import filings  # noqa: E402

os.environ.pop("ANTHROPIC_API_KEY", None)
os.environ.pop("FILINGS_BACKFILL_DAYS", None)
COVER = ("PROSPECTUS SUPPLEMENT\n(To Prospectus dated March 1, 2026)\n5,000,000 Shares\nCommon Stock\n"
         "We are offering 5,000,000 shares of our common stock.\n"
         "Public offering price $30.00 per share\n")
BODY = ("UNDERWRITING\nWe have granted the underwriters an option to purchase up to 750,000 additional "
        "shares for a period of 30 days from the date of this prospectus supplement. We, our executive "
        "officers and directors have agreed not to sell or transfer any common stock for 90 days after "
        "the date of this prospectus supplement without the consent of the representatives.\n")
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
        name = url.rsplit("/", 1)[1]
        if name == "index.json":
            folder = url.rsplit("/", 2)[1]
            doc = next(d for key, d in self.pages["folders"].items() if folder.endswith(key))
            return Reply(200, {"directory": {"item": [{"name": doc, "size": "9000"}]}})
        if name in self.pages:
            return Reply(200, "<html><body><p>" + self.pages[name].replace("\n", "</p><p>") + "</p></body></html>")
        return Reply(404, "")


def log(accession, symbol, primary):
    conn.execute("INSERT INTO filing_log(accession, symbol, cik, form, filed, accepted, items, primary_doc)"
                 " VALUES (?, ?, 'CIK0000000011', '424B5', '2026-12-08', '2026-12-08T20:00:00.000Z', '', ?)",
                 (accession, symbol, primary))


log("0000000011-26-000001", "AAA", "new.htm")
sec = Sec({"folders": {"0001": "new.htm", "0002": "old.htm"}, "new.htm": COVER + BODY, "old.htm": COVER + BODY})
got = offerings.read_new(conn, {"AAA": "A Co"}, TODAY, session=sec, sleep=lambda s: None)
detail = json.loads(conn.execute("SELECT detail FROM filing_events").fetchone()[0])
check("a priced offering is kept with its lock-up, from one reading",
      (got["events"], detail.get("lockup_days"), "not to sell" in detail.get("lockup_quote", "")), (1, 90, True))
check("and is not opened a second time for it",
      offerings.read_lockups(conn, TODAY, session=Sec({"folders": {}}), sleep=lambda s: None)["filings"], 0)

# An offering kept before the lock-up was looked for: no term in its detail.
log("0000000011-26-000002", "BBB", "old.htm")
conn.execute("INSERT INTO filing_reads(accession, reader, read_at) VALUES ('0000000011-26-000002', 'offerings', 'x')")
conn.execute("INSERT INTO filing_events(accession, kind, symbol, filed, accepted, detail, quote, url, read_by)"
             " VALUES ('0000000011-26-000002', 'offering', 'BBB', '2026-12-08', '2026-12-08T20:00:00.000Z', ?, 'q', 'u', 'pattern')",
             (json.dumps({"security": "common_equity", "how": "underwritten", "seller": "company",
                          "preliminary": False, "amount": 1.5e8, "form": "424B5"}),))
back = offerings.read_lockups(conn, TODAY, session=sec, sleep=lambda s: None)
old = json.loads(conn.execute("SELECT detail FROM filing_events WHERE symbol = 'BBB'").fetchone()[0])
check("it is reopened once and its term filled in",
      (back["filings"], back["opened"], back["found"], old.get("lockup_days"), old["amount"]), (1, 1, 1, 90, 1.5e8))
check("and never again",
      offerings.read_lockups(conn, TODAY, session=Sec({"folders": {}}), sleep=lambda s: None)["filings"], 0)
listed = filings.events(conn, {"AAA", "BBB"}, TODAY)
check("both come back with the term for the page",
      sorted((e["symbol"], e["detail"].get("lockup_days")) for e in listed), [("AAA", 90), ("BBB", 90)])

print()
if FAILED:
    print(f"{len(FAILED)} failed: {', '.join(FAILED)}")
    sys.exit(1)
print("all passed")
