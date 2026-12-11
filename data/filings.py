"""What companies told the SEC in the last few days, and which of it matters.

One sweep, several readers.

**The sweep.** Each night every company's list of recent filings is asked
for once (data.sec.gov, one request a company, the longest-unasked first,
stopped by the clock) and the filings that any reader could want are written
to `filing_log`. Nothing is opened here. The buyback reader, and the readers
below, work from that log, so a company is asked about once however many
things are being looked for.

**Flags that need no reading.** An 8-K says what it is about by item number,
and some items are news by themselves: the company can no longer stand behind
financial statements it has filed (4.02), it has changed its auditor (4.01),
its exchange has told it it is failing a listing rule (3.01), it is in
bankruptcy (1.03), a debt has been accelerated (2.04), it is writing an asset
down (2.06), it is closing something or laying people off (2.05). These are
taken from the item alone. What the filing says beyond that is a link away.

**Executive changes, which do.** Item 5.02 covers every departure,
appointment and pay arrangement of every director and officer, and most of
them are a director joining a committee. The ones a reader wants are the
chief executive and the chief financial officer leaving or arriving, so each
5.02 filing is opened and the passages naming those offices are read.

Never part of a screen. These are facts about a company, filed by the company.
"""
from __future__ import annotations

import datetime as dt
import json
import logging
import os
import re
import sqlite3
import time
from typing import Iterable

import requests

from data import edgar, settings

log = logging.getLogger(__name__)

ARCHIVES = "https://www.sec.gov/Archives/edgar/data"

#: How far back a filing is still worth logging. The job runs nightly; the
#: slack is for a weekend and a night that did not run.
LOOKBACK_DAYS = 5
SWEEP_BUDGET_SECONDS = 600
READ_BUDGET_SECONDS = 240

# ---- catching up
#
# A night reads the last few days. A catch-up run reads further back, once,
# so the lists and each stock's history do not start empty on the day a
# reader was written: FILINGS_BACKFILL_DAYS says how far, and is set only on
# a run started by hand. Every reader marks what it has read, so a catch-up
# that runs out of time is finished by the next one, and nothing is read
# twice. Posting and emailing look only at the last few days whatever this
# says (unposted, unalerted), so a catch-up tells nobody anything.
BACKFILL_MAX_DAYS = 400
#: A catch-up stops asking this long after it began, whatever is left: the
#: job has a limit, and a job killed at it saves nothing.
BACKFILL_MINUTES = 250
_STARTED = time.time()


def window() -> int:
    """How many days back a filing is logged and read on this run."""
    try:
        asked = int(os.environ.get("FILINGS_BACKFILL_DAYS") or 0)
    except ValueError:
        asked = 0
    return max(LOOKBACK_DAYS, min(asked, BACKFILL_MAX_DAYS))


def catching_up() -> bool:
    return window() > LOOKBACK_DAYS


def budget(seconds: float, catch_up: float = 6.0) -> float:
    """The seconds a reader may spend: its own on a night, `catch_up` times
    that on a catch-up run, and never past the run's own deadline."""
    if not catching_up():
        return seconds
    left = _STARTED + BACKFILL_MINUTES * 60 - time.time()
    return max(0.0, min(seconds * catch_up, left))

#: The forms the readers work from. Logged whether or not tonight's code has a
#: reader for each: a filing not logged the week it was filed is not seen again.
FORMS = frozenset({
    "8-K", "8-K/A",
    "424B3", "424B4", "424B5", "424B7", "S-1", "S-3", "S-3ASR", "FWP",
    "SC 13D", "SC 13D/A", "SC 13G", "SCHEDULE 13D", "SCHEDULE 13D/A", "SCHEDULE 13G",
    "144",
    # A report that will be late, and the forms a deal or a fight is made on.
    "NT 10-K", "NT 10-Q",
    "SC TO-T", "SC TO-I", "SC 14D9", "DEFM14A", "PREM14A", "DEFC14A", "PREC14A",
})

#: Exhibits opened per filing, and the size past which one is skipped.
MAX_DOCUMENTS = 3
MAX_DOCUMENT_BYTES = 3_000_000

# ------------------------------------------------------------------ the sweep


def listed(recent: dict, today: dt.date, days: int | None = None) -> list[dict]:
    """The filings in a company's recent list that a reader could want and
    that were filed in the last `days`, newest first."""
    days = window() if days is None else days
    out = []
    forms = recent.get("form") or []

    def cell(key: str, index: int) -> str:
        column = recent.get(key) or []
        return str(column[index]) if index < len(column) else ""
    for index, form in enumerate(forms):
        if form not in FORMS:
            continue
        try:
            filed = dt.date.fromisoformat(cell("filingDate", index))
        except ValueError:
            continue
        if not 0 <= (today - filed).days <= days:
            continue
        out.append({"accession": cell("accessionNumber", index), "form": form,
                    "filed": filed.isoformat(), "accepted": cell("acceptanceDateTime", index),
                    "items": cell("items", index), "primary": cell("primaryDocument", index)})
    return sorted(out, key=lambda f: f["accepted"], reverse=True)


def sweep(conn: sqlite3.Connection, symbols: Iterable[str], today: dt.date, *,
          budget_seconds: float = SWEEP_BUDGET_SECONDS, notice=None,
          sleep=time.sleep, clock=time.monotonic,
          session: requests.Session | None = None) -> dict:
    """List each company's recent filings and log the ones worth reading.

    A company is asked once a day at most, the longest-unasked first and the
    caller's order after that, and the whole thing stops at the clock: what is
    not reached tonight is first in line tomorrow.

    Never raises. Returns {"asked", "logged", "refused", "remaining", "status"}.
    """
    out = {"asked": 0, "logged": 0, "refused": 0, "remaining": 0, "status": "ok"}
    if settings.get("data.provider") == "synthetic":
        return out
    try:
        return _sweep(conn, [s.upper() for s in symbols], today, out, budget_seconds,
                      notice, sleep, clock, session or requests.Session())
    except Exception as exc:                          # noqa: BLE001 - never the nightly
        conn.rollback()
        out["status"] = "down"
        if notice:
            notice(f"filings: {type(exc).__name__}: {str(exc)[:160]}; stopped there.")
        return out


def _sweep(conn, symbols, today, out, budget_seconds, notice, sleep, clock, session) -> dict:
    asked_at = {row["symbol"]: row["checked_at"] for row in conn.execute(
        "SELECT symbol, checked_at FROM filings_checked")}
    stamp = today.isoformat()
    order = {s: i for i, s in enumerate(symbols)}
    # A catch-up asks everyone again, asked today or not: tonight's asking
    # looked five days back and this one looks further.
    waiting = sorted((s for s in symbols
                      if catching_up() or str(asked_at.get(s) or "")[:10] < stamp),
                     key=lambda s: (str(asked_at.get(s) or ""), order[s]))
    cik_map = edgar._ticker_to_cik(session)
    base = (settings.get("edgar.base_url") or "https://data.sec.gov").rstrip("/")
    agent = edgar._user_agent()
    started = clock()
    done = 0
    for symbol in waiting:
        if clock() - started > budget(budget_seconds):
            break
        done += 1
        cik = next((cik_map[n] for n in edgar._cik_candidates(symbol) if n in cik_map), None)
        if cik:
            reply = session.get(f"{base}/submissions/{cik}.json",
                                headers={"User-Agent": agent}, timeout=30)
            sleep(edgar.REQUEST_PAUSE)
            if reply.status_code in edgar.THROTTLE_STATUSES:
                # About us, not the company: ask again tomorrow, and ease off.
                out["refused"] += 1
                sleep(edgar.THROTTLE_PAUSE)
                if out["refused"] >= 20 and out["refused"] == done:
                    out["status"] = "down"
                    break
                continue
            out["asked"] += 1
            if reply.status_code == 200:
                recent = (reply.json().get("filings") or {}).get("recent") or {}
                for filing in listed(recent, today):
                    added = conn.execute(
                        "INSERT OR IGNORE INTO filing_log(accession, symbol, cik, form, filed,"
                        " accepted, items, primary_doc) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (filing["accession"], symbol, cik, filing["form"], filing["filed"],
                         filing["accepted"], filing["items"], filing["primary"]))
                    out["logged"] += added.rowcount
        conn.execute("INSERT OR REPLACE INTO filings_checked(symbol, checked_at) VALUES (?, ?)",
                     (symbol, stamp))
        if done % 50 == 0:
            conn.commit()
            if notice and done % 500 == 0:
                notice(f"  filings {done}/{len(waiting)}")
    conn.commit()
    out["remaining"] = max(0, len(waiting) - done)
    return out


def unread(conn: sqlite3.Connection, reader: str, forms: Iterable[str], today: dt.date,
           days: int | None = None) -> list[dict]:
    """Logged filings of `forms` from the last `days` that `reader` has not
    dealt with, newest first."""
    days = window() if days is None else days
    wanted = list(forms)
    marks = ",".join("?" for _ in wanted)
    first = (today - dt.timedelta(days=days)).isoformat()
    return [dict(row) for row in conn.execute(
        f"SELECT * FROM filing_log WHERE form IN ({marks}) AND filed >= ?"
        " AND accession NOT IN (SELECT accession FROM filing_reads WHERE reader = ?)"
        " ORDER BY accepted DESC", (*wanted, first, reader))]


def mark_read(conn: sqlite3.Connection, reader: str, accession: str) -> None:
    conn.execute("INSERT OR REPLACE INTO filing_reads(accession, reader, read_at)"
                 " VALUES (?, ?, datetime('now'))", (accession, reader))


# ------------------------------------------------------- opening a filing

def pick_documents(items: list[dict], primary: str, exhibits: bool = True) -> list[str]:
    """The files of a filing worth reading: the filing itself and, when
    `exhibits`, its press releases (exhibit 99), smallest first so a release
    is read before a deck."""
    wanted = []
    for item in items:
        name = str(item.get("name") or "")
        low = name.lower()
        if not low.endswith((".htm", ".html")) or "index" in low:
            continue
        try:
            size = int(item.get("size") or 0)
        except (TypeError, ValueError):
            size = 0
        if size > MAX_DOCUMENT_BYTES:
            continue
        is_primary = name == primary
        is_release = exhibits and bool(re.search(r"ex[-_.]?(?:hibit)?[-_.]?99", low))
        if is_primary or is_release:
            wanted.append((0 if is_primary else 1, size, name))
    return [name for _, _, name in sorted(wanted)[:MAX_DOCUMENTS]]


def folder_of(cik: str, accession: str) -> str:
    return f"{ARCHIVES}/{int(str(cik).upper().replace('CIK', ''))}/{accession.replace('-', '')}"


def index_url(cik: str, accession: str) -> str:
    """The filing's own page on SEC's site, for a reader to open."""
    return f"{folder_of(cik, accession)}/{accession}-index.htm"


def filing_text(session: requests.Session, cik: str, filing: dict, agent: str,
                sleep=time.sleep, exhibits: bool = True) -> tuple[str, str] | None:
    """(the filing's readable text, the address of its index page), or None
    when SEC did not hand it over."""
    from data import press_release                     # noqa: PLC0415
    folder = folder_of(cik, filing["accession"])
    headers = {"User-Agent": agent}
    reply = session.get(f"{folder}/index.json", headers=headers, timeout=30)
    sleep(edgar.REQUEST_PAUSE)
    if reply.status_code != 200:
        return None
    names = pick_documents(((reply.json().get("directory") or {}).get("item")) or [],
                           filing.get("primary") or filing.get("primary_doc") or "", exhibits)
    parts = []
    for name in names:
        page = session.get(f"{folder}/{name}", headers=headers, timeout=60)
        sleep(edgar.REQUEST_PAUSE)
        if page.status_code == 200:
            parts.append(press_release.as_text(page.text))
    if not parts:
        return None
    return "\n\n".join(parts), index_url(cik, filing["accession"])


# ------------------------------------------------ flags that need no reading

#: 8-K item -> (kind, what it means in a line). The item is the whole reading.
ITEM_EVENTS = {
    "4.02": ("restatement", "Says financial statements it has filed can no longer be relied on"),
    "4.01": ("auditor", "Changed its auditor"),
    "3.01": ("delisting", "Told by its exchange it is failing a listing rule, or is delisting"),
    "1.03": ("bankruptcy", "Bankruptcy or receivership"),
    "2.04": ("default", "An event that accelerates a debt or other obligation"),
    "2.06": ("impairment", "A material write-down of an asset"),
    "2.05": ("restructuring", "Exit or restructuring costs: a closure or layoffs"),
    "3.02": ("private_sale", "Sold stock or convertibles privately, without registering the sale"),
    "2.01": ("acquisition", "Completed buying or selling a business or major assets"),
    "5.01": ("control", "A change in who controls the company"),
}
#: Forms that are news by being filed at all: form -> (kind, what it means).
FORM_EVENTS = {
    "NT 10-K": ("late_filing", "Told the SEC it cannot file its annual report on time"),
    "NT 10-Q": ("late_filing", "Told the SEC it cannot file its quarterly report on time"),
    "SC TO-I": ("issuer_tender", "Offering to buy back its own shares by tender"),
    "SC 14D9": ("tender_response", "Told its shareholders what it makes of a tender offer for their shares"),
    "DEFM14A": ("merger_vote", "Asked its shareholders to vote on a merger"),
    "PREM14A": ("merger_vote", "Preparing to ask its shareholders to vote on a merger"),
    "SC TO-T": ("tender", "A buyer has made a tender offer for its shares"),
    "PREC14A": ("proxy_fight", "A contested shareholder vote is being prepared"),
    "DEFC14A": ("proxy_fight", "A contested shareholder vote: proxy materials sent in a fight"),
}
#: Forms somebody else can file about a company. The same filing is listed
#: under the filer too, so these are kept only when SEC's own header names
#: the company they were logged under as the subject.
THIRD_PARTY_FORMS = ("SC TO-T", "PREC14A", "DEFC14A")
#: Which list on the page each kind belongs to.
GROUPS = {
    "restatement": "flags", "auditor": "flags", "delisting": "flags", "bankruptcy": "flags",
    "default": "flags", "impairment": "flags",
    "restructuring": "restructuring",
    "departure": "executives", "appointment": "executives",
    # Read by data/offerings.py and data/stakes.py from the same log.
    "private_sale": "offerings", "offering": "offerings",
    "stake": "stakes",
    "late_filing": "flags",
    "acquisition": "deals", "control": "deals", "issuer_tender": "deals", "tender": "deals",
    "tender_response": "deals", "merger_vote": "deals", "proxy_fight": "deals",
    # Read by data/takeovers.py: the company agreeing to be bought.
    "to_be_acquired": "deals",
    # Read by data/planned.py; written by data/indexes.py.
    "planned_sale": "planned",
    "index_add": "index", "index_remove": "index",
    # Written by data/dividends.py.
    "dividend_cut": "dividends", "dividend_raise": "dividends", "dividend_start": "dividends",
    # Written by data/contracts.py.
    "contract": "contracts",
}
LABELS = {kind: label for kind, label in ITEM_EVENTS.values()}
#: The flags a room should hear about the night they are filed.
URGENT = ("restatement", "delisting", "bankruptcy", "default", "auditor", "late_filing")


def item_kinds(items: str) -> list[str]:
    """The kinds an 8-K's item list amounts to, in the order above."""
    have = {part.strip() for part in str(items or "").split(",")}
    return [kind for item, (kind, _) in ITEM_EVENTS.items() if item in have]


def _store_event(conn, filing: dict, kind: str, detail: dict, quote: str, read_by: str) -> bool:
    added = conn.execute(
        "INSERT OR IGNORE INTO filing_events(accession, kind, symbol, filed, accepted, detail,"
        " quote, url, read_by) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (filing["accession"], kind, filing["symbol"], filing["filed"], filing["accepted"],
         json.dumps(detail), quote, index_url(filing["cik"], filing["accession"]), read_by))
    return bool(added.rowcount)


def flag_new(conn: sqlite3.Connection, today: dt.date) -> dict:
    """Turn logged 8-Ks into events by their item numbers alone. No request
    is made. Returns {"filings", "events"}."""
    out = {"filings": 0, "events": 0}
    for filing in unread(conn, "items", ("8-K", "8-K/A"), today):
        out["filings"] += 1
        for kind in item_kinds(filing["items"]):
            out["events"] += _store_event(conn, filing, kind, {}, "", "item")
        mark_read(conn, "items", filing["accession"])
    conn.commit()
    return out


def note_event(conn: sqlite3.Connection, key: str, kind: str, symbol: str, day: dt.date,
               detail: dict, url: str = "", read_by: str = "list") -> bool:
    """Keep an event that is not a filing (an index change, say) beside the
    ones that are, so the page, the room and the alerts treat it the same.
    `key` stands where the accession number would."""
    added = conn.execute(
        "INSERT OR IGNORE INTO filing_events(accession, kind, symbol, filed, accepted, detail,"
        " quote, url, read_by) VALUES (?, ?, ?, ?, ?, ?, '', ?, ?)",
        (key, kind, symbol.upper(), day.isoformat(), f"{day.isoformat()}T00:00:00.000Z",
         json.dumps(detail), url, read_by))
    return bool(added.rowcount)


_SUBJECT = re.compile(r"SUBJECT COMPANY:.*?CENTRAL INDEX KEY:\s*(\d+)", re.DOTALL | re.IGNORECASE)
_FILED_BY = re.compile(r"FILED BY:.*?COMPANY CONFORMED NAME:\s*([^\n<]+)", re.DOTALL | re.IGNORECASE)
_FILER = re.compile(r"FILER:.*?CENTRAL INDEX KEY:\s*(\d+)", re.DOTALL | re.IGNORECASE)


def header_parties(text: str) -> dict:
    """Who a filing is about and who filed it, from SEC's header for it.

    A filing one party makes about another names a "subject company" and is
    "filed by" someone; a company's own filing names only a "filer".
    Returns {"subject", "filer", "filed_by"}, numbers as ints, any of them
    None when the header does not say.
    """
    subject, filer, by = _SUBJECT.search(text or ""), _FILER.search(text or ""), _FILED_BY.search(text or "")
    return {"subject": int(subject.group(1)) if subject else None,
            "filer": int(filer.group(1)) if filer else None,
            "filed_by": " ".join(by.group(1).split())[:80] if by else None}


def is_subject(parties: dict, cik: str) -> bool:
    """Whether the filing is about this company: named as the subject, or,
    where nobody is, filed by the company itself."""
    own = int(str(cik).upper().replace("CIK", ""))
    if parties.get("subject") is not None:
        return parties["subject"] == own
    return parties.get("filer") == own


def flag_forms(conn: sqlite3.Connection, today: dt.date, *,
               budget_seconds: float = 90, sleep=time.sleep, clock=time.monotonic,
               session: requests.Session | None = None) -> dict:
    """Turn logged filings into events by the form they were made on: a
    report that will be late, a tender offer, a merger vote, a proxy fight.

    A company's own forms need no request. The ones another party can file
    are checked against SEC's header for the filing first, one small request
    each, and dropped when they are about somebody else.

    Never raises. Returns {"filings", "events", "elsewhere", "status"}.
    """
    out = {"filings": 0, "events": 0, "elsewhere": 0, "status": "ok"}
    try:
        session = session or requests.Session()
        agent = edgar._user_agent()
        started = clock()
        for filing in unread(conn, "forms", FORM_EVENTS, today):
            kind, _ = FORM_EVENTS[filing["form"]]
            detail = {"form": filing["form"]}
            if filing["form"] in THIRD_PARTY_FORMS:
                if clock() - started > budget(budget_seconds):
                    break
                reply = session.get(
                    f"{folder_of(filing['cik'], filing['accession'])}/{filing['accession']}-index-headers.html",
                    headers={"User-Agent": agent}, timeout=30)
                sleep(edgar.REQUEST_PAUSE)
                if reply.status_code != 200:
                    continue                           # asked again tomorrow
                parties = header_parties(reply.text)
                if not is_subject(parties, filing["cik"]):
                    out["elsewhere"] += 1
                    mark_read(conn, "forms", filing["accession"])
                    continue
                if parties.get("filed_by"):
                    detail["by"] = parties["filed_by"]
            out["filings"] += 1
            out["events"] += _store_event(conn, filing, kind, detail, "", "form")
            mark_read(conn, "forms", filing["accession"])
        conn.commit()
        return out
    except Exception as exc:                          # noqa: BLE001 - never the nightly
        conn.rollback()
        out["status"] = "down"
        log.warning("filings by form: %s: %s", type(exc).__name__, str(exc)[:160])
        return out


# --------------------------------------------------------- executive changes

ROLES = ("CEO", "CFO", "COO", "President", "Chair", "Other")
#: The offices worth a line on the page. A director joining a committee is not.
KEPT_ROLES = ("CEO", "CFO", "COO", "President", "Chair")
REASONS = ("resigned", "retired", "terminated", "died", "interim", "promoted", "not_stated", "other")
OFFICE = re.compile(
    r"chief\s+executive\s+officer|chief\s+financial\s+officer|chief\s+operating\s+officer"
    r"|principal\s+(?:executive|financial)\s+officer|\bCEO\b|\bCFO\b|\bCOO\b"
    r"|\bpresident\b|chair(?:man|woman|person)?\s+of\s+the\s+board|executive\s+chair",
    re.IGNORECASE)
PASSAGE_CHARS = 600
MAX_PASSAGES_CHARS = 7000
MODEL = "claude-haiku-5-5"

EXEC_SCHEMA = {
    "type": "object",
    "properties": {"changes": {"type": "array", "items": {
        "type": "object",
        "properties": {
            "kind": {"type": "string", "enum": ["departure", "appointment"]},
            "role": {"type": "string", "enum": list(ROLES)},
            "person": {"type": "string"},
            "effective": {"type": ["string", "null"]},
            "reason": {"type": "string", "enum": list(REASONS)},
            "quote": {"type": "string"},
        },
        "required": ["kind", "role", "person", "effective", "reason", "quote"],
        "additionalProperties": False,
    }}},
    "required": ["changes"],
    "additionalProperties": False,
}

EXEC_SYSTEM = """You read passages from a company's 8-K filing (Item 5.02) and report changes in its most senior offices.

Report only a person leaving or taking up one of these offices at the company that filed: chief executive officer, chief financial officer, chief operating officer, president, or chair of the board. Use role "Other" for any other office or for a director, and those will be ignored, so you may simply leave them out.

Do NOT report: a change the passages call "previously announced" or "previously disclosed", or mention only as background to something else; pay, bonus, equity award or employment-agreement changes for someone who stays in their office; a director joining or leaving a committee; a director who is not the chair joining or leaving the board; an officer of a subsidiary.

For each change:
- kind: "departure" when the person stops holding the office (resigns, retires, is removed, dies, or moves to a different role), "appointment" when the person takes it up, including on an interim basis. A person who moves from one listed office to another is one departure and one appointment.
- role: the office, as CEO, CFO, COO, President or Chair.
- person: the person's name as written.
- effective: the date the change takes effect as YYYY-MM-DD if the passages give one, else null.
- reason: for a departure, "resigned", "retired", "terminated" (removed, or left without the passages saying it was their choice), "died", or "not_stated". For an appointment, "interim" if it is interim or acting, "promoted" if the person already worked at the company, else "other".
- quote: the one sentence from the passages that states the change, copied exactly.

Use only what the passages say. If there is no such change, return an empty list."""

_LEAVING = re.compile(r"\b(resign\w*|retir\w*|step(?:ped|s|ping)?\s+down|terminat\w*|depart\w*"
                      r"|ceas\w+\s+to\s+serve|will\s+no\s+longer\s+serve|remov\w+)\b", re.IGNORECASE)
_ARRIVING = re.compile(r"\b(appoint\w*|named|elected|promot\w*|will\s+succeed|succeed\w*)\b", re.IGNORECASE)
_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"“(])")
_ROLE_OF = (
    ("CEO", re.compile(r"chief\s+executive\s+officer|\bCEO\b|principal\s+executive\s+officer", re.I)),
    ("CFO", re.compile(r"chief\s+financial\s+officer|\bCFO\b|principal\s+financial\s+officer", re.I)),
    ("COO", re.compile(r"chief\s+operating\s+officer|\bCOO\b", re.I)),
    ("Chair", re.compile(r"chair(?:man|woman|person)?\s+of\s+the\s+board|executive\s+chair", re.I)),
    ("President", re.compile(r"\bpresident\b", re.I)),
)


def enabled() -> bool:
    return bool((os.environ.get("ANTHROPIC_API_KEY") or "").strip())


def passages(text: str, pattern: re.Pattern, around: int = PASSAGE_CHARS,
             limit: int = MAX_PASSAGES_CHARS) -> str:
    """The parts of a filing that match `pattern`, with room either side,
    joined in order. Empty when nothing in it does."""
    spans: list[list[int]] = []
    for match in pattern.finditer(text or ""):
        start = max(0, match.start() - around)
        end = min(len(text), match.end() + around)
        if spans and start <= spans[-1][1]:
            spans[-1][1] = max(spans[-1][1], end)
        else:
            spans.append([start, end])
    out, used = [], 0
    for start, end in spans:
        piece = text[start:end].strip()
        if used + len(piece) > limit:
            piece = piece[:max(0, limit - used)]
        if piece:
            out.append(piece)
            used += len(piece)
        if used >= limit:
            break
    return "\n[...]\n".join(out)


def executives_by_pattern(text: str) -> list[dict]:
    """Senior changes by rule, for a run with no key for the model.

    Narrow on purpose: one sentence that names the office of chief executive
    or chief financial officer and says the person is leaving or arriving.
    The name is not attempted. A missed change costs a day; a wrong one is a
    line on a company's page saying its chief executive has gone.
    """
    out, seen = [], set()
    for sentence in _SENTENCE.split(text or ""):
        line = " ".join(sentence.split())
        role = next((name for name, rx in _ROLE_OF[:2] if rx.search(line)), None)
        if not role:
            continue
        leaving, arriving = bool(_LEAVING.search(line)), bool(_ARRIVING.search(line))
        if leaving == arriving:
            # Neither, or both in one sentence ("X resigned and Y was
            # appointed"): the rule cannot say who did which.
            continue
        kind = "departure" if leaving else "appointment"
        if (kind, role) in seen:
            continue
        seen.add((kind, role))
        out.append({"kind": kind, "role": role, "person": "", "effective": None,
                    "reason": "not_stated" if leaving else "other",
                    "quote": line[:400], "read_by": "pattern"})
    return out


def executives_by_model(text: str, symbol: str, name: str, client=None) -> list[dict] | None:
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
            max_tokens=2000,
            output_config={"effort": "low",
                           "format": {"type": "json_schema", "schema": EXEC_SCHEMA}},
            system=EXEC_SYSTEM,
            messages=[{"role": "user", "content": (
                f"Passages from an 8-K filed by {name or symbol} ({symbol}) follow, "
                f"between the markers.\n\n<passages>\n{text}\n</passages>")}],
        )
    except anthropic.APIError as exc:
        log.warning("filings %s: the model did not answer (%s)", symbol, type(exc).__name__)
        return None
    if response.stop_reason in ("refusal", "max_tokens"):
        return None
    try:
        found = json.loads(next(b.text for b in response.content if b.type == "text"))
        changes = found["changes"]
    except (StopIteration, ValueError, KeyError, TypeError):
        return None
    if not isinstance(changes, list):
        return None
    return [dict(change, read_by="model") for change in changes if isinstance(change, dict)]


def checked_executives(changes: list[dict], text: str) -> list[dict]:
    """The changes a reading may be trusted for: a listed office, a quote
    that is in the filing, and a name that is too. One per (kind, role)."""
    flat = " ".join((text or "").split()).lower()
    out, seen = [], set()
    for change in changes or []:
        kind, role = change.get("kind"), change.get("role")
        if kind not in ("departure", "appointment") or role not in KEPT_ROLES:
            continue
        quote = " ".join(str(change.get("quote") or "").split())[:400]
        if not quote or quote.lower()[:80] not in flat:
            continue
        person = " ".join(str(change.get("person") or "").split())[:80]
        if person and person.lower() not in flat:
            # A name the filing does not contain is dropped; the change, which
            # the quote supports, is kept.
            person = ""
        try:
            effective = dt.date.fromisoformat(str(change.get("effective"))).isoformat()
        except (TypeError, ValueError):
            effective = None
        reason = change.get("reason") if change.get("reason") in REASONS else "not_stated"
        if (kind, role) in seen:
            continue
        seen.add((kind, role))
        out.append({"kind": kind, "role": role, "person": person, "effective": effective,
                    "reason": reason, "quote": quote,
                    "read_by": change.get("read_by") or "model"})
    return out


def read_executives(conn: sqlite3.Connection, names: dict[str, str], today: dt.date, *,
                    budget_seconds: float = READ_BUDGET_SECONDS, notice=None,
                    sleep=time.sleep, clock=time.monotonic,
                    session: requests.Session | None = None) -> dict:
    """Open the logged 8-Ks filed under item 5.02 and read them for a chief
    executive or chief financial officer leaving or arriving.

    Never raises. Returns {"filings", "opened", "events", "status"}.
    """
    out = {"filings": 0, "opened": 0, "events": 0, "status": "ok"}
    try:
        session = session or requests.Session()
        agent = edgar._user_agent()
        use_model = enabled()
        started = clock()
        for filing in unread(conn, "executives", ("8-K", "8-K/A"), today):
            if "5.02" not in str(filing["items"] or ""):
                mark_read(conn, "executives", filing["accession"])
                continue
            if clock() - started > budget(budget_seconds):
                break
            out["filings"] += 1
            got = filing_text(session, filing["cik"], filing, agent, sleep, exhibits=False)
            if got is None:
                # Not marked, so it is opened again tomorrow.
                continue
            out["opened"] += 1
            excerpt = passages(got[0], OFFICE)
            if excerpt:
                symbol = filing["symbol"]
                reading = (executives_by_model(excerpt, symbol, names.get(symbol, ""))
                           if use_model else None)
                if reading is None:
                    reading = executives_by_pattern(excerpt)
                for change in checked_executives(reading, excerpt):
                    detail = {k: change[k] for k in ("role", "person", "effective", "reason")}
                    # One filing can carry a departure and an appointment, and
                    # two offices: the kind alone is not a key.
                    key = f"{change['kind']}:{change['role']}"
                    if _store_event(conn, filing, key, detail, change["quote"], change["read_by"]):
                        out["events"] += 1
                        if notice:
                            notice(f"filings: {symbol} {change['role']} {change['kind']}")
            mark_read(conn, "executives", filing["accession"])
            conn.commit()
        conn.commit()
        return out
    except Exception as exc:                          # noqa: BLE001 - never the nightly
        conn.rollback()
        out["status"] = "down"
        if notice:
            notice(f"filings: {type(exc).__name__}: {str(exc)[:160]}; stopped there.")
        return out


# ------------------------------------------------------------------ reading

def base_kind(kind: str) -> str:
    """"departure:CEO" is a departure."""
    return kind.split(":", 1)[0]


#: A filing that mentions a change in passing, months after it was news.
#: A notice of an insider sale smaller than this is kept on file and not
#: shown. data/planned.py keeps every notice from $1M up; at that size a
#: hundred and twenty days of them came to 2,026, most of them an executive
#: selling a routine lot.
PLANNED_SHOWN_VALUE = 5_000_000.0

_OLD_NEWS = re.compile(
    r"\b(?:as\s+)?previously\s+(?:announced|disclosed|reported)\b|\bas\s+announced\s+on\b",
    re.IGNORECASE)


def sound(kind: str, detail: dict, quote: str) -> bool:
    """Whether a kept event should be shown at all. Two things the first
    night of real filings turned up, checked here so they also clear what
    is already on file:

    - a senior change the filing only mentions as "previously announced"
      (a pay filing naming the retiring chief executive) is not tonight's
      news;
    - an "offering" with no size, no share count and no way of selling is a
      registration of shares that might be issued one day (on the exchange
      of somebody's notes, say), not a sale.

    And one choice made here so it can be changed without rereading a
    filing: a notice of an insider sale under PLANNED_SHOWN_VALUE.
    """
    if kind == "planned_sale" and (detail.get("value") or 0) < PLANNED_SHOWN_VALUE:
        return False
    if kind in ("departure", "appointment") and _OLD_NEWS.search(quote or ""):
        return False
    if kind == "offering":
        sized = detail.get("amount") or detail.get("shares")
        if not sized and not detail.get("preliminary") and detail.get("how") not in ("atm", "resale"):
            return False
    return True


_REINSTATED = re.compile(r"\breinstat", re.IGNORECASE)
_OFFICER_KINDS = ("departure", "appointment")


def undone(conn: sqlite3.Connection) -> set[str]:
    """The filings whose officer changes are a story already over.

    An 8-K can recount a change that has since been reversed: the first real
    night read Nvidia's pay filing, which says its chief executive resigned
    in November and was then reinstated, as the chief executive leaving. The
    sentence was the filing's own and the reading of it was right; what it
    said about today was wrong. So a filing is set aside whole, for its
    officer changes, when it speaks of a reinstatement, or when it has the
    same person both leaving and arriving. A person who really leaves and
    really returns will have been reported at the time, by the filings that
    said so then.
    """
    by_filing: dict[str, list] = {}
    for row in conn.execute("SELECT accession, kind, detail, quote FROM filing_events"):
        kind = base_kind(row["kind"])
        if kind not in _OFFICER_KINDS:
            continue
        try:
            person = str((json.loads(row["detail"] or "{}") or {}).get("person") or "")
        except ValueError:
            person = ""
        by_filing.setdefault(row["accession"], []).append(
            (kind, " ".join(person.lower().split()), row["quote"] or ""))
    out = set()
    for accession, found in by_filing.items():
        left = {person for kind, person, _ in found if kind == "departure" and person}
        came = {person for kind, person, _ in found if kind == "appointment" and person}
        if left & came or any(_REINSTATED.search(quote) for _, _, quote in found):
            out.add(accession)
    return out


def events(conn: sqlite3.Connection, universe: Iterable[str], today: dt.date,
           days: int = 120) -> list[dict]:
    """Events from the last `days` for names in the universe, newest first."""
    keep = {s.upper() for s in universe}
    first = (today - dt.timedelta(days=days)).isoformat()
    over = undone(conn)
    out = []
    for row in conn.execute(
            "SELECT * FROM filing_events WHERE filed >= ? ORDER BY filed DESC, accepted DESC",
            (first,)):
        kind = base_kind(row["kind"])
        if row["symbol"] not in keep or kind not in GROUPS:
            continue
        if kind in _OFFICER_KINDS and row["accession"] in over:
            continue
        try:
            detail = json.loads(row["detail"] or "{}")
        except ValueError:
            detail = {}
        if not sound(kind, detail if isinstance(detail, dict) else {}, row["quote"] or ""):
            continue
        out.append({"symbol": row["symbol"], "filed": row["filed"], "accepted": row["accepted"],
                    "kind": kind, "group": GROUPS[kind], "detail": detail if isinstance(detail, dict) else {},
                    "quote": row["quote"] or "", "url": row["url"], "read_by": row["read_by"],
                    "accession": row["accession"], "key": row["kind"]})
    return out


def unposted(conn: sqlite3.Connection, today: dt.date, days: int = LOOKBACK_DAYS) -> list[dict]:
    """Events not yet sent to the room, oldest first."""
    first = (today - dt.timedelta(days=days)).isoformat()
    over = undone(conn)
    out = []
    for row in conn.execute(
            "SELECT * FROM filing_events WHERE posted_at IS NULL AND filed >= ?"
            " ORDER BY filed, accepted", (first,)):
        item = dict(row)
        try:
            item["detail"] = json.loads(row["detail"] or "{}")
        except ValueError:
            item["detail"] = {}
        item["key"], item["kind"] = row["kind"], base_kind(row["kind"])
        if item["kind"] in _OFFICER_KINDS and row["accession"] in over:
            continue
        if sound(item["kind"], item["detail"], row["quote"] or ""):
            out.append(item)
    return out


def unalerted(conn: sqlite3.Connection, today: dt.date, days: int = LOOKBACK_DAYS) -> list[dict]:
    """Events nobody who starred the stock has been emailed about, oldest first."""
    first = (today - dt.timedelta(days=days)).isoformat()
    over = undone(conn)
    out = []
    for row in conn.execute(
            "SELECT * FROM filing_events WHERE emailed_at IS NULL AND filed >= ?"
            " ORDER BY filed, accepted", (first,)):
        item = dict(row)
        try:
            item["detail"] = json.loads(row["detail"] or "{}")
        except ValueError:
            item["detail"] = {}
        item["key"], item["kind"] = row["kind"], base_kind(row["kind"])
        if item["kind"] in _OFFICER_KINDS and row["accession"] in over:
            continue
        if sound(item["kind"], item["detail"], row["quote"] or ""):
            out.append(item)
    return out


def mark_alerted(conn: sqlite3.Connection, keys: Iterable[tuple[str, str]]) -> None:
    conn.executemany("UPDATE filing_events SET emailed_at = datetime('now')"
                     " WHERE accession = ? AND kind = ?", list(keys))
    conn.commit()


def mark_posted(conn: sqlite3.Connection, keys: Iterable[tuple[str, str]]) -> None:
    conn.executemany("UPDATE filing_events SET posted_at = datetime('now')"
                     " WHERE accession = ? AND kind = ?", list(keys))
    conn.commit()


def record(conn: sqlite3.Connection, session_day: dt.date, swept: dict,
           flagged: dict | None = None, read: dict | None = None) -> None:
    """Tonight's row in the source report."""
    from publish import health                        # noqa: PLC0415 - avoids a cycle
    if swept.get("status") == "down":
        detail = "SEC did not answer for the filings sweep; nothing new listed tonight."
    else:
        detail = (f"{swept.get('asked', 0):,} companies' recent filings listed, "
                  f"{swept.get('logged', 0):,} new filings logged"
                  + (f", {flagged.get('events', 0):,} flagged by item" if flagged else "")
                  + (f", {read.get('events', 0):,} senior changes read" if read else "")
                  + f"; {swept.get('remaining', 0):,} companies not reached tonight.")
    health.record(conn, "filing_log", session_day, detail, status=swept.get("status") or "ok")
