"""At a level tonight: the whole universe read against its own chart.

Every stock page already says where its support, resistance and open gaps
are. This turns the question round: which stocks are at one of those prices
on tonight's close. Five lists, each a fact about the last session and the
chart before it:

  support      the low came to a three-touch level and the close held above
  resistance   the high came to one and the close stayed under
  gaps         the session traded into a gap that had been open
  rs_lead      the relative strength line is at a year's high and the price
               is not
  earnings     gapped up on its last report and has not closed under the low
               of that day since

Nothing here is a screen in the site's sense: there is no base, no pivot and
no stage, and none of these rows says a stock is set up. They are where the
price is against prices that have mattered, and the page says so.

Built from the stock payloads the nightly has just made, so a row here and
the stock's own page cannot disagree.
"""
from __future__ import annotations

import datetime as dt
from typing import Iterable

LISTS = ("support", "resistance", "gaps", "rs_lead", "earnings")
#: An ordinary day's range, as a share of the price, under which a stock is
#: pinned and its levels are noise.
PINNED_ATR_PCT = 1.0
# What a row is built from; the writer keeps only these of each stock's page.
READS = ("symbol", "name", "industry", "bars", "rs_rating", "market_cap", "levels",
         "rs_line_read", "earnings_gap")

TITLES = {
    "support": "On support",
    "resistance": "Testing resistance",
    "gaps": "Into a gap",
    "rs_lead": "RS line leading",
    "earnings": "Earnings gaps holding",
}

NOTES = {
    "support": ("Tonight's low came down to a price the stock has turned at three or more times "
                "in the last 120 sessions, and the close held at or above it. Only stocks that "
                "arrived there today: clear of it within the last week, not at it yesterday. "
                "Most-tested first."),
    "resistance": ("Tonight's high came up to a price the stock has turned at three or more times "
                   "in the last 120 sessions, and the close stayed at or under it. Only stocks that "
                   "arrived there today: clear of it within the last week, not at it yesterday. "
                   "Most-tested first."),
    "gaps": ("Tonight's session traded into a gap that had been open: a range the price jumped "
             "over and had not been back to. Filled means it reached the far side today."),
    "rs_lead": ("The stock's price divided by the S&P 500's is at its highest in a year, within "
                "the last three sessions, while the price itself is still short of its own high. "
                "Strongest RS rating first."),
    "earnings": ("Gapped up 4% or more at the open on its last report, on at least one and a half "
                 "times its usual volume, within the last 40 sessions, and has not closed under "
                 "the low of that day since. Newest report first."),
}

COPY = {
    "header": ("Which stocks are at a price that has mattered, on tonight's close: on support, "
               "against resistance, back inside an open gap, leading the index on its relative "
               "strength line, or holding a gap up on earnings. Read off each stock's own chart."),
    "footer": ("Levels are prices tested three or more times in 120 sessions; gaps are sessions "
               "whose whole range sat clear of the one before, by at least 1% and half an ordinary "
               "day's range. Where the price is, not where it will go. None of these lists is a "
               "screen, a setup or a recommendation, and a level that held today can fail tomorrow."),
}


def _base(payload: dict) -> dict:
    bars = payload.get("bars") or []
    close = bars[-1][4] if bars else None
    prior = bars[-2][4] if len(bars) > 1 else None
    return {
        "symbol": payload["symbol"],
        "name": payload.get("name"),
        "industry": payload.get("industry"),
        "close": close,
        "change_pct": round((close / prior - 1) * 100, 2) if close and prior else None,
        "rs": payload.get("rs_rating"),
        "market_cap": payload.get("market_cap"),
    }


def build(payloads: Iterable[dict], as_of: dt.date) -> dict:
    lists: dict[str, list[dict]] = {key: [] for key in LISTS}
    for payload in payloads:
        base = None
        levels = payload.get("levels") or {}
        # A stock that barely moves is always "at a level": one being bought
        # out trades in a band a few cents wide, every pivot in it clusters,
        # and the first real night led the list with a level "tested 27
        # times". Under PINNED_ATR_PCT a day it is pinned, not testing.
        pinned = (levels.get("atr_pct") or 0) < PINNED_ATR_PCT
        for touch in ([] if pinned else levels.get("tonight") or []):
            base = base or _base(payload)
            lists[touch["kind"]].append(dict(
                base, level=touch["price"], touches=touch["touches"],
                last_ago=touch["sessions_ago"], away_pct=touch["away_pct"],
                atr_pct=levels.get("atr_pct")))
        for gap in levels.get("gaps_entered") or []:
            base = base or _base(payload)
            lists["gaps"].append(dict(
                base, gap_date=gap["date"], direction=gap["direction"],
                top=gap["top"], bottom=gap["bottom"], filled=gap["closed"],
                sessions_ago=gap["sessions_ago"], on_earnings=gap["earnings"]))
        read = payload.get("rs_line_read") or {}
        if read.get("before_price"):
            base = base or _base(payload)
            lists["rs_lead"].append(dict(
                base, price_off_high_pct=read["price_off_high_pct"],
                line_3m_pct=read.get("change_3m_pct"),
                high_ago=read["high_sessions_ago"]))
        gap = payload.get("earnings_gap")
        if gap and gap.get("held"):
            base = base or _base(payload)
            lists["earnings"].append(dict(
                base, report=gap["date"], gap_pct=gap["gap_pct"], volume_x=gap["volume_x"],
                day_low=gap["day_low"], day_high=gap["day_high"],
                vs_low_pct=gap["close_vs_low_pct"], vs_high_pct=gap["close_vs_high_pct"],
                sessions_since=gap["sessions_since"], gap_filled=gap["gap_filled"]))

    cap = lambda row: -(row.get("market_cap") or 0)          # noqa: E731
    lists["support"].sort(key=lambda r: (-r["touches"], abs(r["away_pct"]), cap(r)))
    lists["resistance"].sort(key=lambda r: (-r["touches"], abs(r["away_pct"]), cap(r)))
    lists["gaps"].sort(key=lambda r: (r["filled"], cap(r)))
    lists["rs_lead"].sort(key=lambda r: (-(r.get("rs") or 0), cap(r)))
    lists["earnings"].sort(key=lambda r: (r["report"], r["gap_pct"]), reverse=True)

    return {
        "as_of": as_of.isoformat(),
        "lists": {key: {"title": TITLES[key], "note": NOTES[key],
                        "total": len(rows), "rows": rows}
                  for key, rows in lists.items()},
        "copy": COPY,
    }
