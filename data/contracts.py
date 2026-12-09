"""Government contracts: new federal awards to the companies this site follows.

From USAspending, the Treasury's public record of federal spending. Each
night the largest new contract awards of the last four months are asked for,
and each recipient is matched to a followed company: by its own name, or by
its parent's, which the same source gives. General Dynamics wins ships as
National Steel and Shipbuilding, and Palantir sells to the government as
Palantir USG.

Two things a reader has to know, and the page says both.

**The Defense Department's awards arrive about ninety days late.** The
department holds its procurement data back that long. A civilian agency's
award (NASA, Veterans Affairs, Homeland Security, Energy) is here within
days; a Pentagon award is here a season after the Pentagon announced it.
Every award is dated the day it was signed, never the day it was seen, so a
late one sorts where it belongs and is not sent to anyone as news.

**The figure is what has been obligated, not what the contract could be
worth.** A five-year contract with a ceiling in the billions shows the first
order placed under it.

Matching is by name and deliberately strict: a recipient this cannot place
with certainty is left out. A missed award costs a row; a contract pinned on
the wrong company is a false statement about it.
"""
from __future__ import annotations

import datetime as dt
import json
import logging
import re
import time

import requests

from data import filings, settings, store

log = logging.getLogger(__name__)

SEARCH = "https://api.usaspending.gov/api/v2/search/spending_by_award/"
RECIPIENT = "https://api.usaspending.gov/api/v2/recipient/{id}/"
AWARD_PAGE = "https://www.usaspending.gov/award/{id}"
AGENT = "tape-research"
KV_PARENTS = "contracts.parents"
KV_DAY = "contracts.fetched_on"
#: Awards smaller than this are not asked for.
MIN_AMOUNT = 20_000_000
#: How far back a new award is asked for: the Defense Department's lag and
#: a month of slack.
WINDOW_DAYS = 125
PAGES = 3
PAGE_ROWS = 100
#: Parent lookups a night; each is one request, kept for good once made.
PARENT_BUDGET = 80
#: Contracts: definitive contracts, purchase orders, delivery orders, BPA calls.
CONTRACT_CODES = ["A", "B", "C", "D"]

_SUFFIX = re.compile(
    r"\b(?:INCORPORATED|INC|CORPORATION|CORP|COMPANY|CO|LLC|L L C|LTD|LIMITED|PLC|LP|L P|NV|SA|AG|"
    r"HOLDINGS?|THE|CLASS [A-C]|COMMON STOCK|COMMON SHARES|ORDINARY SHARES|"
    r"AMERICAN DEPOSITARY SHARES?|NEW)\b")
#: Names a company contracts under that its listing does not carry, by the
#: name as normalised below. Only the well known; the parent lookup does the rest.
ALIASES = {
    "GENERAL ELECTRIC": "GE", "INTERNATIONAL BUSINESS MACHINES": "IBM", "BOEING": "BA",
    "RAYTHEON": "RTX", "LOCKHEED MARTIN": "LMT", "NORTHROP GRUMMAN SYSTEMS": "NOC",
    "NORTHROP GRUMMAN": "NOC", "GENERAL DYNAMICS": "GD", "L3HARRIS TECHNOLOGIES": "LHX",
    "HUNTINGTON INGALLS": "HII", "HUNTINGTON INGALLS INDUSTRIES": "HII",
    "BOOZ ALLEN HAMILTON": "BAH", "SCIENCE APPLICATIONS INTERNATIONAL": "SAIC",
    "LEIDOS": "LDOS", "CACI": "CACI", "HONEYWELL INTERNATIONAL": "HON",
    "MICROSOFT": "MSFT", "AMAZON WEB SERVICES": "AMZN", "ORACLE AMERICA": "ORCL",
    "DELL FEDERAL SYSTEMS": "DELL", "ACCENTURE FEDERAL SERVICES": "ACN",
}


def normal(name: str) -> str:
    """A company name with its punctuation and legal suffixes taken off."""
    text = re.sub(r"[^A-Z0-9& ]", " ", (name or "").upper().replace(".", ""))
    text = _SUFFIX.sub(" ", text)
    return " ".join(text.split())


def index(names: dict[str, str]) -> dict[str, str]:
    """{normalised company name: symbol} for the followed companies. A name
    two companies share is left out: it cannot place an award."""
    seen: dict[str, str | None] = {}
    for symbol, name in names.items():
        key = normal(name)
        if len(key) < 3:
            continue
        seen[key] = None if key in seen and seen[key] != symbol else symbol
    return {key: symbol for key, symbol in seen.items() if symbol}


def place(recipient: str, parents: list[str], by_name: dict[str, str], universe: set[str]) -> str | None:
    """The followed company an award belongs to, or None. The recipient's own
    name first, then each parent's; an alias only for a company followed."""
    for name in [recipient, *parents]:
        key = normal(name)
        if key in by_name:
            return by_name[key]
        alias = ALIASES.get(key)
        if alias and alias in universe:
            return alias
    return None


def tidy(description: str) -> str:
    """A contract's description, which the source shouts, in sentence case
    and cut at a word."""
    text = " ".join((description or "").split())
    text = re.sub(r"^(?:IGF::[A-Z,:]+::IGF|EXPRESS REPORT:)\s*", "", text)
    if not text:
        return ""
    text = text[0].upper() + text[1:].lower()
    if len(text) > 140:
        text = text[:140].rsplit(" ", 1)[0] + "…"
    return text


def _parents(conn) -> dict[str, list[str]]:
    try:
        kept = json.loads(store.get_kv(conn, KV_PARENTS, "") or "{}")
        return kept if isinstance(kept, dict) else {}
    except (TypeError, ValueError):
        return {}


def refresh(conn, names: dict[str, str], today: dt.date, notice=None,
            sleep=time.sleep, session=None) -> dict:
    """Ask for the new awards and keep the ones that belong to a followed
    company. Never raises. Returns {"status", "awards", "kept", "looked_up"}."""
    out = {"status": "ok", "awards": 0, "kept": 0, "looked_up": 0}
    if settings.get("data.provider") == "synthetic":
        return dict(out, status="skipped")
    if store.get_kv(conn, KV_DAY, "") == today.isoformat():
        return dict(out, status="fresh")
    try:
        session = session or requests.Session()
        headers = {"User-Agent": AGENT, "Content-Type": "application/json"}
        awards = []
        for page in range(1, PAGES + 1):
            reply = session.post(SEARCH, headers=headers, timeout=60, json={
                "filters": {
                    "award_type_codes": CONTRACT_CODES,
                    "time_period": [{"start_date": (today - dt.timedelta(days=WINDOW_DAYS)).isoformat(),
                                     "end_date": today.isoformat(), "date_type": "new_awards_only"}],
                    "award_amounts": [{"lower_bound": MIN_AMOUNT}]},
                "fields": ["Award ID", "Recipient Name", "Award Amount", "Awarding Agency",
                           "Base Obligation Date", "Description", "recipient_id"],
                "sort": "Award Amount", "order": "desc", "limit": PAGE_ROWS, "page": page})
            sleep(0.5)
            if reply.status_code != 200:
                raise ValueError(f"HTTP {reply.status_code}")
            rows = reply.json().get("results") or []
            awards += rows
            if len(rows) < PAGE_ROWS:
                break
        out["awards"] = len(awards)
        by_name, universe = index(names), set(names)
        parents = _parents(conn)
        for award in awards:
            key = str(award.get("generated_internal_id") or "")
            signed = str(award.get("Base Obligation Date") or "")[:10]
            amount = award.get("Award Amount")
            if not key or not signed or not amount:
                continue
            recipient = str(award.get("Recipient Name") or "")
            rid = str(award.get("recipient_id") or "")
            symbol = place(recipient, parents.get(rid, []), by_name, universe)
            if symbol is None and rid and rid not in parents and out["looked_up"] < PARENT_BUDGET:
                out["looked_up"] += 1
                found = session.get(RECIPIENT.format(id=rid), headers=headers, timeout=30)
                sleep(0.3)
                parents[rid] = ([str(p.get("parent_name") or "") for p in found.json().get("parents") or []]
                                if found.status_code == 200 else [])
                symbol = place(recipient, parents[rid], by_name, universe)
            if symbol is None:
                continue
            try:
                day = dt.date.fromisoformat(signed)
            except ValueError:
                continue
            detail = {"amount": float(amount), "agency": award.get("Awarding Agency"),
                      "what": tidy(award.get("Description")), "recipient": recipient.title(),
                      "award_id": award.get("Award ID")}
            if filings.note_event(conn, f"usa-{key}", "contract", symbol, day, detail,
                                  url=AWARD_PAGE.format(id=key), read_by="list"):
                out["kept"] += 1
        store.set_kv(conn, KV_PARENTS, json.dumps(parents, separators=(",", ":")))
        store.set_kv(conn, KV_DAY, today.isoformat())
        conn.commit()
        if notice:
            notice(f"Government contracts: {out['awards']} new awards of ${MIN_AMOUNT / 1e6:.0f}M or more, "
                   f"{out['kept']} newly kept for followed companies, {out['looked_up']} parents looked up.")
        return out
    except Exception as exc:                          # noqa: BLE001 - never the nightly
        conn.rollback()
        if notice:
            notice(f"Government contracts not read ({type(exc).__name__}: {str(exc)[:120]}).")
        return dict(out, status="down")
