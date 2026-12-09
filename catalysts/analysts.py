"""Analyst rating changes: upgrades, downgrades, new coverage, targets moved.

SOMEBODY ELSE'S OPINION, DATED
------------------------------

Like the price targets in catalysts/forecast.py, none of this is the site's
reading. A firm changed its mind about a stock on a day, and that is a fact
about the firm. It is published the way the news feed is: who, when, from
what to what, and never in the site's voice. The page that lists them does
not say an upgrade is good news. It says Morgan Stanley moved Micron from
Equal-Weight to Overweight on Tuesday.

WHERE IT COMES FROM, AND HOW FRESH IT IS
----------------------------------------

Yahoo's per-company history of rating actions, through the same undocumented
endpoint as the forecasts, with the same rate limit. There is no free feed
of every action in the market on a day, so this asks company by company:

  * every company, when its forecast is refreshed -- about once a week;
  * the largest NIGHTLY companies, every night.

So a change at a large company is here the night it is made, and one at a
small company can be up to a week old when it first appears. Each row
carries the day the firm acted, not the day this site noticed, and the page
says how the asking works.

Yahoo's wording for the action is kept as the category (up, down, init) and
the grades are printed as the firm wrote them. Firms do not share a scale --
one's Outperform is another's Overweight -- and translating them onto one
would be this site's opinion about theirs.
"""
from __future__ import annotations

import datetime as dt
import logging
from collections.abc import Sequence

log = logging.getLogger(__name__)

#: The largest companies, asked every night.
NIGHTLY = 600
#: How far back an action is kept when it is first read. Older than this is
#: history nobody is waiting for, and Yahoo sends a decade of it.
KEEP_DAYS = 120
#: What the page lists, and what a stock's own page shows.
PAGE_DAYS = 14
STOCK_DAYS = 90
STOCK_ROWS = 8
#: A target moved by at least this much is worth a row when the rating did
#: not change.
TARGET_MOVE_PCT = 10.0
#: This many of the largest companies in a row with no history at all means
#: the endpoint is refusing, not that nobody covers Apple.
STAND_DOWN_AFTER = 12

ACTIONS = {"up": "up", "upgrade": "up", "down": "down", "downgrade": "down",
           "init": "init", "initiated": "init", "main": "main", "maintains": "main",
           "reit": "reit", "reiterated": "reit"}


def _number(value) -> float | None:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if out == out and out > 0 and out != float("inf") else None


def _text(value) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text if text and text.lower() not in ("nan", "none", "nat") else None


def _day(value) -> dt.date | None:
    if value is None:
        return None
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    try:
        return value.to_pydatetime().date()               # a pandas Timestamp
    except Exception:                                     # noqa: BLE001
        pass
    try:
        return dt.date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def rows_from_records(records: Sequence[dict], today: dt.date,
                      keep_days: int = KEEP_DAYS) -> list[dict]:
    """Yahoo's rows as ours, newest first, inside the keeping window.

    Written against the frame's known spellings (GradeDate, Firm, ToGrade,
    FromGrade, Action, currentPriceTarget, priorPriceTarget) and tolerant of
    any of them being missing: the endpoint has no contract.
    """
    floor = today - dt.timedelta(days=keep_days)
    out: dict[tuple, dict] = {}
    for record in records:
        day = _day(record.get("GradeDate") or record.get("Date") or record.get("index"))
        firm = _text(record.get("Firm"))
        action = ACTIONS.get((_text(record.get("Action")) or "").lower())
        if not day or not firm or not action or day < floor or day > today:
            continue
        row = {
            "day": day.isoformat(), "firm": firm, "action": action,
            "from_grade": _text(record.get("FromGrade")),
            "to_grade": _text(record.get("ToGrade")),
            "target": _number(record.get("currentPriceTarget")),
            "prior_target": _number(record.get("priorPriceTarget")),
        }
        # An "upgrade" from a grade to the same grade is a reiteration that
        # the source filed under the wrong word.
        if row["action"] in ("up", "down") and row["from_grade"] == row["to_grade"]:
            row["action"] = "main"
        out.setdefault((row["day"], firm), row)
    return sorted(out.values(), key=lambda r: (r["day"], r["firm"]), reverse=True)


def read(ticker, symbol: str, today: dt.date | None = None) -> list[dict] | None:
    """One company's recent actions from a yfinance Ticker. None when the
    endpoint gave nothing readable, which is not the same as no actions."""
    try:
        frame = ticker.upgrades_downgrades
    except Exception as exc:                              # noqa: BLE001
        log.debug("rating changes failed for %s: %s", symbol, exc)
        return None
    if frame is None or getattr(frame, "empty", True):
        return None
    try:
        records = frame.reset_index().to_dict("records")
    except Exception:                                     # noqa: BLE001
        return None
    return rows_from_records(records, today or dt.date.today())


def store(conn, symbol: str, rows: Sequence[dict]) -> int:
    """Keep the actions not already held. Returns how many were new."""
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    new = 0
    for row in rows:
        cursor = conn.execute(
            "INSERT OR IGNORE INTO analyst_actions(symbol, day, firm, action, from_grade,"
            " to_grade, target, prior_target, seen_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (symbol.upper(), row["day"], row["firm"], row["action"], row.get("from_grade"),
             row.get("to_grade"), row.get("target"), row.get("prior_target"), now))
        new += cursor.rowcount or 0
    conn.execute("INSERT OR REPLACE INTO analyst_asked(symbol, asked_at) VALUES (?,?)",
                 (symbol.upper(), now))
    return new


def sweep(conn, symbols: Sequence[str], priority: dict[str, float] | None,
          today: dt.date, limit: int = NIGHTLY, notice=None) -> dict:
    """Ask the largest companies tonight, skipping any already asked today
    (the forecast refresh asks too). {asked, answered, new, status}."""
    from data import settings                             # noqa: PLC0415
    if settings.get("data.provider") == "synthetic":
        return _synthetic(conn, symbols, today)
    from catalysts.forecast import _yf                    # noqa: PLC0415
    from catalysts.yf import yahoo_symbol                 # noqa: PLC0415
    yf = _yf()
    if yf is None:
        return {"asked": 0, "answered": 0, "new": 0, "status": "yfinance unavailable"}
    start = dt.datetime.combine(today, dt.time.min, dt.timezone.utc).isoformat(timespec="seconds")
    done = {r[0] for r in conn.execute(
        "SELECT symbol FROM analyst_asked WHERE asked_at >= ?", (start,))}
    ranked = sorted((s for s in symbols if (priority or {}).get(s)),
                    key=lambda s: -(priority or {}).get(s, 0.0))[:limit]
    asked = answered = new = empty_run = 0
    status = "ok"
    for symbol in ranked:
        if symbol.upper() in done:
            continue
        asked += 1
        try:
            rows = read(yf.Ticker(yahoo_symbol(symbol)), symbol, today)
        except Exception as exc:                          # noqa: BLE001
            log.debug("rating sweep failed for %s: %s", symbol, exc)
            rows = None
        if rows is None:
            empty_run += 1
            if empty_run >= STAND_DOWN_AFTER:
                status = f"stood down after {empty_run} companies in a row gave nothing"
                break
            continue
        empty_run = 0
        answered += 1
        new += store(conn, symbol, rows)
    conn.commit()
    if notice:
        notice(f"rating changes: asked about {asked:,} of the {len(ranked):,} largest, "
               f"{answered:,} answered, {new:,} new actions ({status}).")
    return {"asked": asked, "answered": answered, "new": new, "status": status}


def load(conn, symbols: Sequence[str], today: dt.date,
         days: int = STOCK_DAYS) -> list[dict]:
    """Every action held for these companies in the last `days`, newest first."""
    wanted = {s.upper() for s in symbols}
    floor = (today - dt.timedelta(days=days)).isoformat()
    try:
        cursor = conn.execute(
            "SELECT symbol, day, firm, action, from_grade, to_grade, target, prior_target,"
            " seen_at FROM analyst_actions WHERE day >= ? ORDER BY day DESC, symbol, firm",
            (floor,))
    except Exception:                                     # noqa: BLE001
        return []
    keys = ("symbol", "day", "firm", "action", "from_grade", "to_grade", "target",
            "prior_target", "seen_at")
    return [dict(zip(keys, row)) for row in cursor if row[0] in wanted]


def asked_summary(conn) -> dict:
    """How many companies have ever been asked, for the page's footnote."""
    try:
        row = conn.execute("SELECT COUNT(*), MAX(asked_at) FROM analyst_asked").fetchone()
    except Exception:                                     # noqa: BLE001
        return {"companies": 0, "last": None}
    return {"companies": row[0] or 0, "last": row[1]}


def _synthetic(conn, symbols: Sequence[str], today: dt.date) -> dict:
    """A plausible fortnight of actions for the offline fixture."""
    import random                                         # noqa: PLC0415
    rng = random.Random(20261209)
    firms = ["Morgan Stanley", "Goldman Sachs", "JP Morgan", "Barclays", "Piper Sandler",
             "Wedbush", "Needham", "Evercore ISI", "UBS", "Jefferies"]
    ladder = ["Sell", "Underweight", "Neutral", "Hold", "Overweight", "Buy", "Outperform"]
    new = 0
    for symbol in symbols:
        if rng.random() > 0.08:
            continue
        action = rng.choice(["up", "up", "down", "down", "init", "main", "main"])
        lo, hi = sorted(rng.sample(range(len(ladder)), 2))
        target = round(rng.uniform(20, 600), 0)
        prior = round(target * rng.uniform(0.7, 1.3), 0)
        row = {"day": (today - dt.timedelta(days=rng.randint(0, 20))).isoformat(),
               "firm": rng.choice(firms), "action": action,
               "from_grade": None if action == "init" else ladder[lo if action == "up" else hi]
               if action in ("up", "down") else ladder[hi],
               "to_grade": ladder[hi if action in ("up", "init") else lo]
               if action != "main" else ladder[hi],
               "target": target, "prior_target": None if action == "init" else prior}
        new += store(conn, symbol, [row])
    conn.commit()
    return {"asked": len(symbols), "answered": len(symbols), "new": new, "status": "synthetic"}
