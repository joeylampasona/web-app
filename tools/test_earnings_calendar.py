"""Earnings dates from Finnhub's calendar, with Yahoo behind it.

Run with: python tools/test_earnings_calendar.py
"""
from __future__ import annotations

import datetime as dt
import os
import pathlib
import sqlite3
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from catalysts import finnhub, yf  # noqa: E402

FAILED = []
TODAY = dt.date(2026, 12, 9)


def check(name: str, got, want) -> None:
    if got != want:
        FAILED.append(name)
        print(f"FAIL {name}\n   got  {got!r}\n   want {want!r}")
    else:
        print(f"ok   {name}")


PAYLOAD = {"earningsCalendar": [
    {"symbol": "MU", "date": "2026-12-16", "hour": "amc", "epsActual": None, "epsEstimate": 3.1},
    {"symbol": "ORCL", "date": "2026-12-08", "hour": "amc", "epsActual": 1.64, "epsEstimate": 1.6},
    {"symbol": "LATE", "date": "2026-12-07", "epsActual": None, "epsEstimate": 0.4},
    {"symbol": "ODD", "date": "2026-12-20", "epsActual": 9.9, "epsEstimate": 1.0},
    {"symbol": "OUT", "date": "2027-06-01", "epsActual": None},
    {"symbol": "", "date": "2026-12-16"},
    {"symbol": "BAD", "date": "soon"},
]}
rows = finnhub.parse_range(PAYLOAD, dt.date(2026, 12, 1), dt.date(2026, 12, 31), TODAY)
check("the readable rows inside the span", sorted(rows), ["LATE", "MU", "ODD", "ORCL"])
check("a date ahead is an expectation, not a report",
      (rows["MU"][0]["reported"], rows["MU"][0]["eps"], rows["MU"][0]["estimate"]), (False, None, 3.1))
check("a day that has come, with a figure, is reported",
      (rows["ORCL"][0]["reported"], rows["ORCL"][0]["eps"]), (True, 1.64))
check("a day that has come with no figure yet is not", rows["LATE"][0]["reported"], False)
check("a figure on a day that has not come is not believed",
      (rows["ODD"][0]["reported"], rows["ODD"][0]["eps"]), (False, None))


class Reply:
    def __init__(self, status, payload=None):
        self.status_code, self._payload = status, payload or {}

    def json(self):
        return self._payload


asked: list[tuple[str, str]] = []
replies: list = []


def fake_get(url, params=None, headers=None, timeout=None):
    asked.append((params["from"], params["to"]))
    assert "X-Finnhub-Token" in headers and "token" not in url
    reply = replies.pop(0) if replies else Reply(200, {"earningsCalendar": []})
    if isinstance(reply, Exception):
        raise reply
    return reply


finnhub.requests.get = fake_get
os.environ.pop("FINNHUB_API_KEY", None)
found, tally = finnhub.dates_between(TODAY, TODAY + dt.timedelta(days=20), TODAY, sleep=lambda s: None)
check("without a key nothing is asked", (found, tally["status"], asked), ({}, "no key", []))

os.environ["FINNHUB_API_KEY"] = "test-key"
replies[:] = [Reply(200, PAYLOAD)]
found, tally = finnhub.dates_between(dt.date(2026, 12, 1), dt.date(2026, 12, 20), TODAY,
                                     sleep=lambda s: None)
check("a week a request, end to end with no day asked twice",
      asked, [("2026-12-01", "2026-12-07"), ("2026-12-08", "2026-12-14"), ("2026-12-15", "2026-12-20")])
check("each request keeps only its own week", (sorted(found), tally["answered"], tally["status"]),
      (["LATE"], 3, "ok"))

asked.clear()
replies[:] = [Reply(200, PAYLOAD), Reply(429)]
found, tally = finnhub.dates_between(dt.date(2026, 12, 1), dt.date(2026, 12, 31), TODAY,
                                     sleep=lambda s: None)
check("a refusal stops the asking and keeps what came before",
      (len(asked), sorted(found), tally["status"]), (2, ["LATE"], "stopped at 2026-12-08: HTTP 429"))
replies[:] = [finnhub.requests.ConnectionError("down")]
check("so does a dropped connection",
      finnhub.dates_between(TODAY, TODAY, TODAY, sleep=lambda s: None)[1]["status"],
      "stopped at 2026-12-09: ConnectionError")

conn = sqlite3.connect(":memory:")
conn.row_factory = sqlite3.Row
for name in ("008_earnings_cache.sql", "018_eps_record.sql", "024_earnings_source.sql"):
    conn.executescript((ROOT / "data" / "migrations" / name).read_text())
old = "2026-11-01T00:00:00+00:00"
conn.executemany(
    "INSERT INTO earnings_dates(symbol, date, confirmed, fetched_at, eps, estimate) VALUES (?,?,?,?,?,?)",
    [("MU", "2026-12-18", "tentative", old, None, None),      # Yahoo's guess at the same report
     ("MU", "2026-09-24", "confirmed", old, 2.9, 2.8),        # last quarter, reported
     ("MU", "2027-03-25", "tentative", old, None, None),      # the quarter after: another report
     ("ORCL", "2026-09-10", "confirmed", old, 1.5, 1.4),
     ("LATE", "2026-12-07", "confirmed", old, 0.5, 0.4),      # Yahoo already has this report
     ("KEEP", "2026-12-17", "tentative", old, None, None)])   # Finnhub has nothing on this one
found = {"MU": rows["MU"], "ORCL": rows["ORCL"], "LATE": rows["LATE"], "ZZZ": [{"date": dt.date(2026, 12, 15), "reported": False,
                                                           "eps": None, "estimate": None}]}
kept = finnhub.keep_dates(conn, found, ["MU", "ORCL", "LATE", "KEEP", "NEWCO"], TODAY)
check("only the companies followed are kept", sorted(kept), ["MU", "ORCL"])
check("a past day the calendar has no figure for does not undo a report already on file",
      tuple(conn.execute("SELECT confirmed, eps FROM earnings_dates WHERE symbol='LATE'").fetchone()),
      ("confirmed", 0.5))
check("the calendar's date replaces the other guess at the same report, and nothing else",
      [r["date"] for r in conn.execute("SELECT date FROM earnings_dates WHERE symbol='MU' ORDER BY date")],
      ["2026-09-24", "2026-12-16", "2027-03-25"])
check("a reported day carries its figures",
      tuple(conn.execute("SELECT confirmed, eps, estimate FROM earnings_dates"
                         " WHERE symbol='ORCL' AND date='2026-12-08'").fetchone()),
      ("confirmed", 1.64, 1.6))
check("a company Finnhub did not date is left as it was",
      conn.execute("SELECT COUNT(*) FROM earnings_dates WHERE symbol='KEEP'").fetchone()[0], 1)
check("what Finnhub dated is fresh, so Yahoo is asked only about the rest",
      yf.stale_symbols(conn, ["MU", "ORCL", "KEEP", "NEWCO"]), ["KEEP", "NEWCO"])
check("a company with no past report on file still needs Yahoo once",
      finnhub.without_history(conn, ["MU", "ORCL", "KEEP", "NEWCO"], TODAY), ["KEEP", "NEWCO"])
check("the dates ahead read back for the calendar",
      [(e.date.isoformat(), e.confirmed) for e in yf.load_dates(conn, ["MU"], TODAY)["MU"]],
      [("2026-12-16", "tentative"), ("2027-03-25", "tentative")])
check("and the reported ones for everything measured from a report day",
      [d.isoformat() for d in yf.reported_dates(conn, ["ORCL"], TODAY)["ORCL"]],
      ["2026-12-08", "2026-09-10"])

# ------------------------------------------- one date a report, on the way out
# What the first night with both sources left in the table.
two = sqlite3.connect(":memory:")
two.row_factory = sqlite3.Row
for name in ("008_earnings_cache.sql", "018_eps_record.sql", "024_earnings_source.sql"):
    two.executescript((ROOT / "data" / "migrations" / name).read_text())
two.executemany(
    "INSERT INTO earnings_dates(symbol, date, confirmed, fetched_at, eps, estimate, source) VALUES (?,?,?,?,?,?,?)",
    [("CBRL", "2027-03-02", "tentative", "2026-12-10T07:00:00+00:00", None, None, "finnhub"),
     ("CBRL", "2027-03-03", "tentative", "2026-12-10T07:05:00+00:00", None, None, "yahoo"),   # a day off, fetched later
     ("CBRL", "2027-06-02", "tentative", "2026-12-01T07:00:00+00:00", None, None, None),      # the quarter after
     ("DRFT", "2027-02-02", "tentative", "2026-11-20T07:00:00+00:00", None, None, None),      # Yahoo's old guess
     ("DRFT", "2027-02-08", "tentative", "2026-12-05T07:00:00+00:00", None, None, None),      # and its newer one
     ("SAME", "2027-01-20", "tentative", "2026-12-10T07:00:00+00:00", None, None, "finnhub"),
     ("SAME", "2027-01-21", "tentative", "2026-12-10T07:00:00+00:00", None, None, "finnhub"),
     ("DONE", "2026-12-09", "confirmed", "2026-12-10T07:00:00+00:00", 1.0, 0.9, "yahoo"),
     ("DONE", "2026-12-10", "tentative", "2026-12-10T07:00:00+00:00", None, None, "finnhub")])
out = {s: [(e.date.isoformat(), e.confirmed) for e in rows]
       for s, rows in yf.load_dates(two, ["CBRL", "DRFT", "SAME", "DONE"], TODAY).items()}
check("Finnhub's date over Yahoo's a day off, and the next quarter untouched",
      out["CBRL"], [("2027-03-02", "tentative"), ("2027-06-02", "tentative")])
check("one source's newer guess over its older one", out["DRFT"], [("2027-02-08", "tentative")])
check("the earlier day when nothing else tells them apart", out["SAME"], [("2027-01-20", "tentative")])
check("a report that has happened over a guess beside it", out["DONE"], [("2026-12-09", "confirmed")])
check("nothing was deleted to do it",
      two.execute("SELECT COUNT(*) FROM earnings_dates").fetchone()[0], 9)
twice = {"DUPE": [{"date": dt.date(2027, 3, 2), "reported": False, "eps": None, "estimate": None},
                  {"date": dt.date(2027, 3, 3), "reported": False, "eps": None, "estimate": None}]}
kept2 = finnhub.keep_dates(two, twice, ["DUPE"], TODAY)
check("a report the calendar itself carries twice is written once",
      [e.date.isoformat() for e in kept2["DUPE"]], ["2027-03-02"])
check("and marked as Finnhub's",
      two.execute("SELECT source FROM earnings_dates WHERE symbol='DUPE'").fetchone()[0], "finnhub")

print()
if FAILED:
    print(f"{len(FAILED)} failed: {', '.join(FAILED)}")
    sys.exit(1)
print("all passed")
