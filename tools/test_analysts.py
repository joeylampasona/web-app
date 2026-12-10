"""Analyst rating changes: reading Yahoo's rows, keeping them once, and the
page and per-stock block built from them.

Run with: python tools/test_analysts.py
"""
from __future__ import annotations

import datetime as dt
import pathlib
import sqlite3
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from catalysts import analysts, forecast  # noqa: E402
from publish import analysts as page, gated  # noqa: E402

FAILED = []
TODAY = dt.date(2026, 12, 9)


def check(name: str, got, want) -> None:
    if got != want:
        FAILED.append(name)
        print(f"FAIL {name}\n   got  {got!r}\n   want {want!r}")
    else:
        print(f"ok   {name}")


class Stamp:
    """Stands in for a pandas Timestamp."""
    def __init__(self, day): self.day = day
    def to_pydatetime(self): return dt.datetime.combine(self.day, dt.time(13, 30))


RECORDS = [
    {"GradeDate": Stamp(dt.date(2026, 12, 8)), "Firm": "Morgan Stanley", "ToGrade": "Overweight",
     "FromGrade": "Equal-Weight", "Action": "up", "priceTargetAction": "Raises",
     "currentPriceTarget": 140.0, "priorPriceTarget": 98.0},
    {"GradeDate": Stamp(dt.date(2026, 12, 7)), "Firm": "Barclays", "ToGrade": "Underweight",
     "FromGrade": "Equal-Weight", "Action": "down", "currentPriceTarget": float("nan"),
     "priorPriceTarget": 0.0},
    {"GradeDate": Stamp(dt.date(2026, 12, 4)), "Firm": "Needham", "ToGrade": "Buy",
     "FromGrade": "", "Action": "init", "currentPriceTarget": 150.0, "priorPriceTarget": 0.0},
    {"GradeDate": Stamp(dt.date(2026, 12, 3)), "Firm": "UBS", "ToGrade": "Buy",
     "FromGrade": "Buy", "Action": "main", "currentPriceTarget": 155.0, "priorPriceTarget": 120.0},
    {"GradeDate": Stamp(dt.date(2026, 12, 2)), "Firm": "Wedbush", "ToGrade": "Outperform",
     "FromGrade": "Outperform", "Action": "up", "currentPriceTarget": 130.0, "priorPriceTarget": 128.0},
    {"GradeDate": Stamp(dt.date(2021, 1, 5)), "Firm": "Old Firm", "ToGrade": "Buy",
     "FromGrade": "Hold", "Action": "up"},
    {"GradeDate": Stamp(dt.date(2026, 12, 1)), "Firm": "", "ToGrade": "Buy", "Action": "up"},
    {"GradeDate": None, "Firm": "Nobody", "ToGrade": "Buy", "Action": "up"},
    {"GradeDate": Stamp(dt.date(2026, 12, 1)), "Firm": "Odd", "ToGrade": "Buy", "Action": "sideways"},
]
rows = analysts.rows_from_records(RECORDS, TODAY)
check("the readable rows inside the window, newest first",
      [(r["day"], r["firm"], r["action"]) for r in rows],
      [("2026-12-08", "Morgan Stanley", "up"), ("2026-12-07", "Barclays", "down"),
       ("2026-12-04", "Needham", "init"), ("2026-12-03", "UBS", "main"),
       ("2026-12-02", "Wedbush", "main")])
check("an upgrade keeps both grades and both targets",
      (rows[0]["from_grade"], rows[0]["to_grade"], rows[0]["target"], rows[0]["prior_target"]),
      ("Equal-Weight", "Overweight", 140.0, 98.0))
check("a missing or zero target is no target", (rows[1]["target"], rows[1]["prior_target"]), (None, None))
check("new coverage has no grade before it", rows[2]["from_grade"], None)
check("an 'upgrade' to the same grade is a reiteration", rows[4]["action"], "main")


class Frame:
    empty = False
    def reset_index(self): return self
    def to_dict(self, how): return RECORDS


class Ticker:
    upgrades_downgrades = Frame()


class Refusing:
    @property
    def upgrades_downgrades(self): raise RuntimeError("429")


class Empty:
    class upgrades_downgrades:                     # noqa: N801
        empty = True


check("read through a ticker", len(analysts.read(Ticker(), "MU", TODAY)), 5)
check("a refusal is None, not an empty list", analysts.read(Refusing(), "MU", TODAY), None)
check("and so is an empty frame", analysts.read(Empty(), "MU", TODAY), None)

conn = sqlite3.connect(":memory:")
conn.executescript((ROOT / "data" / "migrations" / "023_analyst_actions.sql").read_text())
conn.executescript((ROOT / "data" / "migrations" / "010_forecasts.sql").read_text())
check("five new the first time", analysts.store(conn, "MU", rows), 5)
check("none the second", analysts.store(conn, "MU", rows), 0)
check("and the company is marked as asked", analysts.asked_summary(conn)["companies"], 1)

forecast.store(conn, {"AMD": {"symbol": "AMD", "targets": {}, "rating_changes": [
    {"day": "2026-12-08", "firm": "Citi", "action": "down", "from_grade": "Buy",
     "to_grade": "Neutral", "target": 100.0, "prior_target": 150.0}]}})
held = analysts.load(conn, ["MU", "AMD", "ZZZ"], TODAY)
check("the forecast refresh files its rating changes in the same table",
      [(r["symbol"], r["firm"]) for r in held if r["symbol"] == "AMD"], [("AMD", "Citi")])
check("and does not keep them in the forecast row",
      "rating_changes" in conn.execute("SELECT payload FROM forecasts").fetchone()[0], False)
check("only the companies asked for", {r["symbol"] for r in analysts.load(conn, ["MU"], TODAY)}, {"MU"})

built, blocks = page.build(held, {"MU": "Micron", "AMD": "AMD Inc"}, {"MU", "AMD"}, TODAY,
                           {"MU": 120.0, "AMD": 110.0}, analysts.asked_summary(conn))
lists = {key: [(r["symbol"], r["firm"]) for r in entry["rows"]] for key, entry in built["lists"].items()}
check("each action lands in its list",
      lists, {"upgrades": [("MU", "Morgan Stanley")],
              "downgrades": [("AMD", "Citi"), ("MU", "Barclays")],
              "initiations": [("MU", "Needham")],
              "targets": [("MU", "UBS")]})
row = built["lists"]["upgrades"]["rows"][0]
check("the target against the close, and how far it moved",
      (row["target_vs_close_pct"], row["target_move_pct"], row["name"]), (16.7, 42.9, "Micron"))
check("the page says how new the newest action on file is", built["latest"], "2026-12-08")
check("a small target move with no rating change is not listed",
      [r for r in built["lists"]["targets"]["rows"] if r["firm"] == "Wedbush"], [])
check("the stock's own block has all of its actions", len(blocks["MU"]), 5)
check("and does not repeat the symbol on every row", "symbol" in blocks["MU"][0], False)
check("a company outside the universe is dropped",
      page.build(held, {}, {"AMD"}, TODAY, {})[1].keys() == {"AMD"}, True)
check("nothing held, no page", page.build([], {}, {"MU"}, TODAY, {}), (None, {}))

old = [dict(held[0], day="2026-11-01")]
built_old, blocks_old = page.build(old, {}, {held[0]["symbol"]}, TODAY, {})
check("an action a month old is on the stock's page but not the fortnight's lists",
      (sum(e["total"] for e in built_old["lists"].values()), len(blocks_old[held[0]["symbol"]])), (0, 1))

public, whole = gated.split_board(built)
check("the public page is a sample", (public["gated"], public["free_rows"]), (True, 5))

print()
if FAILED:
    print(f"{len(FAILED)} failed: {', '.join(FAILED)}")
    sys.exit(1)
print("all passed")
