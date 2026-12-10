"""Dates on which a company's share supply is expected to change.

Three kinds, all ahead of tonight, for the Calendar and for each stock's own
roadmap:

  lockup_end        insiders' and early holders' shares come free, about 180
                    days after an IPO
  buyback_window    the company's window to buy its own stock is expected to
                    open, or to shut, for the next few quarters
  buyback_expires   a buyback programme it announced runs out on a stated day

None of these is filed as a date. A lock-up's 180 days is the usual term,
not the company's own; a buyback window is common practice worked out from
reporting dates; only a programme's expiry is the company's own words. Every
row says which it is, and all of them are estimates except the last.

Worked out afresh each night from what is kept -- listing dates, the IPO
calendar, reported quarters, announcements read from 8-Ks -- so nothing has
to be remembered for a date a year off to still be here when it comes.
"""
from __future__ import annotations

import datetime as dt
from typing import Any

from data import buybacks as source
from publish import buybacks as buyback_page, filings as filings_page

LOCKUP = "lockup_end"
WINDOW = "buyback_window"
EXPIRES = "buyback_expires"
TYPE_LABELS = {LOCKUP: "Lock-up ends", WINDOW: "Buyback window", EXPIRES: "Buyback programme ends"}

#: How many changes of a buyback window to lay out ahead: open, shut, open,
#: shut is about two quarters.
WINDOW_CHANGES = 4
#: Rows a reader without a subscription sees of the whole.
FREE_ROWS = 5


def _event(symbol: str, kind: str, day: dt.date, title: str, details: str,
           as_of: dt.date, confirmed: str = "tentative") -> dict:
    return {"ticker": symbol, "type": kind, "type_label": TYPE_LABELS[kind],
            "date": day.isoformat(), "confirmed": confirmed,
            "days_until": (day - as_of).days, "title": title, "details": details,
            "readthrough": None}


def lockup_events(listed: dict[str, dt.date], ipos: list[dict] | None,
                  universe: set[str], as_of: dt.date,
                  filed: list[dict] | None = None) -> list[dict]:
    started, priced = filings_page.lockup_dates(listed, ipos)
    out = []
    # The lock-up that came with an offering: the filing's own term, so it
    # is drawn as a date and not a guess. Underwriters can still let holders
    # out early, and the row says so.
    for row in filings_page.offering_lockups(filed or [], {}, universe, as_of,
                                             ahead=filings_page.LOCKUP_MAX_TERM):
        if row["days_left"] < 0:
            continue
        day = dt.date.fromisoformat(row["effective"])
        out.append(_event(
            row["symbol"], LOCKUP, day, "The lock-up from its offering ends about now",
            row["what"] + ". The underwriters can release holders sooner.", as_of,
            confirmed="confirmed"))
    for symbol, first in started.items():
        if symbol not in universe or not first:
            continue
        ends = first + dt.timedelta(days=filings_page.LOCKUP_DAYS)
        if ends < as_of:
            continue
        out.append(_event(
            symbol, LOCKUP, ends, "A standard lock-up would end about now",
            f"{filings_page.LOCKUP_DAYS} days after "
            + ("its IPO priced" if priced else "it began trading")
            + ". The usual term, not read from the company's own filing, which can differ.",
            as_of))
    return out


def window_events(facts: dict | None, reports, next_report, symbol: str,
                  as_of: dt.date, spent: float | None) -> list[dict]:
    """The next few times a buying company's window is expected to change."""
    if not facts or not facts.get("quarters") or (spent or 0) < buyback_page.MIN_SPEND:
        return []
    out = []
    today = as_of
    for _ in range(WINDOW_CHANGES):
        window = source.window(facts.get("period_end"), reports or (), next_report, today)
        if not window or not window.get("until"):
            break
        try:
            day = dt.date.fromisoformat(window["until"])
        except ValueError:
            break
        opening = window["state"] == "closed"
        basis = {"reported": "its report", "expected": "the date its next report is expected",
                 "typical": "the usual gap after a quarter ends"}.get(window.get("basis"), "practice")
        out.append(_event(
            symbol, WINDOW, day,
            "Its buyback window likely opens" if opening else "Its buyback window likely shuts",
            ("Companies commonly buy again two sessions after they report; worked out from "
             f"{basis}." if opening else
             "Companies commonly stop buying about two weeks before a quarter ends, until they report.")
            + " An estimate from common practice, not something the company files.",
            as_of))
        today = day + dt.timedelta(days=1)
    return out


def expiry_events(announced: list[dict], symbol: str, as_of: dt.date) -> list[dict]:
    out, seen = [], set()
    for item in announced or []:
        try:
            day = dt.date.fromisoformat(str(item.get("expires")))
        except ValueError:
            continue
        if day < as_of or day in seen:
            continue
        seen.add(day)
        size = filings_page.dollars(item.get("amount"))
        out.append(_event(
            symbol, EXPIRES, day, "A buyback programme runs out",
            (f"The {size} programme" if size else "The programme") + f" announced {item.get('filed')}"
            " says it runs to this date. Companies often renew one before it lapses.",
            as_of, confirmed="confirmed"))
    return out


def build(buyback_facts: dict[str, dict], buyback_blocks: dict[str, dict],
          reported: dict[str, list], next_reports: dict[str, Any],
          listed: dict[str, dt.date], ipos: list[dict] | None,
          universe: set[str], as_of: dt.date,
          filed: list[dict] | None = None) -> tuple[dict, dict[str, list[dict]]]:
    """(the whole file, each stock's own dates). `filed` is the filing
    events on file, for the lock-ups that came with offerings."""
    events = lockup_events(listed, ipos, universe, as_of, filed)
    for symbol in sorted(universe):
        block = buyback_blocks.get(symbol)
        if not block:
            continue
        events += window_events(buyback_facts.get(symbol), reported.get(symbol),
                                next_reports.get(symbol), symbol, as_of, block.get("spent_ttm"))
        events += expiry_events(block.get("announced") or [], symbol, as_of)
    events.sort(key=lambda e: (e["date"], e["ticker"], e["type"]))
    by_symbol: dict[str, list[dict]] = {}
    for event in events:
        by_symbol.setdefault(event["ticker"], []).append(event)
    counts: dict[str, int] = {}
    for event in events:
        counts[event["type"]] = counts.get(event["type"], 0) + 1
    return ({"as_of": as_of.isoformat(), "count": len(events), "counts": counts,
             "events": events, "type_labels": TYPE_LABELS}, by_symbol)


def split(whole: dict) -> tuple[dict, dict]:
    """(what the public calendar says about them, the whole thing). The
    lock-up and buyback-window lists are the subscriber's, so the calendar's
    public file carries their counts and a first few."""
    return ({"count": whole["count"], "counts": whole["counts"],
             "events": whole["events"][:FREE_ROWS], "type_labels": whole["type_labels"],
             "gated": True, "free_rows": FREE_ROWS}, whole)
