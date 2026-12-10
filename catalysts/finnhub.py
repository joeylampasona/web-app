"""The day's earnings figures from Finnhub's calendar.

Why a second source for something Yahoo already gives: timing and breadth.
Yahoo's per-company earnings table fills in the reported figure hours after
the release, one request a company, and has no revenue at all. Finnhub's
calendar is one request for the whole day, and each company's row carries
earnings per share and revenue, each against its estimate, soon after the
print. Market Desk has read the same calendar for months.

It needs a free key, FINNHUB_API_KEY. Without one everything here returns
nothing and the reporters run reads Yahoo alone, as it did before.

The key is sent in a header, never in the address, so it cannot end up in a
log line that prints a URL.
"""
from __future__ import annotations

import collections
import datetime as dt
import logging
import os

import requests

log = logging.getLogger(__name__)

URL = "https://finnhub.io/api/v1/calendar/earnings"
QUOTE_URL = "https://finnhub.io/api/v1/quote"

# The free plan allows sixty requests a minute. A quote is a request a
# company, so this is what paces the sweep, with room left for the calendar.
QUOTES_A_MINUTE = 55

# Beyond this share of the estimate, a revenue "surprise" is a mismatch of
# definitions and is not reported as one.
REVENUE_MISMATCH = 0.40

# How many refusals in a row before the rest of a sweep is not asked.
REFUSALS_BEFORE_STANDING_DOWN = 4
TIMEOUT = 30
AGENT = "tape-research"

#: What happened to every request made in this process.
OUTCOMES: "collections.Counter[str]" = collections.Counter()

# When in the day each of Finnhub's labels puts a report, as a New York time
# the reporters run can sort by: before the open, during the session, after
# the close. The exact minute is not known and is not claimed.
HOURS = {"bmo": dt.time(7, 0), "dmh": dt.time(12, 0), "amc": dt.time(16, 5)}


def key() -> str:
    return (os.environ.get("FINNHUB_API_KEY") or "").strip()


def enabled() -> bool:
    return bool(key())


def _number(value) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number else None


def surprise(actual: float | None, estimate: float | None) -> float | None:
    """How far the figure landed from the estimate, in per cent of the
    estimate's size. None when either is missing or the estimate is zero."""
    if actual is None or estimate is None or estimate == 0:
        return None
    return round(100.0 * (actual - estimate) / abs(estimate), 1)


def parse(payload: dict, day: dt.date) -> dict[str, dict]:
    """The calendar's rows for `day`, by ticker. Pure, so it can be tested."""
    out: dict[str, dict] = {}
    for row in (payload or {}).get("earningsCalendar") or []:
        symbol = str(row.get("symbol") or "").upper()
        if not symbol or str(row.get("date") or "") != day.isoformat():
            continue
        eps, estimate = _number(row.get("epsActual")), _number(row.get("epsEstimate"))
        revenue = _number(row.get("revenueActual"))
        revenue_estimate = _number(row.get("revenueEstimate"))
        # A revenue of zero is a row not filled in yet, not a company with
        # no sales.
        revenue = revenue if revenue else None
        revenue_estimate = revenue_estimate if revenue_estimate else None
        # A revenue that lands this far from its estimate is two different
        # definitions of revenue, not a surprise: Jacobs "beat" by 81% on the
        # first day this was read, gross against net. The figure is kept and
        # the comparison is dropped.
        if (revenue and revenue_estimate and
                abs(revenue - revenue_estimate) / revenue_estimate > REVENUE_MISMATCH):
            revenue_estimate = None
        out[symbol] = {
            "hour": HOURS.get(str(row.get("hour") or "").lower()),
            "eps": eps, "estimate": estimate,
            "surprise_pct": surprise(eps, estimate),
            "revenue": revenue, "revenue_estimate": revenue_estimate,
            "revenue_surprise_pct": surprise(revenue, revenue_estimate),
        }
    return out


def calendar(day: dt.date) -> dict[str, dict]:
    """Everybody Finnhub has reporting on `day`. {} without a key, and {}
    when it does not answer: a reporters run must never fail on this."""
    token = key()
    if not token:
        OUTCOMES["no_key"] += 1
        return {}
    try:
        response = requests.get(
            URL, params={"from": day.isoformat(), "to": day.isoformat()},
            headers={"X-Finnhub-Token": token, "User-Agent": AGENT},
            timeout=TIMEOUT)
        if response.status_code != 200:
            OUTCOMES[f"http_{response.status_code}"] += 1
            return {}
        found = parse(response.json(), day)
        OUTCOMES["ok"] += 1
        return found
    except (requests.RequestException, ValueError) as exc:
        OUTCOMES["error"] += 1
        log.debug("finnhub calendar %s: %s", day, type(exc).__name__)
        return {}


def quotes(symbols, *, budget_seconds: float = 420.0, notice=None,
           sleep=None, clock=None) -> dict[str, dict]:
    """A price for each symbol, one request a company, paced to the plan.

    The second source behind Yahoo for the intraday file. It is far slower
    than Yahoo's two hundred a request, so it is meant for the handful Yahoo
    missed, or, on a day Yahoo is down, for the names nearest their pivot:
    the caller passes them in the order that matters and this stops when the
    clock runs out. {} without a key.
    """
    import time                                    # noqa: PLC0415
    from catalysts import yf                       # noqa: PLC0415 - row shape
    sleep = sleep or time.sleep
    clock = clock or time.monotonic
    token = key()
    if not token:
        return {}
    headers = {"X-Finnhub-Token": token, "User-Agent": AGENT}
    gap = 60.0 / QUOTES_A_MINUTE
    started = clock()
    refused = 0
    out: dict[str, dict] = {}
    for asked, symbol in enumerate(symbols):
        if clock() - started > budget_seconds:
            if notice:
                notice(f"quotes: finnhub stopped at {asked:,} of {len(symbols):,} "
                       f"after {budget_seconds:.0f}s and kept what it had.")
            break
        if refused >= REFUSALS_BEFORE_STANDING_DOWN:
            if notice:
                notice(f"quotes: finnhub refused {refused} in a row and was not "
                       f"asked about the rest.")
            break
        try:
            response = requests.get(QUOTE_URL, params={"symbol": symbol.upper()},
                                    headers=headers, timeout=TIMEOUT)
            if response.status_code != 200:
                OUTCOMES[f"quote_http_{response.status_code}"] += 1
                refused += 1
                sleep(gap)
                continue
            refused = 0
            body = response.json() or {}
            # c is the latest price, pc the previous close, t the second it
            # traded. An unknown symbol answers 200 with every figure zero.
            row = yf.quote_row(body.get("c"), body.get("pc"), body.get("t"))
            if row:
                out[symbol] = row
                OUTCOMES["quote_ok"] += 1
            else:
                OUTCOMES["quote_empty"] += 1
        except (requests.RequestException, ValueError):
            OUTCOMES["quote_error"] += 1
            refused += 1
        sleep(gap)
    return out


def complete(row: dict | None) -> bool:
    """Whether a calendar row is enough for a line on its own: when in the
    day, and the reported figure."""
    return bool(row and row.get("hour") is not None and row.get("eps") is not None)


def merged(yahoo: dict | None, finnhub: dict | None) -> dict | None:
    """One company's line for the day from both sources.

    Yahoo's hour is an actual time and is kept when there is one. A figure
    comes from whichever has it, Finnhub first because it has it sooner, and
    the estimate is taken from the same source as the figure so a surprise
    is never one source's actual against the other's estimate. Revenue is
    Finnhub's alone.
    """
    if not yahoo and not finnhub:
        return None
    yahoo, finnhub = yahoo or {}, finnhub or {}
    hour = yahoo.get("hour") if yahoo.get("hour") is not None else finnhub.get("hour")
    if hour is None:
        return None
    figures = finnhub if finnhub.get("eps") is not None else yahoo
    if figures.get("eps") is None:
        # Nobody has the figure yet. An estimate alone is still worth a line.
        figures = finnhub if finnhub.get("estimate") is not None else yahoo
    return {
        "hour": hour,
        "eps": figures.get("eps"), "estimate": figures.get("estimate"),
        "surprise_pct": figures.get("surprise_pct"),
        "revenue": finnhub.get("revenue"),
        "revenue_estimate": finnhub.get("revenue_estimate"),
        "revenue_surprise_pct": finnhub.get("revenue_surprise_pct"),
    }


# ------------------------------------------------- the dates, market-wide
#
# Yahoo gives a company's report dates one request a company, and stops
# answering well before two thousand of them. This calendar gives every
# company reporting in a span of days in one request, so a quarter ahead is
# a dozen requests and the nightly needs Yahoo only for what is not here.

#: How many days one request covers. The calendar caps what it returns, and a
#: week in the middle of earnings season is already about a thousand rows.
SPAN_DAYS = 7
#: A quarter's report by another source this close to the calendar's date is
#: the same report with a different guess at the day.
SAME_REPORT_DAYS = 45
#: Seconds between requests: a dozen of them, well inside sixty a minute.
PAUSE = 1.1


def parse_range(payload: dict, start: dt.date, end: dt.date, today: dt.date
                ) -> dict[str, list[dict]]:
    """The calendar's rows from `start` to `end`, by ticker:
    [{date, reported, eps, estimate}]. Pure, so it can be tested.

    `reported` is a figure actually in the row for a day that has come. A
    date ahead is the calendar's expectation, and is called nothing more.
    """
    out: dict[str, list[dict]] = {}
    for row in (payload or {}).get("earningsCalendar") or []:
        symbol = str(row.get("symbol") or "").upper()
        try:
            day = dt.date.fromisoformat(str(row.get("date") or ""))
        except ValueError:
            continue
        if not symbol or not start <= day <= end:
            continue
        eps = _number(row.get("epsActual"))
        out.setdefault(symbol, []).append({
            "date": day, "reported": eps is not None and day <= today,
            "eps": eps if day <= today else None,
            "estimate": _number(row.get("epsEstimate")),
        })
    return out


def dates_between(start: dt.date, end: dt.date, today: dt.date, *, sleep=None,
                  notice=None) -> tuple[dict[str, list[dict]], dict]:
    """Every report the calendar has from `start` to `end`, a week a request.

    ({symbol: rows}, {requests, answered, rows, status}). Empty without a key.
    The first refusal ends it and the status says so: what came before is
    kept, and the caller asks Yahoo about the rest as it always did.
    """
    import time                                    # noqa: PLC0415
    sleep = sleep or time.sleep
    found: dict[str, list[dict]] = {}
    tally = {"requests": 0, "answered": 0, "rows": 0, "status": "ok"}
    token = key()
    if not token:
        tally["status"] = "no key"
        return found, tally
    cursor = start
    while cursor <= end:
        last = min(cursor + dt.timedelta(days=SPAN_DAYS - 1), end)
        tally["requests"] += 1
        try:
            response = requests.get(
                URL, params={"from": cursor.isoformat(), "to": last.isoformat()},
                headers={"X-Finnhub-Token": token, "User-Agent": AGENT}, timeout=TIMEOUT)
            if response.status_code != 200:
                OUTCOMES[f"http_{response.status_code}"] += 1
                tally["status"] = f"stopped at {cursor.isoformat()}: HTTP {response.status_code}"
                break
            rows = parse_range(response.json(), cursor, last, today)
        except (requests.RequestException, ValueError) as exc:
            OUTCOMES["error"] += 1
            tally["status"] = f"stopped at {cursor.isoformat()}: {type(exc).__name__}"
            break
        OUTCOMES["ok"] += 1
        tally["answered"] += 1
        for symbol, got in rows.items():
            found.setdefault(symbol, []).extend(got)
            tally["rows"] += len(got)
        cursor = last + dt.timedelta(days=1)
        if cursor <= end:
            sleep(PAUSE)
    if notice:
        notice(f"earnings: Finnhub's calendar answered {tally['answered']} of "
               f"{tally['requests']} requests with {tally['rows']:,} report dates "
               f"({tally['status']}).")
    return found, tally


#: What the last keep_dates did, for the night's log: reports the calendar
#: itself carried twice, and other guesses at a report it replaced.
KEPT: "collections.Counter[str]" = collections.Counter()


def keep_dates(conn, found: dict[str, list[dict]], symbols, today: dt.date) -> dict[str, list]:
    """Write the calendar's dates for the companies followed, and return them
    as the events the rest of the calendar is built from.

    A date ahead replaces any other unreported date for the same report: the
    table can hold Yahoo's older guess at the day beside this one, and the
    page would then show the company reporting twice. Dates that carry a
    reported figure are never touched.
    """
    from catalysts import yf as yfmod               # noqa: PLC0415
    from data.types import EarningsEvent            # noqa: PLC0415
    wanted = {s.upper() for s in symbols}
    events: dict[str, list] = {}
    for symbol, rows in found.items():
        if symbol not in wanted:
            continue
        # The calendar itself can carry one report twice, a day apart. Of
        # dates ahead that close together, the earliest is kept.
        ahead = sorted((r for r in rows if r["date"] >= today), key=lambda r: r["date"])
        once = [r for r in rows if r["date"] < today]
        for row in ahead:
            if not any(abs((row["date"] - kept["date"]).days) <= SAME_REPORT_DAYS
                       and kept["date"] >= today for kept in once):
                once.append(row)
            else:
                KEPT["doubled"] += 1
        for row in once:
            # A day gone by with no figure in the calendar yet says nothing:
            # written, it would mark a report Yahoo already gave as unreported.
            if row["date"] < today and not row["reported"]:
                continue
            events.setdefault(symbol, []).append(EarningsEvent(
                symbol, row["date"], "confirmed" if row["reported"] else "tentative",
                eps=row["eps"], estimate=row["estimate"]))
            if row["date"] >= today:
                KEPT["replaced"] += conn.execute(
                    "DELETE FROM earnings_dates WHERE symbol = ? AND date <> ? AND date >= ?"
                    " AND eps IS NULL AND confirmed <> 'confirmed'"
                    " AND ABS(julianday(date) - julianday(?)) <= ?",
                    (symbol, row["date"].isoformat(), today.isoformat(),
                     row["date"].isoformat(), SAME_REPORT_DAYS)).rowcount or 0
    yfmod.store_dates(conn, events, source="finnhub")
    return events


def without_history(conn, symbols, today: dt.date) -> list[str]:
    """The companies with no report on file from before this month. Their
    past quarters -- what the earnings moves, the anchored VWAP and the EPS
    record are measured from -- are Yahoo's to give, once."""
    floor = (today - dt.timedelta(days=30)).isoformat()
    have = {r[0] for r in conn.execute(
        "SELECT DISTINCT symbol FROM earnings_dates WHERE date < ?", (floor,))}
    return [s for s in symbols if s.upper() not in have]
