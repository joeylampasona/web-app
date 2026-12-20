"""The Sunday letter's sector rotation, and the ten cells said in words.

The research series are ranked the way the site's rotation board ranks them
(web/lib/sectors.ts, rotationBoard), so a reader who taps through sees the
same order. Everything here is read from public files.

Run with: python tools/test_letter_rotation.py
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


N = 130   # more than the 126 sessions the series line is drawn over


def stock(symbol, closes, rs=50):
    bars = [[f"d{i:04d}", c, c, c, c, 1000] for i, c in enumerate(closes)]
    return {"symbol": symbol, "name": f"{symbol} Corp", "bars": bars, "rs_rating": rs,
            "range_52w": {"high": max(closes), "low": min(closes)}}


# AAA: flat, then up 20% over the last five sessions. BBB: flat throughout.
AAA = [100.0] * (N - 5) + [104.0, 108.0, 112.0, 116.0, 120.0]
BBB = [100.0] * N
# CCC: jumps 20% just over a month ago, holds, and gives it all back in the
# last week. A week ago its month was the best; now it is the worst.
CCC = [100.0] * (N - 26) + [120.0] * 21 + [100.0] * 5
DDD = [100.0] * N

OUT = pathlib.Path(tempfile.mkdtemp())
CONTENT = pathlib.Path(tempfile.mkdtemp())


def member(symbol, rs):
    return {"symbol": symbol, "name": symbol, "rs_rating": rs}


def group(slug, rs, change):
    return {"slug": slug, "name": slug.replace("-", " ").title(), "rs_rating": rs,
            "rs_change_m1": change}


FILES = {
    "meta.json": {"as_of": "2026-12-18", "screens": []},
    "sectors.json": {
        "as_of": "2026-12-18",
        "strongest": [group("ind-a", 95, 4.0), group("ind-b", 90, -1.0)],
        "weakest": [group("ind-z", 2, -5.0)],
        "themes_strongest": [group("th-a", 80, 3.0), group("th-z", 5, -2.0)],
        # A theme is in both lists when there are few of them: shown once.
        "themes_weakest": [group("th-z", 5, -2.0)],
        "heating_cooling": {
            # Two industries by one name (there are two "Commercial Banks").
            "heating": [{"name": "Banks", "delta": 5}, {"name": "Banks", "delta": 4},
                        {"name": "Oil", "delta": 3}],
            "cooling": []},
        "sector_etfs": [{"symbol": "XLK", "rs_rating": 90}, {"symbol": "XLE", "rs_rating": 10}],
    },
    "etfs/SPY.json": {"m1": 2.0, "w1": 1.0},
    "etfs/XLK.json": {"name": "Technology", "m1": 1.0, "w1": 0.5, "vs50": 1.0},
    "etfs/XLE.json": {"name": "Energy", "m1": 5.0, "w1": -0.5, "vs50": -2.0},
    "rotation.json": {"themes": {"points": [{"id": "th-a", "quadrant": "powering_up"}]}},
    "themes/th-a.json": {"members_detail": [member("TA1", 90), member("TA2", 40),
                                            member("TA3", None)]},
    "themes/th-z.json": {"members_detail": [member("TZ1", 3)]},
    "industries/ind-a.json": {"members_detail": [member(s, r) for s, r in
                                                 (("I1", 99), ("I2", 70), ("I3", 85), ("I4", 60))]},
    "industries/ind-b.json": {"members_detail": []},
    "industries/ind-z.json": {"members_detail": [member("Z1", 9), member("Z2", 1)]},
    "stocks/AAA.json": stock("AAA", AAA),
    "stocks/BBB.json": stock("BBB", BBB),
    "stocks/CCC.json": stock("CCC", CCC),
    "stocks/DDD.json": stock("DDD", DDD),
}
for name, payload in FILES.items():
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload))


def series(slug, title, layers):
    (CONTENT / f"{slug}.json").write_text(json.dumps({"slug": slug, "title": title, "layers": [
        {"name": f"L{i}", "solid": [{"symbol": s} for s in solid],
         "speculative": [{"symbol": s} for s in spec]} for i, (solid, spec) in enumerate(layers)]}))
    return {"slug": slug, "title": title}


(CONTENT / "index.json").write_text(json.dumps([
    # AAA twice across layers is one name; "Fusion" names a group, not a listing.
    # BBB is only in the second layer, which is paid: it counts in the line
    # but is never named.
    series("alpha", "Alpha", [(["AAA", "EEE"], ["Fusion"]), (["BBB", "AAA"], [])]),
    series("beta", "Beta", [(["CCC"], [])]),
    # NOPE has no page: the series is drawn from what it has.
    series("gamma", "Gamma", [(["DDD", "NOPE"], [])]),
    {"slug": "../etc", "title": "Not a slug"},
]))

# ---- the rule shared with the site's quadrants
check("strong and rising is powering up", compose.quadrant(50, 0), "powering_up")
check("weak and rising is turning up", compose.quadrant(49, 1), "turning_up")
check("strong and falling is cooling off", compose.quadrant(80, -0.1), "cooling_off")
check("weak and falling is falling back", compose.quadrant(10, -3), "falling_back")
check("no reading, no quadrant", compose.quadrant(None, 3), None)

# ---- the research series
board = compose.series_board(OUT, CONTENT)
check("ranked by the line's month, a bad slug skipped",
      [r["slug"] for r in board], ["alpha", "gamma", "beta"])
alpha, gamma, beta = board
check("a name in two layers counts once, a placeholder not at all", alpha["names"], 2)
check("the equal-weight month: one name up 20%, one flat", alpha["m1"], 10.0)
check("a name with no page is left out", gamma["names"], 1)
check("a week ago the jump was the best month", beta["was"], 1)
check("and now it is the worst", (beta["rank"], round(beta["m1"], 1)), (3, -16.7))
check("ties a week ago keep the index's order", (alpha["was"], gamma["was"]), (2, 3))
check("share over the 50-day: the flat name is not over it", alpha["above"], 50)
check("the best name over the month, from the free first layer only; "
      "the paid layer's BBB is never named",
      (alpha["leader"], alpha["laggard"]), ({"symbol": "AAA", "m1": 20.0}, None))
check("a one-name series has no separate worst", gamma["laggard"], None)
check("no content folder, no board", compose.series_board(OUT, OUT / "missing"), [])

# ---- the whole section
rot = compose.rotation(OUT, CONTENT)
xlk, xle = rot["sectors"]
check("a sector's month is read against the S&P 500's", (xlk["rel_m1"], xle["rel_m1"]), (-1.0, 3.0))
check("strong but behind the market is cooling off", xlk["state"], "cooling_off")
check("weak but ahead of it is turning up", xle["state"], "turning_up")
check("each theme once, strongest first", [t["slug"] for t in rot["themes"]], ["th-a", "th-z"])
th_a, th_z = rot["themes"]
check("a theme's quadrant comes from the site's rotation file", th_a["state"], "powering_up")
check("or is worked out the same way when it is missing", th_z["state"], "falling_back")
check("its best and weakest stock; a name with no rating is skipped",
      (th_a["best"], th_a["worst"]), ([{"symbol": "TA1", "rs": 90}], [{"symbol": "TA2", "rs": 40}]))
check("a strong industry's top names", [n["symbol"] for n in rot["strong"][0]["names"]],
      ["I1", "I3", "I2"])
check("a weak industry's weakest names", [n["symbol"] for n in rot["weak"][0]["names"]],
      ["Z2", "Z1"])
check("an industry named twice is listed once", [r["name"] for r in rot["heating"]],
      ["Banks", "Oil"])
check("no sectors file, no section", compose.rotation(OUT / "missing", CONTENT), None)

# ---- the letter
d = compose.Digest(as_of="2026-12-18", verdict="Mixed", verdict_blurb="x", rotation=rot)
html = render.html(d, "https://example.test", "u")
check("the section is in the letter", "Sector rotation" in html, True)
check("each series links to its page", 'href="https://example.test/sectors/alpha"' in html, True)
check("each theme links to its page", 'href="https://example.test/themes/th-a"' in html, True)
check("the quadrant is named", "POWERING UP" in html and "COOLING OFF" in html, True)
check("a series that slipped says where it was", "&#9660; from #1" in html, True)
check("and the climbers are named", "Alpha #2 to #1" in html, True)
check("the board is a tap away", "https://example.test/sectors/rotation" in html, True)
check("no rotation, no section",
      "Sector rotation" in render.html(compose.Digest(as_of="x", verdict="Mixed", verdict_blurb="x"),
                                       "s", "u"), False)
text = render.text(d, "https://example.test", "u")
check("the text part carries it", "SECTOR ROTATION" in text and "#3  Beta" in text, True)

# ---- the ten cells, in words
check("a narrow market says so",
      compose.tenths_read([89, 69, 56, 37, 14, 5, 0, 1, 0, 0]).startswith(
          "3 of the ten groups have half or more of their stocks in an uptrend: 89%"), True)
check("and calls it narrow", "A narrow market" in compose.tenths_read([89, 69, 56, 37, 14, 5, 0, 1, 0, 0]), True)
check("a broad one", "A broad market" in compose.tenths_read([80] * 10), True)
check("in between", "Middling" in compose.tenths_read([60] * 5 + [10] * 5), True)
check("one group reads in the singular",
      compose.tenths_read([60] + [10] * 9).startswith("1 of the ten groups has half or more of its"), True)
check("anything but ten cells says nothing", compose.tenths_read([50] * 9), "")
d10 = compose.Digest(as_of="x", verdict="Mixed", verdict_blurb="x", tenths=[80] * 10)
check("the sentence is under the cells", "A broad market" in render.html(d10, "s", "u"), True)


# ---- the send: a letter too long for Gmail goes without the rotation
class Resp:
    def __init__(self, status, payload):
        self.status_code, self._payload, self.text = status, payload, json.dumps(payload)

    def json(self):
        return self._payload


delivered: list[str] = []


def fake_get(url, headers=None, params=None, timeout=None):
    if url.endswith("/email_prefs"):
        return Resp(200, [{"user_id": "u1", "email": "a@example.test",
                           "unsubscribe_token": "t", "last_sent_at": None}])
    if url.endswith("/watchlist"):
        return Resp(200, [])
    if url.endswith("/subscriptions"):
        return Resp(200, [])
    raise AssertionError(url)


def fake_post(url, headers=None, json=None, timeout=None):
    delivered.append(json["html"] + json["text"])
    return Resp(200, {"id": "x"})


send.requests.get, send.requests.post = fake_get, fake_post
send.requests.patch = lambda *a, **k: Resp(204, {})
send.PAUSE_BETWEEN_SENDS = 0
send.compose.SERIES_DIR = CONTENT
send.compose.rotation.__defaults__ = (CONTENT,)
os.environ.update(SUPABASE_URL="https://db.example.test", SUPABASE_SERVICE_ROLE_KEY="k",
                  RESEND_API_KEY="r", SITE_URL="https://example.test")


def run_send() -> str:
    log = io.StringIO()
    with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
        code = send.run(["--send", "--out", str(OUT)])
    check("the send finishes clean", code, 0)
    return log.getvalue()


said = run_send()
check("a letter of ordinary size carries the rotation", "Sector rotation" in delivered[-1], True)
check("and says nothing about size", "clip" in said, False)
send.CLIP_BYTES = 1
said = run_send()
check("one past the clip size goes without it", "Sector rotation" in delivered[-1], False)
check("and still has its stop link", "/unsubscribe?t=t" in delivered[-1], True)
check("and the log says so, by number only",
      "recipient 1/1: letter near Gmail's clip size, sent without the rotation" in said, True)

if FAILED:
    print(f"\n{len(FAILED)} failed")
    sys.exit(1)
print("\nall passed")
