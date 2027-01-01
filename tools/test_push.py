"""Phone notifications: who is told what, that a phone can read it, and that a
price from another day tells nobody anything.

Run with: python tools/test_push.py
"""
from __future__ import annotations

import base64
import datetime as dt
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import http_ece  # noqa: E402
import pywebpush  # noqa: E402
import requests  # noqa: E402
from cryptography.hazmat.primitives import serialization  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import ec  # noqa: E402

from digest import alerts, push  # noqa: E402
from digest import price_alerts as pa  # noqa: E402

FAILED = []


def check(name: str, got, want) -> None:
    if got != want:
        FAILED.append(name)
        print(f"FAIL {name}\n   got  {got!r}\n   want {want!r}")
    else:
        print(f"ok   {name}")


# ---- where it will send
check("the push services", [push.known_host(u) for u in (
    "https://web.push.apple.com/abc", "https://fcm.googleapis.com/fcm/send/x",
    "https://updates.push.services.mozilla.com/wpush/v2/x", "https://wns2-by3p.notify.windows.com/w/?t=x")],
      [True] * 4)
check("and nowhere else", [push.known_host(u) for u in (
    "https://example.test/x", "http://web.push.apple.com/x", "https://push.apple.com.example.test/x",
    "https://evilgoogleapis.com/x", "https://a@fcm.googleapis.com/x", "https://fcm.googleapis.com:8443/x",
    "https://169.254.169.254/latest")], [False] * 7)

# ---- what it says
said = json.loads(push.message("T", [f"line {i}" for i in range(6)], "/watchlist"))
check("a long list is cut and counted", said["body"].split("\n")[-2:], ["line 3", "and 2 more"])

# ---- a price from another day
day = dt.date(2027, 1, 4)
check("only today's prices, or ones that do not say", sorted(alerts.todays({
    "OLD": {"last": 1, "at": "2026-12-31T16:00:00"}, "NEW": {"last": 1, "at": "2027-01-04T10:00:00"},
    "MUM": {"last": 1}}, day)), ["MUM", "NEW"])


# ---- a run, against a pretend database and pretend phones
class Phone:
    """A browser's half of it: makes its own keys and can open what arrives."""

    def __init__(self, name: str, answer: int = 201):
        self.key, self.secret = ec.generate_private_key(ec.SECP256R1()), os.urandom(16)
        self.endpoint, self.answer, self.got = f"https://fcm.googleapis.com/fcm/send/{name}", answer, []

    def row(self, user: str) -> dict:
        point = self.key.public_key().public_bytes(
            serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
        return {"endpoint": self.endpoint, "user_id": user,
                "p256dh": base64.urlsafe_b64encode(point).rstrip(b"=").decode(),
                "auth": base64.urlsafe_b64encode(self.secret).rstrip(b"=").decode()}

    def open(self, body: bytes) -> dict:
        return json.loads(http_ece.decrypt(body, private_key=self.key, auth_secret=self.secret,
                                           version="aes128gcm"))


class Resp:
    def __init__(self, status, payload=None, text=None):
        self.status_code, self._payload = status, payload
        self.text = text if text is not None else json.dumps(payload)
        self.reason, self.headers = "", {}

    def json(self):
        return self._payload


ann, ann2, bob, cy, dee = (Phone("ann"), Phone("ann-old", 410), Phone("bob"), Phone("cy"), Phone("dee", 500))
PHONES = {p.endpoint: p for p in (ann, ann2, bob, cy, dee)}
DB = {
    "push_keys": [],
    "push_devices": [ann.row("u-ann"), ann2.row("u-ann"), bob.row("u-bob"), cy.row("u-cy"), dee.row("u-dee")],
    "watchlist": [{"user_id": "u-ann", "symbol": "AAA"}, {"user_id": "u-ann", "symbol": "BBB"},
                  {"user_id": "u-bob", "symbol": "AAA"}, {"user_id": "u-dee", "symbol": "AAA"}],
    "subscriptions": [{"user_id": "u-ann", "status": "active"}, {"user_id": "u-dee", "comped": True}],
    "push_log": [],
    "price_alerts": [], "email_prefs": [],
}
auth_seen: list[str] = []


def table(url: str) -> str:
    return url.rsplit("/", 1)[1]


def fake_get(url, headers=None, params=None, timeout=None):
    rows = DB[table(url)]
    if table(url) == "price_alerts":
        rows = [r for r in rows if not r.get("fired_at")]
    start, size = int((params or {}).get("offset", 0)), int((params or {}).get("limit", 1000))
    return Resp(200, rows[start:start + size])


def fake_post(url, headers=None, params=None, json=None, data=None, timeout=None, **_):
    if url in PHONES:
        phone = PHONES[url]
        auth_seen.append(headers.get("Authorization") or headers.get("authorization"))
        if phone.answer == 201:
            phone.got.append(phone.open(data))
        return Resp(phone.answer, text="")
    name = table(url)
    if name == "push_keys":
        DB[name] = DB[name] or [json]
        return Resp(201, [])
    have = {(r["user_id"], r["symbol"], r["kind"], r["session"]) for r in DB[name]}
    new = [r for r in json if (r["user_id"], r["symbol"], r["kind"], r["session"]) not in have]
    DB[name] += new
    return Resp(201, new)


def fake_delete(url, headers=None, params=None, timeout=None):
    want = {k: v[3:] for k, v in params.items() if v.startswith("eq.")}
    if want:
        DB[table(url)] = [r for r in DB[table(url)] if any(r.get(k) != v for k, v in want.items())]
    return Resp(204, [])


def fake_patch(url, headers=None, params=None, json=None, timeout=None):
    row = next(r for r in DB["price_alerts"] if r["id"] == params["id"][3:])
    row.update(json)
    return Resp(200, [row])


requests.get, requests.post, requests.delete, requests.patch = fake_get, fake_post, fake_delete, fake_patch
os.environ.update(SUPABASE_URL="https://db.example.test", SUPABASE_SERVICE_ROLE_KEY="k",
                  RESEND_API_KEY="r", SITE_URL="https://example.test")
screens = [{"name": "Bases", "setups": {"forming": [{"symbol": "AAA", "pivot": 100.0},
                                                   {"symbol": "ZZZ", "pivot": 10.0}]}}]
noon = dt.datetime(2027, 1, 4, 17, 0, tzinfo=dt.timezone.utc)
today, before = "2027-01-04T11:45:00", "2026-12-31T16:00:00"
quotes = {"AAA": {"last": 101.0, "at": today}, "BBB": {"last": 5.0, "at": today}, "ZZZ": {"last": 11.0, "at": today}}
log: list[str] = []

push.run(screens, quotes, send=True, now=dt.datetime(2027, 1, 2, 17, 0, tzinfo=dt.timezone.utc), notice=log.append)
check("a weekend run makes the key and sends nothing",
      (len(DB["push_keys"]), ann.got, log[-1]), (1, [], "phones: outside the regular session; nothing sent."))
made = DB["push_keys"][0]
push.run(screens, {"AAA": {"last": 101.0, "at": before}}, send=True, now=noon, notice=log.append)
check("a holiday's stale price tells nobody", (ann.got, DB["push_log"]), ([], []))

failures = push.run(screens, quotes, send=True, now=noon, notice=log.append)
check("the key is made once", DB["push_keys"][0], made)
check("Ann's phone can read hers, about the one starred stock with a pivot", ann.got,
      [{"title": "AAA crossed its pivot", "url": "/stocks/AAA",
        "body": "AAA crossed its pivot of $100.00 (Bases): last $101.00, +1.0%."}])
check("signed", all(a and a.startswith("vapid t=") for a in auth_seen), True)
check("Bob has no subscription, so no pivot", bob.got, [])
check("Cy has starred nothing", cy.got, [])
check("Ann's old phone is forgotten", ann2.endpoint in {d["endpoint"] for d in DB["push_devices"]}, False)
check("Dee's phone refused it: a failure, handed back to try again",
      (failures, {r["user_id"] for r in DB["push_log"]}), (1, {"u-ann"}))
push.run(screens, quotes, send=True, now=noon, notice=log.append)
check("once a day", len(ann.got), 1)
check("a dry run sends nothing", (push.run(screens, quotes, send=False, now=noon, notice=log.append), len(ann.got)), (0, 1))

# ---- a price alert reaches phones too, paid or not
emailed: list[str] = []


def fake_email(api_key, sender, to, *rest):
    if to.startswith("ann"):
        raise pa.DigestError("refused")
    emailed.append(to)


pa.deliver, pa.PAUSE_BETWEEN_SENDS = fake_email, 0
pa.time.sleep = lambda s: None
DB["price_alerts"] = [
    {"id": "b1", "user_id": "u-bob", "symbol": "AAA", "kind": "above", "level": 100, "base": 90},
    {"id": "b2", "user_id": "u-bob", "symbol": "ZZZ", "kind": "above", "level": 10, "base": 9},   # not starred
    {"id": "a1", "user_id": "u-ann", "symbol": "AAA", "kind": "above", "level": 100, "base": 90},
    {"id": "a2", "user_id": "u-ann", "symbol": "ZZZ", "kind": "above", "level": 10, "base": 9},
    {"id": "d1", "user_id": "u-dee", "symbol": "AAA", "kind": "above", "level": 100, "base": 90},
]
DB["email_prefs"] = [{"user_id": "u-ann", "email": "ann@example.test", "unsubscribe_token": "t"}]
ann.got.clear()
pa.run(quotes, send=True, now=noon, notice=log.append)
fired = {r["id"]: bool(r.get("fired_at")) for r in DB["price_alerts"]}
check("Bob, free and off all email, is told on his phone",
      [(m["title"], m["url"]) for m in bob.got], [("AAA hit your alert: $101.00", "/stocks/AAA")])
check("and only about what he starred: the other waits", (fired["b1"], fired["b2"]), (True, False))
check("Ann's email failed but her phone rang: that one is done, the other retried",
      (len(ann.got), fired["a1"], fired["a2"]), (1, True, False))
check("nobody reached Dee: hers waits", fired["d1"], False)
DB["email_prefs"] = [{"user_id": "u-bob", "email": "bob@example.test", "unsubscribe_token": "t"}]
pa.run(quotes, send=True, now=noon, notice=log.append)
check("with email back on, the unstarred one goes by email alone", (emailed, len(bob.got)), (["bob@example.test"], 1))

words = "\n".join(log)
check("the log names no stock, address or phone",
      [w for w in ("AAA", "ZZZ", "@example", "fcm.", made["private_key"]) if w in words], [])

print()
if FAILED:
    print(f"{len(FAILED)} failed: {', '.join(FAILED)}")
    sys.exit(1)
print("all passed")
