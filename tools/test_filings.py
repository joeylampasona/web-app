"""Recent filings: the sweep, flags by item number, and senior changes.

Run with: python tools/test_filings.py
"""
from __future__ import annotations

import datetime as dt
import os
import pathlib
import sqlite3
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.pop("ANTHROPIC_API_KEY", None)          # the rule, not the model

from data import edgar, filings  # noqa: E402
from publish import filings as page, gated  # noqa: E402

FAILED = []
TODAY = dt.date(2026, 12, 9)
# The sweep stands down on the demo data; here it is being asked to run.
_get = filings.settings.get
filings.settings.get = lambda key, default=None: "polygon" if key == "data.provider" else _get(key, default)


def check(name: str, got, want) -> None:
    if got != want:
        FAILED.append(name)
        print(f"FAIL {name}\n   got  {got!r}\n   want {want!r}")
    else:
        print(f"ok   {name}")


# ------------------------------------------------------------------ the sweep
RECENT = {"form": ["8-K", "4", "SCHEDULE 13G", "8-K", "424B5", "8-K", "10-Q"],
          "filingDate": ["2026-12-08", "2026-12-08", "2026-12-07", "2026-11-20", "2026-12-05",
                         "2026-12-09", "2026-12-08"],
          "items": ["4.02,9.01", "", "", "8.01", "", "5.02,9.01", ""],
          "accessionNumber": ["a-1", "a-2", "a-3", "a-4", "a-5", "a-6", "a-7"],
          "acceptanceDateTime": ["2026-12-08T12:00:00.000Z", "", "2026-12-07T10:00:00.000Z", "",
                                 "2026-12-05T09:00:00.000Z", "2026-12-09T08:00:00.000Z", ""],
          "primaryDocument": ["one.htm", "f4.xml", "primary_doc.xml", "old.htm", "p.htm", "ceo.htm", "q.htm"]}
check("the forms a reader could want, newest first, no older than the lookback",
      [(f["accession"], f["form"]) for f in filings.listed(RECENT, TODAY)],
      [("a-6", "8-K"), ("a-1", "8-K"), ("a-3", "SCHEDULE 13G"), ("a-5", "424B5")])

conn = sqlite3.connect(":memory:")
conn.row_factory = sqlite3.Row
conn.executescript((ROOT / "data" / "migrations" / "021_filings.sql").read_text())
conn.execute("CREATE TABLE source_health (k TEXT)")


class Reply:
    def __init__(self, status, body):
        self.status_code, self._body = status, body
        self.text = body if isinstance(body, str) else ""

    def json(self):
        return self._body


CEO_OUT = ("Item 5.02. On December 8, 2026, Jane Doe notified the Board of her decision to resign as "
           "Chief Executive Officer of the Company, effective December 31, 2026. The Board has "
           "appointed John Roe, the Company's Chief Operating Officer, as interim Chief Executive "
           "Officer effective January 1, 2027.")


class Sec:
    def __init__(self, refuse=False):
        self.asked, self.refuse = [], refuse

    def get(self, url, headers=None, timeout=None):
        self.asked.append(url)
        if self.refuse:
            return Reply(429, {})
        if "/submissions/" in url:
            # The restatement is BBB's; everything else in the list is AAA's.
            mine = [0] if "0000000022" in url else list(range(1, 7))
            return Reply(200, {"filings": {"recent": {k: [v[i] for i in mine] for k, v in RECENT.items()}}})
        if url.endswith("/index.json"):
            return Reply(200, {"directory": {"item": [
                {"name": "ceo.htm", "size": "4000"}, {"name": "ex99-1.htm", "size": "9000"}]}})
        if url.endswith("/ceo.htm"):
            return Reply(200, f"<html><body><p>{CEO_OUT}</p></body></html>")
        return Reply(404, "")


edgar._CIK_CACHE = {"AAA": "CIK0000000011", "BBB": "CIK0000000022"}
sec = Sec()
got = filings.sweep(conn, ["AAA", "BBB", "NOCIK"], TODAY, session=sec, sleep=lambda s: None)
check("each company with a CIK is asked once and its filings logged once",
      (got["asked"], got["logged"], got["remaining"], got["status"]), (2, 4, 0, "ok"))
check("the log holds what was listed",
      [r["form"] for r in conn.execute("SELECT form FROM filing_log ORDER BY accepted DESC")],
      ["8-K", "8-K", "SCHEDULE 13G", "424B5"])
sec = Sec()
again = filings.sweep(conn, ["AAA", "BBB", "NOCIK"], TODAY, session=sec, sleep=lambda s: None)
check("nobody is asked twice in a day", (again["asked"], len(sec.asked)), (0, 0))
tomorrow = filings.sweep(conn, ["AAA"], TODAY + dt.timedelta(days=1), session=Sec(), sleep=lambda s: None)
check("asked again the next day, and nothing logged twice", (tomorrow["asked"], tomorrow["logged"]), (1, 0))

clock = iter([0, 0, 1000, 1000, 1000]).__next__
late = filings.sweep(conn, ["AAA", "BBB"], TODAY + dt.timedelta(days=2), session=Sec(),
                     sleep=lambda s: None, clock=clock, budget_seconds=10)
check("the clock stops it, and what is left is counted", (late["asked"], late["remaining"]), (1, 1))

conn2 = sqlite3.connect(":memory:")
conn2.row_factory = sqlite3.Row
conn2.executescript((ROOT / "data" / "migrations" / "021_filings.sql").read_text())
edgar._CIK_CACHE.update({f"S{i}": f"CIK{i:010d}" for i in range(100, 130)})
down = filings.sweep(conn2, [f"S{i}" for i in range(100, 130)], TODAY, session=Sec(refuse=True),
                     sleep=lambda s: None)
check("SEC refusing everyone is down, not thirty companies with no filings",
      (down["status"], down["asked"]), ("down", 0))

# -------------------------------------------------- flags by item number
check("an item is a kind", filings.item_kinds("4.02,9.01"), ["restatement"])
check("several items, several kinds, in a fixed order",
      filings.item_kinds("2.05, 4.01,3.01"), ["auditor", "delisting", "restructuring"])
check("results and exhibits are not flags", filings.item_kinds("2.02,9.01"), [])
flagged = filings.flag_new(conn, TODAY)
check("the logged 8-Ks are flagged without a request", (flagged["filings"], flagged["events"]), (2, 1))
check("and not flagged twice", filings.flag_new(conn, TODAY)["events"], 0)
row = conn.execute("SELECT * FROM filing_events").fetchone()
check("the event names its filing's own page",
      (row["kind"], row["symbol"], row["read_by"], row["url"]),
      ("restatement", "BBB", "item", "https://www.sec.gov/Archives/edgar/data/22/a1/a-1-index.htm"))

# ------------------------------------------------------- senior changes
found = filings.executives_by_pattern(CEO_OUT)
check("the rule finds the chief executive leaving and one arriving",
      sorted((c["kind"], c["role"]) for c in found), [("appointment", "CEO"), ("departure", "CEO")])
check("a director joining a committee is nothing",
      filings.executives_by_pattern("The Board appointed Ann Poe to the Audit Committee."), [])
check("a sentence that says both is left alone",
      filings.executives_by_pattern("Jane Doe resigned as Chief Financial Officer and John Roe was appointed."), [])

model_says = [
    {"kind": "departure", "role": "CEO", "person": "Jane Doe", "effective": "2026-12-31",
     "reason": "resigned", "read_by": "model",
     "quote": "On December 8, 2026, Jane Doe notified the Board of her decision to resign as "
              "Chief Executive Officer of the Company, effective December 31, 2026."},
    {"kind": "appointment", "role": "CEO", "person": "John Roe", "effective": "2027-01-01",
     "reason": "interim", "read_by": "model",
     "quote": "The Board has appointed John Roe, the Company's Chief Operating Officer, as interim "
              "Chief Executive Officer effective January 1, 2027."},
    {"kind": "departure", "role": "Other", "person": "Ann Poe", "effective": None,
     "reason": "resigned", "quote": "x", "read_by": "model"},
    {"kind": "departure", "role": "CFO", "person": "Sam Low", "effective": None, "reason": "resigned",
     "quote": "Sam Low has resigned as Chief Financial Officer.", "read_by": "model"},
]
kept = filings.checked_executives(model_says, CEO_OUT)
check("kept: a listed office and a quote that is in the filing",
      [(c["kind"], c["role"], c["person"], c["effective"], c["reason"]) for c in kept],
      [("departure", "CEO", "Jane Doe", "2026-12-31", "resigned"),
       ("appointment", "CEO", "John Roe", "2027-01-01", "interim")])
check("a name the filing does not contain is dropped, the change kept",
      filings.checked_executives([dict(model_says[0], person="Somebody Else")], CEO_OUT)[0]["person"], "")

sec = Sec()
read = filings.read_executives(conn, {"AAA": "A Co", "BBB": "B Co"}, TODAY, session=sec, sleep=lambda s: None)
check("only the filings under 5.02 are opened", (read["filings"], read["opened"], read["status"]), (1, 1, "ok"))
check("and the exhibit is left: the item is in the 8-K itself",
      [u.rsplit("/", 1)[1] for u in sec.asked], ["index.json", "ceo.htm"])
check("a departure and an appointment from one filing are two events", read["events"], 2)
check("not opened again", filings.read_executives(conn, {}, TODAY, session=Sec(), sleep=lambda s: None)["filings"], 0)

# -------------------------------------------------------------------- the page
events = filings.events(conn, ["AAA", "BBB"], TODAY)
check("events carry their list", sorted({(e["kind"], e["group"]) for e in events}),
      [("appointment", "executives"), ("departure", "executives"), ("restatement", "flags")])
whole, blocks = page.build(events, {"AAA": "A Co", "BBB": "B Co"}, {"AAA", "BBB"}, TODAY)
check("every list, counted",
      {k: whole["counts"][k] for k in ("flags", "executives", "restructuring", "offerings", "stakes", "week")},
      {"flags": 1, "executives": 2, "restructuring": 0, "offerings": 0, "stakes": 0, "week": 3})
check("and every list is there, empty or not", sorted(whole["lists"]), sorted(page.LISTS))
check("a flag in words", whole["lists"]["flags"]["rows"][0]["what"],
      "Says financial statements it has filed can no longer be relied on")
check("a change by rule has no name, and says so plainly",
      sorted(r["what"] for r in whole["lists"]["executives"]["rows"]),
      ["A new chief executive named", "Its chief executive is leaving"])
check("a change with a name and a reason",
      page.describe({"kind": "departure", "detail": {"role": "CFO", "person": "Sam Low", "reason": "retired"}}),
      "Sam Low is leaving as chief financial officer (retiring)")
check("an interim appointment",
      page.describe({"kind": "appointment", "detail": {"role": "CEO", "person": "John Roe", "reason": "interim"}}),
      "John Roe named chief executive (interim)")
check("each stock has its own", sorted(blocks), ["AAA", "BBB"])
check("nothing outside the universe", page.build(events, {}, {"ZZZ"}, TODAY)[1], {})

many = dict(whole, lists={k: {"total": 9, "rows": [{"symbol": f"S{i}"} for i in range(9)]} for k in whole["lists"]})
public, kept_whole = gated.split_filings(many)
check("the public file is the first rows of each list, and none of the one that names who is on a screen",
      {k: len(v["rows"]) for k, v in public["lists"].items()},
      {k: 0 if k == "setups" else gated.FREE_FILING_ROWS for k in many["lists"]})
check("which still says how many there are", public["lists"]["setups"]["total"], 9)
check("and is marked a sample", (public["gated"], public["lists"]["flags"]["total"]), (True, 9))
pub, doc = gated.split_stock({"symbol": "BBB", "filings": blocks["BBB"]}, set(), TODAY)
check("a stock's filings are in its paid half", ("filings" in pub, pub["filings_gated"], "filings" in doc.payload),
      (False, True, True))

waiting = filings.unposted(conn, TODAY)
check("the room hears the flag and the chief executive, in that order",
      page.message([e for e in waiting if page.worth_posting(e)], {"AAA": "A Co", "BBB": "B Co"}, "https://thetape.cc"),
      "**Filings worth knowing**\n"
      "- **BBB** B Co: Says financial statements it has filed can no longer be relied on · filed 2026-12-08\n"
      "- **AAA** A Co: Its chief executive is leaving · filed 2026-12-09\n"
      "- **AAA** A Co: A new chief executive named · filed 2026-12-09\n"
      "<https://thetape.cc/stocks/flows/filings>")
busy = page.message([dict(waiting[0], symbol=f"S{i}") for i in range(60)], {}, "https://thetape.cc")
check("a busy night is cut at a bullet and keeps its link",
      (len(busy) < 1900, busy.endswith("<https://thetape.cc/stocks/flows/filings>"),
       " more on the page" in busy.splitlines()[-2]), (True, True, True))
check("a write-down is on the page, not in the room",
      page.worth_posting({"kind": "impairment", "detail": {}}), False)
check("nor is a new chief operating officer",
      page.worth_posting({"kind": "appointment", "detail": {"role": "COO"}}), False)
filings.mark_posted(conn, [(e["accession"], e["key"]) for e in waiting])
check("told once", filings.unposted(conn, TODAY), [])

# ------------------------------------------- what the first real night showed
check("a retirement the filing calls previously announced is not tonight's news",
      filings.sound("departure", {"role": "CEO"},
                    "These increases reflect the expansion of duties in advance of the previously announced "
                    "retirement of the Corporation's Chief Executive Officer, Mark K. Hardwick."), False)
check("a resignation announced in this filing is",
      filings.sound("departure", {"role": "President"},
                    "In connection with this appointment, Joseph Dominguez will resign as President."), True)
check("shares registered for some later exchange, with no size and no sale, are not an offering",
      filings.sound("offering", {"how": "other", "amount": None, "shares": None, "preliminary": False}, "x"), False)
check("a launch with no size yet still is, and so is a programme",
      (filings.sound("offering", {"how": "underwritten", "preliminary": True}, "x"),
       filings.sound("offering", {"how": "atm"}, "x")), (True, True))
check("a notice of an insider sale under $5M is kept on file and not shown",
      (filings.sound("planned_sale", {"value": 3_000_000}, ""),
       filings.sound("planned_sale", {"value": 5_000_000}, ""),
       filings.sound("planned_sale", {}, "")), (False, True, False))

print()
if FAILED:
    print(f"{len(FAILED)} failed: {', '.join(FAILED)}")
    sys.exit(1)
print("all passed")
