"""Hedge funds: what the tracked funds held at the quarter's end, turned round.

The Market Desk sends the 13F holdings of the funds it tracks keyed by stock:
for each company, which funds hold it, what each did last quarter and how
much of the fund's book it is. The stock pages show that one company at a
time. This is the same table read the other two ways:

- across stocks: which names the most funds hold, opened, added to or sold;
- fund by fund: each fund's largest positions, what it opened and what it
  sold out of.

A 13F is filed up to 45 days after a quarter ends and lists long US positions
only. It says where a fund was, not where it is, and nothing about its shorts
or its options. The page says so.

Free is the count columns and the first few rows of each list; which fund
holds what is the subscriber's, the same split the stock pages make
(publish/gated.py).
"""
from __future__ import annotations

from typing import Any

# Rows kept in each cross-stock list, and positions kept per fund per list.
LIST_ROWS = 40
FUND_ROWS = 12
# A fund's change in a position, as the desk words it, and the count it feeds.
HELD = ("new", "increased", "decreased", "static")
LISTS = {
    "held": ("n", "Most widely held"),
    "new": ("new", "Most new positions"),
    "added": ("added", "Most added to"),
    "sold": ("sold", "Most sold out of"),
}


def build(holders: dict | None, names: dict[str, str], universe: set[str]) -> dict[str, Any] | None:
    """The whole page's file, or None before the desk has sent a holders table."""
    by_ticker = (holders or {}).get("by_ticker") or {}
    if not by_ticker:
        return None

    def stock(symbol: str) -> dict:
        return {"symbol": symbol, "name": names.get(symbol) or symbol,
                # Only a stock in the universe has a page to link to.
                "page": symbol in universe}

    rows = []
    funds: dict[str, dict] = {}
    for raw, payload in by_ticker.items():
        symbol = raw.upper()
        if not payload:
            continue
        rows.append({**stock(symbol), **{k: int(payload.get(k) or 0)
                                         for k in ("n", "new", "added", "trimmed", "sold")},
                     "value": payload.get("value")})
        for held in payload.get("funds") or []:
            name = held.get("name")
            if not name:
                continue
            fund = funds.setdefault(name, {"name": name, "positions": 0, "new": 0, "added": 0,
                                           "trimmed": 0, "sold": 0, "_all": []})
            change = held.get("change")
            if change in HELD:
                fund["positions"] += 1
            key = {"new": "new", "increased": "added", "decreased": "trimmed", "sold": "sold"}.get(change)
            if key:
                fund[key] += 1
            fund["_all"].append({**stock(symbol), "change": change, "pct": held.get("pct") or 0.0})

    lists = {}
    for key, (field, _) in LISTS.items():
        ranked = sorted((r for r in rows if r[field] > 0),
                        key=lambda r: (-r[field], -(r["value"] or 0), r["symbol"]))
        lists[key] = {"total": len(ranked), "rows": ranked[:LIST_ROWS]}

    out_funds = []
    for fund in sorted(funds.values(), key=lambda f: f["name"].lower()):
        held = fund.pop("_all")
        by_weight = sorted(held, key=lambda p: (-p["pct"], p["symbol"]))
        fund["top"] = [p for p in by_weight if p["change"] in HELD][:FUND_ROWS]
        fund["opened"] = [p for p in by_weight if p["change"] == "new"][:FUND_ROWS]
        fund["exited"] = sorted((p for p in held if p["change"] == "sold"),
                                key=lambda p: p["symbol"])[:FUND_ROWS]
        out_funds.append(fund)

    return {
        "period": (holders or {}).get("period"),
        "counted": (holders or {}).get("counted"),
        "tracked": (holders or {}).get("tracked"),
        "stocks": len(rows),
        "labels": {key: label for key, (_, label) in LISTS.items()},
        "lists": lists,
        "funds": out_funds,
    }
