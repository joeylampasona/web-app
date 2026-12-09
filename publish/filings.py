"""Recent filings, as the site shows them: Stocks › Flows › Filings and a
block on each stock's own page.

Five lists, because they answer five different questions:

- **Red flags**: the filings a holder would want to know about tonight. A
  company saying its past statements cannot be relied on, changing its
  auditor, being told it is failing a listing rule, a bankruptcy, a debt
  called in, a write-down. Taken from the 8-K's item number, which is the
  company's own label for what it is filing.
- **Executive changes**: a chief executive, chief financial officer, chief
  operating officer, president or chair leaving or arriving, read from the
  filing itself.
- **Restructuring**: closures and layoffs the company expects to cost it.
- **Offerings**: the company selling stock (a priced sale, a programme to
  sell into the market over time, a private sale), or its holders
  registering theirs for sale. Read from the prospectus cover
  (data/offerings.py), with the size against the company's market value.
- **Large holders**: someone reporting more than 5% of the company, and
  whether they filed as a holder who may push for change (13D) or a passive
  one (13G). Read from the filing's own fields (data/stakes.py).

A flag is a fact that a filing exists, not a verdict. An auditor change is
often routine and a write-down is often overdue; the page says what was
filed and links it. Free is the first few rows of each list; the lists in
full and each stock's own block are the subscriber's (publish/gated.py).
"""
from __future__ import annotations

import datetime as dt
from typing import Any

from data import filings as source

LIST_ROWS = 60
DAYS = 120

LISTS = {"flags": "Red flags", "executives": "Executive changes", "restructuring": "Restructuring",
         "offerings": "Offerings", "stakes": "Large holders"}

ROLE = {"CEO": "chief executive", "CFO": "chief financial officer",
        "COO": "chief operating officer", "President": "president", "Chair": "chair"}
REASON = {"resigned": "resigned", "retired": "retiring", "terminated": "removed",
          "died": "died", "interim": "interim", "promoted": "from inside the company"}

COPY = {
    "header": ("What the companies this site follows told the SEC in the last few days, where "
               "it is the kind of thing a holder would want to hear tonight."),
    "footer": ("From 8-K filings, prospectus supplements and Schedules 13D and 13G. A red flag "
               "is taken from the item number the company filed under and says that the filing "
               "exists, not what to make of it: an auditor change is often routine and a "
               "write-down often overdue. Executive changes and offerings are read from the "
               "filing's own text; the sentence quoted is the company's. An at-the-market "
               "programme is permission to sell up to an amount, not a sale. A large holder's "
               "stake is as of the event date it reports, which can be days before it files. "
               "Found the evening a filing is made, not the minute. Not a signal."),
}


def dollars(amount: float | None) -> str:
    if not amount:
        return ""
    if amount >= 1e9:
        return f"${amount / 1e9:.1f}B"
    return f"${amount / 1e6:.0f}M" if amount >= 1e7 else f"${amount / 1e6:.1f}M"


def _count(shares: float | None) -> str:
    if not shares:
        return ""
    if shares >= 1e9:
        return f"{shares / 1e9:.1f}B"
    return f"{shares / 1e6:.1f}M" if shares >= 1e6 else f"{shares:,.0f}"


def _offering(detail: dict) -> str:
    """A sale of stock in a line: who is selling, how, and how much."""
    size, shares, price = dollars(detail.get("amount")), _count(detail.get("shares")), detail.get("price")
    stock = "convertible notes" if detail.get("security") == "convertible" else "stock"
    if detail.get("how") == "resale" or detail.get("seller") == "holders":
        return (f"Holders are selling {shares} shares" if shares else "Holders are selling shares") \
            + "; the company gets none of the money"
    if detail.get("how") == "atm":
        return (f"Can sell up to {size} of stock into the market over time" if size
                else "Set up a programme to sell stock into the market over time")
    if detail.get("preliminary"):
        return f"Launching a sale of {stock}" + (f", {shares} shares" if shares and stock == "stock" else "") \
            + (f", about {size}" if size else "") + "; not yet priced"
    if stock == "stock" and shares and price:
        return f"Selling {shares} shares at ${price:,.2f}" + (f", {size}" if size else "")
    return f"Selling {size} of {stock}" if size else f"Selling {stock}"


def _stake(detail: dict) -> str:
    """A holder over 5% in a line."""
    holders = [h for h in detail.get("holders") or [] if h]
    who = holders[0] if holders else "A holder"
    if holders and (len(holders) > 1 or detail.get("more_holders")):
        who += " and others"
    percent = detail.get("percent")
    stake = f"{percent:.1f}%" if percent else "more than 5%"
    form = detail.get("form")
    if form == "13D/A":
        return f"{who} updated its stake: {stake}" if percent else f"{who} updated its filing as a large holder"
    if form == "13D":
        return f"{who} reported {stake} and may seek to influence the company"
    return f"{who} reported a passive stake of {stake}"


def describe(event: dict) -> str:
    """One event in a line of plain words."""
    kind, detail = event["kind"], event.get("detail") or {}
    if kind == "offering":
        return _offering(detail)
    if kind == "stake":
        return _stake(detail)
    if kind in source.LABELS:
        return source.LABELS[kind]
    role = ROLE.get(detail.get("role"), "senior officer")
    person = detail.get("person") or ""
    reason = REASON.get(detail.get("reason"))
    if kind == "departure":
        line = f"{person or 'Its ' + role} is leaving" + (f" as {role}" if person else "")
        return line + (f" ({reason})" if reason and reason not in ("interim", "from inside the company") else "")
    line = f"{person or 'A new ' + role} named" + (f" {role}" if person else "")
    return line + (f" ({reason})" if reason in ("interim", "from inside the company") else "")


def _row(event: dict, names: dict[str, str], caps: dict[str, float | None]) -> dict:
    detail = event.get("detail") or {}
    row = {"symbol": event["symbol"], "name": names.get(event["symbol"], event["symbol"]),
           "filed": event["filed"], "kind": event["kind"], "what": describe(event),
           "role": detail.get("role"), "person": detail.get("person") or None,
           "effective": detail.get("effective"), "reason": detail.get("reason"),
           "quote": event.get("quote") or "", "url": event.get("url") or ""}
    if event["kind"] == "offering":
        amount, cap = detail.get("amount"), caps.get(event["symbol"])
        share = 100 * amount / cap if amount and cap else None
        row.update({"form": detail.get("form"), "how": detail.get("how"), "amount": amount,
                    # Past the company's own value is a misreading, not a deal.
                    "pct_cap": round(share, 1) if share is not None and share <= 100 else None})
    elif event["kind"] == "stake":
        row.update({"form": detail.get("form"), "percent": detail.get("percent"),
                    "effective": detail.get("event_date")})
    return row


def build(events: list[dict], names: dict[str, str], universe: set[str], as_of: dt.date,
          caps: dict[str, float | None] | None = None
          ) -> tuple[dict[str, Any] | None, dict[str, list[dict]]]:
    """(the page's file, each stock's own recent events). The file is always
    built once the tracker has run, even with empty lists: "nothing was filed"
    is an answer and is different from "not built yet"."""
    first = (as_of - dt.timedelta(days=DAYS)).isoformat()
    rows = [(_row(e, names, caps or {}), e["group"]) for e in events
            if e["symbol"] in universe and e["filed"] >= first]
    lists: dict[str, list[dict]] = {key: [] for key in LISTS}
    by_symbol: dict[str, list[dict]] = {}
    for row, group in rows:
        lists[group].append(row)
        by_symbol.setdefault(row["symbol"], []).append(
            {k: v for k, v in row.items() if k not in ("symbol", "name")} | {"group": group})
    # Holders who may push for change before the passive ones, each newest
    # first: index funds crossing 5% are many and would bury them.
    lists["stakes"].sort(key=lambda row: row.get("form") == "13G")
    week = (as_of - dt.timedelta(days=7)).isoformat()
    payload = {
        "as_of": as_of.isoformat(),
        "days": DAYS,
        "counts": {key: len(found) for key, found in lists.items()}
                  | {"week": sum(1 for row, _ in rows if row["filed"] >= week)},
        "lists": {key: {"total": len(found), "rows": found[:LIST_ROWS]}
                  for key, found in lists.items()},
        "labels": LISTS,
        "copy": COPY,
    }
    return payload, by_symbol


def worth_posting(event: dict) -> bool:
    """Whether the room is told. The serious flags, a chief executive or
    chief financial officer leaving or arriving, the company selling stock,
    and a new holder who may push for change. A write-down, a restructuring
    charge, the other offices, a private sale, holders reselling and passive
    stakes are on the page."""
    if event["kind"] in source.URGENT:
        return True
    detail = event.get("detail") or {}
    if event["kind"] == "offering":
        # The company selling stock. Holders reselling is on the page.
        return detail.get("seller") != "holders"
    if event["kind"] == "stake":
        return detail.get("form") == "13D"
    return (event["kind"] in ("departure", "appointment")
            and (event.get("detail") or {}).get("role") in ("CEO", "CFO"))


def message(events: list[dict], names: dict[str, str], site: str) -> str | None:
    """One message: a bullet an event, flags first. None when there is nothing."""
    if not events:
        return None
    ordered = sorted(events, key=lambda e: (0 if e["kind"] in source.URGENT else 1, e["symbol"]))
    lines = [f"- **{e['symbol']}** {names.get(e['symbol'], '')}: {describe(e)} · filed {e['filed']}"
             for e in ordered]
    return "\n".join(["**Filings worth knowing**", *fit(lines), f"<{site}/stocks/flows/filings>"])


def fit(lines: list[str], room: int = 1600) -> list[str]:
    """As many bullets as a Discord message holds with its heading and link,
    and a count of the rest. A busy night is cut at a bullet, not mid-word,
    and never loses the link."""
    kept, used = [], 0
    for line in lines:
        if used + len(line) + 1 > room:
            break
        kept.append(line)
        used += len(line) + 1
    left = len(lines) - len(kept)
    return kept + ([f"- and {left} more on the page"] if left else [])
