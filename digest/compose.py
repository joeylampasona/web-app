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

The letter is the same for everyone but for one section: "Your watchlist",
each reader's own starred stocks and how their week went (watchlist() below,
added 2026-12). It reads only the public stock pages, so a reader who does not
subscribe is told nothing the site would not show them. Everything else is one
letter, composed once. The safety bill for the personal part is paid in
digest/send.py: each reader's rows are built from their own user id's stars
inside the loop that sends to them, no symbol is ever logged, and the public
preview carries a made-up list rather than anybody's.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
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
# A reader's own stocks: this many rows, biggest moves of the week first; the
# rest are a tap away on the watchlist page.
MAX_WATCHED = 12
# What changed lately, per stock, in a subscriber's letter; and how far back a
# House trade counts as recent.
MAX_CHANGES_EACH = 2
CONGRESS_DAYS = 90
# Sector rotation: rows under each of its parts. The eleven sectors and the
# themes are short lists and are shown whole; industries and the research
# series are long, so their two ends are shown.
MAX_GROUPS = 3
MAX_GROUP_NAMES = 3
MAX_SERIES = 5
# The research series, written by hand in the site's content folder. The
# digest runs from a full checkout, so it reads them where the site does.
SERIES_DIR = pathlib.Path(__file__).resolve().parents[1] / "web" / "content" / "sectors"
TICKER = re.compile(r"^[A-Z.]{1,6}$")
# The equal-weight line over the same span the site draws it.
INDEX_BARS = 126
# Layers of a series whose names are free (web/lib/sectorView.ts FREE_LAYERS).
FREE_LAYERS = 1
# The site's four rotation quadrants (rankings/rotation.py), in words.
QUADRANT = {"powering_up": "Powering up", "turning_up": "Turning up",
            "cooling_off": "Cooling off", "falling_back": "Falling back"}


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
    # Where money is rotating: the eleven sectors, the themes with their
    # strongest and weakest names, the two ends of the industry ranking, and
    # the research series ranked by their own one-month line. See rotation().
    rotation: dict | None = None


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


def _star_day(created: Any) -> str | None:
    """The New York date a star was set on, from its timestamp."""
    if not created:
        return None
    try:
        when = dt.datetime.fromisoformat(str(created).replace("Z", "+00:00"))
    except ValueError:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=dt.timezone.utc)
    from zoneinfo import ZoneInfo
    return when.astimezone(ZoneInfo("America/New_York")).date().isoformat()


def _flows(page: dict, as_of: str) -> dict:
    """The free half of a stock's flows, as its public page shows them."""
    out: dict[str, Any] = {}
    ins = page.get("insiders") or {}
    if ins.get("buys") or ins.get("sells"):
        out["insiders"] = {k: ins.get(k) for k in ("buys", "sells", "buy_value", "sell_value",
                                                   "window_days")}
    trades = page.get("congress") or []
    if trades:
        try:
            floor = (dt.date.fromisoformat(as_of) - dt.timedelta(days=CONGRESS_DAYS)).isoformat()
        except ValueError:
            floor = ""
        out["congress"] = {"recent": sum(1 for t in trades if str(t.get("traded") or "") >= floor),
                           "days": CONGRESS_DAYS}
    holders = page.get("holders") or {}
    if holders.get("n"):
        out["funds"] = {k: holders.get(k) for k in ("n", "new", "added", "sold")}
    return out


def _paid_bits(reading: dict | None, changes: list[dict] | None) -> dict | None:
    """The subscriber's half for one stock, from the watch document."""
    if not reading and not changes:
        return None
    reading = reading or {}
    keep: dict[str, Any] = {}
    if reading.get("buyback"):
        keep["buyback"] = {k: reading["buyback"].get(k) for k in ("spent_ttm", "pct_cap")}
    if reading.get("analyst"):
        keep["analyst"] = reading["analyst"]
    funds = reading.get("funds") or {}
    if funds.get("opened") or funds.get("sold"):
        keep["funds"] = {k: funds.get(k) or [] for k in ("opened", "sold")}
    keep["changes"] = [{"kind": c.get("kind"), "line": c.get("line"), "date": c.get("date")}
                       for c in (changes or [])[:MAX_CHANGES_EACH]]
    return keep


def watchlist(out: pathlib.Path, stars, as_of: str, paid: dict | None = None) -> list[dict]:
    """One reader's starred stocks as the letter shows them, biggest move of
    the week first (up or down).

    `stars` is the reader's rows ({symbol, created_at, note}) or bare
    symbols. Each row: symbol, name, close, week (% over the last five
    sessions), rs (the 1-99 rating), off_high (% below the 52-week high, 0 at
    it), reports (its own earnings in the coming week, or None), since (the
    move since the star: {pct, date, from}), note, uptrend (over its 50- and
    200-day), groups and weak (its industry and themes, and those falling
    back), flows (insiders, Congress, how many funds hold it: all public),
    and paid (buyback, analyst, fund names and what changed lately) only when
    `paid`, the subscriber's watch document, is passed.

    Read from the public stock pages only, but for `paid`. A symbol with no
    page (delisted, or never in the universe) is left out rather than shown
    empty.
    """
    try:
        week = {d.isoformat() for d in coming_week(dt.date.fromisoformat(as_of))}
    except ValueError:
        week = set()
    states = {}
    rot = _read(out, "rotation.json") or {}
    for kind in ("industries", "themes"):
        for p in (rot.get(kind) or {}).get("points") or []:
            states[(kind, p.get("id"))] = p.get("quadrant")
    theme_names: dict[str, str] = {}
    by_symbol: dict[str, dict] = {}
    for star in stars:
        row = star if isinstance(star, dict) else {"symbol": star}
        symbol = str(row.get("symbol") or "").upper()
        if symbol and symbol not in by_symbol:
            by_symbol[symbol] = row
    rows: list[dict] = []
    for symbol in sorted(by_symbol):
        star = by_symbol[symbol]
        page = _read(out, f"stocks/{symbol}.json")
        if not isinstance(page, dict):
            continue
        bars = [b for b in page.get("bars") or []
                if isinstance(b, (list, tuple)) and len(b) > 4 and isinstance(b[4], (int, float))]
        closes = [b[4] for b in bars]
        if not closes:
            continue
        close = closes[-1]
        moved = (round((close / closes[-6] - 1) * 100, 1)
                 if len(closes) >= 6 and closes[-6] else None)
        high = (page.get("range_52w") or {}).get("high")
        off = round(max(0.0, (1 - close / high) * 100), 1) if isinstance(high, (int, float)) and high else None
        rs = page.get("rs_rating")
        reports = next((str(c.get("date")) for c in page.get("catalyst_roadmap") or []
                        if c.get("type") == "earnings" and not c.get("readthrough")
                        and str(c.get("date")) in week), None)
        since = None
        day = _star_day(star.get("created_at"))
        if day:
            at = next((b for b in bars if str(b[0]) >= day), bars[-1])
            if at[4]:
                since = {"pct": round((close / at[4] - 1) * 100, 1), "date": str(at[0]),
                         "from": "chart" if str(bars[0][0]) > day else "star"}
        sma50 = sum(closes[-50:]) / 50 if len(closes) >= 50 else None
        sma200 = next((v for v in reversed(page.get("sma200") or []) if isinstance(v, (int, float))), None)
        uptrend = None if not sma50 or not sma200 else (close > sma50 and close > sma200)
        groups, weak = [], []
        if page.get("industry"):
            groups.append(page["industry"])
            if states.get(("industries", page.get("industry_slug"))) == "falling_back":
                weak.append(page["industry"])
        for slug in page.get("themes") or []:
            if slug not in theme_names:
                theme_names[slug] = (_read(out, f"themes/{slug}.json") or {}).get("name") or slug
            groups.append(theme_names[slug])
            if states.get(("themes", slug)) == "falling_back":
                weak.append(theme_names[slug])
        rows.append({"symbol": symbol, "name": page.get("name") or symbol,
                     "close": round(close, 2), "week": moved,
                     "rs": rs if isinstance(rs, int) else None,
                     "off_high": off, "reports": reports,
                     "since": since, "note": (str(star.get("note") or "").strip() or None),
                     "uptrend": uptrend, "groups": groups, "weak": weak,
                     "flows": _flows(page, as_of),
                     "paid": _paid_bits((paid or {}).get("stocks", {}).get(symbol),
                                        (paid or {}).get("changes", {}).get(symbol)) if paid else None})
    rows.sort(key=lambda r: -abs(r["week"]) if r["week"] is not None else 0)
    return rows


def watch_summary(rows: list[dict]) -> list[str]:
    """A reader's list at a glance, a sentence a fact."""
    if not rows:
        return []
    lines = []
    measured = [r for r in rows if r.get("uptrend") is not None]
    rated = [r["rs"] for r in rows if r.get("rs") is not None]
    bits = []
    if measured:
        bits.append(f"{sum(1 for r in measured if r['uptrend'])} of {len(measured)} in an uptrend")
    if rated:
        bits.append(f"average RS {round(sum(rated) / len(rated))}")
    weeks = [r["week"] for r in rows if r.get("week") is not None]
    if weeks:
        bits.append(f"{sum(1 for w in weeks if w > 0)} up and {sum(1 for w in weeks if w < 0)} down on the week")
    if bits:
        lines.append(bits[0][0].upper() + ", ".join(bits)[1:] + ".")
    since = sorted((r for r in rows if r.get("since")), key=lambda r: -r["since"]["pct"])
    if len(since) >= 2:
        lines.append(f"Best since you starred it: {since[0]['symbol']} {since[0]['since']['pct']:+.1f}%. "
                     f"Worst: {since[-1]['symbol']} {since[-1]['since']['pct']:+.1f}%.")
    if len(rows) >= 3:
        counts: dict[str, list[str]] = {}
        for r in rows:
            for g in dict.fromkeys(r.get("groups") or []):
                counts.setdefault(g, []).append(r["symbol"])
        top = max(counts.items(), key=lambda kv: (len(kv[1]), kv[0]), default=None) if counts else None
        if top and len(top[1]) >= 2:
            lines.append(f"{round(len(top[1]) / len(rows) * 100)}% of your list is {top[0]}.")
    weak: dict[str, list[str]] = {}
    for r in rows:
        for g in dict.fromkeys(r.get("weak") or []):
            weak.setdefault(g, []).append(r["symbol"])
    for g, names in sorted(weak.items(), key=lambda kv: -len(kv[1]))[:2]:
        lines.append(f"{', '.join(names)} {'sits' if len(names) == 1 else 'sit'} in {g}, "
                     "which is falling back: weak and getting weaker.")
    return lines


def quadrant(strength, change) -> str | None:
    """The site's rule (rankings/rotation.quadrant_for): strong is a rating
    of 50 or better, rising is a change of zero or more."""
    if strength is None or change is None:
        return None
    if strength >= 50:
        return "powering_up" if change >= 0 else "cooling_off"
    return "turning_up" if change >= 0 else "falling_back"


def _closes_by_date(page: Any) -> list[tuple[str, float]]:
    return [(str(b[0]), float(b[4])) for b in (page or {}).get("bars") or []
            if isinstance(b, (list, tuple)) and len(b) > 4
            and isinstance(b[4], (int, float)) and b[4] > 0]


def _ret(closes: list[float], bars: int) -> float | None:
    if len(closes) <= bars or not closes[-1 - bars]:
        return None
    return (closes[-1] / closes[-1 - bars] - 1) * 100


def _sectors(out: pathlib.Path, etfs: list[dict]) -> list[dict]:
    """The eleven SPDR sectors, strongest first by their rating among
    themselves. Rising or falling is the last month against the S&P 500's."""
    spy = (_read(out, "etfs/SPY.json") or {}).get("m1")
    rows = []
    for e in etfs:
        page = _read(out, f"etfs/{e['symbol']}.json") or {}
        m1, w1 = page.get("m1"), page.get("w1")
        rel = round(m1 - spy, 1) if isinstance(m1, (int, float)) and isinstance(spy, (int, float)) else None
        rows.append({"symbol": e["symbol"], "label": page.get("name") or e["symbol"],
                     "rs": e.get("rs_rating"), "w1": w1, "m1": m1, "rel_m1": rel,
                     "vs50": page.get("vs50"),
                     "state": quadrant(e.get("rs_rating"), rel)})
    return rows


def _ends(members: list[dict], strongest: bool, n: int) -> list[dict]:
    ranked = [m for m in members if isinstance(m.get("rs_rating"), int)]
    ranked.sort(key=lambda m: (-m["rs_rating"] if strongest else m["rs_rating"], m["symbol"]))
    return [{"symbol": m["symbol"], "rs": m["rs_rating"]} for m in ranked[:n]]


def _themes(out: pathlib.Path, sectors: dict) -> list[dict]:
    """Every theme, strongest first, with its best and weakest names."""
    states = {p.get("id"): p.get("quadrant")
              for p in ((_read(out, "rotation.json") or {}).get("themes") or {}).get("points") or []}
    seen, rows = set(), []
    for g in (sectors.get("themes_strongest") or []) + (sectors.get("themes_weakest") or []):
        if g["slug"] in seen:
            continue
        seen.add(g["slug"])
        members = (_read(out, f"themes/{g['slug']}.json") or {}).get("members_detail") or []
        change = g.get("rs_change_m1")
        rows.append({"slug": g["slug"], "name": g["name"], "rs": g.get("rs_rating"),
                     "change": change,
                     "state": states.get(g["slug"]) or quadrant(g.get("rs_rating"), change),
                     "best": _ends(members, True, 1), "worst": _ends(members, False, 1)})
    rows.sort(key=lambda r: -(r["rs"] if isinstance(r["rs"], int) else -1))
    return rows


def _industries(out: pathlib.Path, groups: list[dict], strongest: bool) -> list[dict]:
    rows = []
    for g in groups[:MAX_GROUPS]:
        members = (_read(out, f"industries/{g['slug']}.json") or {}).get("members_detail") or []
        rows.append({"slug": g["slug"], "name": g["name"], "rs": g.get("rs_rating"),
                     "change": g.get("rs_change_m1"),
                     "names": _ends(members, strongest, MAX_GROUP_NAMES)})
    return rows


def series_board(out: pathlib.Path, content: pathlib.Path = SERIES_DIR) -> list[dict]:
    """The research series ranked the way the site's rotation board ranks
    them (web/lib/sectors.ts, rotationBoard): each series is an equal-weight
    line of its names over the last 126 sessions, ranked by that line's
    one-month return, beside where the same rank stood five sessions ago.

    Each row: slug, title, m1, w1, rank, was (the rank a week ago, or None),
    above (% of its names over their 50-day), names, and its best and worst
    name over the month among the names a free reader can see (the first
    layer's): the rest of a series' names are the subscription. A port, not a second opinion: if the two disagree,
    this is the one that is wrong.
    """
    try:
        index = json.loads((content / "index.json").read_text())
    except (OSError, ValueError):
        return []
    pages: dict[str, Any] = {}
    raw = []
    for entry in index:
        slug = str(entry.get("slug") or "")
        if not re.fullmatch(r"[a-z0-9-]+", slug):
            continue
        try:
            series = json.loads((content / f"{slug}.json").read_text())
        except (OSError, ValueError):
            continue
        symbols: list[str] = []
        # The names a free reader may see: the first layer's. Every other
        # layer's list of names is the subscription (web/lib/sectorView.ts,
        # FREE_LAYERS), so the best and worst named here come from these.
        free: set[str] = set()
        for i, layer in enumerate(series.get("layers") or []):
            for n in (layer.get("solid") or []) + (layer.get("speculative") or []):
                sym = str(n.get("symbol") or "")
                if TICKER.match(sym) and sym not in symbols:
                    symbols.append(sym)
                    if i < FREE_LAYERS:
                        free.add(sym)
        lines, names = {}, []
        for sym in symbols:
            if sym not in pages:
                pages[sym] = _read(out, f"stocks/{sym}.json")
            bars = _closes_by_date(pages[sym])
            if not bars:
                continue
            closes = [c for _, c in bars]
            sma50 = sum(closes[-50:]) / 50 if len(closes) >= 50 else None
            names.append({"symbol": sym, "m1": _ret(closes, 21),
                          "vs50": (closes[-1] / sma50 - 1) * 100 if sma50 else None})
            lines[sym] = dict(bars[-INDEX_BARS:])
        values: list[float] = []
        if lines:
            dates = sorted({d for m in lines.values() for d in m})[-INDEX_BARS:]
            for d in dates:
                total, n = 0.0, 0
                for m in lines.values():
                    base, c = m.get(dates[0]), m.get(d)
                    if base and c:
                        total += c / base
                        n += 1
                if n:
                    values.append(total / n * 100)
        if len(values) < 2:
            values = []
        tracked = [x for x in names if x["vs50"] is not None]
        moved = sorted((x for x in names if x["m1"] is not None and x["symbol"] in free),
                       key=lambda x: -x["m1"])
        raw.append({
            "slug": slug, "title": entry.get("title") or slug, "names": len(names),
            "m1": _ret(values, 21), "w1": _ret(values, 5),
            "m1_ago": ((values[-6] / values[-6 - 21] - 1) * 100) if len(values) > 27 else None,
            "above": round(sum(1 for x in tracked if x["vs50"] > 0) / len(tracked) * 100)
                     if tracked else None,
            "leader": {"symbol": moved[0]["symbol"], "m1": round(moved[0]["m1"], 1)} if moved else None,
            "laggard": {"symbol": moved[-1]["symbol"], "m1": round(moved[-1]["m1"], 1)}
                       if len(moved) > 1 else None,
        })

    def order(key: str) -> list[str]:
        # Ties keep the index's order, as the site's stable sort does.
        return [x["slug"] for x in sorted((x for x in raw if x[key] is not None),
                                          key=lambda x: -x[key])]
    now, before = order("m1"), order("m1_ago")
    rows = []
    for x in raw:
        rows.append({
            "slug": x["slug"], "title": x["title"], "names": x["names"],
            "m1": None if x["m1"] is None else round(x["m1"], 1),
            "w1": None if x["w1"] is None else round(x["w1"], 1),
            "rank": now.index(x["slug"]) + 1 if x["slug"] in now else len(raw),
            "was": before.index(x["slug"]) + 1 if x["slug"] in before else None,
            "above": x["above"], "leader": x["leader"], "laggard": x["laggard"],
        })
    rows.sort(key=lambda r: r["rank"])
    return rows


def _distinct(rows: list[dict]) -> list[dict]:
    """The first few by name: two industries can share one (there are two
    "Commercial Banks", by charter), and a list naming it twice reads wrong."""
    seen, keep = set(), []
    for r in rows:
        if r.get("name") in seen:
            continue
        seen.add(r.get("name"))
        keep.append({"name": r["name"], "delta": r.get("delta")})
    return keep[:MAX_GROUPS]


def tenths_read(values: list[int]) -> str:
    """The ten cells in one sentence, for a reader who has not met them."""
    if len(values) != 10:
        return ""
    reach = sum(1 for v in values if v >= 50)
    head = (f"{reach} of the ten groups {'has' if reach == 1 else 'have'} half or more of "
            f"{'its' if reach == 1 else 'their'} stocks in an uptrend: {values[0]}% of the "
            f"strongest tenth against {values[-1]}% of the weakest.")
    if reach <= 3:
        tail = " A narrow market: the leaders are holding up and most stocks are not."
    elif reach <= 6:
        tail = " Middling breadth: the uptrend runs about halfway down the ranking."
    else:
        tail = " A broad market: most stocks are in uptrends, not just the leaders."
    return head + tail


def rotation(out: pathlib.Path, content: pathlib.Path = SERIES_DIR) -> dict | None:
    """Where money is moving, for the Sunday letter.

    Public figures only: the sector ETFs, the theme and industry ratings and
    their members' RS ratings are all on the free site, and the series board
    is built from the public stock pages the same way the site builds it.
    Nothing from a screen's forming stage or the gold stars goes in.
    """
    sectors = _read(out, "sectors.json")
    if not isinstance(sectors, dict):
        return None
    hc = sectors.get("heating_cooling") or {}
    result = {
        "sectors": _sectors(out, sectors.get("sector_etfs") or []),
        "themes": _themes(out, sectors),
        "strong": _industries(out, sectors.get("strongest") or [], True),
        "weak": _industries(out, sectors.get("weakest") or [], False),
        "heating": _distinct(hc.get("heating") or []),
        "cooling": _distinct(hc.get("cooling") or []),
        "series": series_board(out, content),
    }
    if not any(result[k] for k in ("sectors", "themes", "strong", "series")):
        return None
    return result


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
        rotation=rotation(out),
    )


def subject(d: Digest) -> str:
    """What lands in the inbox list, where only the first few words show."""
    if d.quiet:
        return "The week ahead: a quiet one"
    head = d.verdict.replace("The tape is ", "").capitalize()
    total = sum(len(s["rows"]) for s in d.setups)
    return f"The week ahead: {head}, {total} set up"
