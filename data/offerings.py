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


# ---- the lock-up that comes with a sale
#
# When a company sells stock through underwriters, it and its directors,
# officers and often its large holders agree not to sell more for a stated
# number of days, usually 30 to 180, counted from the prospectus. The term is
# in the body of the document, not on the cover, in a sentence of a settled
# shape. It is taken by rule and only when the sentence is plainly about a
# restriction on selling: the same phrase, "N days from the date of this
# prospectus supplement", is also how the underwriters' option to buy more
# shares is described, and that one is not a lock-up.
_LOCKUP_TERM = re.compile(
    r"(?:[a-z-]+\s+)?\(?(\d{2,3})\)?[\s-]*days?\s+"
    r"(?:after|from|following)\s+(?:and\s+including\s+)?the\s+date\s+of\s+(?:this|the)\s+"
    r"(?:final\s+)?(?:prospectus|underwriting\s+agreement|offering)",
    re.IGNORECASE)
#: "the 90-day lock-up period", "a 60-day restricted period".
_LOCKUP_NAMED = re.compile(
    r"\b(\d{2,3})[\s-]+day\s+(?:\W?lock[- ]?up\W?|restricted)\s+period", re.IGNORECASE)
_RESTRICTS = re.compile(
    r"lock[- ]?up|restricted\s+period|no\s+sales\s+of\s+similar\s+securities"
    r"|not\s+to\s+(?:offer|sell|dispose|pledge|transfer)"
    r"|(?:will|shall|may)\s+not\b.{0,220}?\b(?:offer|sell|dispose|pledge|transfer|hedge|issue)"
    r"|agreed\s+(?:that|not)\b"
    r"|without\s+the\s+prior\s+written\s+consent", re.IGNORECASE)
_OPTION = re.compile(
    r"option\s+to\s+purchase|option\s+(?:is\s+)?exercisable|additional\s+(?:shares|ADSs|securities)"
    r"|over-?allotment|exercis(?:e|able)\s+(?:this|the|their)\s+option", re.IGNORECASE)
LOCKUP_MIN_DAYS, LOCKUP_MAX_DAYS = 30, 365
LOCKUP_LOOKBACK_DAYS = 380
#: How far either side of the term its meaning is looked for.
_BEFORE, _AFTER = 420, 260


def _is_restriction(flat: str, start: int, end: int) -> bool:
    """Whether a term of days found at `start` is a promise not to sell.

    The first rule read a sentence at a time, and real prospectuses broke
    it: the sentence that carries the term also names the underwriters,
    "Goldman Sachs & Co. LLC", and a full stop inside a name ended the
    sentence before the words that said what was promised. So the text
    around the term is read instead, and the term belongs to whichever is
    nearer before it: words of restriction, or the underwriters' option to
    buy more shares, which is described with the same phrase.
    """
    before, after = flat[max(0, start - _BEFORE):start], flat[end:end + _AFTER]
    held = [m.end() for m in _RESTRICTS.finditer(before)]
    option = [m.end() for m in _OPTION.finditer(before)]
    if option and (not held or option[-1] > held[-1]):
        return False
    return bool(held) or bool(_RESTRICTS.search(after))


def lockup(text: str) -> dict | None:
    """{"days", "quote"}: how long the sellers agreed not to sell more, and
    the passage that says so. The longest term stated, since a company and
    its insiders are sometimes held for different lengths and the last
    shares to come free are the ones a holder is waiting on. None when the
    document states none in a form this can be sure of."""
    flat = " ".join((text or "").split())
    best: tuple[int, int, int] | None = None
    for found in list(_LOCKUP_TERM.finditer(flat)) + list(_LOCKUP_NAMED.finditer(flat)):
        days = int(found.group(1))
        if not LOCKUP_MIN_DAYS <= days <= LOCKUP_MAX_DAYS:
            continue
        named = found.re is _LOCKUP_NAMED
        if not named and not _is_restriction(flat, found.start(), found.end()):
            continue
        if best is None or days > best[0]:
            best = (days, found.start(), found.end())
    if not best:
        return None
    days, start, end = best
    return {"days": days, "quote": _passage(flat, start, end)}


def _passage(flat: str, start: int, end: int, either: int = 180) -> str:
    """The words around a match, cut at spaces, for the quote."""
    left = flat.rfind(" ", 0, max(0, start - either)) + 1
    right = flat.find(" ", min(len(flat), end + either))
    piece = flat[left:right if right != -1 else len(flat)].strip()
    return ("… " if left > 0 else "") + piece[:400] + (" …" if right != -1 else "")


def lockup_miss(text: str) -> str:
    """For the log, when no term was read: the passage that looks most like
    one, so a wording the rule does not know can be seen and learnt. A term
    of days counted from the prospectus first, then any mention of a
    lock-up. Empty when the document has neither."""
    flat = " ".join((text or "").split())
    found = (_LOCKUP_TERM.search(flat)
             or re.search(r"\bdays?\s+(?:after|from|following)\s+the\s+date\s+of\s+(?:this|the)", flat, re.IGNORECASE)
             or re.search(r"lock[- ]?up", flat, re.IGNORECASE))
    return _passage(flat, found.start(), found.end(), 150)[:340] if found else ""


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
                # A priced sale through underwriters, or holders selling
                # through them: how long the sellers are held from selling
                # more. Not a programme that sells over time, and not a
                # launch, whose clock has not started.
                held = (lockup(got[0]) if kept["how"] != "atm" and not kept["preliminary"]
                        else None)
                if held:
                    detail["lockup_days"] = held["days"]
                    detail["lockup_quote"] = held["quote"]
                elif notice and kept["how"] != "atm" and not kept["preliminary"]:
                    notice(f"offerings: {symbol} no lock-up read: {lockup_miss(got[0]) or 'no such sentence'}")
                if filings._store_event(conn, filing, "offering", detail, kept["quote"], kept["read_by"]):
                    out["events"] += 1
                    if notice:
                        notice(f"offerings: {symbol} {kept['how']} {kept['security']}")
            filings.mark_read(conn, "offerings", filing["accession"])
            # Its lock-up was looked for just now, in the same reading.
            filings.mark_read(conn, LOCKUP_READER, filing["accession"])
            conn.commit()
        conn.commit()
        return out
    except Exception as exc:                          # noqa: BLE001 - never the nightly
        conn.rollback()
        out["status"] = "down"
        if notice:
            notice(f"offerings: {type(exc).__name__}: {str(exc)[:160]}; stopped there.")
        return out


#: The mark a filing gets once its lock-up has been looked for. The number
#: goes up when the rule learns a wording, so the ones it missed are looked
#: at again with the new rule and the rest are not.
LOCKUP_READER = "offering_lockups_3"


def read_lockups(conn: sqlite3.Connection, today, *,
                 budget_seconds: float = READ_BUDGET_SECONDS, notice=None,
                 sleep=time.sleep, clock=time.monotonic,
                 session: requests.Session | None = None) -> dict:
    """Go back to the offerings kept before the lock-up was looked for, and
    look for it. A filing is opened once for this and marked; a filing read
    by `read_new` from now on is marked there and never reaches here.

    Never raises. Returns {"filings", "opened", "found", "status"}.
    """
    out = {"filings": 0, "opened": 0, "found": 0, "status": "ok"}
    try:
        session = session or requests.Session()
        agent = edgar._user_agent()
        started = clock()
        # As far back as a lock-up can still be running, on any night: this
        # only reopens offerings already kept that have no term, so it is a
        # handful of filings and then none.
        for filing in filings.unread(conn, LOCKUP_READER, FORMS, today, days=LOCKUP_LOOKBACK_DAYS):
            row = conn.execute(
                "SELECT rowid, detail FROM filing_events WHERE accession = ? AND kind = 'offering'",
                (filing["accession"],)).fetchone()
            try:
                detail = json.loads(row["detail"] or "{}") if row else None
            except ValueError:
                detail = None
            if (not isinstance(detail, dict) or detail.get("lockup_days")
                    or detail.get("how") == "atm" or detail.get("preliminary")):
                # Not an offering that was kept, or one with nothing to find.
                filings.mark_read(conn, LOCKUP_READER, filing["accession"])
                continue
            if clock() - started > filings.budget(budget_seconds):
                break
            out["filings"] += 1
            got = filings.filing_text(session, filing["cik"], filing, agent, sleep, exhibits=False)
            if got is None:
                continue                               # opened again tomorrow
            out["opened"] += 1
            held = lockup(got[0])
            if held:
                detail["lockup_days"] = held["days"]
                detail["lockup_quote"] = held["quote"]
                conn.execute("UPDATE filing_events SET detail = ? WHERE rowid = ?",
                             (json.dumps(detail, separators=(",", ":")), row["rowid"]))
                out["found"] += 1
            elif notice and out["opened"] <= 40:
                notice(f"offering lock-ups: {filing['symbol']} none read: "
                       f"{lockup_miss(got[0]) or 'no such sentence'}")
            filings.mark_read(conn, LOCKUP_READER, filing["accession"])
            conn.commit()
        conn.commit()
        return out
    except Exception as exc:                          # noqa: BLE001 - never the nightly
        conn.rollback()
        out["status"] = "down"
        if notice:
            notice(f"offering lock-ups: {type(exc).__name__}: {str(exc)[:160]}; stopped there.")
        return out
