"""Turn the published tree into one person's Sunday email.

Everything here reads `out/`, which the nightly already wrote. Nothing in this
module touches the network or the database, so it can be run over a fixture and
read before anything is sent — which is how it should be read the first few
times.

The shape of the email follows the site: the market's condition first, then
the week to come a day at a time, then what is set up, what companies filed,
and where prices stood against their own charts. Every figure in it is in
the public tree, counts and first rows only, because the letter goes to
people who do not subscribe. A quiet week says it is quiet rather than
padding itself out, for the same reason the site does: a week when nothing is
set up is a fact about the market, and dressing it up would make the letter
worth less every time it arrived.

The same letter goes to everyone. Nothing in it is personal -- no watchlist, no
holdings, nothing drawn from an account -- which means the preview one person
reads is exactly what every subscriber receives, and the worst a bug can do is
send the wrong market summary rather than the wrong person's data. Personalised
sections are a later decision with a heavier safety bill; this one is a
newsletter.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
from dataclasses import dataclass, field
from typing import Any

# How many names to list per section. A letter nobody finishes is a letter
# nobody reads, and the site is one tap away for the rest.
MAX_PER_SCREEN = 6
MAX_EVENTS = 8
MAX_PRICED = 8
# The week laid out a day at a time: this many reporters named a day, by the
# size of the move the options price, and this many of anything else.
MAX_DAY_REPORTERS = 4
MAX_DAY_OTHER = 3
# Rows under each of the newer departments.
MAX_FILED = 4
MAX_NAMES = 5


@dataclass
class Digest:
    """One person's letter, before it is rendered into HTML or text."""
    as_of: str
    verdict: str
    verdict_blurb: str
    checks: list[str] = field(default_factory=list)
    indexes: list[dict] = field(default_factory=list)
    setups: list[dict] = field(default_factory=list)
    week_events: list[dict] = field(default_factory=list)
    # The coming week's reporters with the largest move the options price,
    # and how often that priced move has held. From the Market Desk's chain
    # read, through the published calendar.
    priced_moves: list[dict] = field(default_factory=list)
    priced_record: dict | None = None
    # The strength radar's label for the week, its key ratios and the leading
    # and weakest groups, with the leadership layers' front-line count.
    radar: dict | None = None
    # The four checks as the home page's meter draws them: a label, the
    # reading set large, and whether it is in gear (1), neither (0) or
    # against (-1).
    meter: list[dict] = field(default_factory=list)
    # Share of each tenth of the ranking above both its 50- and 200-day
    # lines, strongest tenth first: the breadth barcode, ten cells wide.
    tenths: list[int] = field(default_factory=list)
    quiet: bool = False
    # The week to come, a day at a time: {date, items: [{kind, text, pill}]}
    # with every weekday present so an empty one reads as empty. Macro
    # releases, who reports, lock-ups ending, IPOs expected to price and
    # buyback windows about to open.
    week: list[dict] = field(default_factory=list)
    # Last week in filings, counted: [{label, value, note}], four at most.
    filed: list[dict] = field(default_factory=list)
    # Companies where two kinds of thing landed together, and the buybacks
    # announced in the week: [{symbol, text}].
    lined_up: list[dict] = field(default_factory=list)
    buybacks: list[dict] = field(default_factory=list)
    # Where prices stood against their own charts at the close:
    # [{label, value, names}].
    levels: list[dict] = field(default_factory=list)
    # What analysts changed in the fortnight: {upgrades, downgrades, rows}.
    analysts: dict | None = None


def _read(out: pathlib.Path, name: str) -> Any | None:
    try:
        return json.loads((out / name).read_text())
    except (OSError, ValueError):
        return None


def _verdict(breadth: Any, indexes: Any) -> tuple[str, str, list[str], list[dict]]:
    """The same four checks the home page runs, in words.

    Deliberately a reimplementation of the scoring in web/lib/marketRead.ts
    rather than a second source of truth for the thresholds: the numbers live
    in one place here, and if the two ever disagree the digest is the one that
    is wrong, because the site is what a reader can check.
    """
    cards = {c["key"]: c for c in (breadth or {}).get("cards", [])}
    regime = (indexes or {}).get("regime") or {}
    checks: list[str] = []
    meter: list[dict] = []
    score = 0
    measured = 0

    if regime.get("above") is not None:
        measured += 1
        score += 1 if regime["above"] else -1
        checks.append(regime.get("note") or "")
        gap = regime.get("vs_200_pct")
        meter.append({
            "label": f"{regime.get('symbol', 'S&P 500')} against its 200-day",
            "value": ("Above" if regime["above"] else "Below") if gap is None
                     else f"{'+' if gap > 0 else '−'}{abs(gap):.1f}%",
            "score": 1 if regime["above"] else -1})

    b = cards.get("breakouts", {}).get("value")
    f = cards.get("failed_pokes", {}).get("value")
    if b is not None and f is not None and (b > 0 or f > 0):
        measured += 1
        step = -1 if f >= b * 1.5 else (1 if b >= f else 0)
        score += step
        meter.append({"label": "Breakouts against failed pokes",
                      "value": f"{b:.0f} : {f:.0f}", "score": step})
        checks.append(f"{b:.0f} cleared a pivot on the last session, "
                      f"{f:.0f} tested one and fell back.")

    for key, label in (("above_50ma", "above their 50-day line"),
                       ("confirmed_uptrend", "in a confirmed uptrend")):
        card = cards.get(key)
        if not card:
            continue
        measured += 1
        v = card["value"]
        if key == "above_50ma":
            step = 1 if v >= 55 else (-1 if v <= 40 else 0)
        else:
            step = 1 if v >= 40 else (-1 if v <= 25 else 0)
        score += step
        meter.append({"label": "Above the 50-day line" if key == "above_50ma"
                      else "In a confirmed uptrend", "value": f"{v:.0f}%", "score": step})
        checks.append(f"{v:.0f}% of the market is {label}.")

    if measured < 2:
        return ("Not enough data to call it",
                "The last run did not publish enough breadth to read the market.",
                checks, meter)

    below_trend = regime.get("above") is False
    if score >= 3 and not below_trend:
        return ("The tape is in gear",
                "Breakouts are being paid for and most of the market is "
                "participating. This is the backdrop these screens are built for.",
                checks, meter)
    if score <= -2:
        return ("The tape is against breakouts",
                "More names are failing at their pivots than holding above them, and "
                "participation is thin. Bases that look clean still tend to fail in this.",
                checks, meter)
    if below_trend and score >= 3:
        return ("Mixed, under a falling benchmark",
                "Breadth is holding up, but the benchmark is below its 200-day "
                "line. Those are the weeks that cost the most, because "
                "everything else is telling you to buy.",
                checks, meter)
    return ("Mixed",
            "Some of the market is working and some of it is not. Breakouts go both "
            "ways in this, so the individual setup matters more than usual.",
            checks, meter)


def coming_week(as_of: dt.date) -> list[dt.date]:
    """Monday to Friday of the week after the close the letter is measured
    at. Sent on a Sunday over Friday's close, that is tomorrow onward."""
    monday = as_of + dt.timedelta(days=7 - as_of.weekday())
    return [monday + dt.timedelta(days=i) for i in range(5)]


def _money(value) -> str:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return ""
    if v >= 1e9:
        return f"${v / 1e9:.1f}B".replace(".0B", "B")
    if v >= 1e6:
        return f"${v / 1e6:.0f}M"
    return f"${v:,.0f}"


def week_days(out: pathlib.Path, as_of: dt.date) -> list[dict]:
    """The coming week a day at a time, from the published tree.

    Everything here is in the public files: the letter goes to people who do
    not subscribe, so it can say no more than the site says to them. The
    lists it reads are the first few rows of each, which for dated lists
    sorted soonest-first is the coming week.
    """
    days = coming_week(as_of)
    by_day: dict[str, list[dict]] = {d.isoformat(): [] for d in days}

    releases = _read(out, "catalysts/releases.json") or {}
    for meeting in (releases.get("fomc") or {}).get("meetings", []):
        if meeting.get("date") in by_day:
            by_day[meeting["date"]].append(
                {"kind": "Fed", "text": meeting.get("label", "FOMC decision")})
    for release in releases.get("releases") or []:
        if release.get("notable") and release.get("date") in by_day:
            by_day[release["date"]].append({"kind": "Macro", "text": release["name"]})

    upcoming = _read(out, "catalysts/upcoming.json") or {}
    reporters: dict[str, dict[str, float | None]] = {}
    for event in upcoming.get("events") or []:
        if (event.get("type") == "earnings" and not event.get("readthrough")
                and event.get("date") in by_day):
            reporters.setdefault(event["date"], {})[event["ticker"]] = event.get("priced_move_pct")
    for day, found in reporters.items():
        ranked = sorted(found, key=lambda s: (-(found[s] or 0), s))
        named = ranked[:MAX_DAY_REPORTERS]
        text = ", ".join(f"{s} ±{found[s]:.0f}%" if found[s] else s for s in named)
        if len(ranked) > len(named):
            text += f" and {len(ranked) - len(named)} more"
        by_day[day].append({"kind": "Earnings", "text": text, "count": len(ranked)})

    filings = _read(out, "market/filings.json") or {}
    lists = filings.get("lists") or {}
    for row in (lists.get("ipos") or {}).get("rows") or []:
        if row.get("kind") == "ipo_upcoming" and row.get("filed") in by_day:
            name = row.get("name") or row.get("symbol") or ""
            symbol = f" ({row['symbol']})" if row.get("symbol") and row["symbol"] != name else ""
            by_day[row["filed"]].append({"kind": "IPO", "text": f"{name}{symbol} expected to price"})
    for row in (lists.get("lockups") or {}).get("rows") or []:
        if row.get("effective") in by_day:
            by_day[row["effective"]].append(
                {"kind": "Lock-up", "text": f"{row['symbol']}: insiders' shares come free about now"})

    buybacks = _read(out, "market/buybacks.json") or {}
    for row in ((buybacks.get("lists") or {}).get("opening") or {}).get("rows") or []:
        until = (row.get("window") or {}).get("until")
        if until in by_day:
            by_day[until].append(
                {"kind": "Buyback", "text": f"{row['symbol']}: its window to buy likely reopens"})

    out_days = []
    for day in days:
        items = by_day[day.isoformat()]
        # Macro first, then who reports, then the rest, a few of each.
        order = {"Fed": 0, "Macro": 1, "Earnings": 2, "IPO": 3, "Lock-up": 4, "Buyback": 5}
        items.sort(key=lambda item: order.get(item["kind"], 9))
        kept, seen = [], {}
        for item in items:
            seen[item["kind"]] = seen.get(item["kind"], 0) + 1
            if seen[item["kind"]] <= MAX_DAY_OTHER:
                kept.append(item)
        out_days.append({"date": day.isoformat(), "items": kept})
    return out_days


def _filed(out: pathlib.Path) -> tuple[list[dict], list[dict], list[dict]]:
    """(the week's filings counted, companies where things lined up, the
    buybacks announced in the week)."""
    filings = _read(out, "market/filings.json") or {}
    buybacks = _read(out, "market/buybacks.json") or {}
    week = filings.get("week_counts") or {}
    tiles = []
    announced = (buybacks.get("counts") or {}).get("announced_week")
    if announced:
        tiles.append({"label": "Buybacks announced", "value": announced, "note": "this week"})
    for key, label in (("flags", "Red flags"), ("executives", "Executive changes"),
                       ("offerings", "Stock offerings"), ("deals", "Deals"),
                       ("stakes", "Large holders")):
        if week.get(key):
            tiles.append({"label": label, "value": week[key], "note": "this week"})
    lists = filings.get("lists") or {}
    lined = [{"symbol": r["symbol"], "text": r.get("what") or ""}
             for r in (lists.get("lined_up") or {}).get("rows") or []][:MAX_FILED]
    floor = ""
    try:
        floor = (dt.date.fromisoformat(buybacks.get("as_of", "")) - dt.timedelta(days=7)).isoformat()
    except ValueError:
        pass
    bought = []
    for row in ((buybacks.get("lists") or {}).get("announced") or {}).get("rows") or []:
        if floor and row.get("filed", "") < floor:
            continue
        size = _money(row.get("amount"))
        bought.append({"symbol": row["symbol"],
                       "text": (f"{size} " if size else "")
                               + ("added to its buyback" if row.get("kind") == "increase"
                                  else "buyback authorised")})
    return tiles[:4], lined, bought[:MAX_FILED]


def _levels(out: pathlib.Path) -> list[dict]:
    board = _read(out, "market/levels.json") or {}
    lists = board.get("lists") or {}
    found = []
    for key, label in (("support", "On support"), ("resistance", "At resistance"),
                       ("rs_lead", "RS line leading"), ("earnings", "Earnings gaps holding")):
        entry = lists.get(key)
        if not entry:
            continue
        found.append({"label": label, "value": entry.get("total", 0),
                      "names": [r["symbol"] for r in (entry.get("rows") or [])[:MAX_NAMES]]})
    return found if any(row["value"] for row in found) else []


def _analysts(out: pathlib.Path) -> dict | None:
    page = _read(out, "market/analysts.json") or {}
    lists = page.get("lists") or {}
    ups, downs = lists.get("upgrades") or {}, lists.get("downgrades") or {}
    if not ups.get("total") and not downs.get("total"):
        return None

    def line(row: dict) -> dict:
        grades = (f"{row['from_grade']} to {row['to_grade']}"
                  if row.get("from_grade") and row.get("to_grade") else row.get("to_grade") or "")
        return {"symbol": row["symbol"], "text": f"{row.get('firm', '')}: {grades}".strip(": ")}

    return {"upgrades": ups.get("total", 0), "downgrades": downs.get("total", 0),
            "days": page.get("days", 14),
            "up_rows": [line(r) for r in (ups.get("rows") or [])[:3]],
            "down_rows": [line(r) for r in (downs.get("rows") or [])[:3]]}


def build(out: pathlib.Path) -> Digest:
    """Compose the week's letter. One letter, the same for every subscriber."""
    meta = _read(out, "meta.json") or {}
    breadth = _read(out, "breadth.json")
    indexes = _read(out, "indexes.json")
    releases = _read(out, "catalysts/releases.json") or {}

    verdict, blurb, checks, meter = _verdict(breadth, indexes)
    barcode = _read(out, "market/barcode.json") or {}

    setups: list[dict] = []
    for screen in meta.get("screens", []):
        key = screen["key"]
        file = _read(out, f"screens/{key}.json") or {}
        fresh = (file.get("setups") or {}).get("fresh_breakout") or []
        forming = (file.get("setups") or {}).get("forming") or []
        rows = [
            {"symbol": s["symbol"], "name": s["name"], "stage": s["stage"],
             "rs": s.get("rs_rating"), "pivot": s.get("pivot"),
             "close": s.get("close")}
            for s in (fresh + forming)[:MAX_PER_SCREEN]
        ]
        if rows:
            setups.append({"screen": screen["name"], "key": key, "rows": rows,
                           "total": screen.get("total", 0)})

    week_events = [
        r for r in (releases.get("releases") or [])
        if r.get("notable") and 0 <= r.get("days_until", 99) <= 9
    ][:MAX_EVENTS]
    for meeting in (releases.get("fomc") or {}).get("meetings", []):
        if 0 <= meeting.get("days_until", 99) <= 9:
            week_events.insert(0, {"date": meeting["date"],
                                   "name": meeting.get("label", "FOMC decision"),
                                   "notable": True})

    # Biggest priced moves among the company's own reports in the next week.
    # A peer's read-through row carries no priced move, so it cannot appear.
    upcoming = _read(out, "catalysts/upcoming.json") or {}
    priced_moves = sorted(
        ({"symbol": e["ticker"], "date": e["date"], "priced": e["priced_move_pct"]}
         for e in upcoming.get("events") or []
         if e.get("type") == "earnings" and not e.get("readthrough")
         and e.get("priced_move_pct") and 0 <= e.get("days_until", 99) <= 9),
        key=lambda r: -r["priced"])[:MAX_PRICED]
    context = _read(out, "market/context.json") or {}
    record = context.get("earnings_priced")
    priced_record = record if record and record.get("n") and record.get("inside_pct") is not None else None

    try:
        week = week_days(out, dt.date.fromisoformat(meta.get("as_of", "")))
    except ValueError:
        week = []
    filed, lined_up, bought = _filed(out)
    levels = _levels(out)
    analysts = _analysts(out)

    quiet = (not setups and not week_events and not priced_moves
             and not any(day["items"] for day in week) and not filed)

    radar = None
    radar_file = _read(out, "market/radar.json")
    if radar_file and radar_file.get("read"):
        by = {g["symbol"]: g for g in radar_file.get("groups") or []}
        layers = (_read(out, "market/leadership.json") or {})
        counts, week_ago = layers.get("counts") or {}, layers.get("week_ago") or {}
        radar = {
            "label": radar_file["read"]["label"],
            "sub": radar_file["read"]["sub"],
            "pairs": [{"label": p["label"], "rs126": p["now"].get("rs126"),
                       "start126": (p.get("start") or {}).get("rs126")}
                      for p in radar_file.get("pairs") or []],
            "leaders": [by[k]["label"] for k in radar_file["map"]["leaders"][:4] if k in by],
            "weakest": [by[k]["label"] for k in radar_file["map"]["weakest"][:3] if k in by],
            "front": counts.get("front"),
            "front_week_ago": week_ago.get("front"),
        }

    return Digest(
        as_of=meta.get("as_of", ""),
        verdict=verdict,
        verdict_blurb=blurb,
        checks=[c for c in checks if c],
        indexes=(indexes or {}).get("rows", []),
        setups=setups,
        week_events=week_events,
        priced_moves=priced_moves,
        priced_record=priced_record,
        radar=radar,
        meter=meter,
        tenths=[int(v) for v in barcode.get("healthy_by_tenth") or []],
        quiet=quiet,
        week=week,
        filed=filed,
        lined_up=lined_up,
        buybacks=bought,
        levels=levels,
        analysts=analysts,
    )


def subject(d: Digest) -> str:
    """What lands in the inbox list, where only the first few words show."""
    if d.quiet:
        return "The week ahead: a quiet one"
    head = d.verdict.replace("The tape is ", "").capitalize()
    total = sum(len(s["rows"]) for s in d.setups)
    return f"The week ahead: {head}, {total} set up"
