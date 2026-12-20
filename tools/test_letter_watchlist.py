"""The Sunday letter's one personal section: "Your watchlist".

Each reader gets their own starred stocks and nobody else's, from the public
stock pages only, and no symbol or address reaches the (public) log.

Run with: python tools/test_letter_watchlist.py
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from digest import compose, render, send  # noqa: E402

FAILED = []


def check(name: str, got, want) -> None:
    if got != want:
        FAILED.append(name)
        print(f"FAIL {name}\n   got  {got!r}\n   want {want!r}")
    else:
        print(f"ok   {name}")


def bars(closes):
    return [[f"2026-12-{i + 1:02d}", c, c, c, c, 1000] for i, c in enumerate(closes)]


def page(symbol, closes, high, rs=80, roadmap=()):
    return {"symbol": symbol, "name": f"{symbol} Corp", "bars": bars(closes),
            "range_52w": {"high": high, "low": 1}, "rs_rating": rs,
            "catalyst_roadmap": list(roadmap)}


OUT = pathlib.Path(tempfile.mkdtemp())
FILES = {
    "meta.json": {"as_of": "2026-12-18", "screens": []},
    # Up 10% on the week, 20% off its high, reports Wednesday.
    "stocks/UPP.json": page("UPP", [100, 100, 100, 100, 100, 110], 137.5, 91,
                            [{"type": "earnings", "date": "2026-12-23", "title": "Quarterly earnings"}]),
    # Down 20% on the week, at its high (it can't be, but the floor is 0).
    "stocks/DWN.json": page("DWN", [100, 100, 100, 100, 100, 80], 79, 12,
                            # A peer's report read across is not this stock reporting.
                            [{"type": "earnings", "date": "2026-12-22", "readthrough": {"from": "X"}}]),
    # Barely moved; reports, but the week after next.
    "stocks/FLT.json": page("FLT", [50, 50, 50, 50, 50, 50.5], 60, None,
                            [{"type": "earnings", "date": "2027-01-05"}]),
    "stocks/OTH.json": page("OTH", [10, 10, 10, 10, 10, 12], 12),
}
# The free half of UPP's flows, as its public page carries them.
FILES["stocks/UPP.json"].update({
    "insiders": {"buys": 2, "sells": 1, "buy_value": 1_200_000, "sell_value": 50_000, "window_days": 180},
    "congress": [{"member": "M", "traded": "2026-12-01"}, {"member": "N", "traded": "2026-01-02"}],
    "holders": {"n": 5, "new": 2, "added": 1, "sold": 0}})
for name, payload in FILES.items():
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload))

rows = compose.watchlist(OUT, ["flt", "UPP", "DWN", "GONE"], "2026-12-18")
check("biggest move first, either way; a symbol with no page is left out",
      [r["symbol"] for r in rows], ["DWN", "UPP", "FLT"])
up = next(r for r in rows if r["symbol"] == "UPP")
check("the week is the last five sessions", up["week"], 10.0)
check("off the high, in percent", up["off_high"], 20.0)
check("its own report in the coming week is named", up["reports"], "2026-12-23")
down = next(r for r in rows if r["symbol"] == "DWN")
check("a peer's report read across is not this stock's", down["reports"], None)
check("off the high never goes below zero", down["off_high"], 0.0)
flat = next(r for r in rows if r["symbol"] == "FLT")
check("a report after the coming week is not named", flat["reports"], None)
check("no rating reads as none, not zero", flat["rs"], None)
check("an empty list is an empty list", compose.watchlist(OUT, [], "2026-12-18"), [])

d = compose.Digest(as_of="2026-12-18", verdict="Mixed", verdict_blurb="x")
html = render.html(d, "https://example.test", "u", rows)
check("the section is in the letter", "Your watchlist" in html, True)
check("with each stock linked to its page", 'href="https://example.test/stocks/UPP"' in html, True)
check("and when it reports", "reports Wed 23 Dec" in html, True)
check("a stock not starred is not in it", "OTH" in html, False)
check("no rows asks them to star something",
      "Nothing starred yet" in render.html(d, "s", "u", []), True)
check("and None leaves the section out", "Your watchlist" in render.html(d, "s", "u"), False)
text = render.text(d, "https://example.test", "u", rows)
check("the text part carries it too", "YOUR WATCHLIST" in text and "UPP" in text, True)
many = compose.watchlist(OUT, ["UPP"], "2026-12-18") * (compose.MAX_WATCHED + 3)
check("a long list is cut, and says how many more",
      "And 3 more" in render.html(d, "s", "u", many), True)


# ---- the send: two readers, two different lists, and a public log.
class Resp:
    def __init__(self, status, payload):
        self.status_code, self._payload, self.text = status, payload, json.dumps(payload)

    def json(self):
        return self._payload


PEOPLE = [
    {"user_id": "u-ann", "email": "ann@example.test", "unsubscribe_token": "t-ann", "last_sent_at": None},
    {"user_id": "u-bob", "email": "bob@example.test", "unsubscribe_token": "t-bob", "last_sent_at": None},
    {"user_id": "u-cy", "email": "cy@example.test", "unsubscribe_token": "t-cy", "last_sent_at": None},
]
STARS = [{"user_id": "u-ann", "symbol": "UPP", "created_at": "2026-12-04T15:00:00Z",
          "note": "Waiting on the new plant"},
         {"user_id": "u-ann", "symbol": "FLT", "created_at": None, "note": None},
         {"user_id": "u-bob", "symbol": "DWN", "created_at": "2026-12-01T15:00:00Z", "note": None},
         # Somebody who does not take the letter: their stars go nowhere.
         {"user_id": "u-zed", "symbol": "OTH"}]
delivered: dict[str, str] = {}


def fake_get(url, headers=None, params=None, timeout=None):
    if url.endswith("/email_prefs"):
        return Resp(200, PEOPLE)
    if url.endswith("/watchlist"):
        offset = int(params["offset"])
        return Resp(200, STARS[offset:offset + int(params["limit"])])
    if url.endswith("/subscriptions"):
        # Ann subscribes; Bob's lapsed a year ago.
        return Resp(200, [{"user_id": "u-ann", "status": "active", "current_period_end": "2099-01-01T00:00:00+00:00", "comped": False},
                          {"user_id": "u-bob", "status": "canceled", "current_period_end": "2025-01-01T00:00:00+00:00", "comped": False}])
    if url.endswith("/gated_content"):
        return Resp(200, [{"payload": WATCH_DOC}])
    raise AssertionError(url)


# The subscribers' watch document: the paid half of each stock's flows.
WATCH_DOC = {"as_of": "2026-12-18", "stocks": {
    "UPP": {"buyback": {"spent_ttm": 2_000_000_000, "pct_cap": 1.5},
            "funds": {"opened": ["Fund Alpha"], "sold": []}},
    "DWN": {"analyst": {"day": "2026-12-15", "firm": "Secret Firm", "action": "down",
                        "to_grade": "Sell", "target": 70}}},
    "changes": {"UPP": [{"kind": "insider", "line": "A director bought $1.2M", "date": "2026-12-16"}],
                "DWN": [{"kind": "rating", "line": "Secret Firm cut it to Sell", "date": "2026-12-15"}]}}


def fake_post(url, headers=None, json=None, timeout=None):
    delivered[json["to"][0]] = json["html"] + json["text"]
    return Resp(200, {"id": "x"})


def fake_patch(url, headers=None, params=None, json=None, timeout=None):
    return Resp(204, {})


send.requests.get, send.requests.post, send.requests.patch = fake_get, fake_post, fake_patch
send.PAUSE_BETWEEN_SENDS = 0
send.PAGE = 2   # so the stars are read in more than one page
os.environ.update(SUPABASE_URL="https://db.example.test", SUPABASE_SERVICE_ROLE_KEY="k",
                  RESEND_API_KEY="r", SITE_URL="https://example.test")
log = io.StringIO()
with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
    code = send.run(["--send", "--out", str(OUT)])
check("the send finishes clean", code, 0)
ann, bob, cy = (delivered.get(p["email"], "") for p in PEOPLE)
check("Ann's letter has her stocks", "/stocks/UPP" in ann and "/stocks/FLT" in ann, True)
check("and not Bob's", "/stocks/DWN" in ann, False)
check("Bob's has his", "/stocks/DWN" in bob, True)
check("and not Ann's", "/stocks/UPP" in bob or "/stocks/FLT" in bob, False)
check("someone with no stars is asked to star some", "Nothing starred yet" in cy, True)
check("nobody gets the stars of someone who does not take the letter",
      any("/stocks/OTH" in body for body in delivered.values()), False)
said = log.getvalue()
check("the log names no stock",
      [s for s in ("UPP", "FLT", "DWN", "OTH") if s in said], [])
check("and no address", "@example.test" in said, False)
check("but says how many each got", "recipient 1/3: sent, 2 of their stock(s) in it" in said, True)
check("and never a note", "new plant" in said, False)
check("Ann's stock shows its move since she starred it", "+10.0% since you starred it" in ann, True)
check("and her note", "Your note: Waiting on the new plant" in ann, True)
check("and its public flows", "insiders bought $1.2M" in ann and "1 House trade in 90 days" in ann
      and "5 funds hold it, 2 new" in ann, True)
check("a subscriber gets the paid lines", "bought back $2.0B in a year" in ann
      and "opened by Fund Alpha" in ann and "A director bought $1.2M" in ann, True)
check("a free reader does not", "Secret Firm" in bob, False)
check("nor anybody else's note", "new plant" in bob or "new plant" in cy, False)
check("the list at a glance", "Average RS 12, 0 up and 1 down on the week." in bob, True)

if FAILED:
    print(f"\n{len(FAILED)} failed")
    sys.exit(1)
print("\nall passed")
