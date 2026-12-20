"""Compose and send the weekly digest.

Sending is off unless it is asked for. Every run is a dry run by default,
writing what it would have sent to a directory you can read.

The letter is composed ONCE and is the same for everyone, but for one
section: "Your watchlist", each reader's own starred stocks (added 2026-12).
That section is the one place a bug could send one person another's data, so:

  * Each reader's rows are built inside the loop, from the stars filed under
    their own user id and nobody else's, and only from the public stock pages.
  * No symbol is printed. A log line says how many rows a person got, never
    which: a watchlist is as personal as an address, and the log is public.
  * The dry-run preview, uploaded as a public artifact, shows a made-up list.

What else is worth guarding:

  * last_sent_at makes a re-run idempotent. A job that half-finished can be run
    again without reaching anyone twice.
  * A non-200 from Supabase raises. An error that came back as an empty
    subscriber list would report "0 sent" and look like a quiet week.
  * The service-role key is read from the environment and never logged. It
    bypasses row-level security by design, which is why it lives in CI secrets
    and nowhere else. It is used for exactly one thing: reading the addresses
    of people who asked for this.
  * No subscriber's address is ever printed or written to the preview. The
    repository is public, so its Actions logs and artifacts are too, and a
    line like "sent to x@y.com" would publish the mailing list every Sunday.
    Recipients are numbered instead.
  * One refused message does not stop the run. Everyone after it would miss
    the letter over one bad address. Failures are counted, the run carries on,
    and it exits non-zero at the end so the failure is still seen.
"""
from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import json
import os
import pathlib
import sys
import time
from typing import Any

import requests

from digest import compose, render

RESEND_ENDPOINT = "https://api.resend.com/emails"

# A re-run inside this window treats a person as already reached.
RESEND_GUARD_HOURS = 72
# Resend's API is rate limited; a small gap is cheaper than a 429 storm.
PAUSE_BETWEEN_SENDS = 0.6
# And if one comes anyway, wait and try again rather than lose the recipient.
RATE_LIMIT_RETRIES = 3
RATE_LIMIT_WAIT = 2.0


class DigestError(RuntimeError):
    pass


def _env(name: str, required: bool = True) -> str:
    value = os.environ.get(name, "").strip()
    if required and not value:
        raise DigestError(f"{name} is not set")
    return value


def _supabase_headers(service_key: str) -> dict[str, str]:
    return {
        "apikey": service_key,
        "Authorization": f"Bearer {service_key}",
        "Content-Type": "application/json",
    }


def fetch_subscribers(url: str, service_key: str) -> list[dict[str, Any]]:
    """Everyone who asked for the digest and has not been switched off."""
    resp = requests.get(
        f"{url}/rest/v1/email_prefs",
        headers=_supabase_headers(service_key),
        params={
            "select": "user_id,email,unsubscribe_token,last_sent_at",
            "weekly_digest": "eq.true",
            "disabled_at": "is.null",
        },
        timeout=30,
    )
    if resp.status_code != 200:
        raise DigestError(f"reading subscribers failed: {resp.status_code} {resp.text[:200]}")
    return resp.json()


#: The public preview's stand-in for a reader's stars. Never anybody's own.
SAMPLE_WATCHLIST = ("AAPL", "MSFT", "NVDA", "JPM", "XOM")
SAMPLE_STARRED = "2026-11-02T15:00:00Z"
#: Gmail clips a message whose HTML passes about 102 KB; this leaves room for
#: what the sending service adds.
CLIP_BYTES = 96_000
#: Rows read per request. PostgREST caps a response, so the stars are paged.
PAGE = 1000


def fetch_watchlists(url: str, service_key: str) -> dict[str, list[dict]]:
    """{user_id: [{symbol, created_at, note}]} for everyone with a star. A
    non-200 raises: an error read as "nobody starred anything" would quietly
    drop the section. Before supabase/watchlist_plus.sql has been run there is
    no note column, and the rows are read without it."""
    columns = "user_id,symbol,created_at,note"
    stars: dict[str, list[dict]] = {}
    offset = 0
    while True:
        resp = requests.get(
            f"{url}/rest/v1/watchlist",
            headers=_supabase_headers(service_key),
            params={"select": columns, "order": "user_id,symbol",
                    "limit": str(PAGE), "offset": str(offset)},
            timeout=30,
        )
        if resp.status_code != 200 and columns.endswith(",note") and "note" in resp.text:
            columns, stars, offset = "user_id,symbol,created_at", {}, 0
            continue
        if resp.status_code != 200:
            raise DigestError(f"reading watchlists failed: {resp.status_code} {resp.text[:200]}")
        rows = resp.json()
        for row in rows:
            stars.setdefault(str(row["user_id"]), []).append({
                "symbol": str(row["symbol"]).upper(), "created_at": row.get("created_at"),
                "note": row.get("note")})
        if len(rows) < PAGE:
            return stars
        offset += PAGE


def fetch_paying(url: str, service_key: str) -> set[str]:
    """Who has a live subscription, by the same rule as the database's. On
    any failure, nobody: a letter that leaves out the paid lines is a smaller
    letter, one that puts them in front of a free reader is a leak."""
    from digest.alerts import is_subscriber
    try:
        resp = requests.get(f"{url}/rest/v1/subscriptions", headers=_supabase_headers(service_key),
                            params={"select": "user_id,status,current_period_end,comped"}, timeout=30)
        if resp.status_code != 200:
            return set()
        now = dt.datetime.now(dt.timezone.utc)
        return {str(row["user_id"]) for row in resp.json() if is_subscriber(row, now)}
    except (requests.RequestException, ValueError, KeyError):
        return set()


def fetch_watch_doc(url: str, service_key: str) -> dict | None:
    """The subscriber's watch document (publish/writer.py _watch_rows), or None."""
    try:
        resp = requests.get(f"{url}/rest/v1/gated_content", headers=_supabase_headers(service_key),
                            params={"select": "payload", "path": "eq.market/watch.json"}, timeout=60)
        rows = resp.json() if resp.status_code == 200 else []
        return rows[0]["payload"] if rows else None
    except (requests.RequestException, ValueError, KeyError, IndexError):
        return None


def mark_sent(url: str, service_key: str, user_id: str) -> bool:
    """Record the send. False if Supabase did not take it.

    A send that is not recorded is one a re-run would repeat, so the caller
    reports it rather than let it pass quietly.
    """
    resp = requests.patch(
        f"{url}/rest/v1/email_prefs",
        headers={**_supabase_headers(service_key), "Prefer": "return=minimal"},
        params={"user_id": f"eq.{user_id}"},
        json={"last_sent_at": dt.datetime.now(dt.timezone.utc).isoformat()},
        timeout=30,
    )
    return resp.status_code < 300


def recently_sent(row: dict[str, Any]) -> bool:
    stamp = row.get("last_sent_at")
    if not stamp:
        return False
    try:
        when = dt.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except ValueError:
        return False
    age = dt.datetime.now(dt.timezone.utc) - when
    return age < dt.timedelta(hours=RESEND_GUARD_HOURS)


def deliver(api_key: str, sender: str, to: str, subject: str,
            html: str, text: str, unsubscribe_url: str) -> str:
    """Hand one message to Resend. Returns its id."""
    for attempt in range(RATE_LIMIT_RETRIES + 1):
        resp = requests.post(
            RESEND_ENDPOINT,
            headers={"Authorization": f"Bearer {api_key}",
                     "Content-Type": "application/json"},
            json={
                "from": sender,
                "to": [to],
                "subject": subject,
                "html": html,
                "text": text,
                # Gmail and Outlook render their own unsubscribe button from
                # these, which is both a courtesy and the thing that keeps
                # complaints from turning into a domain reputation problem.
                "headers": {
                    "List-Unsubscribe": f"<{unsubscribe_url}>",
                    "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
                },
            },
            timeout=30,
        )
        if resp.status_code != 429 or attempt == RATE_LIMIT_RETRIES:
            break
        time.sleep(RATE_LIMIT_WAIT * (attempt + 1))
    if resp.status_code >= 300:
        # Resend's reason can quote the address back. It goes to a public log.
        reason = resp.text[:200].replace(to, "<address>")
        raise DigestError(f"Resend refused a message: {resp.status_code} {reason}")
    return resp.json().get("id", "")


def run(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Send the weekly digest.")
    ap.add_argument("--send", action="store_true",
                    help="actually send. Without it, nothing leaves the building.")
    ap.add_argument("--out", default="out", help="the published tree to read")
    ap.add_argument("--preview-dir", default="var/digest-preview",
                    help="where a dry run writes what it would have sent")
    ap.add_argument("--only", default="",
                    help="one address, for a test send to yourself")
    ap.add_argument("--force", action="store_true",
                    help="ignore last_sent_at. Can send someone a second copy.")
    args = ap.parse_args(argv)

    site = os.environ.get("SITE_URL", "https://thetape.cc").rstrip("/")
    out = pathlib.Path(args.out)
    if not (out / "meta.json").exists():
        raise DigestError(f"no published data at {out}/ — nothing to send")

    url = _env("SUPABASE_URL").rstrip("/")
    service_key = _env("SUPABASE_SERVICE_ROLE_KEY")
    sender = os.environ.get("DIGEST_FROM", "The Tape <noreply@thetape.cc>")
    api_key = _env("RESEND_API_KEY", required=args.send)

    # One letter, composed before the loop, because every subscriber gets the
    # same one. Composing per person would invite the bug where they stop
    # being the same.
    digest = compose.build(out)
    subject = compose.subject(digest)
    print(f"this week's letter: {subject!r}", flush=True)

    subscribers = fetch_subscribers(url, service_key)
    if args.only:
        subscribers = [s for s in subscribers if s.get("email") == args.only]
    print(f"{len(subscribers)} subscriber(s) opted in", flush=True)

    preview = pathlib.Path(args.preview_dir)
    if not args.send:
        # One letter, not one per person: they differ only in the stop link,
        # a key that unsubscribes its owner, and in the reader's own stocks.
        # The preview is uploaded to a public repository's artifacts, so it
        # gets a placeholder link and a made-up watchlist instead of anybody's
        # token, address or stars.
        sample = f"{site}/unsubscribe?t=PREVIEW"
        mine = compose.watchlist(out, [{"symbol": sym, "created_at": SAMPLE_STARRED, "note": None}
                                       for sym in SAMPLE_WATCHLIST], digest.as_of)
        preview.mkdir(parents=True, exist_ok=True)
        (preview / "letter.html").write_text(render.html(digest, site, sample, mine))
        (preview / "letter.txt").write_text(
            f"Subject: {subject}\n\n{render.text(digest, site, sample, mine)}")

    # Read before the loop so a failure stops the run before anyone is sent
    # a letter without their section.
    stars = fetch_watchlists(url, service_key)
    # The paid lines (buyback, analysts, fund names, what changed) go only to
    # a live subscriber, from the subscriber's own watch document.
    paying = fetch_paying(url, service_key) if args.send else set()
    watch_doc = fetch_watch_doc(url, service_key) if paying else None
    if paying and watch_doc is None:
        print("the subscribers' watch document could not be read; paid lines left out", flush=True)
    total = len(subscribers)
    sent = skipped = failed = unrecorded = 0
    for n, row in enumerate(subscribers, 1):
        user_id, email = row["user_id"], row["email"]
        who = f"recipient {n}/{total}"
        if not args.force and recently_sent(row):
            skipped += 1
            continue

        if not args.send:
            sent += 1
            continue

        # What differs per recipient: their own stop link, and their own
        # stocks, by their own user id.
        unsubscribe = f"{site}/unsubscribe?t={row['unsubscribe_token']}"
        mine = compose.watchlist(out, stars.get(str(user_id), []), digest.as_of,
                                 paid=watch_doc if str(user_id) in paying else None)
        html = render.html(digest, site, unsubscribe, mine)
        text = render.text(digest, site, unsubscribe, mine)
        if len(html.encode()) > CLIP_BYTES and digest.rotation:
            # Past this Gmail hides the rest of the letter, the stop link with
            # it. The rotation is the longest part and is a tap away on the
            # site, so it is the one this reader's letter goes without.
            lean = dataclasses.replace(digest, rotation=None)
            html = render.html(lean, site, unsubscribe, mine)
            text = render.text(lean, site, unsubscribe, mine)
            print(f"  {who}: letter near Gmail's clip size, sent without the rotation", flush=True)
        try:
            deliver(api_key, sender, email, subject, html, text, unsubscribe)
        except (DigestError, requests.RequestException) as exc:
            failed += 1
            print(f"  {who}: NOT sent — {str(exc).replace(email, '<address>')}",
                  flush=True)
            continue
        sent += 1
        print(f"  {who}: sent, {len(mine)} of their stock(s) in it", flush=True)
        if not mark_sent(url, service_key, user_id):
            unrecorded += 1
            print(f"  {who}: sent, but not recorded — a re-run would send "
                  "it again", flush=True)
        time.sleep(PAUSE_BETWEEN_SENDS)

    if args.send:
        print(f"\n{sent} sent, {skipped} skipped as already reached this week, "
              f"{failed} failed", flush=True)
    else:
        print(f"\n{sent} would be sent (nothing sent), {skipped} skipped as "
              "already reached this week", flush=True)
        print(f"Read the letter in {preview}/", flush=True)

    if failed or unrecorded:
        # Exit non-zero so the run shows red. Re-running is safe: whoever was
        # reached and recorded is skipped by the 72-hour guard.
        print(f"digest incomplete: {failed} not sent, {unrecorded} sent but "
              "unrecorded", file=sys.stderr, flush=True)
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(run())
    except DigestError as exc:
        print(f"digest failed: {exc}", file=sys.stderr)
        sys.exit(1)
