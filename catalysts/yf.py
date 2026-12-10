"""yfinance-backed earnings dates and option chains.

yfinance scrapes an undocumented endpoint. It breaks without notice and rate
limits opaquely, so every call here degrades to empty rather than raising: a
missing earnings date costs a badge, a failed nightly run costs the whole site.
"""
from __future__ import annotations

import collections
import datetime as dt
import logging
from collections.abc import Sequence

from data.types import EarningsEvent, OptionChain, OptionContract, OptionExpiry

log = logging.getLogger(__name__)


def _yf():
    try:
        import yfinance  # noqa: PLC0415 - optional dependency, imported lazily
        return yfinance
    except Exception as exc:                      # noqa: BLE001
        log.warning("yfinance unavailable (%s) — earnings and IV will be empty", exc)
        return None


def _number(value) -> float | None:
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if value == value else None


def earnings_dates(symbols: Sequence[str]) -> dict[str, list[EarningsEvent]]:
    yf = _yf()
    out: dict[str, list[EarningsEvent]] = {}
    if yf is None:
        return out
    for symbol in symbols:
        try:
            frame = yf.Ticker(yahoo_symbol(symbol)).get_earnings_dates(limit=8)
            if frame is None or frame.empty:
                continue
            events: list[EarningsEvent] = []
            for stamp, row in frame.iterrows():
                date = stamp.date() if hasattr(stamp, "date") else stamp
                reported = row.get("Reported EPS")
                confirmed = "confirmed" if reported == reported and reported is not None \
                    else "tentative"
                events.append(EarningsEvent(symbol, date, confirmed,
                                            eps=_number(reported),
                                            estimate=_number(row.get("EPS Estimate"))))
            if events:
                out[symbol] = events
        except Exception as exc:                  # noqa: BLE001
            log.debug("earnings lookup failed for %s: %s", symbol, exc)
    return out


def option_chain(symbol: str) -> OptionChain | None:
    yf = _yf()
    if yf is None:
        return None
    try:
        ticker = yf.Ticker(yahoo_symbol(symbol))
        expiries = list(ticker.options or [])
        if not expiries:
            return None
        spot = _spot_price(ticker.fast_info)
        rows: list[OptionExpiry] = []
        # Every contract, kept alongside the near-the-money IV summary. The
        # download is the expensive part and it already happened; discarding
        # these rows and fetching them again for gamma would double the cost of
        # the slowest stage in the nightly.
        contracts: list[OptionContract] = []
        for text in expiries[:8]:
            chain = ticker.option_chain(text)
            expiry = dt.date.fromisoformat(text)
            sides = (("call", chain.calls), ("put", chain.puts))
            frames = [f for _, f in sides if f is not None and not f.empty]
            for side, frame in sides:
                if frame is None or frame.empty:
                    continue
                contracts.extend(_contracts(frame, expiry, side))
            if not frames:
                continue
            ivs: list[float] = []
            for frame in frames:
                near = frame.copy()
                if spot and "strike" in near:
                    near["distance"] = (near["strike"] - spot).abs()
                    near = near.nsmallest(6, "distance")
                # Above a floor, not merely above zero: an unquoted contract
                # arrives with an implied volatility of about 0.00001, and a
                # few of those drag an expiry's average to nothing.
                ivs.extend(float(v) for v in near.get("impliedVolatility", [])
                           if v == v and v >= 0.01)
            if ivs:
                rows.append(OptionExpiry(expiry, sum(ivs) / len(ivs), len(ivs)))
        if not rows and not contracts:
            return None
        return OptionChain(symbol=symbol, spot=spot, expiries=rows, rows=contracts,
                           source="yahoo")
    except Exception as exc:                      # noqa: BLE001
        log.debug("option chain failed for %s: %s", symbol, exc)
        return None


#: What happened to every chain request made in this process.
CHAIN_OUTCOMES: "collections.Counter[str]" = collections.Counter()

# Seconds to wait, once, when Yahoo answers "too many requests"; and how many
# such answers in a row before it is left alone for the rest of the process.
# A night without chains is better than a night spent waiting on them.
RATE_LIMIT_WAIT = 20
RATE_LIMITS_BEFORE_STANDING_DOWN = 3
CHAIN_PAUSE = 0.05

_rate_limited_in_a_row = 0


class _StoodDown(Exception):
    pass


def chains_standing_down() -> bool:
    return _rate_limited_in_a_row >= RATE_LIMITS_BEFORE_STANDING_DOWN


def reset_chains() -> None:
    global _rate_limited_in_a_row                  # noqa: PLW0603
    _rate_limited_in_a_row = 0


def _rate_limited(exc: Exception) -> bool:
    return ("ratelimit" in type(exc).__name__.lower()
            or "too many requests" in str(exc).lower())


def _chain_request(ask):
    """One Yahoo request, waited out once when it is rate limited."""
    import time                                    # noqa: PLC0415
    global _rate_limited_in_a_row                  # noqa: PLW0603
    if chains_standing_down():
        CHAIN_OUTCOMES["not_asked"] += 1
        raise _StoodDown
    for attempt in (1, 2):
        try:
            found = ask()
            _rate_limited_in_a_row = 0
            CHAIN_OUTCOMES["ok"] += 1
            time.sleep(CHAIN_PAUSE)
            return found
        except Exception as exc:                   # noqa: BLE001
            if not _rate_limited(exc):
                CHAIN_OUTCOMES["error"] += 1
                raise
            CHAIN_OUTCOMES["rate_limited"] += 1
            _rate_limited_in_a_row += 1
            if chains_standing_down():
                raise _StoodDown from exc
            if attempt == 1:
                time.sleep(RATE_LIMIT_WAIT)
    raise _StoodDown


def _number(value) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    return 0.0 if number != number else number


def _new_york_date(stamp) -> dt.date | None:
    """The New York date of a moment Yahoo gave as seconds or as a timestamp."""
    import zoneinfo                                # noqa: PLC0415
    zone = zoneinfo.ZoneInfo("America/New_York")
    try:
        if hasattr(stamp, "to_pydatetime"):
            moment = stamp.to_pydatetime()
            if moment.tzinfo is None:
                moment = moment.replace(tzinfo=dt.timezone.utc)
            return moment.astimezone(zone).date()
        seconds = float(stamp)
        if seconds != seconds or seconds <= 0:
            return None
        return dt.datetime.fromtimestamp(seconds, zone).date()
    except Exception:                              # noqa: BLE001 - NaT and friends
        return None


def quoted_chain(symbol: str, today: dt.date, *, horizon_days: int = 95,
                 at_least: int = 4, at_most: int = 30
                 ) -> tuple[float, list[dict]]:
    """Every contract Yahoo lists on the expiries inside the horizon.

    Returns the underlying's price and one plain row a contract: expiry,
    side, strike, Yahoo's own open interest, its implied volatility, the bid
    and ask, and `fresh`: whether the contract traded on the chain's latest
    session. Nothing is filtered here.
    Which rows are readings is the caller's decision, and it cannot make it
    from rows already thrown away.

    (0.0, []) when there is no chain, and when Yahoo has started refusing.
    """
    yf = _yf()
    if yf is None:
        return 0.0, []
    rows: list[dict] = []
    spot = 0.0
    session: dt.date | None = None
    try:
        ticker = yf.Ticker(yahoo_symbol(symbol))
        listed = list(_chain_request(lambda: ticker.options) or [])
        dated = []
        for text in listed:
            try:
                dated.append((dt.date.fromisoformat(text), text))
            except ValueError:
                continue
        dated = [d for d in sorted(dated) if d[0] >= today]
        inside = [d for d in dated if (d[0] - today).days <= horizon_days]
        wanted = (inside if len(inside) >= at_least else dated[:at_least])[:at_most]
        for expiry, text in wanted:
            try:
                chain = _chain_request(lambda t=text: ticker.option_chain(t))
            except _StoodDown:
                raise
            except Exception as exc:               # noqa: BLE001
                # One expiry missing is not the chain missing.
                log.debug("option chain %s %s: %s", symbol, text, exc)
                continue
            underlying = getattr(chain, "underlying", None) or {}
            spot = spot or _number(underlying.get("regularMarketPrice"))
            if session is None and _number(underlying.get("regularMarketTime")) > 0:
                session = _new_york_date(underlying.get("regularMarketTime"))
            for side, frame in (("call", chain.calls), ("put", chain.puts)):
                if frame is None or frame.empty or "strike" not in frame:
                    continue
                for record in frame.to_dict("records"):
                    strike = _number(record.get("strike"))
                    if strike <= 0:
                        continue
                    rows.append({
                        "expiry": expiry, "side": side, "strike": strike,
                        "oi": int(_number(record.get("openInterest"))),
                        "iv": _number(record.get("impliedVolatility")),
                        "bid": _number(record.get("bid")),
                        "ask": _number(record.get("ask")),
                        # Contracts traded on the last day this one traded,
                        # which is today's only when `fresh` says so.
                        "volume": int(_number(record.get("volume"))),
                        "traded": _new_york_date(record.get("lastTradeDate")),
                    })
        if rows and spot <= 0:
            spot = _spot_price(ticker.fast_info)
        # The latest session is the underlying's; failing that, the latest
        # day any contract on the chain traded.
        session = session or max((r["traded"] for r in rows if r["traded"]),
                                 default=None)
        for row in rows:
            row["fresh"] = bool(session and row["traded"] == session)
    except _StoodDown:
        return 0.0, []
    except Exception as exc:                       # noqa: BLE001
        log.debug("option chain failed for %s: %s", symbol, exc)
        return 0.0, []
    return spot, rows


# The keys a spot price has been known to arrive under, in preference order.
#
# `last_price` is not among them, and it was the only one we asked for. The
# call returned None for every name, spot became 0.0, and gamma's profile()
# returns None the moment spot is not positive — so every company on the site
# reported "no usable open interest" while the open interest was sitting there
# untouched. Implied volatility came off the same chains and was fine, because
# it only uses spot to sort for the near-the-money strikes and guards that with
# `if spot`. One field name, and the difference between a section that works
# and a section that has never once had a row in it.
#
# Several keys rather than the correct one alone: this is an undocumented
# surface that has already renamed this field once.
_SPOT_KEYS = ("lastPrice", "last_price", "regularMarketPrice",
              "previousClose", "previous_close")


def _spot_price(info) -> float:
    """The underlying's price from a fast-info mapping, or 0.0 if none of the
    keys it might use carry one."""
    for key in _SPOT_KEYS:
        try:
            value = info.get(key)
        except Exception:                          # noqa: BLE001
            continue
        if value is None:
            continue
        try:
            number = float(value)
        except (TypeError, ValueError):
            continue
        if number > 0:
            return number
    return 0.0


def _contracts(frame, expiry: dt.date, side: str) -> list[OptionContract]:
    """One side of one expiry, as plain rows.

    Open interest is the field gamma concentration is built on and the field
    most likely to be missing: it is published once a day by OCC and arrives
    late, and yfinance surfaces it as NaN when it has nothing. A NaN that became
    a zero silently would make a name look like it had no optionality at all, so
    rows without usable open interest are dropped here and counted by the
    caller rather than carried as zeros.
    """
    out: list[OptionContract] = []
    if "strike" not in frame:
        return out
    has_oi = "openInterest" in frame
    has_iv = "impliedVolatility" in frame
    for row in frame.itertuples(index=False):
        try:
            strike = float(getattr(row, "strike"))
            oi = float(getattr(row, "openInterest")) if has_oi else 0.0
            iv = float(getattr(row, "impliedVolatility")) if has_iv else 0.0
        except (TypeError, ValueError):
            continue
        # NaN fails every comparison with itself; this is the cheap test.
        if strike != strike or oi != oi or iv != iv:
            continue
        if strike <= 0 or oi <= 0 or iv <= 0:
            continue
        out.append(OptionContract(expiry=expiry, side=side, strike=strike,
                                  open_interest=int(oi), implied_volatility=iv))
    return out

# ---------------------------------------------------------------- cache
#
# Yahoo rate-limits a per-ticker scrape long before two thousand names are
# through it, and the failures are individually harmless and collectively
# fatal: the roadmap simply empties. Storing what arrives means a throttled
# night costs the names it missed rather than all of them.

# How long a stored date is trusted before it is looked up again. Companies
# announce a quarter ahead and rarely move it, so a week is generous and keeps
# the nightly request count low enough that Yahoo mostly answers.
FRESH_DAYS = 7


def store_dates(conn, by_symbol: dict[str, list], source: str = "yahoo") -> int:
    """Keep what was fetched, and whose it is. Returns rows written."""
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    written = 0
    for symbol, events in by_symbol.items():
        for event in events:
            # A figure once had is kept if a later answer leaves it out.
            conn.execute(
                "INSERT INTO earnings_dates"
                "(symbol, date, confirmed, fetched_at, eps, estimate, source)"
                " VALUES (?,?,?,?,?,?,?)"
                " ON CONFLICT(symbol, date) DO UPDATE SET confirmed=excluded.confirmed,"
                " fetched_at=excluded.fetched_at, source=excluded.source,"
                " eps=COALESCE(excluded.eps, earnings_dates.eps),"
                " estimate=COALESCE(excluded.estimate, earnings_dates.estimate)",
                (symbol.upper(), event.date.isoformat(), event.confirmed, now,
                 getattr(event, "eps", None), getattr(event, "estimate", None), source))
            written += 1
    conn.commit()
    return written


def stale_symbols(conn, symbols, fresh_days: int = FRESH_DAYS) -> list[str]:
    """The names worth asking about tonight.

    A symbol with a stored date fetched inside the window is skipped, which is
    what keeps the request count under Yahoo's patience. Everything else — never
    fetched, or fetched long enough ago that the date may have moved — is asked
    for.
    """
    cutoff = (dt.datetime.now(dt.timezone.utc)
              - dt.timedelta(days=fresh_days)).isoformat(timespec="seconds")
    fresh = {r[0] for r in conn.execute(
        "SELECT DISTINCT symbol FROM earnings_dates WHERE fetched_at >= ?",
        (cutoff,))}
    return [s for s in symbols if s.upper() not in fresh]


#: Dates this close together at one company are one report dated twice.
SAME_REPORT_DAYS = 45


def load_dates(conn, symbols, as_of: dt.date) -> dict[str, list[EarningsEvent]]:
    """Everything stored for these names that has not already happened, one
    date a report.

    The table can hold two dates for one report: two sources that differ by
    a day, or one source that moved its guess and left the old one behind.
    The first night with both sources showed most companies reporting on two
    consecutive days. So dates within SAME_REPORT_DAYS of each other are one
    report, and one is kept: a reported one first, then Finnhub's calendar
    over Yahoo's projection, then the one fetched last, then the earlier day.
    Nothing is deleted for this; the choice is made on the way out.
    """
    wanted = {s.upper() for s in symbols}
    found: dict[str, list[tuple]] = {}
    for row in conn.execute(
            "SELECT symbol, date, confirmed, fetched_at, source FROM earnings_dates"
            " WHERE date >= ? ORDER BY date", (as_of.isoformat(),)):
        symbol = row[0]
        if symbol not in wanted:
            continue
        try:
            day = dt.date.fromisoformat(row[1])
        except (TypeError, ValueError):
            continue
        found.setdefault(symbol, []).append((day, row[2], row[3] or "", row[4] or "yahoo"))
    out: dict[str, list[EarningsEvent]] = {}
    for symbol, rows in found.items():
        groups: list[list[tuple]] = []
        for row in rows:                                  # already by date
            if groups and (row[0] - groups[-1][-1][0]).days <= SAME_REPORT_DAYS:
                groups[-1].append(row)
            else:
                groups.append([row])
        for group in groups:
            day, status, _, _ = max(group, key=lambda r: (
                r[1] == "confirmed", r[3] == "finnhub", r[2], -r[0].toordinal()))
            out.setdefault(symbol, []).append(EarningsEvent(symbol, day, status))
    return out


def reported_dates(conn, symbols, as_of: dt.date) -> dict[str, list[dt.date]]:
    """Report dates that have happened, per symbol, newest first.

    Only rows Yahoo returned with a reported EPS. Its future rows are
    estimates, and a past date that was only ever estimated is a day the
    company may not have reported at all -- measuring the move across it
    would attribute an ordinary week to earnings.
    """
    wanted = {s.upper() for s in symbols}
    out: dict[str, list[dt.date]] = {}
    for row in conn.execute(
            "SELECT symbol, date FROM earnings_dates"
            " WHERE date < ? AND confirmed = 'confirmed' ORDER BY date DESC",
            (as_of.isoformat(),)):
        if row[0] not in wanted:
            continue
        try:
            out.setdefault(row[0], []).append(dt.date.fromisoformat(row[1]))
        except (TypeError, ValueError):
            continue
    return out


#: How many reported quarters the record looks back over.
EPS_RECORD_QUARTERS = 4


def eps_records(conn, symbols, as_of: dt.date) -> dict[str, dict]:
    """Each company's last four reported quarters against the estimate.

    {beats, misses, inline, of, latest: {date, eps, estimate}}, from what the
    earnings table gave for past report dates. No surprise percentage: against
    an estimate near zero it means nothing (Market Desk saw CSIQ at -1,173%).
    A company with no quarter carrying both figures has no record.
    """
    wanted = {s.upper() for s in symbols}
    rows: dict[str, list[tuple]] = {}
    try:
        cursor = conn.execute(
            "SELECT symbol, date, eps, estimate FROM earnings_dates"
            " WHERE date < ? AND eps IS NOT NULL AND estimate IS NOT NULL"
            " ORDER BY date DESC", (as_of.isoformat(),))
    except Exception:                               # noqa: BLE001 - before 018
        return {}
    for symbol, day, eps, estimate in cursor:
        if symbol in wanted and len(rows.setdefault(symbol, [])) < EPS_RECORD_QUARTERS:
            rows[symbol].append((day, eps, estimate))
    out = {}
    for symbol, quarters in rows.items():
        # Compared at the cent the figures are quoted to.
        beats = sum(1 for _, e, est in quarters if round(e - est, 2) > 0)
        misses = sum(1 for _, e, est in quarters if round(e - est, 2) < 0)
        day, eps, estimate = quarters[0]
        out[symbol] = {"beats": beats, "misses": misses,
                       "inline": len(quarters) - beats - misses, "of": len(quarters),
                       "latest": {"date": day, "eps": round(eps, 2),
                                  "estimate": round(estimate, 2)}}
    return out


# ------------------------------------------------------------------ quotes

#: The endpoint Yahoo's own pages read a watchlist from. It answers for a few
#: hundred names in one request, which is the whole reason to use it: a probe
#: from the runner got 400 of 400 in under half a second, where one request a
#: name against the previous source took six minutes on a good day.
QUOTE_URL = "https://query1.finance.yahoo.com/v7/finance/quote"
QUOTE_BATCH = 200

#: What happened to every name asked in this process, by how it was answered.
QUOTE_OUTCOMES: "collections.Counter[str]" = collections.Counter()

_NEW_YORK = None


def _new_york():
    global _NEW_YORK                                # noqa: PLW0603
    if _NEW_YORK is None:
        from zoneinfo import ZoneInfo               # noqa: PLC0415
        _NEW_YORK = ZoneInfo("America/New_York")
    return _NEW_YORK


def yahoo_symbol(symbol: str) -> str:
    """Yahoo's spelling of a ticker. Class shares take a dash: BRK.B is BRK-B."""
    return symbol.strip().upper().replace(".", "-")


def _positive(value) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    return number if number == number and number > 0 else 0.0


def quote_row(last, previous, traded_at=None) -> dict | None:
    """One published quote, in the shape every reader of the file expects."""
    last = _positive(last)
    if last <= 0:
        return None
    previous = _positive(previous)
    at = None
    stamp = _positive(traded_at)
    if stamp:
        # New York wall time without an offset, because that is what the file
        # has always carried and what the page prints as it stands.
        at = (dt.datetime.fromtimestamp(stamp, dt.timezone.utc)
              .astimezone(_new_york()).replace(tzinfo=None)
              .isoformat(timespec="seconds"))
    return {
        "last": round(last, 4),
        "prev_close": round(previous, 4) if previous else None,
        # None rather than zero with nothing to compare against: unknown must
        # not read as unchanged.
        "change_pct": round(100.0 * (last / previous - 1.0), 2) if previous else None,
        "at": at,
    }


def _quotes_from_endpoint(yf, symbols: Sequence[str]) -> dict[str, dict]:
    """The quote endpoint, two hundred names a request."""
    from yfinance.data import YfData                # noqa: PLC0415 - optional
    data = YfData()
    spelled = {yahoo_symbol(s): s for s in symbols}
    asked = list(spelled)
    out: dict[str, dict] = {}
    for start in range(0, len(asked), QUOTE_BATCH):
        batch = asked[start:start + QUOTE_BATCH]
        try:
            response = data.get(QUOTE_URL, params={"symbols": ",".join(batch)})
            if response.status_code != 200:
                QUOTE_OUTCOMES[f"batch_http_{response.status_code}"] += 1
                continue
            rows = (response.json().get("quoteResponse") or {}).get("result") or []
        except Exception as exc:                    # noqa: BLE001
            QUOTE_OUTCOMES["batch_error"] += 1
            log.debug("yahoo quote batch failed: %s", exc)
            continue
        for row in rows:
            symbol = spelled.get(str(row.get("symbol") or "").upper())
            if not symbol:
                continue
            found = quote_row(row.get("regularMarketPrice"),
                              row.get("regularMarketPreviousClose"),
                              row.get("regularMarketTime"))
            if found is not None:
                # Shares so far today and an ordinary day's, so a page can say
                # whether a move through a pivot has volume behind it.
                found["volume"] = int(_positive(row.get("regularMarketVolume"))) or None
                found["avg_volume"] = int(_positive(
                    row.get("averageDailyVolume3Month")
                    or row.get("averageDailyVolume10Day"))) or None
                out[symbol] = found
    return out


def _quotes_from_download(yf, symbols: Sequence[str]) -> dict[str, dict]:
    """The library's own batch download: the last two daily closes.

    Slower and with no trade time, but it is the library's public surface. The
    endpoint above is reached through its internals, which have moved before;
    when they move again this still answers.
    """
    spelled = {yahoo_symbol(s): s for s in symbols}
    out: dict[str, dict] = {}
    try:
        frame = yf.download(list(spelled), period="5d", interval="1d", threads=True,
                            progress=False, auto_adjust=False, group_by="ticker")
    except Exception as exc:                        # noqa: BLE001
        QUOTE_OUTCOMES["download_error"] += 1
        log.debug("yahoo download failed: %s", exc)
        return out
    for yahoo, symbol in spelled.items():
        try:
            closes = [float(v) for v in frame[yahoo]["Close"].dropna().tolist()]
        except Exception:                           # noqa: BLE001
            continue
        if not closes:
            continue
        found = quote_row(closes[-1], closes[-2] if len(closes) > 1 else None)
        if found is not None:
            out[symbol] = found
    return out


def quotes(symbols: Sequence[str]) -> dict[str, dict]:
    """A delayed price for many companies at once. Missing names are absent.

    Never raises: an empty answer sends the caller to its next source.
    """
    QUOTE_OUTCOMES.clear()
    wanted = list(dict.fromkeys(str(s).upper() for s in symbols if s))
    yf = _yf()
    if yf is None or not wanted:
        return {}
    out: dict[str, dict] = {}
    try:
        out = _quotes_from_endpoint(yf, wanted)
    except Exception as exc:                        # noqa: BLE001
        QUOTE_OUTCOMES["endpoint_unavailable"] += 1
        log.debug("yahoo quote endpoint unavailable: %s", exc)
    QUOTE_OUTCOMES["endpoint"] += len(out)
    missing = [s for s in wanted if s not in out]
    # Only when a request failed or a real share is missing. A handful of
    # names Yahoo does not carry is ordinary and not worth a second pass.
    failed = any(key.startswith(("batch_", "endpoint_unavailable"))
                 for key in QUOTE_OUTCOMES)
    if missing and (failed or len(missing) > max(5, len(wanted) // 20)):
        rest = _quotes_from_download(yf, missing)
        QUOTE_OUTCOMES["download"] += len(rest)
        out.update(rest)
    QUOTE_OUTCOMES["missing"] += len(wanted) - len(out)
    return out


# ------------------------------------------------------- the day of a report

def report_day_quotes(symbols: Sequence[str]) -> dict[str, dict]:
    """For companies reporting today: the price in and out of the session.

    The same endpoint as the delayed quotes, read for different fields. Before
    the bell it carries the pre-market price, after it the post-market one,
    and either way the session's own move. Absent names are absent; never
    raises.
    """
    yf = _yf()
    wanted = list(dict.fromkeys(str(s).upper() for s in symbols if s))
    if yf is None or not wanted:
        return {}
    out: dict[str, dict] = {}
    try:
        from yfinance.data import YfData            # noqa: PLC0415 - optional
        data = YfData()
        spelled = {yahoo_symbol(s): s for s in wanted}
        asked = list(spelled)
        for start in range(0, len(asked), QUOTE_BATCH):
            response = data.get(QUOTE_URL,
                                params={"symbols": ",".join(asked[start:start + QUOTE_BATCH])})
            if response.status_code != 200:
                continue
            for row in (response.json().get("quoteResponse") or {}).get("result") or []:
                symbol = spelled.get(str(row.get("symbol") or "").upper())
                if not symbol:
                    continue

                def pct(key: str) -> float | None:
                    try:
                        value = float(row.get(key))
                    except (TypeError, ValueError):
                        return None
                    return round(value, 2) if value == value else None

                # The day Yahoo has the report on, in New York. It moves on to
                # the next quarter some time after the release, so it can say
                # a company reports today but not that it does not.
                due_on = None
                stamp = _positive(row.get("earningsTimestamp"))
                if stamp:
                    due_on = (dt.datetime.fromtimestamp(stamp, dt.timezone.utc)
                              .astimezone(_new_york()).date().isoformat())
                out[symbol] = {
                    # The long name: the short one is cut off at thirty letters.
                    "name": row.get("longName") or row.get("shortName") or "",
                    "due_on": due_on,
                    "market_cap": _positive(row.get("marketCap")) or None,
                    "session_pct": pct("regularMarketChangePercent"),
                    # The New York day that session was. On a holiday or a
                    # weekend it is the last one traded, not today.
                    "session_on": (_new_york_date(row.get("regularMarketTime")).isoformat()
                                   if _new_york_date(row.get("regularMarketTime")) else None),
                    "pre_pct": pct("preMarketChangePercent"),
                    "post_pct": pct("postMarketChangePercent"),
                    "state": row.get("marketState") or "",
                }
    except Exception as exc:                        # noqa: BLE001
        log.debug("report-day quotes failed: %s", exc)
    return out


def report_row(symbol: str, day: dt.date) -> dict | None:
    """The line for `day` in a company's earnings table, or None.

    The hour it was set for, in New York, and the figure against the estimate
    once Yahoo has it, which can be hours after the release. One request a
    company, so the caller asks only about the ones it means to name.
    """
    yf = _yf()
    if yf is None:
        return None
    try:
        frame = yf.Ticker(yahoo_symbol(symbol)).get_earnings_dates(limit=6)
        if frame is None or frame.empty:
            return None
        for stamp, row in frame.iterrows():
            local = stamp.tz_convert(_new_york()) if getattr(stamp, "tzinfo", None) else stamp
            if local.date() != day:
                continue

            def number(key: str) -> float | None:
                value = row.get(key)
                try:
                    value = float(value)
                except (TypeError, ValueError):
                    return None
                return value if value == value else None

            return {"hour": local.time().replace(tzinfo=None),
                    "eps": number("Reported EPS"),
                    "estimate": number("EPS Estimate"),
                    "surprise_pct": number("Surprise(%)")}
    except Exception as exc:                        # noqa: BLE001
        log.debug("earnings table failed for %s: %s", symbol, exc)
    return None
