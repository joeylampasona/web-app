"""Price alerts a reader sets on their watchlist, and the nightly's paid
flows on each watched stock.

Run with: python tools/test_price_alerts.py
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from digest import price_alerts as pa  # noqa: E402

FAILED = []


def check(name: str, got, want) -> None:
    if got != want:
        FAILED.append(name)
        print(f"FAIL {name}\n   got  {got!r}\n   want {want!r}")
    else:
        print(f"ok   {name}")


# ---- when an alert is reached
above = {"id": "1", "symbol": "AAA", "kind": "above", "level": 110, "base": 100}
below = {"id": "2", "symbol": "AAA", "kind": "below", "level": 90, "base": 100}
up = {"id": "3", "symbol": "AAA", "kind": "up_pct", "level": 10, "base": 100}
down = {"id": "4", "symbol": "AAA", "kind": "down_pct", "level": 10, "base": 100}
check("rises to: at the level counts", (pa.hit(above, 110), pa.hit(above, 109.99)), (True, False))
check("falls to", (pa.hit(below, 90), pa.hit(below, 90.01)), (True, False))
check("up a percentage from where it was set", (pa.hit(up, 110), pa.hit(up, 109.9)), (True, False))
check("down a percentage", (pa.hit(down, 90), pa.hit(down, 90.1)), (True, False))
check("a percentage with no base never fires", pa.hit({**up, "base": None}, 500), False)
check("the line says what happened",
      pa.line(down, 88), "AAA is down 12.0% from $100.00, where you set the alert (you asked for 10%): last $88.00.")
check("one alert's subject", pa.subject([(above, 111.5)]), "AAA hit your alert: $111.50")
check("several", pa.subject([(above, 111), ({**below, "symbol": "BBB"}, 1)]), "Price alerts: AAA, BBB")


# ---- the run
class Resp:
    def __init__(self, status, payload):
        self.status_code, self._payload, self.text = status, payload, json.dumps(payload)

    def json(self):
        return self._payload


WAITING = [
    {"id": "a1", "user_id": "u-ann", "symbol": "AAA", "kind": "above", "level": 110, "base": 100},
    {"id": "a2", "user_id": "u-ann", "symbol": "BBB", "kind": "below", "level": 50, "base": 60},
    {"id": "b1", "user_id": "u-bob", "symbol": "AAA", "kind": "up_pct", "level": 5, "base": 100},
    # Cy unsubscribed from all email: the alert waits.
    {"id": "c1", "user_id": "u-cy", "symbol": "AAA", "kind": "above", "level": 100, "base": 90},
    # Another run already claimed this one.
    {"id": "d1", "user_id": "u-dee", "symbol": "AAA", "kind": "above", "level": 100, "base": 90},
]
fired, released, delivered = {}, [], []


def fake_get(url, headers=None, params=None, timeout=None):
    if url.endswith("/price_alerts"):
        return Resp(200, WAITING)
    if url.endswith("/email_prefs"):
        ids = params["user_id"][4:-1].split(",")
        people = {"u-ann": "ann@example.test", "u-bob": "bob@example.test", "u-dee": "dee@example.test"}
        return Resp(200, [{"user_id": i, "email": people[i], "unsubscribe_token": f"t-{i}"}
                          for i in ids if i in people])
    if url.endswith("/push_keys"):        # supabase/push.sql not run: emails only
        return Resp(404, {"code": "PGRST205"})
    raise AssertionError(url)


def fake_patch(url, headers=None, params=None, json=None, timeout=None):
    alert = params["id"][3:]
    if json.get("fired_at") is None:
        released.append(alert)
        return Resp(204, [])
    if alert == "d1":
        return Resp(200, [])
    fired[alert] = json["fired_price"]
    return Resp(200, [{"id": alert}])


def fake_deliver(api_key, sender, to, subject, html, text, unsubscribe):
    if to.startswith("bob"):
        raise pa.DigestError(f"refused {to}")
    delivered.append((to, subject, text))


pa.requests.get, pa.requests.patch = fake_get, fake_patch
pa.deliver = fake_deliver
pa.PAUSE_BETWEEN_SENDS = 0
pa.time.sleep = lambda s: None
os.environ.update(SUPABASE_URL="https://db.example.test", SUPABASE_SERVICE_ROLE_KEY="k",
                  RESEND_API_KEY="r", SITE_URL="https://example.test")
log: list[str] = []
monday_noon = dt.datetime(2026, 12, 21, 17, 0, tzinfo=dt.timezone.utc)   # 12pm ET
quotes = {"AAA": {"last": 111.0}, "BBB": {"last": 55.0}}
failures = pa.run(quotes, send=True, now=monday_noon, notice=log.append)

check("one failure, Bob's refused email", failures, 1)
check("Ann's reached alert fired, her other did not", ("a1" in fired, "a2" in fired), (True, False))
check("at the price it was seen at", fired.get("a1"), 111.0)
check("Bob's alert is handed back after the failed send", released, ["b1"])
check("Cy's waits, unsubscribed", "c1" in fired, False)
check("an alert another run claimed is not sent twice",
      [to for to, _, _ in delivered if to.startswith("dee")], [])
check("Ann got one email about AAA", [(to, subj) for to, subj, _ in delivered],
      [("ann@example.test", "AAA hit your alert: $111.00")])
check("it links to the watchlist to set it again", "https://example.test/watchlist" in delivered[0][2], True)
said = "\n".join(log)
check("the log names no address", "@example.test" in said, False)
check("and no stock", "AAA" in said or "BBB" in said, False)
check("and says what happened, by number",
      "price alerts: 5 waiting, 4 reached, 1 emailed, 0 on a phone, 1 held for an unsubscribed reader, 1 failed" in said, True)

saturday = dt.datetime(2026, 12, 19, 17, 0, tzinfo=dt.timezone.utc)
log.clear()
check("nothing outside the session", pa.run(quotes, send=True, now=saturday, notice=log.append), 0)
check("and it says so", log, ["price alerts: outside the regular session; nothing sent."])


def missing_get(url, headers=None, params=None, timeout=None):
    return Resp(404, {"code": "42P01", "message": "relation does not exist"})


pa.requests.get = missing_get
check("before the table exists there is nothing waiting",
      pa.fetch_waiting("https://db.example.test", "k"), [])


# ---- the nightly's paid flows on each stock (publish/writer.py)
from publish import writer  # noqa: E402


class FakeMarket:
    universe = ["AAA", "BBB"]


class FakeCalendar:
    def next_earnings(self, symbol):
        return None


doc = writer._watch_rows(
    FakeMarket(), FakeCalendar(), {}, {},
    {"AAA": {"spent_ttm": 5e9, "pct_cap": 2.0, "authorized": {"amount": 1e10},
             "announced": [{"filed": "2026-11-01", "kind": "authorized", "amount": 1e10, "pct_cap": 4.0},
                           {"filed": "2026-06-01", "kind": "added", "amount": 2e9}]}},
    [], dt.date(2026, 12, 18),
    holders={"AAA": {"period": "2026-09-30", "funds": [
        {"name": "Small", "change": "new", "pct": 0.1}, {"name": "Big", "change": "new", "pct": 5.0},
        {"name": "Holder", "change": "static", "pct": 9.0}, {"name": "Gone", "change": "sold", "pct": 0}]},
        "NOTOURS": {"funds": [{"name": "X", "change": "new", "pct": 1}]}},
    ratings={"BBB": [{"day": "2026-12-01", "firm": "Old", "action": "up", "to_grade": "Buy", "target": 10},
                     {"day": "2026-12-10", "firm": "New", "action": "down", "to_grade": "Hold", "target": 8}]})
aaa = doc["stocks"]["AAA"]
check("a buyback: a year's spending, its share, what is authorised, the latest announcement",
      aaa["buyback"], {"spent_ttm": 5e9, "pct_cap": 2.0, "authorized": 1e10,
                       "last": {"filed": "2026-11-01", "kind": "authorized", "amount": 1e10, "pct_cap": 4.0}})
check("the funds that opened it, largest position first, and the one that sold",
      aaa["funds"], {"opened": ["Big", "Small"], "sold": ["Gone"], "period": "2026-09-30"})
check("a stock outside the universe gets nothing", "NOTOURS" in doc["stocks"], False)
check("the latest analyst action", doc["stocks"]["BBB"]["analyst"],
      {"day": "2026-12-10", "firm": "New", "action": "down", "to_grade": "Hold", "target": 8})

if FAILED:
    print(f"\n{len(FAILED)} failed")
    sys.exit(1)
print("\nall passed")
