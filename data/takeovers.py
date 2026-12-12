"""A company agreeing to be bought: the merger agreement on its own 8-K.

A reader of the filing log (data/filings.py). A company that signs an
agreement to be bought files it within four business days under item 1.01,
a material definitive agreement, with the press release beside it. The
deal readers already take a merger vote, a tender offer and a closing from
the form or item alone; this is the day the deal is struck, which is the
day the price moves, and the headline check found it missing (Ashland
agreeing to be bought by Clariant had no row anywhere).

Item 1.01 also covers every credit agreement and supply contract, and the
buyer files a merger agreement under the same item with the same words.
What decides it is which party the agreement says is being bought, and
whether that is the company the filing is filed under. The model reads the
passages; with no key, a narrow rule does: the filing has to define the
company it was filed by as the party that merges into or becomes a
subsidiary of the other. A deal missed costs a day; one put on the wrong
company, the buyer's holders reading that theirs is being sold, is worse.

What is kept: who is buying, the price a share and in what, the total
where the filing gives one, and a sentence from the filing that says so.
"""
from __future__ import annotations

import datetime as dt
import json
import logging
import os
import re
import sqlite3
import time

import requests

from data import edgar, filings

log = logging.getLogger(__name__)

#: Numbered: the first night's model calls were all refused (a null in an
#: enum), and the rule named a buyer by the tail of its description. A new
#: number reads those filings again, and a reading replaces the one before.
READER = "takeovers_2"
KIND = "to_be_acquired"
READ_BUDGET_SECONDS = 180
MODEL = filings.MODEL

#: What a merger agreement is called. A filing with none of these is not one.
AGREEMENT = re.compile(
    r"agreement\s+and\s+plan\s+of\s+(?:merger|amalgamation)|merger\s+agreement"
    r"|arrangement\s+agreement|scheme\s+of\s+arrangement|plan\s+of\s+arrangement"
    r"|business\s+combination\s+agreement|transaction\s+agreement"
    r"|tender\s+offer\s+to\s+(?:acquire|purchase)\s+all",
    re.IGNORECASE)
#: Where the passages are taken from: the agreement named, and the price.
_PASSAGE = re.compile(
    AGREEMENT.pattern + r"|right\s+to\s+receive|wholly[- ]owned\s+subsidiary"
    r"|merge\s+with\s+and\s+into|per\s+share\s+in\s+cash",
    re.IGNORECASE)

ROLES = ("target", "buyer", "merger_of_equals", "not_a_merger")
PAYS = ("cash", "stock", "cash_and_stock", "other")

SCHEMA = {
    "type": "object",
    "properties": {
        "role": {"type": "string", "enum": list(ROLES)},
        "buyer": {"type": "string"},
        "price_per_share": {"type": ["number", "null"]},
        # A string, not a null in the enum: the API refuses that schema, and
        # on the first night refused every call made with it.
        "paid_in": {"type": "string", "enum": [*PAYS, "not_stated"]},
        "value_usd": {"type": ["number", "null"]},
        "quote": {"type": "string"},
    },
    "required": ["role", "buyer", "price_per_share", "paid_in", "value_usd", "quote"],
    "additionalProperties": False,
}

SYSTEM = """You read passages from an 8-K a company filed with the SEC under item 1.01 and say whether the company that filed it has agreed to be bought.

- role: "target" when the filing company has agreed to be acquired: it will merge into, or become a wholly owned subsidiary of, another company, or its holders will be paid for their shares. "buyer" when the filing company is the one acquiring another. "merger_of_equals" when two companies combine and neither is described as acquiring the other. "not_a_merger" when the agreement is something else: a credit agreement, a supply contract, an asset sale that leaves the company's shares outstanding, a purchase of a business by the company.
- Merger agreements define the parties ("Parent", "Merger Sub", "the Company"). In a buyer's own 8-K "the Company" in the agreement is often the business being bought, not the filer. Decide by who the filing company is, from its name given below, not by the defined term.
- buyer: the acquirer's name as the filing gives it, without "Parent" or "Merger Sub". Empty unless role is "target".
- price_per_share: what each of the filing company's shares will receive, in US dollars, when stated as a figure. For stock or mixed consideration give the cash part only if there is one, else null.
- paid_in: "cash", "stock", "cash_and_stock" or "other"; "not_stated" when the passages do not say or role is not "target".
- value_usd: the transaction's total value in dollars when the passages state one (equity or enterprise value), else null.
- quote: one sentence copied word for word from the passages that shows the role. Empty when role is "not_a_merger"."""


def enabled() -> bool:
    return bool((os.environ.get("ANTHROPIC_API_KEY") or "").strip())


def by_model(text: str, symbol: str, name: str, client=None) -> dict | None:
    """The model's reading. None when it could not be asked or did not answer
    in the form asked for: the caller falls back to the rule."""
    try:
        import anthropic                               # noqa: PLC0415 - optional
    except ImportError:
        return None
    client = client or anthropic.Anthropic()
    try:
        response = client.messages.create(
            model=(os.environ.get("FILINGS_MODEL") or "").strip() or MODEL,
            max_tokens=1200,
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
            system=SYSTEM,
            messages=[{"role": "user", "content": (
                f"The filing company is {name or symbol} (ticker {symbol}). Passages from its "
                f"8-K follow, between the markers.\n\n<passages>\n{text}\n</passages>")}],
        )
    except anthropic.APIError as exc:
        log.warning("takeovers %s: the model did not answer (%s)", symbol, type(exc).__name__)
        return None
    if response.stop_reason in ("refusal", "max_tokens"):
        return None
    try:
        found = json.loads(next(b.text for b in response.content if b.type == "text"))
    except (StopIteration, ValueError):
        return None
    if not isinstance(found, dict) or found.get("role") not in ROLES:
        return None
    found["read_by"] = "model"
    return found


# ------------------------------------------------------------------ the rule

#: A party defined in the agreement: `Acme Corp., a Delaware corporation (the
#: "Company")`. Group 1 is the name, group 2 the term.
_DEFINED = re.compile(
    r"([A-Z][\w.,&'’\- ]{1,240}?)(?:,\s+an?\s+[\w ]{1,40}?(?:corporation|company|limited|plc|"
    r"partnership|trust|entity))?\s*\(\s*(?:the\s+|together\s+with[^)]{0,40}?\s+)?[\"“]"
    r"(Company|Parent|Buyer|Purchaser|Acquiror|Acquirer|Target)[\"”]",
    re.IGNORECASE)
#: Which defined term is the one being bought.
_BOUGHT = re.compile(
    r"with\s+and\s+into\s+(?:the\s+)?(Company|Target)\b"
    r"|\b(Company|Target)\s+(?:will|shall|would)\s+(?:continue|survive)\w*\s+as\s+(?:a\s+)?"
    r"(?:direct\s+or\s+indirect\s+)?wholly[- ]owned\s+subsidiary"
    r"|\b(Company|Target)\s+(?:will|shall)\s+(?:merge|be\s+merged)\s+with\s+and\s+into",
    re.IGNORECASE)
_BUYER_TERMS = ("parent", "buyer", "purchaser", "acquiror", "acquirer")
_PRICE = re.compile(
    r"right\s+to\s+receive[^.;]{0,160}?\$\s?([\d,]+(?:\.\d+)?)(?:\s+per\s+share)?"
    r"(?:[^.;]{0,20}?\bin\s+cash)?", re.IGNORECASE)
_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"“(])")


_DESCRIBED = re.compile(
    r",?\s+an?\s+(?:[\w\-]+\s+){0,6}?(?:corporation|company|limited|plc|partnership|trust|"
    r"entity|société|aktiengesellschaft|corp\.?)\b.*$", re.IGNORECASE)
_DATED = re.compile(r"^.*?\b(?:19|20)\d{2},?\s+", re.DOTALL)
_PARTY = re.compile(r".*\b(?:with|among|by|between)\s+(?=[A-Z])", re.DOTALL)
_SENTENCE_END = re.compile(r".*(?<=[a-z]{2}[.;])\s+(?=[A-Z])", re.DOTALL)


def clean_name(text: str) -> str:
    """A party's name from the words the agreement puts before its defined
    term: "... with Samsung Electronics Co., Ltd., a corporation formed and
    existing under the laws of the Republic of Korea" is "Samsung
    Electronics Co., Ltd."."""
    name = " ".join(str(text or "").split())
    name = _DESCRIBED.sub("", name)
    name = _SENTENCE_END.sub("", name)
    name = _DATED.sub("", name) if re.search(r"\b(?:19|20)\d{2}\b", name) else name
    name = _PARTY.sub("", name)
    name = re.sub(r"^(?:[a-z][\w'’\-]*\s+)+", "", name)
    return name.strip(" ,;")


def _is(name: str, filer: str) -> bool:
    """Whether a name defined in the agreement is the filing company."""
    from data import newscheck                         # noqa: PLC0415
    called = newscheck.calls_it(filer)
    return bool(called) and re.search(
        rf"(?<![A-Za-z0-9]){re.escape(called)}(?![A-Za-z0-9])", name, re.IGNORECASE) is not None


def by_pattern(text: str, filer: str) -> dict:
    """The rule's reading, for a run with no key for the model."""
    flat = " ".join((text or "").split())
    none = {"role": "not_a_merger", "buyer": "", "price_per_share": None, "paid_in": None,
            "value_usd": None, "quote": "", "read_by": "pattern"}
    if not AGREEMENT.search(flat):
        return none
    defined: dict[str, str] = {}
    for match in _DEFINED.finditer(flat):
        term = match.group(2).lower()
        # The name runs back over the words before it ("... with Clariant
        # AG"); what is left from its first capital is the name.
        defined.setdefault(term, clean_name(match.group(1)))
    bought = _BOUGHT.search(flat)
    if not bought:
        return none
    term = next(g for g in bought.groups() if g).lower()
    if term not in defined or not _is(defined[term], filer):
        # The agreement buys somebody, but nothing ties that party to the
        # company the filing is under. It may well be the buyer's 8-K.
        return dict(none, role="buyer" if any(_is(name, filer) for t, name in defined.items()
                                              if t != term) else "not_a_merger")
    buyer = next((defined[t] for t in _BUYER_TERMS if t in defined), "")
    price = _PRICE.search(flat)
    per_share = None
    paid_in = None
    if price:
        try:
            per_share = float(price.group(1).replace(",", ""))
        except ValueError:
            per_share = None
        paid_in = "cash" if re.search(r"\bin\s+cash\b", price.group(0), re.IGNORECASE) else None
    sentence = next((s for s in _SENTENCE.split(flat) if bought.group(0) in s), bought.group(0))
    return {"role": "target", "buyer": buyer, "price_per_share": per_share, "paid_in": paid_in,
            "value_usd": None, "quote": sentence[:400], "read_by": "pattern"}


#: A name starts with a word of its own: not "Co.", "Ltd." or "Inc.".
_NAMED = re.compile(r"^(?!(?:co|ltd|inc|llc|plc|corp|limited|sa|ag|nv)\b)[A-Z0-9]", re.IGNORECASE)


def checked(found: dict | None, text: str) -> dict | None:
    """The reading a page may be trusted with, or None. A target, with a
    quote that is in the filing, a buyer the filing names, and a price a
    share that the filing states."""
    if not found or found.get("role") != "target":
        return None
    flat = " ".join((text or "").split())
    low = flat.lower()
    quote = " ".join(str(found.get("quote") or "").split())[:400]
    if not quote or quote.lower()[:80] not in low:
        return None
    buyer = clean_name(found.get("buyer") or "")[:80]
    if buyer and (buyer.lower() not in low or not _NAMED.search(buyer)):
        buyer = ""
    price = found.get("price_per_share")
    if isinstance(price, (int, float)) and price > 0:
        shown = f"{price:,.2f}"
        if not any(form in flat for form in (shown, shown.rstrip("0").rstrip("."), f"{price:g}")):
            price = None
    else:
        price = None
    value = found.get("value_usd")
    value = float(value) if isinstance(value, (int, float)) and value > 0 else None
    paid_in = found.get("paid_in") if found.get("paid_in") in PAYS else None
    return {"buyer": buyer, "price_per_share": price, "paid_in": paid_in, "value_usd": value,
            "quote": quote, "read_by": found.get("read_by") or "model"}


def read_new(conn: sqlite3.Connection, names: dict[str, str], today: dt.date, *,
             budget_seconds: float = READ_BUDGET_SECONDS, notice=None,
             sleep=time.sleep, clock=time.monotonic,
             session: requests.Session | None = None, client=None) -> dict:
    """Open the logged 8-Ks filed under item 1.01 not yet read here, and keep
    the ones where the company agrees to be bought.

    Never raises. Returns {"filings", "opened", "agreements", "events", "status"}.
    """
    out = {"filings": 0, "opened": 0, "agreements": 0, "events": 0, "status": "ok"}
    try:
        session = session or requests.Session()
        agent = edgar._user_agent()
        use_model = enabled() or client is not None
        started = clock()
        for filing in filings.unread(conn, READER, ("8-K", "8-K/A"), today):
            if "1.01" not in str(filing["items"] or ""):
                filings.mark_read(conn, READER, filing["accession"])
                continue
            if clock() - started > filings.budget(budget_seconds):
                break
            out["filings"] += 1
            got = filings.filing_text(session, filing["cik"], filing, agent, sleep)
            if got is None:
                continue                               # opened again tomorrow
            out["opened"] += 1
            text = got[0]
            symbol = filing["symbol"]
            name = names.get(symbol, "")
            excerpt = filings.passages(text, _PASSAGE) if AGREEMENT.search(text) else ""
            if excerpt:
                out["agreements"] += 1
                reading = by_model(excerpt, symbol, name, client) if use_model else None
                if reading is None:
                    reading = by_pattern(excerpt, name)
                found = checked(reading, excerpt)
                if found:
                    detail = {k: found[k] for k in ("buyer", "price_per_share", "paid_in",
                                                    "value_usd")}
                    # A reading replaces an earlier one of the same filing, and
                    # keeps when the room and the watchers were told of it: a
                    # corrected buyer's name is not news twice.
                    fixed = conn.execute(
                        "UPDATE filing_events SET detail = ?, quote = ?, read_by = ?"
                        " WHERE accession = ? AND kind = ?",
                        (json.dumps(detail), found["quote"], found["read_by"],
                         filing["accession"], KIND)).rowcount
                    if not fixed and filings._store_event(conn, filing, KIND, detail,
                                                          found["quote"], found["read_by"]):
                        out["events"] += 1
                        if notice:
                            notice(f"takeovers: {symbol} agreed to be bought"
                                   + (f" by {found['buyer']}" if found["buyer"] else "")
                                   + (f" at ${found['price_per_share']:,.2f}"
                                      if found["price_per_share"] else ""))
            filings.mark_read(conn, READER, filing["accession"])
            conn.commit()
        out["buyers_dropped"] = reconcile(conn, names, notice)
        conn.commit()
        return out
    except Exception as exc:                          # noqa: BLE001 - never the nightly
        conn.rollback()
        out["status"] = "down"
        if notice:
            notice(f"takeovers: {type(exc).__name__}: {str(exc)[:160]}; stopped there.")
        return out


#: A company kept as bought is set aside when another row this close in
#: time names it as the buyer.
SAME_DEAL_DAYS = 60


def reconcile(conn: sqlite3.Connection, names: dict[str, str], notice=None) -> int:
    """Set aside a company kept as bought when another company's row names
    it as the buyer.

    The catch-up found Texas Pacific Land "agreeing to be bought" from its
    own 8-K on the same agreement that has it buying EagleRock: the buyer
    filed the agreement under the same item with the same terms, and one
    reading took the filer for the target. The target's row names its buyer,
    so the buyer's row is the one in the wrong. Run every night over what is
    on file, so a row from an earlier night is cleared too. Returns how many
    were set aside."""
    rows = [dict(r) for r in conn.execute(
        "SELECT accession, symbol, filed, detail FROM filing_events WHERE kind = ?", (KIND,))]
    buyers = []
    for row in rows:
        try:
            buyer = str((json.loads(row["detail"] or "{}") or {}).get("buyer") or "")
        except ValueError:
            buyer = ""
        if buyer:
            buyers.append((row["symbol"], buyer, dt.date.fromisoformat(row["filed"][:10])))
    gone = 0
    for row in rows:
        name = names.get(row["symbol"], "")
        if not name:
            continue
        day = dt.date.fromisoformat(row["filed"][:10])
        named_by = next((symbol for symbol, buyer, filed in buyers
                         if symbol != row["symbol"] and abs((filed - day).days) <= SAME_DEAL_DAYS
                         and _is(buyer, name)), None)
        if named_by:
            conn.execute("DELETE FROM filing_events WHERE accession = ? AND kind = ?",
                         (row["accession"], KIND))
            gone += 1
            if notice:
                notice(f"takeovers: {row['symbol']} set aside, it is the buyer in {named_by}'s row")
    return gone


def describe(detail: dict) -> str:
    """The line for the page and the room."""
    buyer = clean_name(detail.get("buyer") or "")
    if buyer and not _NAMED.search(buyer):
        buyer = ""
    line = "Agreed to be bought" + (f" by {buyer}" if buyer else "")
    price, paid_in = detail.get("price_per_share"), detail.get("paid_in")
    if price:
        line += f" for ${price:,.2f} a share"
        if paid_in == "cash":
            line += " in cash"
        elif paid_in == "cash_and_stock":
            line += " in cash, plus stock"
    elif paid_in == "stock":
        line += ", paid in stock"
    value = detail.get("value_usd")
    if value:
        line += (f", about ${value / 1e9:,.1f}B in all" if value >= 1e9
                 else f", about ${value / 1e6:,.0f}M in all")
    return line
