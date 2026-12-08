"""Early leaders: stocks showing the signs that came before the big runs.

The names that went on to triple or more mostly showed the same handful of
things months before the run was obvious. Five of them are measured here,
each a plain yes or no that the page prints, never a score:

  rs_waking          RS 80 or better tonight, from 60 or below three months
                     ago: a stock leaving the middle of the pack.
  new_uptrend        The start of a stage-2 uptrend: above a 200-day line
                     that is rising again, after a stretch spent mostly under
                     a 200-day that was flat or falling.
  sales_accelerating Year-on-year sales growth higher in each of the last
                     three filed quarters, and positive.
  group_turning      Its industry's RS up over both the last month and the
                     last three months.
  funds_buying       More of the tracked funds opened or added than trimmed
                     or sold last quarter (Market Desk's 13F read).

A stock is an early leader when it has both of the first two, the price
signs. The other three are evidence beside it, and a stock with no filed
quarters or no fund data shows those signs as unknown, not as failed.

The two price signs need only bars, so `price_signs` can be asked about any
past session, which is what the historical test does. Whether any of this
beats picking at random is a question for that test, and the page says so.
"""
from __future__ import annotations

import statistics
from typing import Any

from data.market import Market
from patterns import indicators

RS_NOW = 80
RS_BEFORE = 60
LOOKBACK = 63              # three months, for RS and the share above the 200-day
WAS_BELOW_FROM, WAS_BELOW_TO = 189, 63   # the window the stock spent under its 200-day
WAS_BELOW_SHARE = 0.5
RISING_OVER = 20           # sessions over which tonight's 200-day must be rising
FLAT_MAX = 1.02            # the 200-day three months ago, no more than 2% over six months ago
NEED_BARS = 200 + WAS_BELOW_FROM

SIGNS = ["rs_waking", "new_uptrend", "sales_accelerating", "group_turning", "funds_buying"]
LABELS = {
    "rs_waking": "RS waking up",
    "new_uptrend": "New uptrend starting",
    "sales_accelerating": "Sales growth speeding up",
    "group_turning": "Its group turning up",
    "funds_buying": "Funds buying in",
}

# Emerging themes: a group whose members are turning together.
THEME_MIN_MEMBERS = 4
THEME_RS_RISE = 10         # median RS up this much over three months
THEME_ABOVE_RISE = 20      # share above the 200-day up this many points
THEME_ABOVE_NOW = 50       # and at least half of it above now


def new_uptrend(closes: list[float], offset: int = 0) -> dict | None:
    """The stage-2 start test at `offset` sessions back, with its readings,
    or None when there is too little history to ask."""
    if offset:
        closes = closes[:-offset]
    if len(closes) < NEED_BARS:
        return None
    sma = indicators.sma(closes, 200)
    now, then = sma[-1], sma[-1 - RISING_OVER]
    s63, s126 = sma[-1 - LOOKBACK], sma[-1 - 2 * LOOKBACK]
    if None in (now, then, s63, s126):
        return None
    window = range(len(closes) - WAS_BELOW_FROM, len(closes) - WAS_BELOW_TO)
    below = [closes[i] < sma[i] for i in window if sma[i] is not None]
    share_below = sum(below) / len(below) if below else 0.0
    ok = (closes[-1] > now and now > then
          and share_below >= WAS_BELOW_SHARE and s63 <= s126 * FLAT_MAX)
    return {"ok": ok, "vs200": round((closes[-1] / now - 1) * 100, 2),
            "share_below": round(share_below * 100)}


def rs_waking(now: Any, before: Any) -> bool | None:
    if not isinstance(now, int) or not isinstance(before, int):
        return None
    return now >= RS_NOW and before <= RS_BEFORE


def sales_accelerating(quarters: list[dict] | None) -> bool | None:
    """Three year-on-year growth rates in a row, each higher than the last."""
    revenue = [q.get("revenue") for q in (quarters or [])]
    if len(revenue) < 7 or any(r is None for r in revenue[-7:]):
        return None
    growth = []
    for i in (-3, -2, -1):
        base = revenue[i - 4]
        if not base or base <= 0:
            return None
        growth.append(revenue[i] / base - 1)
    return growth[2] > growth[1] > growth[0] and growth[2] > 0


def funds_buying(holder: dict | None) -> bool | None:
    if not holder:
        return None
    up = (holder.get("new") or 0) + (holder.get("added") or 0)
    down = (holder.get("trimmed") or 0) + (holder.get("sold") or 0)
    if up + down == 0:
        return None
    return up > down


def group_turning(row: dict | None) -> bool | None:
    if not row:
        return None
    m1, m3 = row.get("rs_change_m1"), row.get("rs_change_m3")
    if m1 is None or m3 is None:
        return None
    return m1 > 0 and m3 > 0


def price_signs(market: Market, ratings_now: dict, ratings_before: dict,
                offset: int = 0) -> dict[str, dict]:
    """{symbol: {"rs_waking", "new_uptrend", ...readings}} at `offset` sessions
    back: the two signs that need nothing but bars. For the historical test,
    `ratings_now` and `ratings_before` are the ratings at the offset and three
    months before it."""
    out: dict[str, dict] = {}
    for symbol in market.universe:
        closes = list(market.closes(symbol))
        trend = new_uptrend(closes, offset)
        out[symbol] = {
            "rs_waking": rs_waking(ratings_now.get(symbol), ratings_before.get(symbol)),
            "new_uptrend": None if trend is None else trend["ok"],
            "vs200": None if trend is None else trend["vs200"],
        }
    return out


def compute(market: Market, bundle, industries: list[dict], fundamentals: dict | None,
            holders: dict | None, theme_names: dict[str, str] | None = None) -> dict[str, Any]:
    """Tonight's early leaders and emerging themes, for the page and the screener."""
    signs = price_signs(market, bundle.now, bundle.m3)
    by_member = {m: r for r in industries for m in r.get("symbols", [])}
    rows = []
    for symbol in market.universe:
        s = signs[symbol]
        group = by_member.get(symbol)
        industry = (group or {}).get("name") or market.industries.get(symbol, "")
        quarters = ((fundamentals or {}).get(symbol) or {}).get("quarters")
        full = {
            "rs_waking": s["rs_waking"],
            "new_uptrend": s["new_uptrend"],
            "sales_accelerating": sales_accelerating(quarters),
            "group_turning": group_turning(group),
            "funds_buying": funds_buying((holders or {}).get(symbol)),
        }
        met = sum(1 for v in full.values() if v is True)
        measured = sum(1 for v in full.values() if v is not None)
        core = bool(full["rs_waking"] and full["new_uptrend"])
        if not core and met < 3:
            continue
        closes = market.closes(symbol)
        ref = market.refs.get(symbol)
        rows.append({
            "symbol": symbol, "name": ref.name if ref else symbol, "industry": industry,
            "close": round(closes[-1], 2) if closes else None,
            "rs": bundle.now.get(symbol), "rs_before": bundle.m3.get(symbol),
            "vs200": s["vs200"],
            "m3": round((closes[-1] / closes[-64] - 1) * 100, 2) if len(closes) > 64 else None,
            "signs": full, "met": met, "measured": measured, "core": core,
            "themes": market.themes.get(symbol, []),
        })
    rows.sort(key=lambda r: (not r["core"], -r["met"],
                             -(r["rs"] if isinstance(r["rs"], int) else 0)))
    return {
        "as_of": market.as_of.isoformat(),
        "labels": LABELS,
        "rules": {"rs_now": RS_NOW, "rs_before": RS_BEFORE, "lookback": LOOKBACK},
        "leaders": [r for r in rows if r["core"]],
        "watch": [r for r in rows if not r["core"]],
        "themes": emerging_themes(market, bundle, signs, theme_names or {}),
    }


def _share_above_200(market: Market, symbols: list[str], offset: int) -> float | None:
    above = n = 0
    for symbol in symbols:
        closes = list(market.closes(symbol))
        if offset:
            closes = closes[:-offset]
        if len(closes) < 200:
            continue
        sma = sum(closes[-200:]) / 200
        n += 1
        above += closes[-1] > sma
    return round(100 * above / n) if n else None


def emerging_themes(market: Market, bundle, signs: dict, theme_names: dict[str, str]) -> list[dict]:
    """Themes whose members are turning together: median RS up, more of them
    above the 200-day than three months ago, and most of them above it now."""
    members: dict[str, list[str]] = {}
    for symbol in market.universe:
        for theme in market.themes.get(symbol, []):
            members.setdefault(theme, []).append(symbol)
    out = []
    for theme, symbols in members.items():
        if len(symbols) < THEME_MIN_MEMBERS:
            continue
        now = [bundle.now.get(s) for s in symbols if isinstance(bundle.now.get(s), int)]
        before = [bundle.m3.get(s) for s in symbols if isinstance(bundle.m3.get(s), int)]
        if len(now) < THEME_MIN_MEMBERS or len(before) < THEME_MIN_MEMBERS:
            continue
        rs_now, rs_before = statistics.median(now), statistics.median(before)
        above_now = _share_above_200(market, symbols, 0)
        above_before = _share_above_200(market, symbols, LOOKBACK)
        if above_now is None or above_before is None:
            continue
        turning = [s for s in symbols if signs.get(s, {}).get("new_uptrend")]
        waking = [s for s in symbols if signs.get(s, {}).get("rs_waking")]
        emerging = (rs_now - rs_before >= THEME_RS_RISE
                    and above_now - above_before >= THEME_ABOVE_RISE
                    and above_now >= THEME_ABOVE_NOW)
        out.append({
            "slug": theme, "name": theme_names.get(theme, theme), "members": len(symbols),
            "rs_now": round(rs_now), "rs_before": round(rs_before),
            "rs_rise": round(rs_now - rs_before),
            "above_now": above_now, "above_before": above_before,
            "turning": sorted(turning), "waking": sorted(waking),
            "emerging": emerging,
        })
    out.sort(key=lambda t: (not t["emerging"], -t["rs_rise"]))
    return out
