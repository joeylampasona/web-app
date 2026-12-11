"""Headlines against what the filing readers found.

The readers work from SEC filings by rule: an 8-K item, a phrase on a
prospectus cover, a sentence about a repurchase programme. A rule that is
wrong is silent. The night Micron announced a buyback and nothing appeared,
nothing said so either.

The headline feed is a second witness that costs nothing more: it is already
fetched every night, with tickers attached. So each night the headlines that
plainly say one of the things a reader looks for (a buyback announced, stock
being sold, a chief executive or finance chief changing, a company agreeing
to be bought, a dividend cut, a red flag, a move into the S&P 500) are set
against what the readers have for that company. A headline with nothing
beside it is listed for whoever runs this, once, with what was on the
filings log around then, which says where it was lost: no filing at all, or
a filing that was opened and read as nothing.

Nothing here reaches the site or a subscriber. A headline is somebody
else's sentence, often about a company other than the one it is tagged
with, and a reader that found nothing may be right. It is a list of things
to look at, for operations.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sqlite3
from collections.abc import Iterable

from data import store

#: How far back headlines are looked at.
LOOKBACK_DAYS = 10
#: A headline this recent is left for tomorrow: the filing behind it may not
#: be in yet, and the readers have not had a night with it.
GRACE_DAYS = 2
#: A reader's event counts as the same news when it was filed no earlier
#: than this before the headline. Commentary trails the filing by weeks: the
#: first night listed a buyback as unread that had been read from a filing
#: a month before a columnist wrote about it.
MATCH_BACK_DAYS = 60
#: Once listed, a company and subject are not listed again for this long.
QUIET_DAYS = 30
#: How many lines the message carries; the log carries all of them.
MESSAGE_LINES = 5

KV_LATEST = "newscheck.latest"
KV_SEEN = "newscheck.seen"

_LEGAL = re.compile(
    r"class action|shareholder alert|investor alert|equity alert|stock alert|"
    r"investigation|investigating|law firm|\bllp\b|deadline|lawsuit|securities litigation|"
    r"investors with losses|fair deal", re.IGNORECASE)
_NOT_NEWS = re.compile(r"\betfs?\b|\bfunds?\b|stock market (today|midday)", re.IGNORECASE)
_ASKING = re.compile(
    r"^(can|will|should|is|are|why|what|how|does|do|could|would|which|where|when)\b",
    re.IGNORECASE)

#: Anything but the end of a clause; a point inside a number is not one.
_GAP = r"(?:[^.;:?]|(?<=\d)\.(?=\d))"

# Each subject: what it is called, the phrase that states it, the phrase that
# rules a headline out, and the lists a reader's event must be on to answer it.
TOPICS: dict[str, dict] = {
    "buyback": {
        "label": "buyback",
        "says": re.compile(
            r"\b(announc\w+|authoriz\w+|authoris\w+|approv\w+|increas\w+|expand\w+|boost\w+|"
            r"rais\w+|sets?|renew\w+|new|initiat\w+|launch\w+|additional|ups|plans?|unveil\w+|"
            r"adds?)\b" + _GAP + r"{0,60}?\b(buy-?backs?|repurchase)\b"
            r"|[$€£][\d.,]+ ?(billion|million|bn|[bm])\b" + _GAP + r"{0,25}\b(buy-?back|repurchase)",
            re.IGNORECASE),
        "not": re.compile(
            r"\b(transactions?|status|update|report)s? (under|in|of|on)\b|concurrent|"
            r"own shares|to hedge", re.IGNORECASE),
        "groups": ("buyback",),
    },
    "offering": {
        "label": "stock offering",
        "says": re.compile(
            r"\b(pric\w+|proposed|launch\w*|commenc\w*|announc\w+)\b" + _GAP + r"{0,70}?\b("
            r"public offering|secondary offering|follow-on offering|registered direct offering|"
            r"underwritten offering|offering of (class [ab] )?(common|ordinary) (stock|shares)|"
            r"private placement)", re.IGNORECASE),
        "not": re.compile(
            r"\bnotes?\b|convertible|preferred|depositary|debentures?|\bbonds?\b|"
            r"initial public offering|\bipo\b|listing|results of", re.IGNORECASE),
        "groups": ("offerings",),
    },
    "executive": {
        "label": "chief executive or finance chief",
        "says": re.compile(
            r"\b(ceo|cfo|chief executive( officer)?|chief financial officer)\b" + _GAP + r"{0,40}?\b("
            r"transition|resign\w*|retir\w*|step\w* down|to depart|departs?|departure|"
            r"succession|successor|to leave|ousted|fired)\b"
            r"|\b(appoints?|names?|taps|elevates|promotes|hires)\b" + _GAP + r"{0,80}?\b("
            r"ceo|cfo|chief executive|chief financial officer)\b",
            re.IGNORECASE),
        "not": re.compile(r"\bformer\b|\bsays\b|\bex-", re.IGNORECASE),
        "groups": ("executives",),
    },
    "acquired": {
        "label": "being bought",
        "says": re.compile(
            r"\bto be acquired\b|\bto be taken private\b|\bto go private\b|\btake-private\b|"
            r"\bagree[sd]? to (a )?(sale|merger|buyout)\b|\bto merge with\b|"
            r"\bmerger agreement\b", re.IGNORECASE),
        "not": re.compile(r"\bcalls? off\b|\bterminat\w+|\brejects?\b|\brumou?r", re.IGNORECASE),
        "groups": ("deals",),
    },
    "dividend_cut": {
        "label": "dividend cut",
        "says": re.compile(
            r"\b(cuts?|slash\w*|suspend\w*|eliminat\w*|halts?|omits?)\b" + _GAP + r"{0,30}?\bdividend"
            r"|\bdividend\b" + _GAP + r"{0,15}?\b(cut|suspension|suspended)\b", re.IGNORECASE),
        "not": re.compile(r"\b(risk|could|might|may|if|fears?|safe|avoid\w*)\b", re.IGNORECASE),
        "groups": ("dividends",),
    },
    "flag": {
        "label": "red flag",
        "says": re.compile(
            r"\bto restate\b|\brestat\w+ (of )?(its |previously )?(issued )?(financial|results|"
            r"earnings)|delisting (notice|notification|determination)|"
            r"notice of (non-?compliance|delisting)|non-?compliance with (nasdaq|nyse)|"
            r"\bfiles? for (chapter 11|bankruptcy)|chapter 11 (filing|protection|petition)|"
            r"going concern|auditor (resign|dismiss)\w*|"
            r"\b(dismiss|replac)\w+ (its )?(independent )?audit", re.IGNORECASE),
        "not": re.compile(r"\bregains?\b|\bemerges?\b", re.IGNORECASE),
        "groups": ("flags",),
    },
    "index": {
        "label": "S&P 500 change",
        "says": re.compile(
            r"\b(to join|joins|joining|added to|to be added to|set to join|will join)\b"
            r"" + _GAP + r"{0,30}?s&p 500\b", re.IGNORECASE),
        "not": re.compile(r"\bcould\b|\bmight\b|\bcandidates?\b|\bnext\b", re.IGNORECASE),
        "groups": ("index",),
    },
}

# ---------------------------------------------------------------- whose news

_SUFFIX = re.compile(
    r"[,.]|\((new|the)\)|\b(inc|incorporated|corp|corporation|co|company|companies|ltd|limited|"
    r"plc|llc|lp|nv|sa|ag|se|holdings?|group|trust|class [a-c]|common stock|ordinary shares|"
    r"american depositary shares?|ads|adr)\b", re.IGNORECASE)
#: First words too common to mean one company on their own.
_COMMON = frozenset((
    "american", "first", "united", "national", "general", "global", "international", "new",
    "north", "south", "west", "east", "western", "eastern", "northern", "southern", "the",
    "pacific", "atlantic", "liberty", "capital", "energy", "bank", "financial", "federal",
    "home", "city", "star", "blue", "red", "green", "gold", "royal", "summit", "premier",
    "advanced", "applied", "standard", "universal", "public", "digital", "core", "sun",
    "main", "old", "great", "best", "one", "two", "community", "central", "national",
    "southwest", "northwest", "columbia", "texas", "california", "virginia",
))


def calls_it(name: str) -> str:
    """What a headline would call the company: "Ormat Technologies, Inc." is
    "ormat"; "First Advantage Corporation" is "first advantage". Empty when
    the name gives nothing safe to look for."""
    words = _SUFFIX.sub(" ", name or "").split()
    if not words:
        return ""
    first = words[0].lower()
    if len(first) >= 4 and first not in _COMMON:
        return first
    return " ".join(w.lower() for w in words[:2]) if len(words) >= 2 else ""


def named_at(title: str, symbol: str, name: str) -> int | None:
    """Where the headline names this company, or None if it does not.

    An article is tagged with every company it touches: the underwriter on
    an offering, the buyer in a deal, three peers in a comparison. Only the
    one the headline is about counts, and that one is named in it: by what
    it is called, or by its ticker as a word of its own.
    """
    found = []
    called = calls_it(name)
    if called:
        hit = re.search(rf"(?<![A-Za-z0-9]){re.escape(called)}(?![A-Za-z0-9])", title, re.IGNORECASE)
        if hit:
            found.append(hit.start())
    letters = [c for c in title if c.isalpha()]
    shouting = letters and sum(c.isupper() for c in letters) / len(letters) > 0.6
    if len(symbol) >= 2 and not shouting:
        hit = re.search(rf"(?<![A-Za-z0-9.&]){re.escape(symbol)}(?![A-Za-z0-9&])", title)
        if hit:
            found.append(hit.start())
    return min(found) if found else None


def statement(title: str) -> str:
    """The part of a headline that states something: up to the colon a
    commentary headline puts before its question. Empty for a headline that
    is itself a question, or is not about a company's news at all."""
    title = " ".join((title or "").split())
    if not title or _LEGAL.search(title) or _NOT_NEWS.search(title):
        return ""
    head = title.split(": ", 1)[0]
    if _ASKING.search(head) or (head == title and title.endswith("?")):
        return ""
    return head


def subjects(title: str) -> list[tuple[str, int]]:
    """(subject, where in the headline it is said) for each subject a
    headline states."""
    head = statement(title)
    out = []
    for key, topic in TOPICS.items():
        said = topic["says"].search(head)
        if said and not topic["not"].search(head):
            out.append((key, said.start()))
    return out


# ---------------------------------------------------------------- the check

def _on_file(conn: sqlite3.Connection, symbols: Iterable[str], today: dt.date,
             days: int) -> dict[tuple[str, str], list[str]]:
    """(symbol, list) -> the days a reader put something there."""
    from data import filings                         # noqa: PLC0415
    out: dict[tuple[str, str], list[str]] = {}
    for event in filings.events(conn, symbols, today, days=days):
        out.setdefault((event["symbol"], event["group"]), []).append(event["filed"])
    first = (today - dt.timedelta(days=days)).isoformat()
    try:
        for row in conn.execute(
                "SELECT symbol, filed FROM buyback_events WHERE filed >= ?", (first,)):
            out.setdefault((row["symbol"], "buyback"), []).append(row["filed"])
    except sqlite3.Error:
        pass
    return out


def _day(text: str) -> str:
    return f"{dt.date.fromisoformat(text):%b} {dt.date.fromisoformat(text).day}"


def near(conn: sqlite3.Connection, symbol: str, day: dt.date, topic: str) -> str:
    """What the filings log has for the company around a headline's day, in
    a few words: this is what says whether a filing was missed or misread."""
    first, last = day - dt.timedelta(days=6), day + dt.timedelta(days=6)
    try:
        rows = conn.execute(
            "SELECT accession, form, filed, items FROM filing_log WHERE symbol = ?"
            " AND filed >= ? AND filed <= ? ORDER BY filed DESC",
            (symbol, first.isoformat(), last.isoformat())).fetchall()
    except sqlite3.Error:
        return ""
    reports = [r for r in rows if r["form"].startswith("8-K")]
    wanted = reports
    if topic == "offering":
        wanted = [r for r in rows if r["form"].startswith(("424B", "FWP", "S-1", "S-3"))]
    if not wanted:
        kind = "prospectus" if topic == "offering" else "8-K"
        return f"No {kind} on the filings log within a week of it."
    row, opened = wanted[0], None
    if topic == "buyback":
        # The one the buyback reader made most of: a mention, then any it
        # opened, then the newest. An 8-K about a director is not the one.
        seen = {}
        try:
            for r in wanted:
                got = conn.execute("SELECT mention FROM buyback_filings WHERE accession = ?",
                                   (r["accession"],)).fetchone()
                if got is not None:
                    seen[r["accession"]] = got
        except sqlite3.Error:
            seen = {}
        best = sorted((r for r in wanted if r["accession"] in seen),
                      key=lambda r: -int(seen[r["accession"]]["mention"] or 0))
        if best:
            row, opened = best[0], seen[best[0]["accession"]]
    said = f"{row['form']} filed {_day(row['filed'])}"
    if row["items"] and row["form"].startswith("8-K"):
        said += f" (items {row['items']})"
    if topic == "buyback":
        if opened is None:
            count = ("The one 8-K on the log near it was not" if len(wanted) == 1
                     else f"None of the {len(wanted)} 8-Ks on the log near it was")
            return (f"{count} of a kind the buyback reader opens "
                    f"(newest: {said}).")
        return (f"{said} was opened and mentions a buyback, but no programme was read from it."
                if opened["mention"] else f"{said} was opened and read as not mentioning one.")
    more = f", and {len(wanted) - 1} more" if len(wanted) > 1 else ""
    return f"{said}{more}: on the log, nothing read from it on this."


def find(conn: sqlite3.Connection, names: dict[str, str], today: dt.date) -> dict:
    """Every headline in the window that states a subject, against the
    readers. Returns {"headlines", "stated", "answered", "open": [...]}: the
    open ones are a company and subject with a headline and nothing on file,
    oldest headline kept, newest first."""
    first = (today - dt.timedelta(days=LOOKBACK_DAYS)).isoformat()
    last = (today - dt.timedelta(days=GRACE_DAYS)).isoformat()
    try:
        rows = conn.execute(
            "SELECT symbol, published_at, title, publisher, url FROM news"
            " WHERE published_at >= ? AND substr(published_at, 1, 10) <= ?"
            " ORDER BY published_at", (first, last)).fetchall()
    except sqlite3.Error:
        return {"headlines": 0, "stated": 0, "answered": 0, "open": []}
    on_file = _on_file(conn, names, today, LOOKBACK_DAYS + MATCH_BACK_DAYS + 1)
    stated: dict[tuple[str, str], dict] = {}
    answered: set[tuple[str, str]] = set()
    seen_titles = set()
    for row in rows:
        symbol = row["symbol"]
        if symbol not in names:
            continue
        seen_titles.add(row["url"])
        for topic, where in subjects(row["title"]):
            at = named_at(row["title"], symbol, names[symbol])
            # Named, and before the thing said: "X to be acquired by Y" is
            # X's news and not Y's.
            if at is None or at > where:
                continue
            key = (symbol, topic)
            if key in stated or key in answered:
                continue
            published = row["published_at"][:10]
            since = (dt.date.fromisoformat(published)
                     - dt.timedelta(days=MATCH_BACK_DAYS)).isoformat()
            if any(filed >= since
                   for group in TOPICS[topic]["groups"]
                   for filed in on_file.get((symbol, group), ())):
                answered.add(key)
                continue
            stated[key] = {"symbol": symbol, "topic": topic, "label": TOPICS[topic]["label"],
                           "title": " ".join(row["title"].split()), "publisher": row["publisher"],
                           "published": published, "url": row["url"]}
    found = sorted(stated.values(), key=lambda f: (f["published"], f["symbol"]), reverse=True)
    for item in found:
        item["near"] = near(conn, item["symbol"],
                            dt.date.fromisoformat(item["published"]), item["topic"])
    return {"headlines": len(seen_titles), "stated": len(stated) + len(answered),
            "answered": len(answered), "open": found}


def run(conn: sqlite3.Connection, names: dict[str, str], today: dt.date,
        session: dt.date | None = None, notice=None, keep: bool = True) -> dict:
    """Tonight's check. Never raises. What operations has not been told is
    kept for the message to them; a company and subject they were told of
    in the last month is counted and not listed again. Telling is `told`,
    called once the message has gone: a rerun that posts nothing uses
    nothing up. `keep=False` looks without keeping, for a look by hand."""
    try:
        found = find(conn, names, today)
        try:
            seen = json.loads(store.get_kv(conn, KV_SEEN, "") or "{}")
        except ValueError:
            seen = {}
        cutoff = (today - dt.timedelta(days=QUIET_DAYS)).isoformat()
        seen = {k: v for k, v in seen.items() if isinstance(v, str) and v >= cutoff}
        new = [f for f in found["open"] if f"{f['symbol']}|{f['topic']}" not in seen]
        out = {"session": session.isoformat() if session else None,
               "headlines": found["headlines"], "stated": found["stated"],
               "answered": found["answered"], "open": len(found["open"]), "new": new}
        if keep:
            store.set_kv(conn, KV_SEEN, json.dumps(seen, separators=(",", ":")))
            store.set_kv(conn, KV_LATEST, json.dumps(out, separators=(",", ":")))
            conn.commit()
        if notice:
            notice(f"headline check: {found['headlines']:,} headlines read, "
                   f"{found['stated']:,} state something a reader looks for, "
                   f"{found['answered']:,} of those are on file, {len(new):,} unanswered "
                   f"and not yet told"
                   + (f", {len(found['open']) - len(new):,} told before."
                      if len(found["open"]) > len(new) else "."))
            for item in new:
                notice(f"headline check: {line(item)}")
        return out
    except Exception as exc:                            # noqa: BLE001 - never the nightly
        if notice:
            notice(f"headline check skipped: {type(exc).__name__}: {str(exc)[:160]}")
        return {"session": None, "headlines": 0, "stated": 0, "answered": 0, "open": 0,
                "new": []}


def told(conn: sqlite3.Connection, items: Iterable[dict], today: dt.date) -> None:
    """Operations has been told of these; leave them be for a month."""
    try:
        seen = json.loads(store.get_kv(conn, KV_SEEN, "") or "{}")
    except ValueError:
        seen = {}
    for item in items:
        seen[f"{item['symbol']}|{item['topic']}"] = today.isoformat()
    store.set_kv(conn, KV_SEEN, json.dumps(seen, separators=(",", ":")))
    conn.commit()


def latest(conn: sqlite3.Connection, session: str | None = None) -> dict | None:
    """The kept result, if it is for this session (or any, with none named)."""
    try:
        kept = json.loads(store.get_kv(conn, KV_LATEST, "") or "null")
    except (ValueError, sqlite3.Error):
        return None
    if not isinstance(kept, dict) or (session and kept.get("session") != session):
        return None
    return kept


# ---------------------------------------------------------------- saying it

def line(item: dict) -> str:
    title = item["title"] if len(item["title"]) <= 90 else item["title"][:87].rstrip() + "..."
    said = (f"{item['symbol']}, {item['label']}: \"{title}\" "
            f"({item['publisher']}, {_day(item['published'])}).")
    return f"{said} {item['near']}".strip()


def lines(kept: dict | None) -> list[str]:
    """For the message to operations. Empty when nothing is new tonight."""
    new = (kept or {}).get("new") or []
    if not new:
        return []
    out = [f"🔎 In the headlines, with nothing beside it from the filing readers "
           f"({kept.get('answered', 0):,} of {kept.get('stated', 0):,} such headlines were "
           f"on file):"]
    out += [f"  {line(item)}" for item in new[:MESSAGE_LINES]]
    if len(new) > MESSAGE_LINES:
        out.append(f"  and {len(new) - MESSAGE_LINES:,} more, in the nightly's log.")
    return out
