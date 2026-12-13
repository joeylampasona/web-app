"""What changed for each stock: the watchlist digest's reading of the edition.

One list a stock of what the night's edition has that is new about it: what
insiders bought or sold, what members of the House traded, an analyst's
upgrade or downgrade, a report coming within days, the stock coming to a
level or into a gap, a screen it has started forming on or broken out of,
and, for the watchlist page, what was filed. Read from what the nightly has
already published (the public tree and the staged subscriber documents), so
it says nothing the site does not.

Two readers. The watchlist page shows the last few sessions of it for the
stocks a subscriber starred (written into the subscriber's watch document).
The nightly watchlist email (digest/filing_alerts.py) sends each item once:
every item has a key, and the keys already sent are kept.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
from collections.abc import Iterable

#: How many sessions back the page's "lately" reaches.
PAGE_DAYS = 5
#: A report this many days off or fewer is worth a line.
EARNINGS_WITHIN = 5
#: An insider sale below this is routine enough to leave out; purchases are
#: always kept, since somebody spending their own money is the signal.
MIN_INSIDER_SALE = 1_000_000.0
STAGES = {"forming": "forming", "fresh_breakout": "broke out", "breakdown": "broke down"}
ACTIONS = {"up": "upgraded it to", "down": "downgraded it to", "init": "started coverage at",
           "main": "kept it at", "reit": "reiterated", "target": "moved its target"}


def _read(path: pathlib.Path) -> dict:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return doc.get("payload", doc) if isinstance(doc, dict) else {}


def _money(value: float | None) -> str:
    if not value:
        return ""
    if value >= 1e9:
        return f"${value / 1e9:.1f}B"
    if value >= 1e6:
        return f"${value / 1e6:.1f}M"
    return f"${value / 1e3:.0f}K"


def _day(iso: str) -> str:
    try:
        d = dt.date.fromisoformat(iso[:10])
    except ValueError:
        return iso
    return f"{d:%b} {d.day}"


def _item(symbol: str, kind: str, line: str, date: str, key: str, url: str = "") -> dict:
    return {"symbol": symbol, "kind": kind, "line": line, "date": date[:10], "url": url, "key": key}


def insiders(out_dir: pathlib.Path, keep: set[str], since: dt.date) -> list[dict]:
    """Purchases, and sales over MIN_INSIDER_SALE, a stock a day."""
    found: dict[tuple, dict] = {}
    for day in _read(out_dir / "market" / "insiders.json").get("days") or []:
        for row in day.get("rows") or []:
            symbol, code = row.get("symbol"), row.get("code")
            traded = str(row.get("traded_at") or day.get("date") or "")[:10]
            if symbol not in keep or code not in ("P", "S") or traded < since.isoformat():
                continue
            group = found.setdefault((symbol, traded, code), {"value": 0.0, "who": []})
            group["value"] += float(row.get("value") or 0)
            who = row.get("owner")
            if who and who not in group["who"]:
                group["who"].append(f"{who}" + (f" ({row['role']})" if row.get("role") else ""))
    out = []
    for (symbol, traded, code), group in found.items():
        if code == "S" and group["value"] < MIN_INSIDER_SALE:
            continue
        verb = "bought" if code == "P" else "sold"
        names = ", ".join(group["who"][:2]) + (f" and {len(group['who']) - 2} more" if len(group["who"]) > 2 else "")
        out.append(_item(symbol, "insider", f"Insiders {verb} {_money(group['value'])} of stock: {names}",
                         traded, f"insider:{symbol}:{traded}:{code}"))
    return out


def congress(out_dir: pathlib.Path, keep: set[str], since: dt.date) -> list[dict]:
    out = []
    for row in _read(out_dir / "market" / "congress.json").get("rows") or []:
        symbol, filed = row.get("symbol"), str(row.get("filed") or "")
        if symbol not in keep or filed < since.isoformat():
            continue
        kind = str(row.get("type") or "")
        verb = "bought" if kind in ("buy", "purchase") else "sold" if kind.startswith(("sell", "sale")) else kind
        who = row.get("member") or "A member of the House"
        district = f" ({row['district']})" if row.get("district") else ""
        out.append(_item(symbol, "congress",
                         f"{who}{district} {verb} {row.get('amount') or 'an undisclosed amount'}, "
                         f"traded {_day(str(row.get('traded') or filed))}",
                         filed, f"congress:{symbol}:{who}:{row.get('traded')}:{kind}", row.get("url") or ""))
    return out


def ratings(out_dir: pathlib.Path, gated_dir: pathlib.Path, keep: set[str], since: dt.date) -> list[dict]:
    doc = _read(gated_dir / "market" / "analysts.json") or _read(out_dir / "market" / "analysts.json")
    seen, out = set(), []
    for listed in (doc.get("lists") or {}).values():
        for row in (listed or {}).get("rows") or []:
            symbol, day = row.get("symbol"), str(row.get("day") or "")
            key = f"rating:{symbol}:{row.get('firm')}:{day}"
            if symbol not in keep or day < since.isoformat() or key in seen:
                continue
            seen.add(key)
            action = row.get("action")
            line = f"{row.get('firm') or 'An analyst'} {ACTIONS.get(action, action or 'changed its view')}"
            if action in ("up", "down", "init", "main", "reit") and row.get("to_grade"):
                line += f" {row['to_grade']}"
            if row.get("target"):
                line += f", target ${float(row['target']):,.2f}"
                if row.get("prior_target"):
                    line += f" from ${float(row['prior_target']):,.2f}"
            out.append(_item(symbol, "rating", line, day, key))
    return out


def earnings(out_dir: pathlib.Path, keep: set[str]) -> list[dict]:
    out, seen = [], set()
    for event in _read(out_dir / "catalysts" / "upcoming.json").get("events") or []:
        symbol, days = event.get("ticker"), event.get("days_until")
        if (symbol not in keep or event.get("type") != "earnings" or event.get("readthrough")
                or not isinstance(days, int) or not 0 <= days <= EARNINGS_WITHIN or symbol in seen):
            continue
        seen.add(symbol)
        when = "today" if days == 0 else "tomorrow" if days == 1 else f"in {days} days"
        line = f"Reports {_day(event['date'])} ({when})"
        if event.get("confirmed") != "confirmed":
            line += ", date not yet confirmed"
        if isinstance(event.get("priced_move_pct"), (int, float)):
            line += f"; options price a move of about {event['priced_move_pct']:.1f}% either way"
        out.append(_item(symbol, "earnings", line, event["date"], f"earnings:{symbol}:{event['date']}"))
    return out


def levels(out_dir: pathlib.Path, gated_dir: pathlib.Path, keep: set[str], as_of: str) -> list[dict]:
    doc = _read(gated_dir / "market" / "levels.json") or _read(out_dir / "market" / "levels.json")
    out = []
    for key, listed in (doc.get("lists") or {}).items():
        for row in (listed or {}).get("rows") or []:
            symbol = row.get("symbol")
            if symbol not in keep:
                continue
            if key == "support":
                line = f"Came down to support at ${row['level']:,.2f}, a price tested {row['touches']} times"
            elif key == "resistance":
                line = f"Came up to resistance at ${row['level']:,.2f}, a price tested {row['touches']} times"
            elif key == "gaps":
                line = (f"Traded into an open gap from {_day(str(row.get('gap_date')))} "
                        f"(${row['bottom']:,.2f} to ${row['top']:,.2f})"
                        + (", and filled it" if row.get("filled") else ""))
            elif key == "rs_lead":
                line = "Its relative-strength line made a new high before its price did"
            else:
                continue
            out.append(_item(symbol, "rs_line" if key == "rs_lead" else "level", line, as_of,
                             f"level:{symbol}:{as_of}:{key}"))
    return out


def screens(gated_dir: pathlib.Path, out_dir: pathlib.Path, keep: set[str], as_of: str) -> list[dict]:
    out = []
    folder = gated_dir / "screens"
    files = sorted(folder.glob("*.json")) if folder.exists() else sorted((out_dir / "screens").glob("*.json"))
    for path in files:
        doc = _read(path)
        name = doc.get("name") or path.stem
        for stage, rows in (doc.get("setups") or {}).items():
            if stage not in STAGES:
                continue
            for row in rows or []:
                symbol = row.get("symbol")
                if symbol not in keep:
                    continue
                line = f"{STAGES[stage].capitalize()} on {name}"
                if row.get("pivot"):
                    line += f", pivot ${float(row['pivot']):,.2f}"
                    if isinstance(row.get("now_vs_pivot_pct"), (int, float)):
                        line += f" ({row['now_vs_pivot_pct']:+.1f}% from it)"
                out.append(_item(symbol, "screen", line, as_of, f"screen:{symbol}:{path.stem}:{stage}"))
    return out


def funds(gated_dir: pathlib.Path, keep: set[str]) -> list[dict]:
    """This quarter's 13F moves, once a quarter. Email only: the quarter's
    positions are a fact for months, not news every night."""
    out = []
    for symbol in sorted(keep):
        doc = _read(gated_dir / "stocks" / "holders" / f"{symbol.lower()}.json")
        if not doc or not doc.get("period") or not any(doc.get(k) for k in ("new", "added", "sold")):
            continue
        parts = [f"{doc[k]} {label}" for k, label in (("new", "new"), ("added", "added to it"),
                                                     ("trimmed", "trimmed"), ("sold", "sold out"))
                 if doc.get(k)]
        out.append(_item(symbol, "funds",
                         f"Tracked hedge funds in the quarter to {_day(doc['period'])}: {', '.join(parts)} "
                         f"({doc.get('n', 0)} hold it)", doc["period"], f"funds:{symbol}:{doc['period']}"))
    return out


def filed(conn, keep: set[str], today: dt.date, days: int) -> list[dict]:
    """Filings and buybacks, for the page. The email has its own reader of
    these, which marks each filing as sent."""
    from data import buybacks, filings                  # noqa: PLC0415
    from publish import filings as page                 # noqa: PLC0415
    out = []
    for event in filings.events(conn, keep, today, days=days):
        if page.worth_alerting(event):
            out.append(_item(event["symbol"], "filing", page.describe(event), event["filed"],
                             f"filing:{event['accession']}:{event['key']}", event.get("url") or ""))
    for event in buybacks.events(conn, keep, today, days=days):
        size = page.dollars(event.get("amount"))
        out.append(_item(event["symbol"], "buyback",
                         "Announced a buyback" + (f" of {size}" if size else ""),
                         event["filed"], f"buyback:{event['accession']}", event.get("url") or ""))
    return out


def collect(out_dir: pathlib.Path, gated_dir: pathlib.Path, keep: Iterable[str], as_of: str,
            today: dt.date, *, days: int = PAGE_DAYS, conn=None, with_funds: bool = False) -> list[dict]:
    """Every item for these stocks, newest first. `conn` adds filings and
    buybacks; `with_funds` adds the quarter's 13F moves."""
    symbols = {s.upper() for s in keep}
    since = dt.date.fromisoformat(as_of) - dt.timedelta(days=days)
    found = (insiders(out_dir, symbols, since) + congress(out_dir, symbols, since)
             + ratings(out_dir, gated_dir, symbols, since) + earnings(out_dir, symbols)
             + levels(out_dir, gated_dir, symbols, as_of) + screens(gated_dir, out_dir, symbols, as_of))
    if with_funds:
        found += funds(gated_dir, symbols)
    if conn is not None:
        found += filed(conn, symbols, today, days)
    found.sort(key=lambda i: (i["date"], i["symbol"]), reverse=True)
    return found


def by_symbol(items: list[dict], per_stock: int = 8) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for item in items:
        held = out.setdefault(item["symbol"], [])
        if len(held) < per_stock:
            held.append({k: item[k] for k in ("kind", "line", "date", "url")})
    return out
