"""Offerings: a company selling stock, or its holders selling theirs.

A reader of the filing log (data/filings.py). When a company sells stock it
files a prospectus supplement, and the cover page says what is being sold, by
whom, how much and at what price. Three forms carry it:

- **424B5**, a takedown from a shelf: an underwritten or registered-direct
  sale, or an at-the-market programme under which the company may sell up to
  a stated amount over time. Often filed twice, once on launch ("subject to
  completion", no price) and once priced.
- **424B4**, a priced offering from its own registration.
- **424B7**, holders reselling shares they already own. Not dilution, since
  the company issues nothing, but it is supply.

The same forms are used for bonds, and large companies file them for bonds
far more often than for stock. So the cover is read and anything that is not
common equity or convertible into it is dropped. The reading is checked as
the others are: the quote must be on the cover and each figure must be one
the cover contains.

A private sale needs no reading: it is 8-K item 3.02, taken by item number
in data/filings.py.

The sandbox this was written in cannot fetch a filing from SEC, so the cover
reader was built on written examples and meets real ones in the nightly.
"""
from __future__ import annotations

import json
import logging
import os
import re
import sqlite3
import time

import requests

from data import edgar, filings

log = logging.getLogger(__name__)

FORMS = ("424B5", "424B4", "424B7")
#: The cover page is the first screen or two of the document.
COVER_CHARS = 6000
READ_BUDGET_SECONDS = 240

SECURITIES = ("common_equity", "convertible", "preferred", "debt", "other")
#: What dilutes, or could.
KEPT = ("common_equity", "convertible")
HOW = ("underwritten", "registered_direct", "atm", "resale", "other")
SELLERS = ("company", "holders", "both")

SCHEMA = {
    "type": "object",
    "properties": {
        "security": {"type": "string", "enum": list(SECURITIES)},
        "how": {"type": "string", "enum": list(HOW)},
        "seller": {"type": "string", "enum": list(SELLERS)},
        "preliminary": {"type": "boolean"},
        "amount_usd": {"type": ["number", "null"]},
        "shares": {"type": ["number", "null"]},
        "price": {"type": ["number", "null"]},
        "quote": {"type": "string"},
    },
    "required": ["security", "how", "seller", "preliminary", "amount_usd", "shares", "price", "quote"],
    "additionalProperties": False,
}

SYSTEM = """You read the cover page of a prospectus supplement a company filed with the SEC (form 424B5, 424B4 or 424B7) and report what is being offered.

- security: "common_equity" for common stock, ordinary shares, American depositary shares, units of stock and warrants, or pre-funded warrants; "convertible" for notes or preferred stock convertible into common stock; "preferred" for non-convertible preferred stock or depositary shares of it; "debt" for notes, bonds, debentures and structured notes; "other" for anything else.
- how: "atm" for an at-the-market programme, where the company may sell up to a stated amount from time to time through a sales agent; "underwritten" for a sale to or through underwriters at a set price; "registered_direct" for a sale directly to named or institutional investors; "resale" when existing holders are registering or selling shares they already own; "other" otherwise.
- seller: "company" when the company receives the proceeds, "holders" when selling stockholders do and the company receives none, "both" when both are selling.
- preliminary: true when the page says it is subject to completion or the price is left blank.
- amount_usd: the gross dollar amount being sold as stated on the page (the total public offering price, the aggregate principal amount, or for an at-the-market programme the maximum aggregate offering price), as a plain number of dollars. null when the page does not state one.
- shares: the number of shares offered, when stated, else null. Not the over-allotment option.
- price: the public offering price per share in dollars, when stated, else null.
- quote: the one sentence from the page that says what is being offered, copied exactly.

A page that only registers shares that may be issued later, on the conversion or exchange of other securities or under a plan, with no sale now, is security "other".

Use only what the page says."""

_MONEY = re.compile(r"\$\s?(\d[\d,]*(?:\.\d+)?)\s*(billion|million)?", re.IGNORECASE)
_DEBT = re.compile(
    r"\d(?:\.\d+)?\s?%\s+(?:[\w-]+\s+){0,4}(?:notes?|debentures?|bonds?)\b"
    r"|\b(?:senior|subordinated|floating\s+rate)\s+(?:[\w-]+\s+){0,2}notes?\s+due\b"
    r"|\bmedium-term\s+notes?\b|\bdepositary\s+shares,?\s+each\s+representing\b", re.IGNORECASE)
_CONVERTIBLE = re.compile(r"\bconvertible\b", re.IGNORECASE)
_EQUITY = re.compile(
    r"shares\s+of\s+(?:our\s+|its\s+)?(?:class\s+[a-c]\s+)?common\s+stock|\bcommon\s+shares\b"
    r"|\bordinary\s+shares\b|american\s+depositary\s+shares|pre-funded\s+warrants", re.IGNORECASE)
_ATM = re.compile(
    r"at[- ]the[- ]market|at\s+market\s+issuance|equity\s+distribution\s+agreement"
    r"|(?:open\s+market\s+)?sales?\s+agreement", re.IGNORECASE)
_UP_TO = re.compile(
    r"aggregate\s+(?:gross\s+)?(?:offering|sales?)\s+price\s+of\s+up\s+to\s+\$\s?(\d[\d,]*(?:\.\d+)?)\s*(billion|million)?",
    re.IGNORECASE)
_SHARES = re.compile(r"\b(\d{1,3}(?:,\d{3})+)\s+(?:shares|american\s+depositary\s+shares)\b", re.IGNORECASE)
_PRICE = re.compile(r"\$\s?(\d{1,5}(?:\.\d{1,4})?)\s+per\s+(?:share|ADS)\b", re.IGNORECASE)
_HOLDERS = re.compile(r"selling\s+(?:stock|share|security)holders?", re.IGNORECASE)
_NO_PROCEEDS = re.compile(r"will\s+not\s+receive\s+any\s+(?:of\s+the\s+)?proceeds", re.IGNORECASE)
_PRELIMINARY = re.compile(r"subject\s+to\s+completion", re.IGNORECASE)


def cover(text: str) -> str:
    """The cover page: the start of the document, cut at a line's end."""
    head = (text or "")[:COVER_CHARS]
    cut = head.rfind("\n")
    return head[:cut] if len(text or "") > COVER_CHARS and cut > COVER_CHARS // 2 else head


def _number(digits: str, unit: str = "") -> float:
    scale = {"billion": 1e9, "million": 1e6}.get((unit or "").lower(), 1.0)
    return float(digits.replace(",", "")) * scale


def read_by_pattern(page: str, form: str) -> dict:
    """A deliberately narrow reading for when there is no model: is this
    stock, who is selling, and the size where the cover states it plainly.
    When it cannot tell stock from bonds it says "other" and nothing is kept.
    """
    out = {"security": "other", "how": "other", "seller": "company", "preliminary": False,
           "amount_usd": None, "shares": None, "price": None, "quote": "", "read_by": "pattern"}
    equity, debt = _EQUITY.search(page), _DEBT.search(page)
    if not equity:
        out["security"] = "debt" if debt else "other"
        return out
    if debt and debt.start() < equity.start():
        # Notes named before any stock: a bond deal, unless the notes are
        # called convertible in their own title. The rule does not try to
        # size those.
        out["security"] = "convertible" if _CONVERTIBLE.search(debt.group(0)) else "debt"
        if out["security"] == "debt":
            return out
    else:
        out["security"] = "common_equity"
    out["preliminary"] = bool(_PRELIMINARY.search(page))
    holders = bool(_HOLDERS.search(page))
    if form == "424B7" or (holders and _NO_PROCEEDS.search(page)):
        out["how"], out["seller"] = "resale", "holders"
    elif _UP_TO.search(page) and _ATM.search(page):
        out["how"] = "atm"
    elif holders:
        out["seller"] = "both"
    sentence = next((" ".join(s.split()) for line in page.split("\n")
                     for s in filings._SENTENCE.split(line) if _EQUITY.search(s)), "")
    out["quote"] = sentence[-400:] if len(sentence) > 400 else sentence
    shares, price, ceiling = _SHARES.search(page), _PRICE.search(page), _UP_TO.search(page)
    if out["how"] == "atm" and ceiling:
        out["amount_usd"] = _number(*ceiling.groups())
    else:
        if shares:
            out["shares"] = _number(shares.group(1))
        if price and not out["preliminary"]:
            out["price"] = _number(price.group(1))
        if out["shares"] and out["price"] and out["security"] == "common_equity":
            out["amount_usd"] = out["shares"] * out["price"]
    return out


def read_by_model(page: str, symbol: str, name: str, form: str, client=None) -> dict | None:
    """The model's reading of the cover. None when it could not be asked or
    did not answer in the form asked for: the caller falls back to the rule."""
    try:
        import anthropic                               # noqa: PLC0415 - optional
    except ImportError:
        return None
    client = client or anthropic.Anthropic()
    try:
        response = client.messages.create(
            model=(os.environ.get("FILINGS_MODEL") or "").strip() or filings.MODEL,
            max_tokens=1200,
            output_config={"effort": "low",
                           "format": {"type": "json_schema", "schema": SCHEMA}},
            system=SYSTEM,
            messages=[{"role": "user", "content": (
                f"The cover page of a form {form} filed by {name or symbol} ({symbol}) follows, "
                f"between the markers.\n\n<cover>\n{page}\n</cover>")}],
        )
    except anthropic.APIError as exc:
        log.warning("offerings %s: the model did not answer (%s)", symbol, type(exc).__name__)
        return None
    if response.stop_reason in ("refusal", "max_tokens"):
        return None
    try:
        found = json.loads(next(b.text for b in response.content if b.type == "text"))
    except (StopIteration, ValueError):
        return None
    return dict(found, read_by="model") if isinstance(found, dict) else None


def checked(found: dict, page: str, form: str) -> dict | None:
    """What a reading may be trusted for, or None when it is not an offering
    of stock: the quote must be on the cover, and each figure must be one the
    cover contains (the total may also be the stated shares at the stated
    price)."""
    if not found or found.get("security") not in KEPT:
        return None
    flat = " ".join((page or "").split())
    quote = " ".join(str(found.get("quote") or "").split())[:400]
    if not quote or quote.lower()[:80] not in flat.lower():
        return None
    money = {round(_number(n, u), 2) for n, u in _MONEY.findall(flat)}
    counts = {_number(m) for m in re.findall(r"\b\d{1,3}(?:,\d{3})+\b", flat)}

    def stated(key: str, among: set[float]) -> float | None:
        try:
            value = float(found.get(key))
        except (TypeError, ValueError):
            return None
        if value <= 0:
            return None
        return value if any(abs(value - s) <= 0.005 * s for s in among if s > 0) else None
    shares = stated("shares", counts)
    price = stated("price", money)
    amount = stated("amount_usd", money | ({shares * price} if shares and price else set()))
    how = found.get("how") if found.get("how") in HOW else "other"
    seller = found.get("seller") if found.get("seller") in SELLERS else "company"
    if form == "424B7" and how == "other":
        how, seller = "resale", "holders"
    return {"security": found["security"], "how": how, "seller": seller,
            "preliminary": bool(found.get("preliminary")),
            "amount": amount, "shares": shares, "price": price,
            "quote": quote, "read_by": found.get("read_by") or "model"}


def read_new(conn: sqlite3.Connection, names: dict[str, str], today, *,
             budget_seconds: float = READ_BUDGET_SECONDS, notice=None,
             sleep=time.sleep, clock=time.monotonic,
             session: requests.Session | None = None) -> dict:
    """Open the logged prospectus supplements not yet read and keep the ones
    that sell stock.

    Never raises. Returns {"filings", "opened", "events", "status"}.
    """
    out = {"filings": 0, "opened": 0, "events": 0, "status": "ok"}
    try:
        session = session or requests.Session()
        agent = edgar._user_agent()
        use_model = filings.enabled()
        started = clock()
        for filing in filings.unread(conn, "offerings", FORMS, today):
            if clock() - started > filings.budget(budget_seconds):
                break
            out["filings"] += 1
            got = filings.filing_text(session, filing["cik"], filing, agent, sleep, exhibits=False)
            if got is None:
                continue                               # opened again tomorrow
            out["opened"] += 1
            page = cover(got[0])
            symbol = filing["symbol"]
            reading = (read_by_model(page, symbol, names.get(symbol, ""), filing["form"])
                       if use_model else None)
            if reading is None:
                reading = read_by_pattern(page, filing["form"])
            kept = checked(reading, page, filing["form"])
            if kept:
                detail = {k: kept[k] for k in ("security", "how", "seller", "preliminary",
                                                "amount", "shares", "price")}
                detail["form"] = filing["form"]
                if filings._store_event(conn, filing, "offering", detail, kept["quote"], kept["read_by"]):
                    out["events"] += 1
                    if notice:
                        notice(f"offerings: {symbol} {kept['how']} {kept['security']}")
            filings.mark_read(conn, "offerings", filing["accession"])
            conn.commit()
        conn.commit()
        return out
    except Exception as exc:                          # noqa: BLE001 - never the nightly
        conn.rollback()
        out["status"] = "down"
        if notice:
            notice(f"offerings: {type(exc).__name__}: {str(exc)[:160]}; stopped there.")
        return out
