"""Analyst rating changes, as a page of lists and a block per stock.

Four lists over the last fortnight: upgrades, downgrades, new coverage, and
price targets moved a tenth or more with the rating left alone. Each row is
one firm's action on one company on one day, in the firm's own words for its
grades. See catalysts/analysts.py for where they come from and why some are
days old when they first appear.
"""
from __future__ import annotations

import datetime as dt
from typing import Iterable

from catalysts import analysts as source

LISTS = ("upgrades", "downgrades", "initiations", "targets")
TITLES = {"upgrades": "Upgrades", "downgrades": "Downgrades",
          "initiations": "New coverage", "targets": "Targets moved"}
NOTES = {
    "upgrades": "A firm raised its rating on the stock. Newest first.",
    "downgrades": "A firm lowered its rating on the stock. Newest first.",
    "initiations": "A firm began covering the stock, with the rating it started at. Newest first.",
    "targets": ("A firm kept its rating and moved its price target by a tenth or more. "
                "Largest move first within each day."),
}
COPY = {
    "header": ("What analysts changed in the last fortnight: ratings raised and lowered, coverage "
               "begun, price targets moved. Each row is one firm's opinion on one day, in that "
               "firm's own words for its grades. Theirs, not this site's."),
    "footer": ("From Yahoo's record of rating actions. There is no free feed of every action in "
               "the market, so companies are asked one at a time: the 600 largest every night, the "
               "rest about once a week. A change at a small company can be up to a week old when it "
               "first appears here; the date on each row is the day the firm acted. Firms do not "
               "share a scale, so one's Outperform is another's Overweight, and the grades are "
               "printed as written. An upgrade is a fact about the firm, not a forecast."),
}


def _target_move(row: dict) -> float | None:
    target, prior = row.get("target"), row.get("prior_target")
    if not target or not prior:
        return None
    return round((target / prior - 1) * 100, 1)


def _row(row: dict, names: dict, closes: dict) -> dict:
    symbol = row["symbol"]
    close = closes.get(symbol)
    target = row.get("target")
    return {
        "symbol": symbol, "name": names.get(symbol), "day": row["day"], "firm": row["firm"],
        "action": row["action"], "from_grade": row.get("from_grade"),
        "to_grade": row.get("to_grade"), "target": target,
        "prior_target": row.get("prior_target"), "target_move_pct": _target_move(row),
        # The firm's target against tonight's close. Their arithmetic, shown
        # so a reader need not do it.
        "target_vs_close_pct": (round((target / close - 1) * 100, 1)
                                if target and close else None),
        "close": close,
    }


def build(actions: Iterable[dict], names: dict[str, str], universe: set[str],
          today: dt.date, closes: dict[str, float], asked: dict | None = None
          ) -> tuple[dict | None, dict[str, list]]:
    """(the page, {symbol: its own recent actions})."""
    rows = [_row(a, names, closes) for a in actions if a["symbol"] in universe]
    if not rows:
        return None, {}
    floor = (today - dt.timedelta(days=source.PAGE_DAYS)).isoformat()
    lists: dict[str, list] = {key: [] for key in LISTS}
    by_symbol: dict[str, list] = {}
    for row in rows:
        held = by_symbol.setdefault(row["symbol"], [])
        if len(held) < source.STOCK_ROWS:
            held.append({k: v for k, v in row.items() if k not in ("symbol", "name", "close")})
        if row["day"] < floor:
            continue
        if row["action"] == "up":
            lists["upgrades"].append(row)
        elif row["action"] == "down":
            lists["downgrades"].append(row)
        elif row["action"] == "init":
            lists["initiations"].append(row)
        elif (row["target_move_pct"] is not None
              and abs(row["target_move_pct"]) >= source.TARGET_MOVE_PCT):
            lists["targets"].append(row)
    for key in ("upgrades", "downgrades", "initiations"):
        lists[key].sort(key=lambda r: (r["day"], r["symbol"]), reverse=True)
        lists[key].sort(key=lambda r: r["day"], reverse=True)
    lists["targets"].sort(key=lambda r: (r["day"], abs(r["target_move_pct"])), reverse=True)
    page = {
        "as_of": today.isoformat(),
        "days": source.PAGE_DAYS,
        "lists": {key: {"title": TITLES[key], "note": NOTES[key],
                        "total": len(found), "rows": found}
                  for key, found in lists.items()},
        "asked": asked or {},
        # The newest action on file for any company followed. Yahoo's record
        # can run weeks behind, and a page of empty lists should say why.
        "latest": max(row["day"] for row in rows),
        "copy": COPY,
    }
    return page, by_symbol
