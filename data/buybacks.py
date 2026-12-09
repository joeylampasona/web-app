"""Share buybacks: what a company is allowed to buy back, what it has bought,
when it can buy, and the day it announces a new programme.

Three things, from three places, and they are kept apart because they are
known to different degrees.

1. **What was spent, and what is authorised.** From the company's own XBRL
   filings, the same companyfacts file the fundamentals are read from, in the
   same pass: cash paid to repurchase stock, quarter by quarter, and the size
   of the programme and what is left of it where the company tags those. Each
   figure carries the date it is for, because a programme is often stated once
   and then not restated for years.

2. **The window.** A company does not buy its own stock in the weeks around
   its results: by common practice the window shuts about two weeks before a
   quarter ends and opens again a day or two after the report. No filing says
   so. This is worked out from the company's own reporting dates and is
   labelled an estimate everywhere it appears; a company buying under a
   pre-arranged plan is not bound by it at all.

3. **A new programme, the day it is announced.** From the 8-Ks each company
   has filed in the last few days. A buyback has no item number of its own:
   it arrives under "other events", inside a results release, or beside a
   financing. So every recent 8-K that could carry one is opened and read for
   the language, and only a programme the board has newly approved or
   enlarged counts. "We bought 2 million shares last quarter" is in every
   results release and is not news.

Never part of a screen. A buyback is a fact about what a company is doing
with its cash, not a prediction about its stock.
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

# ------------------------------------------------------------ 1. the figures

SPEND = ["PaymentsForRepurchaseOfCommonStock", "PaymentsForRepurchaseOfEquity"]
AUTHORIZED = ["StockRepurchaseProgramAuthorizedAmount1", "StockRepurchaseProgramAuthorizedAmount"]
REMAINING = ["StockRepurchaseProgramRemainingAuthorizedRepurchaseAmount1",
             "StockRepurchaseProgramRemainingAuthorizedRepurchaseAmount"]

QUARTERS_KEPT = 8
#: A quarter older than this is history, not what the company is doing.
SPEND_FRESH_DAYS = 800
#: "What is left" changes every quarter; an old figure is simply wrong by now.
REMAINING_FRESH_DAYS = 550


def _stated(facts: dict, concepts: list[str]) -> dict | None:
    """The latest dollar figure a company has tagged for one of `concepts`:
    {"amount", "as_of", "first_stated"}. `first_stated` is the earliest date
    the same figure was given without a different one in between, which is
    the nearest a filing comes to saying when a programme was set."""
    best: list[tuple[dt.date, str, float]] = []
    for concept in concepts:
        node = (facts.get("us-gaap") or {}).get(concept)
        rows: dict[dt.date, tuple[str, float]] = {}
        for row in ((node or {}).get("units") or {}).get("USD") or []:
            try:
                end = dt.date.fromisoformat(str(row.get("end")))
                value = float(row["val"])
            except (TypeError, ValueError, KeyError):
                continue
            filed = str(row.get("filed") or "")
            if value <= 0:
                continue
            # A filing restates earlier dates beside the new one. For each
            # date the latest filing wins.
            if end not in rows or filed >= rows[end][0]:
                rows[end] = (filed, value)
        ordered = sorted((end, filed, value) for end, (filed, value) in rows.items())
        if ordered and (not best or ordered[-1][0] > best[-1][0]):
            best = ordered
    if not best:
        return None
    as_of, _, amount = best[-1]
    first = as_of
    for end, _, value in reversed(best):
        if abs(value - amount) > 0.005 * amount:
            break
        first = end
    return {"amount": amount, "as_of": as_of.isoformat(), "first_stated": first.isoformat()}


def facts(doc_facts: dict, today: dt.date | None = None) -> dict | None:
    """The buyback figures in a companyfacts document, or None when the
    company has neither bought stock back lately nor stated a programme."""
    from data import fundamentals                      # noqa: PLC0415 - avoids a cycle
    today = today or dt.date.today()
    quarters = fundamentals._quarters(fundamentals._durations(doc_facts, SPEND))
    recent = [(s, e, v) for s, e, v in quarters if (today - e).days <= SPEND_FRESH_DAYS]
    recent = recent[-QUARTERS_KEPT:]
    # A negative quarter is a restatement working its way through a
    # year-to-date figure, not shares sold back to the market.
    spent = [{"end": e.isoformat(), "spent": round(max(v, 0.0))} for _, e, v in recent]

    def run(rows):
        """Four quarters back to back, or nothing: a gap is a missing filing."""
        if len(rows) < 4:
            return None
        four = rows[-4:]
        if any(not 0 <= (four[i][0] - four[i - 1][1]).days <= 7 for i in range(1, 4)):
            return None
        return round(sum(max(v, 0.0) for _, _, v in four))

    ttm = run(recent)
    prior = run(recent[:-4]) if ttm is not None else None
    authorized = _stated(doc_facts, AUTHORIZED)
    remaining = _stated(doc_facts, REMAINING)
    if remaining and (today - dt.date.fromisoformat(remaining["as_of"])).days > REMAINING_FRESH_DAYS:
        remaining = None
    if remaining:
        remaining.pop("first_stated", None)
    bought = any(q["spent"] > 0 for q in spent)
    if not bought and not authorized and not remaining:
        return None
    return {"period_end": spent[-1]["end"] if spent else None,
            "quarters": spent, "spent_ttm": ttm, "spent_prior_ttm": prior,
            "last_quarter": spent[-1] if spent else None,
            "authorized": authorized, "remaining": remaining}


def load_facts(conn: sqlite3.Connection) -> dict[str, dict]:
    """The stored figures by symbol, for the companies that have any."""
    out: dict[str, dict] = {}
    for row in conn.execute("SELECT symbol, payload FROM buyback_facts"):
        try:
            payload = json.loads(row["payload"] or "null")
        except (TypeError, ValueError):
            payload = None
        if isinstance(payload, dict):
            out[row["symbol"]] = payload
    return out


# -------------------------------------------------------------- 2. the window

#: Days before a quarter ends that the window is taken to shut.
SHUTS_BEFORE_QUARTER_END = 14
#: Trading days after the report that it is taken to open again.
OPENS_AFTER_REPORT = 2
#: When there is no date for a report, how long after the quarter it comes.
TYPICAL_REPORT_LAG = 35
QUARTER_DAYS = 91


def _trading_days_after(day: dt.date, count: int) -> dt.date:
    """`count` weekdays after `day`. Holidays are not known here, so a window
    that opens across one is a day early; the figure is an estimate anyway."""
    out = day
    while count > 0:
        out += dt.timedelta(days=1)
        if out.weekday() < 5:
            count -= 1
    return out


def window(period_end: str | dt.date | None, reports: Iterable[dt.date] = (),
           next_report: str | dt.date | None = None,
           today: dt.date | None = None) -> dict | None:
    """Whether the company's buyback window is, by common practice, open.

    {"state": "open" | "closed", "since", "until", "basis"}. `since` is when
    it last changed and `until` when it is next expected to. `basis` says what
    the next date rests on: "reported" (a report that has happened),
    "expected" (the date its next report is expected) or "typical" (no date
    for the report, so the usual lag after a quarter).

    None without the end of the last quarter the company has filed.
    """
    today = today or dt.date.today()
    try:
        last_end = (period_end if isinstance(period_end, dt.date)
                    else dt.date.fromisoformat(str(period_end)))
    except (TypeError, ValueError):
        return None
    try:
        coming = (next_report if isinstance(next_report, dt.date) or next_report is None
                  else dt.date.fromisoformat(str(next_report)))
    except ValueError:
        coming = None
    happened = sorted(d for d in reports if isinstance(d, dt.date))
    last_change: dt.date | None = None
    for k in range(0, 12):
        quarter_end = last_end + dt.timedelta(days=QUARTER_DAYS * k)
        shuts = quarter_end - dt.timedelta(days=SHUTS_BEFORE_QUARTER_END)
        # The report for this quarter: one that has happened, the one
        # expected, or the usual lag.
        reported = next((d for d in happened
                         if quarter_end < d <= quarter_end + dt.timedelta(days=75)), None)
        if reported:
            report, basis = reported, "reported"
        elif coming and quarter_end < coming <= quarter_end + dt.timedelta(days=75):
            report, basis = coming, "expected"
        else:
            report, basis = quarter_end + dt.timedelta(days=TYPICAL_REPORT_LAG), "typical"
        opens = _trading_days_after(report, OPENS_AFTER_REPORT)
        if today < shuts:
            return {"state": "open", "since": last_change.isoformat() if last_change else None,
                    "until": shuts.isoformat(), "basis": "typical"}
        if today < opens:
            return {"state": "closed", "since": shuts.isoformat(),
                    "until": opens.isoformat(), "basis": basis}
        last_change = opens
    return None


# --------------------------------------------------- 3. a new programme, by 8-K

ARCHIVES = "https://www.sec.gov/Archives/edgar/data"
#: The 8-K items a buyback is announced under: a material agreement (an
#: accelerated repurchase), results, Regulation FD, and other events.
ITEMS = ("1.01", "2.02", "7.01", "8.01")
#: How far back a filing is still worth opening. The job runs nightly; the
#: slack is for a weekend and a night that did not run.
LOOKBACK_DAYS = 5
TIME_BUDGET_SECONDS = 600
#: Exhibits opened per filing, and the size past which one is skipped: a
#: release is tens of kilobytes, and megabytes is a slide deck or a contract.
MAX_DOCUMENTS = 3
MAX_DOCUMENT_BYTES = 3_000_000
PASSAGE_CHARS = 700
MAX_PASSAGES_CHARS = 7000

MENTION = re.compile(
    r"(?:share|stock)\s+(?:repurchase|buy-?\s?back)"
    r"|(?:repurchase|buy-?\s?back)\s+(?:program|programme|plan|authori[sz]ation)"
    r"|repurchase\s+(?:of\s+)?up\s+to"
    r"|accelerated\s+share\s+repurchase"
    r"|tender\s+offer\s+to\s+(?:purchase|repurchase)",
    re.IGNORECASE)

KINDS = ("new", "increase", "accelerated", "tender", "extension", "none")
#: The kinds worth telling somebody about.
NEWS = ("new", "increase", "accelerated", "tender")

MODEL = "claude-haiku-5-5"

SCHEMA = {
    "type": "object",
    "properties": {
        "kind": {"type": "string", "enum": list(KINDS)},
        "amount_usd": {"type": ["number", "null"]},
        "total_usd": {"type": ["number", "null"]},
        "shares": {"type": ["number", "null"]},
        "expires": {"type": ["string", "null"]},
        "quote": {"type": "string"},
    },
    "required": ["kind", "amount_usd", "total_usd", "shares", "expires", "quote"],
    "additionalProperties": False,
}

SYSTEM = """You read passages from a company's 8-K filing and report whether it announces a share buyback.

Only a decision counts: the board has newly authorised a repurchase programme, enlarged or extended an existing one, or the company has entered an accelerated share repurchase or launched a tender offer for its own shares, and this filing is announcing it.

These do NOT count and are kind "none": a report of shares repurchased during a quarter or year; a statement of how much remains under an existing programme; a general intention to return capital; a programme mentioned only as background; repurchases of debt, notes or preferred stock; a company buying another company's shares.

Report:
- kind: "new" for a newly authorised programme (including one that replaces an expired or completed programme); "increase" for an addition to an existing programme; "accelerated" for an accelerated share repurchase agreement; "tender" for a tender offer for its own common shares; "extension" when only the end date moved; "none" otherwise.
- amount_usd: the dollars newly authorised or committed by this announcement, as a plain number (2500000000 for $2.5 billion). null when it is stated only in shares or not stated.
- total_usd: the total authorisation after this announcement, if the filing says so. null otherwise.
- shares: the number of shares, when the programme is stated in shares. null otherwise.
- expires: the programme's end date as YYYY-MM-DD if one is given. null if it has no end date or none is given.
- quote: the one sentence from the passages that states the decision, copied exactly. An empty string for kind "none".

Use only what the passages say. Do not infer an amount."""

_AMOUNT = re.compile(
    r"\$\s?([\d][\d,]*(?:\.\d+)?)\s*(billion|million|bn|mm|m|b)\b", re.IGNORECASE)
_DECIDED = re.compile(r"\b(authori[sz]ed|authori[sz]ation|approved|approval|announc\w+)\b", re.IGNORECASE)
_MORE = re.compile(r"\b(additional|increas\w+|expan\w+|upsiz\w+)\b", re.IGNORECASE)
_NOT_NEWS = re.compile(
    r"\b(remain(?:s|ed|ing)?\s+(?:available|under|authori[sz]ed)|during\s+the\s+(?:quarter|year|period)"
    r"|year[- ]to[- ]date|repurchased\s+(?:approximately\s+)?[\d$]|since\s+inception)\b", re.IGNORECASE)
_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"“(])")


def enabled() -> bool:
    """Whether there is a key for the model that reads the passages."""
    return bool((os.environ.get("ANTHROPIC_API_KEY") or "").strip())


def passages(text: str) -> str:
    """The parts of a filing that talk about a buyback, with room either side,
    joined in order. Empty when nothing in it does."""
    spans: list[list[int]] = []
    for match in MENTION.finditer(text or ""):
        start = max(0, match.start() - PASSAGE_CHARS)
        end = min(len(text), match.end() + PASSAGE_CHARS)
        if spans and start <= spans[-1][1]:
            spans[-1][1] = max(spans[-1][1], end)
        else:
            spans.append([start, end])
    out, used = [], 0
    for start, end in spans:
        piece = text[start:end].strip()
        if used + len(piece) > MAX_PASSAGES_CHARS:
            piece = piece[:max(0, MAX_PASSAGES_CHARS - used)]
        if piece:
            out.append(piece)
            used += len(piece)
        if used >= MAX_PASSAGES_CHARS:
            break
    return "\n[...]\n".join(out)


def _dollars(number: str, unit: str) -> float:
    scale = 1e9 if unit.lower() in ("billion", "bn", "b") else 1e6
    return float(number.replace(",", "")) * scale


def read_by_pattern(text: str) -> dict:
    """A reading of the passages by rule, for a run with no key for the model.

    Deliberately narrow. It wants one sentence that names a repurchase, says
    it was authorised or approved, gives a dollar figure, and is not about
    what was bought or what is left. Anything short of that is "none": a
    missed announcement costs a day, and a false one is an alert about
    nothing sent to a room of people.
    """
    for sentence in _SENTENCE.split(text or ""):
        line = " ".join(sentence.split())
        if not MENTION.search(line) or not _DECIDED.search(line) or _NOT_NEWS.search(line):
            continue
        money = _AMOUNT.search(line)
        if not money:
            continue
        return {"kind": "increase" if _MORE.search(line) else "new",
                "amount_usd": _dollars(money.group(1), money.group(2)),
                "total_usd": None, "shares": None, "expires": None,
                "quote": line[:400], "read_by": "pattern"}
    return {"kind": "none", "amount_usd": None, "total_usd": None, "shares": None,
            "expires": None, "quote": "", "read_by": "pattern"}


def read_by_model(text: str, symbol: str, name: str, client=None) -> dict | None:
    """The model's reading of the passages. None when it could not be asked or
    did not answer in the form asked for: the caller falls back to the rule."""
    try:
        import anthropic                               # noqa: PLC0415 - optional
    except ImportError:
        return None
    client = client or anthropic.Anthropic()
    try:
        response = client.messages.create(
            model=(os.environ.get("BUYBACK_MODEL") or "").strip() or MODEL,
            max_tokens=1500,
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
            system=SYSTEM,
            messages=[{"role": "user", "content": (
                f"Passages from an 8-K filed by {name or symbol} ({symbol}) follow, "
                f"between the markers.\n\n<passages>\n{text}\n</passages>")}],
        )
    except anthropic.APIError as exc:
        log.warning("buyback %s: the model did not answer (%s)", symbol, type(exc).__name__)
        return None
    if response.stop_reason in ("refusal", "max_tokens"):
        return None
    try:
        found = json.loads(next(b.text for b in response.content if b.type == "text"))
    except (StopIteration, ValueError):
        return None
    if not isinstance(found, dict) or found.get("kind") not in KINDS:
        return None
    found["read_by"] = "model"
    return found


def checked(found: dict, text: str) -> dict:
    """What a reading may be trusted for.

    The quote has to be in the passages, near enough: a reading whose
    evidence is not in the filing is not a reading of the filing. A dollar
    figure has to be one the passages contain. And a date has to be a date.
    """
    out = {"kind": found.get("kind") if found.get("kind") in KINDS else "none",
           "amount_usd": None, "total_usd": None, "shares": None, "expires": None,
           "quote": " ".join(str(found.get("quote") or "").split())[:400],
           "read_by": found.get("read_by") or "model"}
    flat = " ".join((text or "").split()).lower()
    if out["kind"] != "none":
        probe = out["quote"].lower()[:80]
        if not probe or probe not in flat:
            out["kind"] = "none"
    stated = {round(_dollars(n, u)) for n, u in _AMOUNT.findall(text or "")}
    for key in ("amount_usd", "total_usd"):
        try:
            value = float(found.get(key))
        except (TypeError, ValueError):
            continue
        # Within half a per cent of a figure in the text: the model rounds.
        if value > 0 and any(abs(value - s) <= 0.005 * s for s in stated):
            out[key] = value
    try:
        shares = float(found.get("shares"))
        out["shares"] = shares if shares > 0 else None
    except (TypeError, ValueError):
        pass
    try:
        out["expires"] = dt.date.fromisoformat(str(found.get("expires"))).isoformat()
    except (TypeError, ValueError):
        pass
    if out["kind"] in NEWS and out["amount_usd"] is None and out["shares"] is None:
        # A programme with no size is not something to alert on.
        out["kind"] = "none"
    if out["kind"] == "none":
        out["quote"] = ""
    return out


def candidates(recent: dict, today: dt.date, days: int = LOOKBACK_DAYS) -> list[dict]:
    """The 8-Ks in a company's recent filings that could carry a buyback and
    were filed in the last `days`, newest first."""
    out = []
    forms = recent.get("form") or []

    def cell(key: str, index: int) -> str:
        column = recent.get(key) or []
        return str(column[index]) if index < len(column) else ""
    for index, form in enumerate(forms):
        if form not in ("8-K", "8-K/A"):
            continue
        try:
            filed = dt.date.fromisoformat(cell("filingDate", index))
        except ValueError:
            continue
        if not 0 <= (today - filed).days <= days:
            continue
        items = cell("items", index)
        if not any(item in items for item in ITEMS):
            continue
        out.append({"accession": cell("accessionNumber", index), "filed": filed.isoformat(),
                    "accepted": cell("acceptanceDateTime", index), "items": items,
                    "primary": cell("primaryDocument", index)})
    return sorted(out, key=lambda f: f["accepted"], reverse=True)


def pick_documents(items: list[dict], primary: str) -> list[str]:
    """The files of a filing worth reading: the 8-K itself and its press
    releases (exhibit 99), smallest first so a release is read before a deck."""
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
        is_release = bool(re.search(r"ex[-_.]?(?:hibit)?[-_.]?99", low))
        if is_primary or is_release:
            wanted.append((0 if is_primary else 1, size, name))
    return [name for _, _, name in sorted(wanted)[:MAX_DOCUMENTS]]


def filing_text(session: requests.Session, cik: str, filing: dict, agent: str,
                sleep=time.sleep) -> tuple[str, str] | None:
    """(the filing's readable text, the address of its index page), or None
    when SEC did not hand it over."""
    from data import press_release                     # noqa: PLC0415
    number = int(cik.upper().replace("CIK", ""))
    folder = f"{ARCHIVES}/{number}/{filing['accession'].replace('-', '')}"
    headers = {"User-Agent": agent}
    reply = session.get(f"{folder}/index.json", headers=headers, timeout=30)
    sleep(edgar.REQUEST_PAUSE)
    if reply.status_code != 200:
        return None
    names = pick_documents(((reply.json().get("directory") or {}).get("item")) or [],
                           filing.get("primary") or "")
    parts = []
    for name in names:
        page = session.get(f"{folder}/{name}", headers=headers, timeout=60)
        sleep(edgar.REQUEST_PAUSE)
        if page.status_code == 200:
            parts.append(press_release.as_text(page.text))
    if not parts:
        return None
    return "\n\n".join(parts), f"{folder}/{filing['accession']}-index.htm"


def refresh(conn: sqlite3.Connection, symbols: Iterable[str], names: dict[str, str],
            today: dt.date, *, budget_seconds: float = TIME_BUDGET_SECONDS,
            notice=None, sleep=time.sleep, clock=time.monotonic,
            session: requests.Session | None = None) -> dict:
    """Look for newly announced buybacks among `symbols`, in the order given.

    Each company's recent 8-Ks are listed (one request), and those not seen
    before are opened and read. A company is asked once a day at most, the
    longest-unasked first, and the whole thing stops at the clock, so what is
    not reached tonight is first in line tomorrow.

    Never raises. Returns {"asked", "filings", "mentions", "events",
    "refused", "remaining", "status"}.
    """
    out = {"asked": 0, "filings": 0, "mentions": 0, "events": 0, "refused": 0,
           "remaining": 0, "status": "ok"}
    if settings.get("data.provider") == "synthetic":
        return out
    try:
        return _refresh(conn, [s.upper() for s in symbols], names, today, out,
                        budget_seconds, notice, sleep, clock, session or requests.Session())
    except Exception as exc:                          # noqa: BLE001 - never the nightly
        conn.rollback()
        out["status"] = "down"
        if notice:
            notice(f"buybacks: {type(exc).__name__}: {str(exc)[:160]}; stopped there.")
        return out


def _refresh(conn, symbols, names, today, out, budget_seconds, notice, sleep, clock,
             session) -> dict:
    asked_at = {row["symbol"]: row["checked_at"] for row in conn.execute(
        "SELECT symbol, checked_at FROM buyback_checked")}
    stamp = today.isoformat()
    # Not yet asked today, the longest-unasked first; the caller's order (most
    # traded first) breaks ties, which is the whole order on the first night.
    order = {s: i for i, s in enumerate(symbols)}
    waiting = sorted((s for s in symbols if str(asked_at.get(s) or "")[:10] < stamp),
                     key=lambda s: (str(asked_at.get(s) or ""), order[s]))
    seen = {row["accession"] for row in conn.execute("SELECT accession FROM buyback_filings")}
    cik_map = edgar._ticker_to_cik(session)
    base = (settings.get("edgar.base_url") or "https://data.sec.gov").rstrip("/")
    agent = edgar._user_agent()
    use_model = enabled()
    started = clock()
    done = 0
    for symbol in waiting:
        if clock() - started > budget_seconds:
            break
        done += 1
        cik = next((cik_map[n] for n in edgar._cik_candidates(symbol) if n in cik_map), None)
        if not cik:
            conn.execute("INSERT OR REPLACE INTO buyback_checked(symbol, checked_at) VALUES (?, ?)",
                         (symbol, stamp))
            continue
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
            for filing in candidates(recent, today):
                if filing["accession"] in seen:
                    continue
                out["filings"] += 1
                got = filing_text(session, cik, filing, agent, sleep)
                if got is None:
                    # Not recorded, so it is opened again tomorrow.
                    continue
                text, url = got
                excerpt = passages(text)
                found = None
                if excerpt:
                    out["mentions"] += 1
                    reading = (read_by_model(excerpt, symbol, names.get(symbol, "")) if use_model
                               else None) or read_by_pattern(excerpt)
                    found = checked(reading, excerpt)
                conn.execute(
                    "INSERT OR REPLACE INTO buyback_filings(accession, symbol, filed, accepted,"
                    " items, mention, read_at) VALUES (?, ?, ?, ?, ?, ?, datetime('now'))",
                    (filing["accession"], symbol, filing["filed"], filing["accepted"],
                     filing["items"], 1 if excerpt else 0))
                seen.add(filing["accession"])
                if found and found["kind"] in NEWS:
                    out["events"] += 1
                    conn.execute(
                        "INSERT OR REPLACE INTO buyback_events(accession, symbol, filed, accepted,"
                        " kind, amount, total, shares, expires, quote, url, read_by)"
                        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (filing["accession"], symbol, filing["filed"], filing["accepted"],
                         found["kind"], found["amount_usd"], found["total_usd"], found["shares"],
                         found["expires"], found["quote"], url, found["read_by"]))
                    if notice:
                        notice(f"buybacks: {symbol} {found['kind']}"
                               + (f" ${found['amount_usd'] / 1e9:.2f}B" if found["amount_usd"] else ""))
        conn.execute("INSERT OR REPLACE INTO buyback_checked(symbol, checked_at) VALUES (?, ?)",
                     (symbol, stamp))
        if done % 50 == 0:
            conn.commit()
            if notice and done % 500 == 0:
                notice(f"  buybacks {done}/{len(waiting)}")
    conn.commit()
    out["remaining"] = max(0, len(waiting) - done)
    return out


def events(conn: sqlite3.Connection, universe: Iterable[str], today: dt.date,
           days: int = 120) -> list[dict]:
    """Announcements from the last `days`, for names in the universe, newest
    first."""
    keep = {s.upper() for s in universe}
    first = (today - dt.timedelta(days=days)).isoformat()
    out = []
    for row in conn.execute(
            "SELECT * FROM buyback_events WHERE filed >= ? ORDER BY filed DESC, accepted DESC",
            (first,)):
        if row["symbol"] not in keep or row["kind"] not in NEWS:
            continue
        out.append({"symbol": row["symbol"], "filed": row["filed"], "accepted": row["accepted"],
                    "kind": row["kind"], "amount": row["amount"], "total": row["total"],
                    "shares": row["shares"], "expires": row["expires"], "quote": row["quote"],
                    "url": row["url"], "read_by": row["read_by"],
                    "accession": row["accession"]})
    return out


def unposted(conn: sqlite3.Connection, today: dt.date, days: int = LOOKBACK_DAYS) -> list[dict]:
    """Announcements not yet sent to the room, oldest first."""
    first = (today - dt.timedelta(days=days)).isoformat()
    return [dict(row) for row in conn.execute(
        "SELECT * FROM buyback_events WHERE posted_at IS NULL AND filed >= ?"
        " ORDER BY filed, accepted", (first,))]


def mark_posted(conn: sqlite3.Connection, accessions: Iterable[str]) -> None:
    conn.executemany("UPDATE buyback_events SET posted_at = datetime('now') WHERE accession = ?",
                     [(a,) for a in accessions])
    conn.commit()


def record(conn: sqlite3.Connection, session_day: dt.date, got: dict) -> None:
    """Tonight's row in the source report, from what refresh() returned."""
    from publish import health                        # noqa: PLC0415 - avoids a cycle
    if got.get("status") == "down":
        detail = "SEC did not answer for the buyback check; nothing new read tonight."
    else:
        detail = (f"{got.get('asked', 0):,} companies' recent 8-Ks listed, "
                  f"{got.get('filings', 0):,} opened, {got.get('mentions', 0):,} mention a buyback, "
                  f"{got.get('events', 0):,} newly announced; "
                  f"{got.get('remaining', 0):,} companies not reached tonight.")
    health.record(conn, "buybacks", session_day, detail, status=got.get("status") or "ok")
