"""Buybacks a company announced by press release and filed nothing for.

The buyback reader (data/buybacks.py) reads 8-Ks. A company does not have
to file one to announce a programme, and some do not: on the first night of
the headline check, Koppers' new $100M programme and Mastercard's $16B were
in the headlines with no 8-K near either. This takes those from the
headline feed (catalysts/news.py), which is already fetched every night.

Narrow on purpose. A headline counts only when it states a programme
announced, enlarged or authorised (the rule data/newscheck.py uses), names
the company before saying so (an article is tagged with every company it
touches), and gives a size in dollars. It waits two days, so an 8-K filed
the same day is read first and the filing is what is kept; and it is not
kept at all when the company has a programme from a filing within 60 days
either side. Each is marked as from a press report wherever it is shown,
with the publisher and a link to the article, never as a filing.
"""
from __future__ import annotations

import datetime as dt
import re
import sqlite3
from collections.abc import Iterable

from data import newscheck

#: How far back headlines are read, and how long one waits for a filing.
LOOKBACK_DAYS = newscheck.LOOKBACK_DAYS
GRACE_DAYS = newscheck.GRACE_DAYS
#: A programme from a filing this close to the headline is the same news.
SAME_NEWS_DAYS = 60
#: What `read_by` starts with on a row taken from a headline.
READ_BY = "headline"

_SIZE = re.compile(
    r"(?<![A-Za-z€£])(?:US)?\$\s?(\d[\d,]*(?:\.\d+)?)\s*(billion|million|bn|mln|b|m)\b",
    re.IGNORECASE)
_MORE = re.compile(r"\b(increas\w*|expand\w*|upsiz\w*|additional|adds?|top[- ]?up)\b", re.IGNORECASE)
_SCALE = {"billion": 1e9, "bn": 1e9, "b": 1e9, "million": 1e6, "mln": 1e6, "m": 1e6}


def size(statement: str) -> float | None:
    """The programme's size in dollars, from the figure nearest the word
    buyback or repurchase. None when the headline gives none in dollars."""
    word = re.search(r"buy-?backs?|repurchase", statement, re.IGNORECASE)
    if not word:
        return None
    found = [(abs(m.start() - word.start()), m) for m in _SIZE.finditer(statement)]
    if not found:
        return None
    match = min(found, key=lambda pair: pair[0])[1]
    try:
        return float(match.group(1).replace(",", "")) * _SCALE[match.group(2).lower()]
    except (ValueError, KeyError):
        return None


def reading(title: str, symbol: str, name: str) -> dict | None:
    """{"kind", "amount"} when the headline states this company announced a
    buyback of a stated size, else None."""
    head = newscheck.statement(title)
    said = [where for topic, where in newscheck.subjects(title) if topic == "buyback"]
    if not head or not said:
        return None
    at = newscheck.named_at(title, symbol, name)
    if at is None or at > said[0]:
        return None
    amount = size(head)
    if not amount:
        return None
    return {"kind": "increase" if _MORE.search(head) else "new", "amount": amount}


def _filed_near(conn: sqlite3.Connection, symbol: str, day: dt.date) -> bool:
    """Whether a programme for the company is already on file around the day."""
    first = (day - dt.timedelta(days=SAME_NEWS_DAYS)).isoformat()
    last = (day + dt.timedelta(days=SAME_NEWS_DAYS)).isoformat()
    row = conn.execute(
        "SELECT 1 FROM buyback_events WHERE symbol = ? AND filed >= ? AND filed <= ?"
        " AND kind IN ('new', 'increase', 'accelerated', 'tender') LIMIT 1",
        (symbol, first, last)).fetchone()
    return row is not None


def read_new(conn: sqlite3.Connection, names: dict[str, str], today: dt.date,
             notice=None) -> dict:
    """Keep the programmes the headlines announce and no filing has.

    Never raises. Returns {"headlines", "stated", "kept", "status"}.
    """
    out = {"headlines": 0, "stated": 0, "kept": 0, "status": "ok"}
    try:
        first = (today - dt.timedelta(days=LOOKBACK_DAYS)).isoformat()
        last = (today - dt.timedelta(days=GRACE_DAYS)).isoformat()
        rows = conn.execute(
            "SELECT article_id, symbol, published_at, title, publisher, url FROM news"
            " WHERE published_at >= ? AND substr(published_at, 1, 10) <= ?"
            " ORDER BY published_at", (first, last)).fetchall()
        seen = set()
        for row in rows:
            symbol = row["symbol"]
            if symbol not in names:
                continue
            seen.add(row["url"])
            found = reading(row["title"], symbol, names[symbol])
            if not found:
                continue
            out["stated"] += 1
            day = dt.date.fromisoformat(row["published_at"][:10])
            if _filed_near(conn, symbol, day):
                continue
            added = conn.execute(
                "INSERT OR IGNORE INTO buyback_events(accession, symbol, filed, accepted, kind,"
                " amount, total, shares, expires, quote, url, read_by)"
                " VALUES (?, ?, ?, ?, ?, ?, NULL, NULL, NULL, ?, ?, ?)",
                (f"news-{row['article_id']}", symbol, day.isoformat(), row["published_at"],
                 found["kind"], found["amount"], " ".join(row["title"].split()), row["url"],
                 f"{READ_BY}:{row['publisher']}"))
            if added.rowcount:
                out["kept"] += 1
                if notice:
                    notice(f"buybacks from the press: {symbol} {found['kind']} "
                           f"${found['amount'] / 1e9:.2f}B ({row['publisher']})")
        out["headlines"] = len(seen)
        conn.commit()
        return out
    except Exception as exc:                          # noqa: BLE001 - never the nightly
        conn.rollback()
        out["status"] = "down"
        if notice:
            notice(f"buybacks from the press: {type(exc).__name__}: {str(exc)[:160]}")
        return out


def publisher(read_by: str | None) -> str | None:
    """Who reported it, for a row taken from a headline; None for a filing."""
    text = str(read_by or "")
    if not text.startswith(READ_BY):
        return None
    return text.partition(":")[2].strip() or "a news report"


def superseded(events: Iterable[dict]) -> set[str]:
    """Rows from a headline that a filing has since covered: the same
    company with a programme filed within SAME_NEWS_DAYS. The filing is the
    record; the report is dropped where both are shown."""
    filed: dict[str, list[dt.date]] = {}
    pressed = []
    for event in events:
        try:
            day = dt.date.fromisoformat(str(event["filed"])[:10])
        except ValueError:
            continue
        if publisher(event.get("read_by")) is None:
            filed.setdefault(event["symbol"], []).append(day)
        else:
            pressed.append((event, day))
    return {e["accession"] for e, day in pressed
            if any(abs((d - day).days) <= SAME_NEWS_DAYS for d in filed.get(e["symbol"], []))}
