"""Buybacks, as the site shows them: Stocks › Flows › Buybacks and a block on
each stock's own page.

Four readings of the same thing, because a reader comes with four different
questions:

- **Announced**: programmes newly authorised or enlarged, newest first, with
  the size against the company's market value and the date. This is the news.
- **Buying most**: who has spent the most on its own stock in the last four
  filed quarters. This is what is actually happening, which is not the same
  as what was announced: a programme is permission, not a purchase.
- **Against its size**: the same spend as a share of market value, so a
  mid-cap retiring a tenth of itself is not hidden behind the megacaps.
- **Windows**: whose buyback window is about to open after results, among the
  companies that do buy. An estimate from reporting dates, and labelled so.

The figures are from each company's own filings and each carries its date
(data/buybacks.py). Free is the first few rows of each list and the counts;
the lists in full and each stock's own block are the subscriber's
(publish/gated.py).
"""
from __future__ import annotations

import datetime as dt
from typing import Any

from data import buybacks as source

LIST_ROWS = 40
ANNOUNCED_DAYS = 120
#: A window that opens within this many days is "about to", one that opened
#: within OPENED_DAYS "just has".
OPENING_DAYS = 10
OPENED_DAYS = 5
#: Below this, "bought back 0.01% of itself" is noise, not a buyer.
MIN_SPEND = 5e6
#: A share count has to move this much in a year to be on a list. Under it
#: is rounding, and stock pay roughly matched by buying.
SHRINKING_PCT = -1.0
DILUTING_PCT = 3.0

COPY = {
    "header": ("Companies buying their own stock: the programmes announced, what was actually "
               "spent, and when each company's window to buy is likely open."),
    "footer": ("From each company's own SEC filings. What was spent is the cash paid to "
               "repurchase stock in the last four quarters it has filed, so it is up to a "
               "quarter behind. A programme is permission to buy, not a purchase, and many are "
               "never completed. The window is an estimate from the company's reporting dates: "
               "by common practice a company stops buying about two weeks before a quarter ends "
               "and starts again two trading days after it reports, but no filing says so and a "
               "company with a pre-arranged plan can buy throughout. The share count is the "
               "weighted-average diluted count for the latest quarter or year filed against the "
               "same period a year before, restated for splits; it is what the buying actually "
               "achieved after stock issued to staff and for deals. Not a signal."),
}


def _pct(part: float | None, whole: float | None) -> float | None:
    if not part or not whole or whole <= 0:
        return None
    share = 100.0 * part / whole
    # No company buys back most of itself in a year. A figure like that is
    # two numbers that do not belong together (a share class, a stale count),
    # and is left out rather than printed.
    return round(share, 2) if share <= 60 else None


def block(facts: dict | None, events: list[dict], cap: float | None,
          reports, next_report, today: dt.date) -> dict | None:
    """One company's buybacks, for its own page. None when there is nothing
    filed and nothing announced."""
    if not facts and not events:
        return None
    facts = facts or {}
    shares = facts.get("shares")
    active = (facts.get("spent_ttm") or facts.get("quarters") or facts.get("authorized")
              or facts.get("remaining") or events)
    if not active and not (shares and shares["change_pct"] >= DILUTING_PCT):
        # Nothing bought, nothing announced and a share count that is not
        # growing: there is nothing to say on its page.
        return None
    ttm = facts.get("spent_ttm")
    out: dict[str, Any] = {
        "quarters": facts.get("quarters") or [],
        "spent_ttm": ttm,
        "spent_prior_ttm": facts.get("spent_prior_ttm"),
        "pct_cap": _pct(ttm, cap),
        "authorized": facts.get("authorized"),
        "remaining": facts.get("remaining"),
        # Whether the share count is actually falling, a year on.
        "shares": shares,
        "window": (source.window(facts.get("period_end"), reports or (), next_report, today)
                   if facts.get("quarters") else None),
        "announced": [{k: e.get(k) for k in ("filed", "kind", "amount", "total", "shares",
                                             "expires", "quote", "url")}
                      | {"pct_cap": _pct(e.get("amount"), cap)} | _reported(e) for e in events],
    }
    return out


def build(facts: dict[str, dict], events: list[dict], caps: dict[str, float | None],
          names: dict[str, str], universe: set[str], reported: dict[str, list],
          next_reports: dict[str, str | None], as_of: dt.date
          ) -> tuple[dict[str, Any] | None, dict[str, dict]]:
    """(the page's file, each stock's own block). The file is None until
    there is a figure or an announcement for anything in the universe."""
    by_symbol_events: dict[str, list[dict]] = {}
    for event in events:
        if event["symbol"] in universe:
            by_symbol_events.setdefault(event["symbol"], []).append(event)

    blocks: dict[str, dict] = {}
    for symbol in sorted(universe):
        found = block(facts.get(symbol), by_symbol_events.get(symbol, []), caps.get(symbol),
                      reported.get(symbol) or (), next_reports.get(symbol), as_of)
        if found:
            blocks[symbol] = found
    if not blocks:
        return None, {}

    def row(symbol: str) -> dict:
        b = blocks[symbol]
        last = (b["quarters"] or [None])[-1]
        return {"symbol": symbol, "name": names.get(symbol, symbol),
                "spent_ttm": b["spent_ttm"], "spent_prior_ttm": b["spent_prior_ttm"],
                "pct_cap": b["pct_cap"], "last_quarter": last,
                "authorized": b["authorized"], "remaining": b["remaining"],
                "window": b["window"], "shares": b.get("shares")}

    # The share count a year on, for every company that files one: who is
    # really shrinking, and who is growing whatever it spends.
    counted = {s: (facts.get(s) or {}).get("shares") for s in universe}
    counted = {s: c for s, c in counted.items() if c}
    shrinking = sorted((s for s, c in counted.items() if c["change_pct"] <= SHRINKING_PCT),
                       key=lambda s: counted[s]["change_pct"])
    diluting = sorted((s for s, c in counted.items() if c["change_pct"] >= DILUTING_PCT),
                      key=lambda s: -counted[s]["change_pct"])

    def count_row(symbol: str) -> dict:
        b = blocks.get(symbol) or {}
        return {"symbol": symbol, "name": names.get(symbol, symbol), "shares": counted[symbol],
                "spent_ttm": b.get("spent_ttm"), "pct_cap": b.get("pct_cap"),
                "last_quarter": None, "authorized": None, "remaining": None, "window": None,
                "spent_prior_ttm": None}

    buying = [s for s, b in blocks.items() if (b["spent_ttm"] or 0) >= MIN_SPEND]
    spenders = sorted(buying, key=lambda s: -blocks[s]["spent_ttm"])
    by_size = sorted((s for s in buying if blocks[s]["pct_cap"]),
                     key=lambda s: -blocks[s]["pct_cap"])

    def days_to(text: str | None) -> int | None:
        try:
            return (dt.date.fromisoformat(str(text)) - as_of).days
        except (TypeError, ValueError):
            return None

    opening, opened = [], []
    for symbol in spenders:
        w = blocks[symbol]["window"]
        if not w:
            continue
        if w["state"] == "closed":
            ahead = days_to(w["until"])
            if ahead is not None and 0 <= ahead <= OPENING_DAYS:
                opening.append((ahead, symbol))
        elif w.get("since"):
            behind = days_to(w["since"])
            if behind is not None and -OPENED_DAYS <= behind <= 0:
                opened.append((-behind, symbol))
    # Soonest first; among those, the larger buyer.
    opening.sort(key=lambda pair: (pair[0], -blocks[pair[1]]["spent_ttm"]))
    opened.sort(key=lambda pair: (pair[0], -blocks[pair[1]]["spent_ttm"]))

    first = (as_of - dt.timedelta(days=ANNOUNCED_DAYS)).isoformat()
    announced = []
    for event in events:
        symbol = event["symbol"]
        if symbol not in universe or event["filed"] < first:
            continue
        announced.append({
            "symbol": symbol, "name": names.get(symbol, symbol),
            "filed": event["filed"], "kind": event["kind"], "amount": event["amount"],
            "total": event["total"], "shares": event["shares"], "expires": event["expires"],
            "pct_cap": _pct(event["amount"], caps.get(symbol)),
            "quote": event["quote"], "url": event["url"]} | _reported(event))

    lists = {
        "announced": announced,
        "spenders": [row(s) for s in spenders[:LIST_ROWS]],
        "by_size": [row(s) for s in by_size[:LIST_ROWS]],
        "opening": [row(s) for _, s in opening[:LIST_ROWS]],
        "opened": [row(s) for _, s in opened[:LIST_ROWS]],
        "shrinking": [count_row(s) for s in shrinking[:LIST_ROWS]],
        "diluting": [count_row(s) for s in diluting[:LIST_ROWS]],
    }
    payload = {
        "as_of": as_of.isoformat(),
        "counts": {"companies": len(blocks), "buying": len(buying),
                   "announced": len(announced), "announced_days": ANNOUNCED_DAYS,
                   "announced_week": sum(
                       1 for a in announced
                       if a["filed"] >= (as_of - dt.timedelta(days=7)).isoformat()),
                   "opening": len(opening), "opened": len(opened),
                   "spent_ttm": round(sum(blocks[s]["spent_ttm"] for s in buying)),
                   "counted": len(counted), "shrinking": len(shrinking), "diluting": len(diluting),
                   # Buying, and the share count did not fall: the spend went
                   # on offsetting stock issued, not on shrinking the company.
                   "buying_not_shrinking": sum(
                       1 for s in buying if s in counted and counted[s]["change_pct"] > SHRINKING_PCT)},
        "lists": {key: {"total": {"spenders": len(spenders), "by_size": len(by_size),
                                  "opening": len(opening), "opened": len(opened),
                                  "announced": len(announced), "shrinking": len(shrinking),
                                  "diluting": len(diluting)}[key],
                        "rows": rows} for key, rows in lists.items()},
        "labels": {"announced": "Announced", "spenders": "Buying most",
                   "by_size": "Against its size", "opening": "Window opening",
                   "opened": "Window just opened", "shrinking": "Share count falling",
                   "diluting": "Share count rising"},
        "copy": COPY,
    }
    return payload, blocks


def _reported(event: dict) -> dict:
    """For a programme taken from a press report: who reported it. Nothing
    for one read from a filing."""
    from data import pressbuybacks                    # noqa: PLC0415
    by = pressbuybacks.publisher(event.get("read_by"))
    return {"reported_by": by} if by else {}


def message(events: list[dict], names: dict[str, str], caps: dict[str, float | None],
            site: str) -> str | None:
    """The line for the room: one bullet a programme, largest first. None
    when there is nothing new to say."""
    if not events:
        return None
    words = {"new": "new programme", "increase": "added to its programme",
             "accelerated": "accelerated repurchase", "tender": "tender offer"}

    def money(amount: float | None) -> str:
        if not amount:
            return ""
        return f"${amount / 1e9:.1f}B" if amount >= 1e9 else f"${amount / 1e6:.0f}M"
    lines = []
    for e in sorted(events, key=lambda e: -(e.get("amount") or 0)):
        symbol = e["symbol"]
        size = money(e.get("amount"))
        share = _pct(e.get("amount"), caps.get(symbol))
        detail = " ".join(part for part in (
            size, f"({share:.1f}% of its market value)" if share else "",
            f"through {e['expires']}" if e.get("expires") else "") if part)
        by = _reported(e).get("reported_by")
        when = (f" · reported {e['filed']} by {by}; no SEC filing for it" if by
                else f" · filed {e['filed']}")
        lines.append(f"- **{symbol}** {names.get(symbol, '')}: {words.get(e['kind'], e['kind'])}"
                     + (f", {detail}" if detail else "") + when)
    head = "**Buybacks announced**" if len(lines) > 1 else "**Buyback announced**"
    from publish.filings import fit                  # a busy night keeps its link
    return "\n".join([head, *fit(lines), f"<{site}/stocks/flows/buybacks>"])
