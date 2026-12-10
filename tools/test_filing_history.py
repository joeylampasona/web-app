"""A catch-up run reads further back, tells nobody, and a stock's page keeps
its history after the lists have moved on.

Run with: python tools/test_filing_history.py
"""
from __future__ import annotations

import datetime as dt
import os
import pathlib
import sqlite3
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.pop("ANTHROPIC_API_KEY", None)
os.environ.pop("FILINGS_BACKFILL_DAYS", None)

from data import buybacks, filings  # noqa: E402
from publish import buybacks as buyback_page, filings as page  # noqa: E402

FAILED = []
TODAY = dt.date(2026, 12, 9)


def check(name: str, got, want) -> None:
    if got != want:
        FAILED.append(name)
        print(f"FAIL {name}\n   got  {got!r}\n   want {want!r}")
    else:
        print(f"ok   {name}")


# ---------------------------------------------------------- the window
check("a night reads five days back", (filings.window(), filings.catching_up()), (5, False))
check("and a reader has its own budget", filings.budget(240), 240)
os.environ["FILINGS_BACKFILL_DAYS"] = "120"
check("a catch-up reads as far as it is told", (filings.window(), filings.catching_up()), (120, True))
check("with more time for each reader", filings.budget(240), 1440.0)
check("and most for the one with the most to open", filings.budget(420, catch_up=20.0), 8400.0)
os.environ["FILINGS_BACKFILL_DAYS"] = "99999"
check("but never further than a year or so", filings.window(), filings.BACKFILL_MAX_DAYS)
os.environ["FILINGS_BACKFILL_DAYS"] = "soon"
check("nonsense is a normal night", filings.window(), 5)
os.environ["FILINGS_BACKFILL_DAYS"] = "120"
real = filings._STARTED
filings._STARTED = real - filings.BACKFILL_MINUTES * 60 - 1
check("past the run's deadline nobody gets another second", filings.budget(240), 0.0)
filings._STARTED = real

RECENT = {"form": ["8-K", "8-K", "10-Q", "8-K"],
          "filingDate": ["2026-12-08", "2026-10-01", "2026-11-01", "2026-06-01"],
          "accessionNumber": ["a1", "a2", "a3", "a4"],
          "acceptanceDateTime": ["2026-12-08T16:05:00", "2026-10-01T16:05:00", "", "2026-06-01T16:05:00"],
          "items": ["8.01", "8.01", "", "8.01"], "primaryDocument": ["a.htm", "b.htm", "c.htm", "d.htm"]}
check("a catch-up lists filings from months back, inside its window",
      [f["accession"] for f in filings.listed(RECENT, TODAY)], ["a1", "a2"])
os.environ.pop("FILINGS_BACKFILL_DAYS")
check("a night lists the last few days", [f["accession"] for f in filings.listed(RECENT, TODAY)], ["a1"])

conn = sqlite3.connect(":memory:")
conn.row_factory = sqlite3.Row
for name in ("020_buybacks.sql", "021_filings.sql", "022_filing_alerts.sql"):
    conn.executescript((ROOT / "data" / "migrations" / name).read_text())


def log(accession, symbol, filed, form="8-K", items="4.02"):
    conn.execute("INSERT INTO filing_log(accession, symbol, cik, form, filed, accepted, items, primary_doc)"
                 " VALUES (?,?,?,?,?,?,?,?)",
                 (accession, symbol, "1", form, filed, filed + "T16:05:00", items, "doc.htm"))


log("old-1", "AAA", "2026-09-15")
log("new-1", "AAA", "2026-12-08")
os.environ["FILINGS_BACKFILL_DAYS"] = "120"
got = filings.flag_new(conn, TODAY)
check("a catch-up turns the old filing into an event too", got["events"], 2)
os.environ.pop("FILINGS_BACKFILL_DAYS")
check("the room is told only about the last few days",
      [e["accession"] for e in filings.unposted(conn, TODAY)], ["new-1"])
check("and so are the people who starred it",
      [e["accession"] for e in filings.unalerted(conn, TODAY)], ["new-1"])
check("nothing is read twice on the night after", filings.flag_new(conn, TODAY)["events"], 0)

# ------------------------------------------------- history on the page
log("ancient", "AAA", "2025-03-01")
os.environ["FILINGS_BACKFILL_DAYS"] = "400"
conn.execute("UPDATE filing_log SET filed = '2025-12-20', accepted = '2025-12-20T16:05:00'"
             " WHERE accession = 'ancient'")
filings.flag_new(conn, TODAY)
os.environ.pop("FILINGS_BACKFILL_DAYS")
events = filings.events(conn, {"AAA"}, TODAY, days=page.HISTORY_DAYS)
check("everything on file is loaded", sorted(e["filed"] for e in events),
      ["2025-12-20", "2026-09-15", "2026-12-08"])
built, blocks = page.build(events, {"AAA": "Aaa Corp"}, {"AAA"}, TODAY)
check("the list is the last 120 days", [r["filed"] for r in built["lists"]["flags"]["rows"]],
      ["2026-12-08", "2026-09-15"])
check("the stock's own page keeps the year-old one as well",
      [r["filed"] for r in blocks["AAA"]], ["2026-12-08", "2026-09-15", "2025-12-20"])
check("and the count is the list's, not the history's", built["counts"]["flags"], 2)
check("an old filing lines nothing up today",
      page.signals_by_symbol([e for e in events if e["filed"] < "2026-10-01"],
                             {"AAA": "Aaa Corp"}, {"AAA"}, TODAY), {})
many = [dict(events[0], filed=(dt.date(2025, 1, 1) + dt.timedelta(days=i)).isoformat(),
             accession=f"m{i}") for i in range(200)]
check("a long history is cut to the newest rows",
      len(page.build(many, {}, {"AAA"}, TODAY)[1]["AAA"]), page.BLOCK_ROWS)

# The buyback announced two years ago is still on the company's page.
conn.execute("INSERT INTO buyback_events(accession, symbol, filed, accepted, kind, amount, total,"
             " shares, expires, quote, url, read_by) VALUES"
             " ('b-old', 'MU', '2024-11-20', '2024-11-20T16:05:00', 'new', 5e9, NULL, NULL, NULL, 'q', 'u', 'pattern'),"
             " ('b-new', 'MU', '2026-12-09', '2026-12-09T16:05:00', 'increase', 2e9, NULL, NULL, NULL, 'q', 'u', 'pattern')")
held = buybacks.events(conn, {"MU"}, TODAY, days=page.HISTORY_DAYS)
check("both announcements are loaded", [e["filed"] for e in held], ["2026-12-09", "2024-11-20"])
whole, stock = buyback_page.build({}, held, {"MU": 1e11}, {"MU": "Micron"}, {"MU"}, {}, {}, TODAY)
check("the Announced list is the recent one",
      [r["filed"] for r in whole["lists"]["announced"]["rows"]], ["2026-12-09"])
check("the company's own page has the programme from two years back too",
      [a["filed"] for a in stock["MU"]["announced"]], ["2026-12-09", "2024-11-20"])

# ---------------------------------------------- a story already over
import json  # noqa: E402


def officer(accession, symbol, key, person, quote, role="CEO"):
    conn.execute("INSERT INTO filing_events(accession, kind, symbol, filed, accepted, detail, quote, url, read_by)"
                 " VALUES (?, ?, ?, '2026-12-09', '2026-12-09T16:05:00', ?, ?, 'u', 'model')",
                 (accession, key, symbol, json.dumps({"role": role, "person": person}), quote))


# The filing the first real night misread: a pay filing recounting November.
officer("nv", "NVDA", "departure", "Jen-Hsun Huang",
        "Jen-Hsun Huang, the Company's President and Chief Executive Officer, resigned on November 11, 2026.")
officer("nv", "NVDA", "appointment:1", "Colette M. Kress",
        "during her tenure as the Company's Interim Chief Executive Officer in November 2026")
officer("nv", "NVDA", "appointment:2", "Jen-Hsun Huang",
        "After Mr. Huang's reinstatement as the Company's President and Chief Executive Officer, the Committee determined", "President")
# An ordinary handover: one out, another in.
officer("co", "CORT", "departure", "Atabak Mokari", "Mr. Mokari will step down as Chief Financial Officer.", "CFO")
officer("co", "CORT", "appointment", "Joshua M. Murray", "The Board appointed Mr. Murray as Chief Financial Officer.", "CFO")
# The same person out and back in one filing, with no such word used.
officer("bk", "BACK", "departure", "Pat Lee", "Pat Lee stepped down as Chief Executive Officer on October 1.")
officer("bk", "BACK", "appointment", "pat  lee", "The Board has appointed Pat Lee as Chief Executive Officer.")
check("a filing that recounts a change since reversed is set aside, and a handover is not",
      filings.undone(conn), {"nv", "bk"})
names = {"NVDA", "CORT", "BACK", "AAA"}
check("so the page says nothing of a chief executive leaving who has not",
      sorted({e["symbol"] for e in filings.events(conn, names, TODAY) if e["group"] == "executives"}), ["CORT"])
check("nor does the room hear it",
      sorted({e["symbol"] for e in filings.unposted(conn, TODAY) if e["kind"] in ("departure", "appointment")}),
      ["CORT"])
check("nor anyone who starred the stock",
      sorted({e["symbol"] for e in filings.unalerted(conn, TODAY) if e["kind"] in ("departure", "appointment")}),
      ["CORT"])

print()
if FAILED:
    print(f"{len(FAILED)} failed: {', '.join(FAILED)}")
    sys.exit(1)
print("all passed")
