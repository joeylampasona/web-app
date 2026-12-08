"""The Indexes & ETFs page: hand-picked funds, each read from its own bars.

The funds come from config/etfs.yaml. Their bars arrive with the grouped-daily
call that stores the whole market, and data/market.load puts them in
`market.series` beside the universe, never in `market.universe`. So no fund
reaches a screen, a breadth count or a stock's RS rating, and nothing here
reads a stock.

Two outputs:

- the board (`market/etfs.json`): every fund's returns, its distance from the
  50- and 200-day lines and from its 52-week high, a three-month shape, and an
  RS rating ranked among these funds only, in the config's groups;
- one file per fund (`etfs/<SYMBOL>.json`): the same reading plus a year and a
  half of bars and the 200-day line aligned to them, for the fund's page.

The RS here is the stocks' formula (the same windows and weights) ranked
against the other funds on the page, 1 to 99. It answers "how is this fund
doing against the rest of the map", not "against every stock", and the page
says so.
"""
from __future__ import annotations

import datetime as dt
from typing import Any

from data import settings
from data.market import Market
from patterns import indicators
from rankings import radar

# Close-to-close windows, in sessions. YTD is computed from the calendar.
WINDOWS = {"d1": 1, "w1": 5, "m1": 21, "m3": 63, "y1": 252}
SPARK_BARS = 63
FILE_BARS = 380            # a year and a half: enough for the 200-day to show a year
RS_MIN_HISTORY = 200       # as for stocks: under this, "not ranked yet"


def groups() -> list[dict[str, Any]]:
    """[{slug, name, funds: [(symbol, label)]}] from config/etfs.yaml."""
    out = []
    for g in settings.etfs().get("groups", []) or []:
        funds = [(str(r[0]).upper(), str(r[1])) for r in g.get("funds", []) or []]
        out.append({"slug": str(g["slug"]), "name": str(g["name"]), "funds": funds})
    return out


def _pct(a: float | None, b: float | None) -> float | None:
    if a is None or b in (None, 0):
        return None
    return round((a / b - 1) * 100, 2)


def _raw_rs(closes: list[float]) -> float | None:
    """The stocks' RS score: a weighted sum of returns over three windows."""
    windows = settings.get("rankings.rs_windows", {"m3": 63, "m6": 126, "m12": 252})
    weights = settings.get("rankings.rs_weights", {"m3": 0.4, "m6": 0.3, "m12": 0.3})
    if len(closes) < RS_MIN_HISTORY:
        return None
    score = 0.0
    for key, n in windows.items():
        n = min(int(n), len(closes) - 1)
        base = closes[-1 - n]
        if not base:
            return None
        score += float(weights.get(key, 0)) * (closes[-1] / base - 1)
    return score


def _ytd_base(bars, as_of: dt.date) -> float | None:
    """The last close of the previous calendar year."""
    for b in reversed(bars):
        if b.date.year < as_of.year:
            return b.close
    return None


def read(market: Market, symbol: str, label: str) -> dict[str, Any] | None:
    """One fund's reading, or None when it has no bars at all."""
    bars = market.series.get(symbol) or []
    bars = [b for b in bars if b.close and b.close > 0]
    if len(bars) < 2:
        return None
    closes = [b.close for b in bars]
    last = closes[-1]
    row: dict[str, Any] = {
        "symbol": symbol, "name": label,
        "as_of": bars[-1].date.isoformat(),
        "close": round(last, 2),
        "sessions": len(closes),
    }
    # A one-session move no fund makes is an unadjusted split or a bad print;
    # every reading across it would be wrong by that much. Say so, show no figure.
    if radar.suspect({b.date: b.close for b in bars}):
        row["suspect"] = True
        return row
    for key, n in WINDOWS.items():
        row[key] = _pct(last, closes[-1 - n]) if len(closes) > n else None
    row["ytd"] = _pct(last, _ytd_base(bars, market.as_of))
    for w in (50, 200):
        ma = indicators.sma(closes, w)[-1] if len(closes) >= w else None
        row[f"vs{w}"] = _pct(last, ma)
    year = closes[-252:]
    row["high_52w"] = round(max(year), 2)
    row["low_52w"] = round(min(year), 2)
    row["from_high"] = _pct(last, max(year))
    tail = closes[-SPARK_BARS:]
    lo, hi = min(tail), max(tail)
    row["spark"] = [round((c - lo) / (hi - lo) * 100) for c in tail] if hi > lo else None
    row["_rs_raw"] = _raw_rs(closes)
    return row


def _rank(rows: list[dict]) -> None:
    """RS 1-99 among the funds with enough history; None for the rest."""
    scored = sorted((r for r in rows if r.get("_rs_raw") is not None), key=lambda r: r["_rs_raw"])
    n = len(scored)
    for i, r in enumerate(scored):
        r["rs"] = max(1, min(99, round(1 + 98 * i / (n - 1)))) if n > 1 else 50
    for r in rows:
        r.setdefault("rs", None)
        r.pop("_rs_raw", None)


def compute(market: Market) -> tuple[dict[str, Any], dict[str, dict]] | None:
    """(board, {symbol: file payload}), or None when no fund has bars."""
    board_groups = []
    every: list[dict] = []
    seen: dict[str, dict] = {}
    missing: list[str] = []
    for g in groups():
        rows = []
        for symbol, label in g["funds"]:
            if symbol in seen:
                rows.append(seen[symbol])
                continue
            row = read(market, symbol, label)
            if row is None:
                missing.append(symbol)
                continue
            row["group"] = g["slug"]
            seen[symbol] = row
            every.append(row)
            rows.append(row)
        board_groups.append({"slug": g["slug"], "name": g["name"], "rows": rows})
    # The funds the Sectors pages name that are not on the map: read the same
    # way and given pages, so those cards can show a price, but kept off the
    # heat map and out of the RS ranking, which stay the hand-picked list.
    others: list[dict] = []
    for symbol, label in settings.sector_funds().items():
        if symbol in seen:
            continue
        row = read(market, symbol, label)
        if row is None:
            continue
        row["group"] = "sector-research"
        row.pop("_rs_raw", None)
        row["rs"] = None
        seen[symbol] = row
        others.append(row)
    if not every:
        return None
    _rank(every)
    board = {
        "as_of": market.as_of.isoformat(),
        "groups": board_groups,
        "missing": missing,
        "count": len(every),
        "others": others,
    }
    files: dict[str, dict] = {}
    names = {g["slug"]: g["name"] for g in board_groups}
    names["sector-research"] = "Named in the sector research"
    for row in every + others:
        symbol = row["symbol"]
        bars = (market.series.get(symbol) or [])[-FILE_BARS:]
        full = market.series.get(symbol) or []
        sma200 = (indicators.sma([b.close for b in full], 200)[-FILE_BARS:]
                  if len(full) >= 200 else [])
        peers = [{k: r.get(k) for k in ("symbol", "name", "d1", "w1", "m1", "m3", "rs")}
                 for g in board_groups if g["slug"] == row["group"] for r in g["rows"]]
        if row["group"] == "sector-research":
            peers = []
        files[symbol] = {
            **row,
            "group_name": names.get(row["group"]),
            "bars": [[b.date.isoformat(), b.open, b.high, b.low, b.close, b.volume] for b in bars],
            "sma200": [round(v, 2) if v is not None else None for v in sma200],
            "peers": peers,
            "funds_ranked": sum(1 for r in every if r.get("rs") is not None),
        }
    return board, files
