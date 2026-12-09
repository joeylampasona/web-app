"""Offline checks on what goes to Discord (publish.discord, and stop press in
the quotes command).

Run: python tools/test_discord.py
"""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import pathlib
import sys
import tempfile
import types

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from cli import commands  # noqa: E402
from digest import alerts  # noqa: E402
from publish import discord  # noqa: E402

failures: list[str] = []


def check(label: str, got, want) -> None:
    ok = got == want
    print(f"  {'ok ' if ok else 'FAIL'} {label:62} {got!r}"[:200])
    if not ok:
        failures.append(label)


for name in ("DISCORD_WEBHOOK_URL", *discord.ROOMS.values(), "SITE_URL"):
    os.environ.pop(name, None)

# ----------------------------------------------------------- the rooms
check("no webhook at all: no room", discord.hook("edition"), "")
os.environ["DISCORD_WEBHOOK_URL"] = "https://hooks.example/one"
check("a room without its own webhook uses the shared one",
      discord.hook("stop_press"), "https://hooks.example/one")
check("so every room is the same room", discord.same_room("edition", "ops"), True)
os.environ["DISCORD_WEBHOOK_OPS"] = "https://hooks.example/ops"
check("a room with its own webhook uses it", discord.hook("ops"), "https://hooks.example/ops")
check("and is then a different room", discord.same_room("edition", "ops"), False)

sent: list[tuple[str, dict, dict]] = []


def opener(request, timeout=None):
    sent.append((request.full_url, json.loads(request.data), dict(request.header_items())))
    return io.BytesIO(b"")


check("a post goes out", discord.post("ops", "x" * 3000, username="Ops", opener=opener), True)
url, body, headers = sent[-1]
check("to that room's webhook", url, "https://hooks.example/ops")
check("cut to what Discord allows", len(body["content"]), discord.LIMIT)
check("under the name given, and a named agent", (body["username"], headers["User-agent"]),
      ("Ops", discord.AGENT))

# ------------------------------------------------- waiting for the site
class Reply(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


answers = iter(["2026-11-19", "2026-11-19", "2026-11-20"])
naps: list[int] = []


def rebuilding(request, timeout=None):
    # The card answers as soon as it is asked for; only the data lags.
    if "/share/" in request.full_url:
        return Reply(b"png")
    return Reply(json.dumps({"as_of": next(answers)}).encode())


check("the site is waited for until it carries the session",
      discord.site_has("2026-11-20", wait_seconds=600, pause=20, sleep=naps.append,
                       opener=rebuilding), True)
check("asking again after each pause", naps, [20, 20])


def no_picture(request, timeout=None):
    if "/share/" in request.full_url:
        raise OSError("the card will not draw")
    return Reply(json.dumps({"as_of": "2026-11-20"}).encode())


check("a site that is rebuilt but cannot draw the card is not ready",
      discord.site_has("2026-11-20", wait_seconds=0, sleep=naps.append, opener=no_picture),
      False)


def refuses(request, timeout=None):
    raise OSError("down")


check("a site that never answers is given up on, not waited on for ever",
      discord.site_has("2026-11-20", wait_seconds=0, sleep=naps.append, opener=refuses), False)

# ----------------------------------------------------------- the edition
meta = {"as_of": "2026-11-20", "universe_count": 2639,
        "screens": [{"name": "VCP", "total": 386, "stages": {"fresh_breakout": 2, "forming": 40}},
                    {"name": "Flat base", "total": 306, "stages": {"forming": 12}}],
        "lost_leaders": ["META"], "lost_leader_reasons": {"META": "SEC refused"},
        "fomc": {"stale": False},
        "sources": [{"label": "Prices", "status": "ok", "detail": "fine"},
                    {"label": "Market Desk", "status": "behind",
                     "detail": "Last run covers 2026-11-18, two sessions before this edition."}]}
edition = {"headline": "Mixed", "blurb": "Some of it is working.",
           "meter": [{"score": 1}, {"score": -1}, {"score": 1}, {"score": 0}],
           "checks": ["SPY is 11.4% above its 200-day average."]}
content, embeds = discord.edition_message(meta, edition)
check("the post opens with the session as a day", content.splitlines()[0],
      "**Friday 11/20 close**: 2,639 names scanned.")
check("one line a screen", content.splitlines()[1], "  VCP: 386 (2 fresh, 40 forming)")
check("the card says how many checks are in gear", embeds[0]["title"],
      "Mixed: 2 of 4 checks in gear")
check("links to the back issue", embeds[0]["url"], "https://thetape.cc/research/record/editions/2026-11-20")
check("and carries the picture, addressed by session", embeds[0]["image"]["url"],
      "https://thetape.cc/share/read.png?v=2026-11-20")
check("no picture when the site has not caught up",
      "image" in discord.edition_message(meta, edition, picture=False)[1][0], False)
check("no edition on file: the counts alone", discord.edition_message(meta, None)[1], [])
check("a day behind is said in the first line",
      "1 day(s) behind" in discord.edition_message(meta, edition, behind=1)[0], True)
ops = discord.ops_lines(meta)
check("operations hears about a dropped leader", ops[1], "  META: SEC refused")
check("and a source that was behind", ops[-1].startswith("  Market Desk (behind): Last run"), True)
check("a clean night says nothing",
      discord.ops_lines({"sources": [{"label": "Prices", "status": "ok", "detail": ""}]}), [])

# ----------------------------------------------------------- stop press
day = dt.date(2026, 11, 23)
at = "2026-11-23T11:00:00"                     # 90 of 390 minutes gone
check("volume pace is volume against the share of the day gone",
      round(discord.volume_pace({"volume": 900_000, "avg_volume": 1_300_000, "at": at}), 2), 3.0)
check("no average volume: no pace", discord.volume_pace({"volume": 9, "at": at}), None)
check("the first minutes of the session give no pace",
      discord.volume_pace({"volume": 9, "avg_volume": 9, "at": "2026-11-23T09:40:00"}), None)

screens = [{"name": "VCP", "setups": {"forming": [
    {"symbol": "AAA", "name": "Alpha", "pivot": 100.0},
    {"symbol": "BBB", "name": "Beta", "pivot": 50.0},
    {"symbol": "CCC", "name": "Gamma", "pivot": 20.0},
    {"symbol": "DDD", "name": "Delta", "pivot": 10.0},
    {"symbol": "EEE", "name": "Epsilon", "pivot": 30.0}]}},
    {"name": "Rising wedge", "direction": "short", "setups": {"forming": [
        {"symbol": "SSS", "name": "Short", "pivot": 40.0}]}}]
quotes = {
    "AAA": {"last": 102.0, "volume": 900_000, "avg_volume": 1_300_000, "at": at},   # 3.0x
    "BBB": {"last": 51.0, "volume": 300_000, "avg_volume": 1_300_000, "at": at},    # 1.0x
    "CCC": {"last": 19.9, "volume": 900_000, "avg_volume": 1_300_000, "at": at},    # under
    "DDD": {"last": 10.5, "volume": 900_000, "avg_volume": 1_300_000,
            "at": "2026-11-20T15:59:00"},                                           # Friday's
    "EEE": {"last": 30.9, "volume": 1_500_000, "avg_volume": 1_300_000, "at": at},  # 5.0x
    "SSS": {"last": 39.0, "volume": 900_000, "avg_volume": 1_300_000, "at": at},    # a short
}
levels = alerts.forming_levels(screens)
events = alerts.detect(levels, quotes, list(levels))
names = {"AAA": "Alpha", "EEE": "Epsilon"}
rows = discord.crossings(events, quotes, names, session=day, already=set())
check("through the pivot, today, on volume: heaviest first",
      [r["symbol"] for r in rows], ["EEE", "AAA"])
check("a name already posted today is not posted again",
      [r["symbol"] for r in discord.crossings(events, quotes, names, session=day,
                                              already={"EEE"})], ["AAA"])
check("the cap holds", len(discord.crossings(events, quotes, names, session=day,
                                             already=set(), most=1)), 1)
message = discord.stop_press_message(rows, "11:04 AM")
check("the post says the prices are delayed and when they were read",
      message.splitlines()[0], "**Stop press**: delayed prices, read 11:04 AM ET")
check("one line a name, with the level, the volume and the screen",
      message.splitlines()[1],
      "`EEE` Epsilon: +3.0% over its 30.00 pivot, 5.0× the usual volume by now. "
      "VCP. <https://thetape.cc/stocks/EEE>")

# The command: what was posted is remembered for the day, and only the day.
out = pathlib.Path(tempfile.mkdtemp())
state = out / "last.json"
state.write_text(json.dumps({"date": day.isoformat(), "posted": ["EEE"]}))
posted: list[str] = []
alerts.in_session = lambda now: True
discord.post = lambda room, content, **kw: posted.append(content) or True


class Monday(dt.datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 11, 23, 16, 4, tzinfo=dt.timezone.utc)


commands.dt = types.SimpleNamespace(datetime=Monday, timezone=dt.timezone, date=dt.date)
args = types.SimpleNamespace(stop_press_state=str(state), send_stop_press=True)
commands._stop_press(args, out, screens, quotes)
kept = json.loads((out / "stop_press.json").read_text())
check("only the new name is posted", ("`AAA`" in posted[0], "`EEE`" in posted[0]), (True, False))
check("and both are remembered for the day, the new one with its level", kept,
      {"date": "2026-11-23", "settled": False,
       "posted": {"EEE": {}, "AAA": {"pivot": 100.0, "screen": "VCP"}}})
state.write_text(json.dumps({"date": "2026-11-20", "posted": ["AAA", "EEE"]}))
posted.clear()
commands._stop_press(args, out, screens, quotes)
check("a note from another day is not carried into this one",
      ("`AAA`" in posted[0], "`EEE`" in posted[0]), (True, True))
posted.clear()
args.send_stop_press = False
(out / "stop_press.json").unlink()
commands._stop_press(args, out, screens, quotes)
check("a dry run posts nothing and marks nothing",
      (posted, json.loads((out / "stop_press.json").read_text())["posted"]), ([], {}))
commands.dt = dt

# After the bell the day's names are held up to the levels they were posted at.
state.write_text(json.dumps({"date": day.isoformat(), "settled": False, "posted": {
    "AAA": {"pivot": 100.0, "screen": "VCP"}, "EEE": {"pivot": 30.0, "screen": "VCP"}}}))
alerts.in_session = lambda now: False


class AfterTheBell(dt.datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 11, 23, 21, 25, tzinfo=dt.timezone.utc)      # 4:25pm New York


commands.dt = types.SimpleNamespace(datetime=AfterTheBell, timezone=dt.timezone,
                                    date=dt.date, time=dt.time)
closing = {"AAA": {"last": 99.0, "at": "2026-11-23T16:00:01"},
           "EEE": {"last": 31.2, "at": "2026-11-23T16:00:02"}}
posted.clear()
args.send_stop_press = True
commands._stop_press(args, out, screens, closing)
check("after the bell the day's names are settled, held first", posted[0].splitlines()[:3],
      ["**Stop press, settled**: Monday's 2 names after the bell",
       "Held above the pivot (1): `EEE` +4.0% against 30.00",
       "Fell back under it (1): `AAA` -1.0% against 100.00"])
kept = json.loads((out / "stop_press.json").read_text())
check("and that is remembered", kept["settled"], True)
state.write_text(json.dumps(kept))
posted.clear()
commands._stop_press(args, out, screens, closing)
check("so it is said once", posted, [])
commands.dt = dt

# ------------------------------------------------- what follows the edition
diff = {"screens": {"vcp": {"newly_forming": ["AAA", "BBB"]}, "flat_base": {"newly_forming": []}}}
labels = {"screens": [{"key": "vcp", "name": "VCP"}, {"key": "flat_base", "name": "Flat base"}]}
check("new names are listed under their screen",
      discord.new_on_screens(diff, labels).splitlines()[:2],
      ["**New on a screen**: started forming a base last night", "  VCP: `AAA`, `BBB`"])
check("a night with none says nothing",
      discord.new_on_screens({"screens": {"vcp": {"newly_forming": []}}}, labels), None)

friday = dt.date(2026, 11, 20)
check("the session after a Friday is Monday", discord.next_session(friday), dt.date(2026, 11, 23))
upcoming = {"events": [
    {"ticker": "AAA", "type": "earnings", "date": "2026-11-23", "readthrough": None},
    {"ticker": "ZZZ", "type": "earnings", "date": "2026-11-23", "readthrough": None},
    {"ticker": "BBB", "type": "earnings", "date": "2026-11-23", "readthrough": {"from": "AAA"}},
    {"ticker": "CCC", "type": "earnings", "date": "2026-11-24", "readthrough": None},
    {"ticker": "DDD", "type": "dividend_ex_date", "date": "2026-11-23", "readthrough": None}]}
releases = {"releases": [{"date": "2026-11-23", "name": "Gross Domestic Product", "notable": True},
                         {"date": "2026-11-23", "name": "Minor Table", "notable": False}],
            "fomc": {"meetings": [{"date": "2026-11-23", "label": "FOMC decision"}]}}
line = discord.morning_line(upcoming, releases, {"AAA": "VCP", "BBB": "VCP"}, friday).splitlines()
check("the morning line is for the next session", line[0], "**The morning line**: Monday 11/23")
check("it names who on a screen reports, not a peer's read-through", line[1],
      "Reporting, and on a screen: `AAA` (VCP)")
check("and counts the rest", line[2], "1 more in the universe report the same day.")
check("then the data due, the Fed first", line[3],
      "Data due: FOMC decision; Gross Domestic Product")
check("a morning with nothing on a screen and no data says nothing",
      discord.morning_line({"events": upcoming["events"][1:2]}, {}, {}, friday), None)

reads = [{"symbol": "OLD", "report_date": "2026-11-01", "covers": True},
         {"symbol": "PRIOR", "report_date": "2026-11-19", "covers": False},
         {"symbol": "WSM", "report_date": "2026-11-19", "name": "Williams-Sonoma, Inc.",
          "covers": True, "glance": {"end": "2026-11-01"},
          "takeaway": "Profitable; the question is growth.",
          "flags": [{"text": "Revenue +6.7% year over year"}],
          "verdict": {"growth": "FLAT", "proof": "SHOWN", "question": "Can it hold?"},
          "test": "The next test is whether the quarter repeats."},
         {"symbol": "WMT", "report_date": "2026-11-19", "covers": True,
          "name": "Walmart Inc. Common Stock"},
         {"symbol": "ROST", "report_date": "2026-11-20", "covers": True,
          "name": "Ross Stores Inc"}]
rows = discord.reads_to_post(reads, {"WMT": "Flat base"}, friday, {"ROST": "2026-11-20"})
check("reads: recent, not posted before, a name on a screen first",
      [r["symbol"] for r in rows], ["WMT", "WSM"])
check("a read of the quarter before the report waits for the filing",
      "PRIOR" in [r["symbol"] for r in rows], False)
embed = discord.read_embed(reads[2], {})
check("a card says which quarter its figures are from", embed["footer"]["text"],
      "Reported 11/19 · quarter ended 11/1")
check("a read's card leads with the company and the takeaway", embed["title"],
      "WSM Williams-Sonoma: Profitable; the question is growth.")
check("then the figures, the verdict and the question", embed["description"].splitlines(),
      ["• Revenue +6.7% year over year", "Growth flat, proof shown.", "Can it hold?",
       "The next test is whether the quarter repeats."])
check("a share class is not part of a company's name",
      (discord.company_name("Walmart Inc. Common Stock"),
       discord.company_name("Warner Music Group Corp. Class A Common Stock")),
      ("Walmart Inc.", "Warner Music Group Corp."))
check("and the card says when it reported and what screen it is on",
      discord.read_embed(reads[3], {"WMT": "Flat base"})["footer"]["text"],
      "Reported 11/19 · on Flat base")
memory = discord.remember_reads({"ANC": "2026-09-01", "ROST": "2026-11-20"}, rows, friday)
check("what was posted is remembered, and the old forgotten", memory,
      {"ROST": "2026-11-20", "WMT": "2026-11-19", "WSM": "2026-11-19"})

# ------------------------------------------- who reported, and the reaction
def utc(hour, minute, day=23):
    return dt.datetime(2026, 11, day, hour, minute, tzinfo=dt.timezone.utc)


check("9:20 in New York is the morning run", discord.which_run(utc(14, 20)), "pre")
check("an hour early in winter is neither", discord.which_run(utc(13, 20)), None)
check("after the open is too late for the morning run", discord.which_run(utc(14, 31)), None)
check("6:00 in the evening is the evening run", discord.which_run(utc(23, 0)), "post")
check("5:00 is not yet", discord.which_run(utc(22, 0)), None)
check("a Saturday is neither", discord.which_run(utc(14, 20, day=21)), None)

rq = {"BIG": {"name": "Big Co. Common Stock", "market_cap": 9e11, "pre_pct": 2.14,
              "post_pct": 0.3, "session_pct": 1.0},
      "SCR": {"name": "Screen Inc", "market_cap": 1e9, "pre_pct": -3.0, "post_pct": 6.25,
              "session_pct": -1.0},
      "MID": {"name": "Mid Corp", "market_cap": 5e10, "pre_pct": None, "post_pct": -4.0,
              "session_pct": 0.5},
      "DAY": {"name": "Day Ltd", "market_cap": 2e10, "session_pct": 3.3}}
named = discord.reporters_to_name(["BIG", "DAY", "MID", "SCR", "OLD"], rq, {"SCR": "VCP"}, {"OLD"})
check("names on a screen first, then the largest, never one already named",
      named, ["SCR", "BIG", "MID", "DAY"])
tables = {"BIG": {"hour": dt.time(6, 0), "eps": 0.65, "estimate": 0.64, "surprise_pct": 2.16},
          "SCR": {"hour": dt.time(16, 5), "eps": None, "estimate": 1.0, "surprise_pct": None},
          "MID": {"hour": dt.time(16, 0), "eps": 1.91, "estimate": 1.87, "surprise_pct": 2.21},
          "DAY": None}
pre = discord.reporter_rows("pre", named, rq, tables, {"SCR": "VCP"})
check("the morning run names only those set for before the bell",
      [(r["symbol"], r["move"], r["when"]) for r in pre], [("BIG", 2.14, "before the bell")])
post = discord.reporter_rows("post", named, rq, tables, {"SCR": "VCP"})
check("the evening run names the rest: after the bell, or the day's move for a morning one",
      [(r["symbol"], r["move"], r["when"]) for r in post],
      [("SCR", 6.25, "after the bell"), ("BIG", 1.0, "on the day"), ("MID", -4.0, "after the bell")])
check("a company with no line for today is not named", "DAY" in [r["symbol"] for r in post], False)
text = discord.reporters_message("pre", pre, dt.date(2026, 11, 23), "9:21 AM", others=4).splitlines()
check("the post says which run, the day and when prices were read", text[0],
      "**Reported before the open**: Monday 11/23, prices read 9:21 AM ET")
check("a line has the move, the figure against the estimate and no share class", text[1],
      "`BIG` Big Co.: +2.1% before the bell · EPS 0.65 against 0.64 expected (+2.2%)")
check("and says how many were not looked up", text[2],
      "4 more in the universe are due today and were not looked up.")
check("a figure Yahoo does not have yet is said, with the screen",
      discord.reporters_message("post", post, dt.date(2026, 11, 23), "6:01 PM").splitlines()[1],
      "`SCR` Screen Inc: +6.2% after the bell · EPS not in yet · on VCP")
check("nobody to name says nothing",
      discord.reporters_message("pre", [], dt.date(2026, 11, 23), "9:21 AM"), None)

priced = discord.implied_moves({"priced": {"upcoming": [
    {"ticker": "SCR", "report_date": "2026-08-20", "implied_pct": 4.0},
    {"ticker": "SCR", "report_date": "2026-11-23", "implied_pct": 12.23},
    {"ticker": "BIG", "report_date": "2026-11-23", "implied_pct": None}]}})
check("the implied move is the one for the newest report, and only where there is one",
      priced, {"SCR": 12.23})
post = discord.reporter_rows("post", named, rq, tables, {"SCR": "VCP"}, priced)
check("the move is set beside what the options priced",
      discord.reporters_message("post", post, dt.date(2026, 11, 23), "6:01 PM").splitlines()[1],
      "`SCR` Screen Inc: +6.2% after the bell, options priced ±12.2% · EPS not in yet · on VCP")
check("a company the table does not cover says nothing about options",
      "options" in discord.reporters_message("post", post, dt.date(2026, 11, 23),
                                             "6:01 PM").splitlines()[2], False)

check("on a Sunday the week to come is next week",
      discord.coming_week(dt.date(2026, 11, 22)), (dt.date(2026, 11, 23), dt.date(2026, 11, 27)))
check("on a Wednesday it is the week in progress",
      discord.coming_week(dt.date(2026, 11, 25)), (dt.date(2026, 11, 23), dt.date(2026, 11, 27)))
week = {"events": [
    {"ticker": "SCR", "type": "earnings", "date": "2026-11-23", "readthrough": None},
    {"ticker": "AAA", "type": "earnings", "date": "2026-11-23", "readthrough": None},
    {"ticker": "ZZZ", "type": "earnings", "date": "2026-11-23", "readthrough": None},
    {"ticker": "PEER", "type": "earnings", "date": "2026-11-23", "readthrough": {"from": "SCR"}},
    {"ticker": "QQQQ", "type": "earnings", "date": "2026-11-25", "readthrough": None},
    {"ticker": "LATE", "type": "earnings", "date": "2026-11-30", "readthrough": None},
    {"ticker": "DIV", "type": "dividend_ex_date", "date": "2026-11-24", "readthrough": None}]}
ahead = discord.week_ahead_message(week, {"SCR": "VCP", "AAA": "Flat base", "PEER": "VCP"},
                                   priced, dt.date(2026, 11, 22)).splitlines()
check("the week's earnings names its week", ahead[0],
      "**The week's earnings**: 11/23 to 11/27, the names on a screen")
check("a day lists who on a screen reports, the priced move, and the rest by count", ahead[1],
      "Mon 11/23: `AAA` (Flat base), `SCR` (VCP) ±12% · 1 more in the universe")
check("a day with reporters but none on a screen says so", ahead[2],
      "Wed 11/25: none on a screen · 1 in the universe")
check("a day with no reporters is left out, and next week's are not this week's",
      [line[:3] for line in ahead[1:3]], ["Mon", "Wed"])
check("the ± is explained when it is used", ahead[3],
      "_± is the move the options price for the report._")
check("a week with no reports says nothing",
      discord.week_ahead_message({"events": []}, {}, {}, dt.date(2026, 11, 22)), None)
twice = {"events": [
    {"ticker": "SCR", "type": "earnings", "date": "2026-11-23", "confirmed": "tentative",
     "readthrough": None},
    {"ticker": "SCR", "type": "earnings", "date": "2026-11-24", "confirmed": "confirmed",
     "readthrough": None},
    {"ticker": "AAA", "type": "earnings", "date": "2026-11-25", "confirmed": "tentative",
     "readthrough": None},
    {"ticker": "AAA", "type": "earnings", "date": "2026-11-23", "confirmed": "tentative",
     "readthrough": None}]}
dated = discord.week_ahead_message(
    week, {"SCR": "VCP", "AAA": "Flat base", "PEER": "VCP"}, {}, dt.date(2026, 11, 22),
    also={"2026-11-24": ["Macro: CPI", "Lock-up: NEWCO: insiders' shares come free about now"],
          "2026-12-25": ["Macro: outside the week"]})
check("the week's other dates go under the earnings",
      ("**Also dated this week**" in dated, "Tue 11/24: Macro: CPI · Lock-up: NEWCO" in dated,
       "outside the week" in dated, dated.splitlines()[-1].startswith("<")), (True, True, False, True))
check("with no reporters the other dates still make a post",
      discord.week_ahead_message({"events": []}, {}, {}, dt.date(2026, 11, 22),
                                 also={"2026-11-24": ["Macro: CPI"]}).splitlines()[:2],
      ["**Also dated**: 11/23 to 11/27", "Tue 11/24: Macro: CPI"])
crowded = discord.week_ahead_message(
    week, {"SCR": "VCP"}, {}, dt.date(2026, 11, 22),
    also={f"2026-11-{23 + i}": ["Macro: " + "x" * 700] for i in range(5)})
check("and a crowded week keeps the link and stays inside one message",
      (len(crowded) <= discord.LIMIT, crowded.splitlines()[-1].startswith("<")), (True, True))

both = discord.week_ahead_message(twice, {"SCR": "VCP", "AAA": "Flat base"}, {},
                                  dt.date(2026, 11, 22)).splitlines()
check("a company listed on two days is named once: the confirmed day, else the earliest",
      both[1:3], ["Mon 11/23: `AAA` (Flat base)", "Tue 11/24: `SCR` (VCP)"])

# -------------------------------------------------------------- the wrap
follow = {"screens": {
    "vcp": {"name": "VCP", "breakouts": [
        {"symbol": "AAA", "breakout_date": "2026-11-17", "now_pct": 6.0, "now_below_pivot": False},
        {"symbol": "BBB", "breakout_date": "2026-11-18", "now_pct": -3.0, "now_below_pivot": True},
        {"symbol": "OLD", "breakout_date": "2026-11-12", "now_pct": 9.0, "now_below_pivot": False}]},
    "flat_base": {"name": "Flat base", "breakouts": [
        {"symbol": "AAA", "breakout_date": "2026-11-17", "now_pct": 6.0, "now_below_pivot": False},
        {"symbol": "CCC", "breakout_date": "2026-11-20", "now_pct": 1.0, "now_below_pivot": False}]}}}
editions = {"editions": [
    {"date": "2026-11-20", "headline": "Mixed", "breakouts": 14, "failed": 24},
    {"date": "2026-11-19", "headline": "Risk on", "breakouts": 16, "failed": 23},
    {"date": "2026-11-13", "headline": "Risk off", "breakouts": 1, "failed": 2}]}
text = discord.wrap_message(follow, editions, dt.date(2026, 11, 20))
lines = text.splitlines()
check("the wrap names its week", lines[0], "**The week on the tape**: 11/16 to 11/20")
check("the reads in order, this week's only", lines[1],
      "The read each night: Thu Risk on · Fri Mixed")
check("the market's own tally for the week", lines[2],
      "Across the market, 30 closes through a pivot and 47 tests that fell back.")
check("a name on two screens broke out once, and last week's is left out",
      lines[3].startswith("On the base screens, 3 broke out. 2 still sit above the pivot "
                          "at Friday's close, 1 closed back under it."), True)
check("the furthest above, with screen and day", lines[4],
      "Furthest above: `AAA` +6.0% (VCP, Tue), `CCC` +1.0% (Flat base, Fri), "
      "`BBB` -3.0% (VCP, Wed)")
check("it ends on the page that has them all", lines[-1],
      "Every breakout and how it went: https://thetape.cc/research/record/followthrough")
check("a week with nothing at all says nothing",
      discord.wrap_message({"screens": {}}, {"editions": []}, dt.date(2026, 11, 20)), None)

print()
if failures:
    print(f"FAILED ({len(failures)}): " + ", ".join(failures))
    sys.exit(1)
print("ALL DISCORD CHECKS PASS")
