"""Phone notifications about the stocks on a reader's watchlist.

A second way out for the two alerts that already run in the intraday quotes
job, to phones and browsers whose owner switched notifications on
(supabase/push.sql, web/components/PushPanel.tsx):

  * Price alerts a reader set. Anyone with an account; sent from
    digest/price_alerts.py, which asks this file for the reader's phones.
  * Pivots: crossed, near, broke. Subscribers only, by the rule in
    digest/alerts.py: the level is part of what is paid for, and a
    notification is one more place the paywall cannot reach. Sent by run().

Only ever about a stock on the reader's watchlist at the time.

The signing key is made here on the first run and kept in Supabase, in a table
only the service-role key can read. Nobody has to copy it anywhere, and it
opens nothing by itself: a notification also needs the phone's own address,
which is in the same database.

What is guarded:

  * Once per person, stock, event and session (push_log), claimed before the
    send and handed back if no phone took it.
  * Only to the push services' own hosts. The address came from a browser.
  * A phone that is gone (404 or 410) is forgotten.
  * No address, no stock and no endpoint is printed: the Actions log is public.
"""
from __future__ import annotations

import base64
import datetime as dt
import json
import os
from typing import Any
from urllib.parse import urlsplit

import requests

from digest import alerts
from digest.send import DigestError, _supabase_headers

HOSTS = ("push.apple.com", "googleapis.com", "google.com",
         "push.services.mozilla.com", "notify.windows.com")
CONTACT = "mailto:hello@thetape.cc"
# A phone that was off for the afternoon is not told about it that night.
KEEP_TRYING_SECONDS = 2 * 60 * 60
LINES = 4
PAGE = 1000


def missing(resp: requests.Response) -> bool:
    """The table has not been made yet: the SQL file has not been run."""
    return resp.status_code == 404 or "42P01" in resp.text or "PGRST205" in resp.text


def _rows(url: str, key: str, table: str, params: dict[str, str]) -> list[dict] | None:
    """Every row, a page at a time, or None if the table is not there yet."""
    rows: list[dict] = []
    while True:
        resp = requests.get(f"{url}/rest/v1/{table}", headers=_supabase_headers(key),
                            params={**params, "limit": str(PAGE), "offset": str(len(rows))},
                            timeout=30)
        if resp.status_code != 200:
            if missing(resp):
                return None
            raise DigestError(f"reading {table} failed: {resp.status_code} {resp.text[:200]}")
        page = resp.json()
        rows += page
        if len(page) < PAGE:
            return rows


# ------------------------------------------------------------------ the key

def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def new_keys() -> dict[str, str]:
    """A P-256 pair in the spelling browsers and pywebpush both read."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    private = ec.generate_private_key(ec.SECP256R1())
    return {
        "public_key": _b64(private.public_key().public_bytes(
            serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)),
        "private_key": _b64(private.private_numbers().private_value.to_bytes(32, "big")),
    }


def private_key(url: str, key: str, *, make: bool) -> str | None:
    """The signing key, made and saved if there is none. None before push.sql."""
    read = {"select": "private_key", "id": "eq.1", "order": "id"}
    rows = _rows(url, key, "push_keys", read)
    if rows is None:
        return None
    if not rows and make:
        # Two runs at once: the second insert is ignored and both read the first's.
        resp = requests.post(f"{url}/rest/v1/push_keys",
                             headers={**_supabase_headers(key),
                                      "Prefer": "resolution=ignore-duplicates,return=minimal"},
                             params={"on_conflict": "id"}, json={"id": 1, **new_keys()},
                             timeout=30)
        if resp.status_code not in (200, 201):
            # The body could quote the row back, and the row is the key.
            raise DigestError(f"saving the notification key failed: {resp.status_code}")
        rows = _rows(url, key, "push_keys", read) or []
    return rows[0]["private_key"] if rows else None


# ------------------------------------------------------------------ who

def fetch_people(url: str, key: str, now: dt.datetime) -> dict[str, dict[str, Any]]:
    """{user_id: {devices, symbols, paid}} for everyone with a phone switched on
    and at least one stock on their list."""
    devices = _rows(url, key, "push_devices",
                    {"select": "endpoint,user_id,p256dh,auth", "order": "endpoint"})
    if not devices:
        return {}
    people: dict[str, dict[str, Any]] = {}
    for d in devices:
        people.setdefault(d["user_id"], {"devices": [], "symbols": set(), "paid": False})[
            "devices"].append(d)
    for row in _rows(url, key, "watchlist",
                     {"select": "user_id,symbol", "order": "user_id,symbol"}) or []:
        if row["user_id"] in people:
            people[row["user_id"]]["symbols"].add(str(row["symbol"]).upper())
    for row in _rows(url, key, "subscriptions",
                     {"select": "user_id,status,current_period_end,comped",
                      "order": "user_id"}) or []:
        if row["user_id"] in people and alerts.is_subscriber(row, now):
            people[row["user_id"]]["paid"] = True
    return {uid: p for uid, p in people.items() if p["symbols"]}


def _config() -> tuple[str, str]:
    return ((os.environ.get("SUPABASE_URL") or "").rstrip("/"),
            os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or "")


def watched_symbols() -> set[str]:
    """What a subscriber with a phone on is waiting for, or nothing on any
    error. For the quote sweep's order, like alerts.watched_symbols()."""
    url, key = _config()
    if not url or not key:
        return set()
    try:
        people = fetch_people(url, key, dt.datetime.now(dt.timezone.utc))
    except (DigestError, requests.RequestException, KeyError):
        return set()
    return set().union(*(p["symbols"] for p in people.values() if p["paid"]))


# ------------------------------------------------------------------ sending

def known_host(endpoint: str) -> bool:
    parts = urlsplit(endpoint)
    host = parts.hostname or ""
    return (parts.scheme == "https" and parts.port in (None, 443) and not parts.username
            and any(host == h or host.endswith("." + h) for h in HOSTS))


def _forget(url: str, key: str, endpoint: str) -> None:
    try:
        requests.delete(f"{url}/rest/v1/push_devices", headers=_supabase_headers(key),
                        params={"endpoint": f"eq.{endpoint}"}, timeout=30)
    except requests.RequestException:
        pass        # it is refused again next time, and forgotten then


def message(title: str, lines: list[str], link: str) -> str:
    """What the phone is handed (web/public/sw.js reads it)."""
    shown = lines[:LINES]
    if len(lines) > LINES:
        shown.append(f"and {len(lines) - LINES} more")
    return json.dumps({"title": title[:120], "body": "\n".join(shown)[:600], "url": link})


def deliver(devices: list[dict], payload: str, signing_key: str, url: str, key: str) -> int:
    """Send to each of one reader's phones. Returns how many took it."""
    try:
        from pywebpush import WebPushException, webpush
    except ImportError:
        return 0
    took = 0
    for d in devices:
        if not known_host(d["endpoint"]):
            continue
        try:
            webpush({"endpoint": d["endpoint"],
                     "keys": {"p256dh": d["p256dh"], "auth": d["auth"]}},
                    data=payload, vapid_private_key=signing_key,
                    # A new dict each time: the library writes the host into it.
                    vapid_claims={"sub": CONTACT}, ttl=KEEP_TRYING_SECONDS,
                    headers={"Urgency": "high"}, timeout=20)
            took += 1
        except WebPushException as exc:
            status = getattr(exc.response, "status_code", None)
            if status in (404, 410):
                _forget(url, key, d["endpoint"])
        except (requests.RequestException, ValueError, TypeError):
            # A phone that cannot be reached, or whose saved keys are not keys.
            continue
    return took


class Phones:
    """The phones to send to this run, for a caller with its own message."""

    def __init__(self, url: str, key: str, signing_key: str | None,
                 people: dict[str, dict[str, Any]]):
        self.url, self.key, self.signing_key, self.people = url, key, signing_key, people

    def watches(self, user_id: str, symbol: str) -> bool:
        return bool(self.signing_key) and symbol.upper() in (
            self.people.get(user_id) or {}).get("symbols", ())

    def send(self, user_id: str, title: str, lines: list[str], link: str) -> bool:
        person = self.people.get(user_id)
        if not person or not self.signing_key:
            return False
        return deliver(person["devices"], message(title, lines, link),
                       self.signing_key, self.url, self.key) > 0


def phones(now: dt.datetime, *, send: bool, notice=print) -> Phones:
    """Everyone with notifications on. Empty on any trouble: the emails go out
    whether or not this works."""
    url, key = _config()
    try:
        signing_key = private_key(url, key, make=send)
        people = fetch_people(url, key, now) if signing_key else {}
        return Phones(url, key, signing_key, people)
    except (DigestError, requests.RequestException, KeyError, ImportError) as exc:
        notice(f"phones: could not be read ({type(exc).__name__}); emails only")
        return Phones(url, key, None, {})


# ------------------------------------------------------------------ pivots

def _claim(url: str, key: str, rows: list[dict]) -> set[tuple[str, str]]:
    resp = requests.post(f"{url}/rest/v1/push_log",
                         headers={**_supabase_headers(key),
                                  "Prefer": "resolution=ignore-duplicates,return=representation"},
                         params={"on_conflict": "user_id,symbol,kind,session"},
                         json=rows, timeout=30)
    if resp.status_code not in (200, 201):
        raise DigestError(f"recording notifications failed: {resp.status_code}")
    return {(r["symbol"], r["kind"]) for r in resp.json()}


def _release(url: str, key: str, user_id: str, session: str, pairs: set[tuple[str, str]]) -> None:
    for symbol, kind in pairs:
        requests.delete(f"{url}/rest/v1/push_log", headers=_supabase_headers(key),
                        params={"user_id": f"eq.{user_id}", "symbol": f"eq.{symbol}",
                                "kind": f"eq.{kind}", "session": f"eq.{session}"}, timeout=30)


def run(screens: list[dict], quotes: dict[str, dict], *, send: bool,
        now: dt.datetime | None = None, notice=print) -> int:
    """Tell subscribers' phones about pivots on their lists. Returns failures."""
    now = now or dt.datetime.now(dt.timezone.utc)
    url, key = _config()
    if not url or not key:
        notice("phones: Supabase is not configured; skipped.")
        return 0
    # Before the session check, so the switch on the site works as soon as the
    # job has run once after push.sql, whatever the hour.
    signing_key = private_key(url, key, make=send)
    if signing_key is None:
        notice("phones: not set up yet (supabase/push.sql); skipped.")
        return 0
    if not alerts.in_session(now):
        notice("phones: outside the regular session; nothing sent.")
        return 0

    everyone = fetch_people(url, key, now)
    people = {uid: p for uid, p in everyone.items() if p["paid"]}
    day = now.astimezone(alerts.NEW_YORK).date()
    session = day.isoformat()
    levels = alerts.forming_levels(screens)
    quotes = alerts.todays(quotes, day)
    sent = failed = quiet = 0
    for n, (user_id, person) in enumerate(sorted(people.items()), 1):
        events = alerts.detect(levels, quotes, person["symbols"])
        if not events:
            quiet += 1
            continue
        if not send:
            notice(f"  reader {n}/{len(people)}: would notify about {len(events)} event(s)")
            continue
        fresh = _claim(url, key, [{"user_id": user_id, "symbol": e.symbol, "kind": e.kind,
                                   "session": session} for e in events])
        events = [e for e in events if (e.symbol, e.kind) in fresh]
        if not events:
            quiet += 1
            continue
        link = f"/stocks/{events[0].symbol}" if len(events) == 1 else "/watchlist"
        payload = message(alerts.subject(events), [alerts._line(e) for e in events], link)
        if deliver(person["devices"], payload, signing_key, url, key):
            sent += 1
        else:
            failed += 1
            _release(url, key, user_id, session, fresh)
            notice(f"  reader {n}/{len(people)}: NOT sent, no phone took it")
    if send:
        cutoff = (day - dt.timedelta(days=alerts.KEEP_DAYS)).isoformat()
        requests.delete(f"{url}/rest/v1/push_log", headers=_supabase_headers(key),
                        params={"session": f"lt.{cutoff}"}, timeout=30)
    notice(f"phones: {len(everyone)} reader(s) with notifications on, {len(people)} subscribed, "
           f"{sent} notified, {quiet} with nothing new, {failed} failed")
    return failed
