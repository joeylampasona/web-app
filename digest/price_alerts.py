"""Price alerts: told when a stock reaches a price its reader set.

By email, and on any phone with notifications on (digest/push.py) while the
stock is still on the reader's watchlist.

A reader sets these on their watchlist page (supabase/watchlist_plus.sql,
table price_alerts): rises to a price, falls to a price, or moves a
percentage from the price when the alert was set. This runs inside the
intraday quotes job, beside the pivot alerts (digest/alerts.py), on the same
delayed prices.

Anyone signed in may set them, three at a time on a free account and fifty
for a subscriber (the database enforces the cap). Unlike the pivot alerts
there is nothing paid in them: the price is the reader's own and the quote is
the public delayed one.

What is guarded:

  * An alert fires once. It is claimed before the email is sent, by setting
    fired_at only where fired_at is still empty, and only an alert the claim
    returned is sent; a failed send hands it back so the next run tries again.
  * Nothing goes out outside the regular session, when the delayed price is
    still yesterday's close.
  * Someone who unsubscribed from all email (email_prefs.disabled_at) is not
    sent one. Their alert goes to their phone if they have one on, and waits
    if they do not.
  * Reaching either the inbox or the phone counts as told; only an alert that
    reached neither is handed back.
  * No address and no symbol is printed: recipients are numbered, and the
    Actions log is public.
"""
from __future__ import annotations

import datetime as dt
import html as htmlmod
import os
import time
from typing import Any, Iterable

import requests

from digest import push
from digest.alerts import NEW_YORK, in_session, todays
from digest.send import DigestError, PAUSE_BETWEEN_SENDS, _supabase_headers, deliver

TABLE = "price_alerts"


def fetch_waiting(url: str, key: str) -> list[dict[str, Any]]:
    """Every alert that has not fired, or none if the table is not there yet."""
    resp = requests.get(f"{url}/rest/v1/{TABLE}", headers=_supabase_headers(key),
                        params={"select": "id,user_id,symbol,kind,level,base",
                                "fired_at": "is.null"}, timeout=30)
    if resp.status_code != 200:
        if push.missing(resp):
            return []
        raise DigestError(f"reading {TABLE} failed: {resp.status_code} {resp.text[:200]}")
    return resp.json()


def waiting_symbols() -> set[str]:
    """Every symbol an alert waits on, or nothing on any error. For the quote
    sweep, so these are priced even when no screen lists them."""
    url = (os.environ.get("SUPABASE_URL") or "").rstrip("/")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or ""
    if not url or not key:
        return set()
    try:
        return {str(a["symbol"]).upper() for a in fetch_waiting(url, key)}
    except (DigestError, requests.RequestException, KeyError):
        return set()


def hit(alert: dict, last: float) -> bool:
    """Whether the price has reached what the reader asked for."""
    level, base = float(alert["level"]), alert.get("base")
    kind = alert["kind"]
    if kind == "above":
        return last >= level
    if kind == "below":
        return last <= level
    if not base:
        return False
    # Rounded, so 90 against 100 is the 10% it looks like and not 9.999...
    move = round(100.0 * (last / float(base) - 1.0), 6)
    return move >= level if kind == "up_pct" else move <= -level


def line(alert: dict, last: float) -> str:
    symbol, level = alert["symbol"], float(alert["level"])
    kind = alert["kind"]
    if kind == "above":
        return f"{symbol} rose to ${last:,.2f}, past the ${level:,.2f} you set."
    if kind == "below":
        return f"{symbol} fell to ${last:,.2f}, under the ${level:,.2f} you set."
    base = float(alert["base"])
    move = 100.0 * (last / base - 1.0)
    word = "up" if kind == "up_pct" else "down"
    return (f"{symbol} is {word} {abs(move):.1f}% from ${base:,.2f}, where you set the alert "
            f"(you asked for {level:g}%): last ${last:,.2f}.")


def subject(fired: list[tuple[dict, float]]) -> str:
    if len(fired) == 1:
        alert, last = fired[0]
        return f"{alert['symbol']} hit your alert: ${last:,.2f}"
    names = ", ".join(dict.fromkeys(a["symbol"] for a, _ in fired))
    return f"Price alerts: {names}"


def render(fired: list[tuple[dict, float]], site: str, unsubscribe: str,
           stamp: str) -> tuple[str, str]:
    """(html, text). Plain, like the pivot alerts: read on a phone."""
    watch = f"{site}/watchlist"
    text = ("\n\n".join(f"{line(a, last)}\n  {site}/stocks/{a['symbol']}" for a, last in fired)
            + f"\n\nDelayed quotes as of {stamp} ET. Each alert is sent once; set it again "
              f"on your watchlist: {watch}\nNot investment advice."
            + f"\n\nUnsubscribe from all email: {unsubscribe}\n")
    items = "".join(
        f'<li style="margin:0 0 12px"><a href="{site}/stocks/{a["symbol"]}" '
        f'style="color:#1a56db;font-weight:600;text-decoration:none">{a["symbol"]}</a> '
        f'{htmlmod.escape(line(a, last)[len(a["symbol"]) + 1:])}</li>'
        for a, last in fired)
    html = (
        '<div style="font-family:-apple-system,Segoe UI,Roboto,sans-serif;'
        'font-size:15px;line-height:1.5;color:#111;max-width:560px">'
        f'<ul style="padding-left:18px;margin:0 0 16px">{items}</ul>'
        f'<p style="color:#555;font-size:13px">Delayed quotes as of {stamp} ET. Each alert is '
        f'sent once; <a href="{watch}">set it again on your watchlist</a>. Not investment advice.</p>'
        f'<p style="color:#555;font-size:13px"><a href="{unsubscribe}">Unsubscribe from all email</a></p></div>')
    return html, text


def _claim(url: str, key: str, alert: dict, last: float, now: dt.datetime) -> bool:
    """Mark one alert fired, only if nothing else has. True if this run won it."""
    resp = requests.patch(
        f"{url}/rest/v1/{TABLE}",
        headers={**_supabase_headers(key), "Prefer": "return=representation"},
        params={"id": f"eq.{alert['id']}", "fired_at": "is.null"},
        json={"fired_at": now.isoformat(), "fired_price": round(last, 4)}, timeout=30)
    if resp.status_code != 200:
        raise DigestError(f"recording an alert failed: {resp.status_code} {resp.text[:200]}")
    return bool(resp.json())


def _release(url: str, key: str, alert: dict) -> None:
    requests.patch(f"{url}/rest/v1/{TABLE}", headers=_supabase_headers(key),
                   params={"id": f"eq.{alert['id']}"},
                   json={"fired_at": None, "fired_price": None}, timeout=30)


def _people(url: str, key: str, user_ids: Iterable[str]) -> dict[str, dict]:
    ids = sorted(set(user_ids))
    if not ids:
        return {}
    resp = requests.get(f"{url}/rest/v1/email_prefs", headers=_supabase_headers(key),
                        params={"select": "user_id,email,unsubscribe_token",
                                "user_id": f"in.({','.join(ids)})",
                                "disabled_at": "is.null"}, timeout=30)
    if resp.status_code != 200:
        raise DigestError(f"reading email_prefs failed: {resp.status_code} {resp.text[:200]}")
    return {row["user_id"]: row for row in resp.json() if row.get("email")}


def run(quotes: dict[str, dict], *, send: bool, now: dt.datetime | None = None,
        notice=print) -> int:
    """Check every waiting alert against the latest quotes. Returns failures."""
    now = now or dt.datetime.now(dt.timezone.utc)
    url = (os.environ.get("SUPABASE_URL") or "").rstrip("/")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or ""
    if not url or not key:
        notice("price alerts: Supabase is not configured; skipped.")
        return 0
    if not in_session(now):
        notice("price alerts: outside the regular session; nothing sent.")
        return 0
    api_key = os.environ.get("RESEND_API_KEY") or ""
    if send and not api_key:
        notice("price alerts: RESEND_API_KEY is not set; nothing sent.")
        return 0

    waiting = fetch_waiting(url, key)
    quotes = todays(quotes, now.astimezone(NEW_YORK).date())
    due: dict[str, list[tuple[dict, float]]] = {}
    for alert in waiting:
        last = (quotes.get(str(alert["symbol"]).upper()) or {}).get("last")
        if isinstance(last, (int, float)) and last > 0 and hit(alert, float(last)):
            due.setdefault(alert["user_id"], []).append((alert, float(last)))
    if not due:
        notice(f"price alerts: {len(waiting)} waiting, none reached")
        return 0

    people = _people(url, key, due)
    phones = push.phones(now, send=send, notice=notice)
    site = os.environ.get("SITE_URL", "https://thetape.cc").rstrip("/")
    sender = os.environ.get("DIGEST_FROM", "The Tape <noreply@thetape.cc>")
    stamp = now.astimezone(NEW_YORK).strftime("%-I:%M %p")
    total = len(due)
    sent = failed = held = notified = 0
    for n, (user_id, fired) in enumerate(sorted(due.items()), 1):
        who = f"recipient {n}/{total}"
        person = people.get(user_id)
        if person is None:   # unsubscribed from everything: the phone or nothing
            fired = [(a, last) for a, last in fired if phones.watches(user_id, a["symbol"])]
            if not fired:
                held += 1
                continue
        if not send:
            notice(f"  {who}: would send {len(fired)} price alert(s)")
            continue
        won = [(a, last) for a, last in fired if _claim(url, key, a, last, now)]
        if not won:
            continue
        ringing = [(a, last) for a, last in won if phones.watches(user_id, a["symbol"])]
        rang = bool(ringing) and phones.send(
            user_id, subject(ringing), [line(a, last) for a, last in ringing],
            f"/stocks/{ringing[0][0]['symbol']}" if len(ringing) == 1 else "/watchlist")
        notified += rang
        if person is None:
            if not rang:
                failed += 1
                for a, _ in won:
                    _release(url, key, a)
                notice(f"  {who}: NOT sent, no phone took it")
            continue
        unsubscribe = f"{site}/unsubscribe?t={person['unsubscribe_token']}"
        html, text = render(won, site, unsubscribe, stamp)
        try:
            deliver(api_key, sender, person["email"], subject(won), html, text, unsubscribe)
        except (DigestError, requests.RequestException) as exc:
            failed += 1
            # What the phone already said is not said again; the rest is retried.
            for a, _ in won:
                if not (rang and any(a is b for b, _ in ringing)):
                    _release(url, key, a)
            notice(f"  {who}: NOT sent — {str(exc).replace(person['email'], '<address>')}")
            continue
        sent += 1
        notice(f"  {who}: sent {len(won)} price alert(s)")
        time.sleep(PAUSE_BETWEEN_SENDS)
    notice(f"price alerts: {len(waiting)} waiting, {sum(len(f) for f in due.values())} reached, "
           f"{sent} emailed, {notified} on a phone, {held} held for an unsubscribed reader, {failed} failed")
    return failed
