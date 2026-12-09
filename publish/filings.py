"""Recent filings, as the site shows them: Stocks › Flows › Filings and a
block on each stock's own page.

Three lists for now, because they answer three different questions:

- **Red flags**: the filings a holder would want to know about tonight. A
  company saying its past statements cannot be relied on, changing its
  auditor, being told it is failing a listing rule, a bankruptcy, a debt
  called in, a write-down. Taken from the 8-K's item number, which is the
  company's own label for what it is filing.
- **Executive changes**: a chief executive, chief financial officer, chief
  operating officer, president or chair leaving or arriving, read from the
  filing itself.
- **Restructuring**: closures and layoffs the company expects to cost it.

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

LISTS = {"flags": "Red flags", "executives": "Executive changes", "restructuring": "Restructuring"}

ROLE = {"CEO": "chief executive", "CFO": "chief financial officer",
        "COO": "chief operating officer", "President": "president", "Chair": "chair"}
REASON = {"resigned": "resigned", "retired": "retiring", "terminated": "removed",
          "died": "died", "interim": "interim", "promoted": "from inside the company"}

COPY = {
    "header": ("What the companies this site follows told the SEC in the last few days, where "
               "it is the kind of thing a holder would want to hear tonight."),
    "footer": ("From 8-K filings. A red flag is taken from the item number the company filed "
               "under and says that the filing exists, not what to make of it: an auditor change "
               "is often routine and a write-down often overdue. Executive changes are read from "
               "the filing's own text; the sentence quoted is the company's. Found the evening a "
               "filing is made, not the minute. Not a signal."),
}


def describe(event: dict) -> str:
    """One event in a line of plain words."""
    kind, detail = event["kind"], event.get("detail") or {}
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


def _row(event: dict, names: dict[str, str]) -> dict:
    detail = event.get("detail") or {}
    return {"symbol": event["symbol"], "name": names.get(event["symbol"], event["symbol"]),
            "filed": event["filed"], "kind": event["kind"], "what": describe(event),
            "role": detail.get("role"), "person": detail.get("person") or None,
            "effective": detail.get("effective"), "reason": detail.get("reason"),
            "quote": event.get("quote") or "", "url": event.get("url") or ""}


def build(events: list[dict], names: dict[str, str], universe: set[str], as_of: dt.date
          ) -> tuple[dict[str, Any] | None, dict[str, list[dict]]]:
    """(the page's file, each stock's own recent events). The file is always
    built once the tracker has run, even with empty lists: "nothing was filed"
    is an answer and is different from "not built yet"."""
    first = (as_of - dt.timedelta(days=DAYS)).isoformat()
    rows = [(_row(e, names), e["group"]) for e in events
            if e["symbol"] in universe and e["filed"] >= first]
    lists: dict[str, list[dict]] = {key: [] for key in LISTS}
    by_symbol: dict[str, list[dict]] = {}
    for row, group in rows:
        lists[group].append(row)
        by_symbol.setdefault(row["symbol"], []).append(
            {k: v for k, v in row.items() if k not in ("symbol", "name")} | {"group": group})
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
    """Whether the room is told. The serious flags, and a chief executive or
    chief financial officer leaving or arriving. A write-down, a
    restructuring charge and the other offices are on the page."""
    if event["kind"] in source.URGENT:
        return True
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
