"""What changed on your watchlist: one email a night to each subscriber with
watchlist alerts on, listing what is new about the stocks they starred.

It began as alerts for what a company files, and still carries those: an
email when a stock a subscriber starred has a red flag, a senior change, a sale of stock, a
buyback, a holder who may push for change, a deal, a large notice of sale by
an insider, an index change, a lock-up about to end, or a buyback window
about to open.

The pivot alerts (digest/alerts.py) run during the session on live prices.
These run once, after the nightly has read the day's filings, and say what
was found. One email a person a night, listing every starred stock that has
something, and nothing on a night none does.

Who gets them is the same as the pivot alerts and uses the same switch:
people with watchlist alerts on in settings, not unsubscribed, with a live
subscription. Subscribers only, because most of what the email says is on
the paid side of the Filings and Buybacks pages.

Sent once. Each event carries a mark for "the watchers were emailed" in the
nightly's own database (filing_events.emailed_at, buyback_events.emailed_at,
and a kept list for lock-ups), set after the night's emails go out. The mark
is on the event, not on the person: someone who stars a stock tomorrow is not
sent last week's filings, and a person whose one email failed is not retried,
because retrying would mean sending everyone else theirs twice. The failure
is counted in the log.

Beside the filings, the rest of the edition (digest/watch_changes.py): what
insiders bought or sold, members of the House traded, an analyst's upgrade
or downgrade, a report within days, the stock coming to a level or into a
gap, a screen it started forming on or broke out of, and the quarter's
hedge-fund moves. Each of those is sent once too, by a key kept in TOLD_KEY.

No address is printed: recipients are numbered, as in the pivot alerts.
"""
from __future__ import annotations

import datetime as dt
import html as htmlmod
import json
import os
import sqlite3
import time
from typing import Iterable

import requests

from data import buybacks as buybacks_source, filings as source, store
from digest import alerts
from digest.send import DigestError, PAUSE_BETWEEN_SENDS, deliver
from publish import filings as page

LOCKUP_KEY = "alerts.lockups"
#: The keys of the edition's other items already sent (digest/watch_changes.py).
TOLD_KEY = "alerts.told"
TOLD_KEPT = 6000
#: The most lines one email carries; the rest are on the watchlist page. The
#: first night of the digest tells each watcher where every stock stands.
MAX_LINES = 40
#: What leads when an email is cut: what was filed, then the rest.
LEAD = {"filing": 0, "buyback": 0, "insider": 1, "rating": 2, "earnings": 3, "congress": 4,
        "funds": 5, "screen": 6, "level": 7, "rs_line": 8}
#: A lock-up is mentioned once, when it is this many days off or fewer.
LOCKUP_WITHIN = 7
#: And a buyback window once, when it is estimated to open within this many.
WINDOW_WITHIN = 5
BUYBACK_WORDS = {"new": "a new programme", "increase": "more added to its programme",
                 "accelerated": "an accelerated repurchase", "tender": "a tender offer for its own shares"}


def _told_lockups(conn: sqlite3.Connection) -> set[str]:
    try:
        return set(json.loads(store.get_kv(conn, LOCKUP_KEY, "") or "[]"))
    except (TypeError, ValueError):
        return set()


def gather(conn: sqlite3.Connection, universe: Iterable[str], names: dict[str, str],
           listed: dict[str, dt.date], today: dt.date,
           windows: list[dict] | None = None, ipos: list[dict] | None = None) -> list[dict]:
    """Everything not yet emailed about, as {"symbol", "line", "date", "url",
    "mark"}; `mark` says how to record that it was sent.

    `windows` are the Buybacks page's "window opening" rows: companies that
    buy their own stock whose window is estimated to open soon."""
    keep = {s.upper() for s in universe}
    out = []
    for event in source.unalerted(conn, today):
        if event["symbol"] in keep and page.worth_alerting(event):
            out.append({"symbol": event["symbol"], "line": page.describe(event),
                        "date": event["filed"], "url": event.get("url") or "",
                        "mark": ("filing", event["accession"], event["key"])})
    first = (today - dt.timedelta(days=source.LOOKBACK_DAYS)).isoformat()
    for row in conn.execute(
            "SELECT * FROM buyback_events WHERE emailed_at IS NULL AND filed >= ?"
            " ORDER BY filed, accepted", (first,)):
        if row["symbol"] not in keep or row["kind"] not in buybacks_source.NEWS:
            continue
        size = page.dollars(row["amount"])
        from data import pressbuybacks               # noqa: PLC0415
        by = pressbuybacks.publisher(row["read_by"])
        out.append({"symbol": row["symbol"],
                    "line": f"Announced a buyback: {BUYBACK_WORDS.get(row['kind'], row['kind'])}"
                            + (f", {size}" if size else "")
                            + (f" (reported by {by}; no SEC filing for it)" if by else ""),
                    "date": row["filed"], "url": row["url"] or "",
                    "mark": ("buyback", row["accession"], "")})
    told = _told_lockups(conn)
    # An IPO's lock-up and the one that came with an offering, alike.
    filed = source.events(conn, keep, today, days=page.LOCKUP_MAX_TERM)
    for row in page.lockup_rows(filed, listed, ipos, names, keep, today):
        key = f"{row['symbol']}:{row['effective']}"
        if 0 <= row["days_left"] <= LOCKUP_WITHIN and key not in told:
            out.append({"symbol": row["symbol"], "line": row["what"], "date": today.isoformat(),
                        "url": "", "mark": ("lockup", key, "")})
    for row in windows or []:
        window = row.get("window") or {}
        try:
            opens = dt.date.fromisoformat(str(window.get("until")))
        except ValueError:
            continue
        key = f"window:{row.get('symbol')}:{opens.isoformat()}"
        if (row.get("symbol") in keep and window.get("state") == "closed"
                and 0 <= (opens - today).days <= WINDOW_WITHIN and key not in told):
            spent = page.dollars(row.get("spent_ttm"))
            out.append({"symbol": row["symbol"],
                        "line": (f"Its buyback window likely opens about {opens:%b} {opens.day}, an estimate "
                                 "from its reporting dates" + (f"; it spent {spent} on its own stock "
                                                               "in the last four quarters filed" if spent else "")),
                        "date": today.isoformat(), "url": "", "mark": ("lockup", key, "")})
    return out


def _told(conn: sqlite3.Connection) -> list[str]:
    try:
        kept = json.loads(store.get_kv(conn, TOLD_KEY, "") or "[]")
        return [str(k) for k in kept] if isinstance(kept, list) else []
    except (TypeError, ValueError):
        return []


def more(conn: sqlite3.Connection, out_dir, gated_dir, universe: Iterable[str], as_of: str,
         today: dt.date) -> list[dict]:
    """The edition's other news about each stock, not yet sent. Read from what
    was published tonight; the filings and buybacks are gather's."""
    from digest import watch_changes                  # noqa: PLC0415
    told = set(_told(conn))
    found = watch_changes.collect(out_dir, gated_dir, universe, as_of, today,
                                  days=2, with_funds=True)
    return [{**{k: i[k] for k in ("symbol", "line", "date", "url")}, "kind": i["kind"],
             "mark": ("told", i["key"], "")} for i in found if i["key"] not in told]


def mark(conn: sqlite3.Connection, items: list[dict]) -> None:
    """Record that the watchers were emailed about each of these."""
    source.mark_alerted(conn, [(m[1], m[2]) for m in (i["mark"] for i in items) if m[0] == "filing"])
    conn.executemany("UPDATE buyback_events SET emailed_at = datetime('now') WHERE accession = ?",
                     [(m[1],) for m in (i["mark"] for i in items) if m[0] == "buyback"])
    lockups = [m[1] for m in (i["mark"] for i in items) if m[0] == "lockup"]
    if lockups:
        store.set_kv(conn, LOCKUP_KEY, json.dumps(sorted(_told_lockups(conn) | set(lockups))[-400:]))
    told = [m[1] for m in (i["mark"] for i in items) if m[0] == "told"]
    if told:
        kept = _told(conn)
        store.set_kv(conn, TOLD_KEY, json.dumps((kept + [k for k in told if k not in set(kept)])[-TOLD_KEPT:]))
    conn.commit()


def subject(items: list[dict]) -> str:
    symbols = list(dict.fromkeys(i["symbol"] for i in items))
    if len(items) == 1:
        line = items[0]["line"]
        return f"{symbols[0]}: {line[:1].lower() + line[1:]}"[:110]
    if len(symbols) == 1:
        return f"{symbols[0]}: {len(items)} things changed"
    rest = f" and {len(symbols) - 3} more" if len(symbols) > 3 else ""
    return f"What changed on your watchlist: {', '.join(symbols[:3])}{rest}"


def trim(items: list[dict], limit: int = MAX_LINES) -> tuple[list[dict], int]:
    """The lines one email carries, the most telling first, and how many
    were left for the page. Kept in their original order otherwise."""
    if len(items) <= limit:
        return items, 0
    ranked = sorted(range(len(items)), key=lambda i: (LEAD.get(items[i].get("kind", "filing"), 9), i))
    keep = sorted(ranked[:limit])
    return [items[i] for i in keep], len(items) - limit


def render(items: list[dict], site: str, unsubscribe: str, more: int = 0) -> tuple[str, str]:
    """(html, text), a short block a stock. Plain on purpose."""
    by_symbol: dict[str, list[dict]] = {}
    for item in items:
        by_symbol.setdefault(item["symbol"], []).append(item)
    settings_url = f"{site}/settings"
    foot = ("From tonight's edition: SEC filings, Form 4s, the House's disclosures, analysts' "
            "changes, the calendar, levels and screens. A description of what happened, not a "
            "prediction, and not investment advice.")
    text_blocks, html_blocks = [], []
    for symbol, found in by_symbol.items():
        text_blocks.append(
            f"{symbol}\n" + "\n".join(
                f"  - {i['line']} ({i['date']})" + (f"\n    {i['url']}" if i["url"] else "")
                for i in found) + f"\n  {site}/stocks/{symbol}#news")
        rows = "".join(
            f'<li style="margin:0 0 6px">{htmlmod.escape(i["line"])} '
            f'<span style="color:#777">({i["date"]})</span>'
            + (f' · <a href="{htmlmod.escape(i["url"])}" style="color:#1a56db">'
               f'{"the filing" if i.get("kind", "filing") in ("filing", "buyback") else "the source"}</a>'
               if i["url"] else "") + "</li>" for i in found)
        html_blocks.append(
            f'<p style="margin:0 0 4px"><a href="{site}/stocks/{symbol}#news" '
            f'style="color:#1a56db;font-weight:600;text-decoration:none">{symbol}</a></p>'
            f'<ul style="padding-left:18px;margin:0 0 16px">{rows}</ul>')
    if more:
        text_blocks.append(f"And {more} more on your watchlist page: {site}/watchlist")
        html_blocks.append(f'<p style="margin:0 0 16px">And {more} more on '
                           f'<a href="{site}/watchlist" style="color:#1a56db">your watchlist page</a>.</p>')
    text = ("\n\n".join(text_blocks) + f"\n\n{foot}"
            + f"\n\nTurn these off: {settings_url}\nUnsubscribe from all email: {unsubscribe}\n")
    html = (
        '<div style="font-family:-apple-system,Segoe UI,Roboto,sans-serif;'
        'font-size:15px;line-height:1.5;color:#111;max-width:560px">'
        + "".join(html_blocks)
        + f'<p style="color:#555;font-size:13px">{foot}</p>'
        f'<p style="color:#555;font-size:13px"><a href="{settings_url}">Turn these off</a>'
        f' · <a href="{unsubscribe}">Unsubscribe from all email</a></p></div>')
    return html, text


def run(conn: sqlite3.Connection, items: list[dict], *, send: bool, notice=print,
        watchers: dict | None = None) -> int:
    """Email each watcher what was found for their stocks. Returns failures."""
    if not items:
        notice("filing alerts: nothing new tonight.")
        return 0
    url = (os.environ.get("SUPABASE_URL") or "").rstrip("/")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or ""
    api_key = os.environ.get("RESEND_API_KEY") or ""
    if watchers is None:
        if not url or not key:
            notice("filing alerts: Supabase is not configured; skipped, and nothing marked.")
            return 0
        watchers = alerts.fetch_watchers(url, key)
    if send and not api_key:
        notice("filing alerts: RESEND_API_KEY is not set; nothing sent, and nothing marked.")
        return 0
    site = os.environ.get("SITE_URL", "https://thetape.cc").rstrip("/")
    sender = os.environ.get("DIGEST_FROM", "The Tape <noreply@thetape.cc>")

    total = len(watchers)
    sent = failed = quiet = 0
    for n, (_, person) in enumerate(watchers.items(), 1):
        who = f"recipient {n}/{total}"
        mine = [i for i in items if i["symbol"] in person["symbols"]]
        if not mine:
            quiet += 1
            continue
        if not send:
            notice(f"  {who}: would send {len(mine)} line(s) on "
                   f"{len({i['symbol'] for i in mine})} stock(s)")
            continue
        unsubscribe = f"{site}/unsubscribe?t={person['token']}"
        shown, more = trim(mine)
        html, text = render(shown, site, unsubscribe, more)
        try:
            deliver(api_key, sender, person["email"], subject(mine), html, text, unsubscribe)
        except (DigestError, requests.RequestException) as exc:
            failed += 1
            notice(f"  {who}: NOT sent — {str(exc).replace(person['email'], '<address>')}")
            continue
        sent += 1
        notice(f"  {who}: sent {len(mine)} line(s)")
        time.sleep(PAUSE_BETWEEN_SENDS)
    if send:
        # The edition's other news is remembered only for stocks somebody
        # watches: a screen stage lasts weeks, and the kept list would turn
        # over in days if it held every stock's. A stock starred later is told
        # where it stands once, which is what a new star should bring.
        watched = {s for person in watchers.values() for s in person["symbols"]}
        mark(conn, [i for i in items if i["mark"][0] != "told" or i["symbol"] in watched])
    notice(f"filing alerts: {len(items)} event(s), {total} watcher(s), {sent} emailed, "
           f"{quiet} with none of their stocks, {failed} failed")
    return failed
