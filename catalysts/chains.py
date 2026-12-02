"""One company's option book, joined from two free sources.

    OCC      open interest for every listed series. The clearing house's own
             figure, the whole book, one request a company.
    Yahoo    an implied volatility for each contract, one request an expiry.

Cboe used to give both in one document and has refused the nightly since
2026-11-19. Yahoo alone was the fallback, and its open interest covers a
fraction of the book: the first night without Cboe the gamma board went from
461 companies to 225.

How the two are joined, so nobody reads more into a row than is there:

  * Open interest is OCC's wherever OCC answered. A series OCC lists and
    Yahoo does not is kept, on any expiry Yahoo was asked about.
  * Yahoo gives every contract an implied volatility, and where there is
    no quote it derives one from the last trade, however old. So a figure
    is believed only where the contract has a two-sided quote no wider than
    half its own mid, or traded on the chain's latest session, and only
    between 3% and 500%. Market Desk found the same thing the same evening:
    on thin names the unbelieved figures put skew at 160 points.
  * A contract without a believed figure takes the nearest strike's on the
    same expiry: its own side first, then the other side, then the nearest
    expiry that has one. Gamma is not sensitive enough to a neighbouring
    strike's volatility for that to move a level.
  * The per-expiry reading the High IV page ranks is built only from
    volatilities Yahoo actually quoted, never from borrowed ones.
  * If OCC did not answer, Yahoo's own open interest stands and the chain
    says so in `source`, which is what marks a gamma row "partial".
"""
from __future__ import annotations

import collections
import datetime as dt
import logging
import zoneinfo

from catalysts import occ, yf
from data.types import OptionChain, OptionContract, OptionExpiry

log = logging.getLogger(__name__)

#: Outside this an implied volatility is a placeholder, not a reading.
IV_LOW, IV_HIGH = 0.03, 5.0

#: How far out Yahoo is asked, in days. Gamma looks ninety days ahead; the
#: few extra cover an expiry that falls just past it by today's date and
#: inside it by the session's.
HORIZON_DAYS = 95

#: Never fewer than this many expiries, however far out they are. A company
#: with quarterly expiries only would otherwise bring one, and the High IV
#: reading needs the expiry either side of an event.
MIN_EXPIRIES = 4

#: Never more than this many. A handful of the largest companies list an
#: expiry most days of the week, and a request each is the cost.
MAX_EXPIRIES = 30

#: How many near-the-money contracts a side contributes to an expiry's
#: reading. Unchanged from the Yahoo-only chain, so the High IV page does not
#: change meaning underneath itself.
NEAR_THE_MONEY = 6

#: And never one whose strike is further than this from the price, however
#: few strikes the chain lists. On a thin chain the six nearest strikes reach
#: deep in the money, where a quote of 7.90 by 11.50 on a 7.50 call with the
#: stock at 11.77 passes every test above and implies a volatility near 500%.
#: On 2026-11-28 that put Marten Transport top of the High IV page at 494%;
#: inside this band its December expiry has no reading at all, which is the
#: truth. Measured the same morning: no change to any expiry of AAPL, NVDA,
#: TSLA, SPY, SMCI, GME, MSTR or F.
NEAR_BAND = 0.25

#: A chain must agree with itself. An at-the-money straddle costs about
#: 0.8 x volatility x sqrt(time) of the price, so it implies a volatility of
#: its own; an expiry's reading outside these multiples of that is not a
#: reading. Market Desk's bound, from the night of 2026-12-01, when Yahoo's
#: quotes went missing and its stale volatility field put AAPL at 114 beside
#: a straddle pricing 0.63%: a sound AAPL read 23.1 against 19.8.
AGREE_LOW, AGREE_HIGH = 0.4, 2.5

#: A big chain quoted two-sided on almost none of it is Yahoo's data missing,
#: not a market.
BIG_CHAIN, MIN_QUOTED_SHARE = 200, 0.02

#: What happened to every company asked about in this process.
OUTCOMES: "collections.Counter[str]" = collections.Counter()

_NEW_YORK = zoneinfo.ZoneInfo("America/New_York")


def today() -> dt.date:
    return dt.datetime.now(_NEW_YORK).date()


def usable(iv) -> bool:
    return iv is not None and iv == iv and IV_LOW <= iv <= IV_HIGH


def wide(bid: float, ask: float) -> bool:
    """A two-sided quote too wide to be a price: more than half its own mid
    apart, and more than a dime. What a quote left over from the close looks
    like at two in the morning."""
    return bid > 0 and ask > 0 and (ask - bid) > max(0.25 * (bid + ask), 0.10)


def believed(row: dict) -> bool:
    """Whether Yahoo's implied volatility for this contract is a reading."""
    bid, ask = row.get("bid", 0.0), row.get("ask", 0.0)
    if not usable(row.get("iv")) or wide(bid, ask):
        return False
    return (bid > 0 and ask > 0) or bool(row.get("fresh"))


def straddle_iv(rows: list[dict], expiry: dt.date, spot: float,
                as_of: dt.date) -> float | None:
    """The volatility an expiry's at-the-money straddle implies, from the
    nearest strike quoted two-sided and not wide on both sides. None when no
    strike near the money has both."""
    days = (expiry - as_of).days
    if days <= 0 or spot <= 0:
        return None
    pairs: dict[float, dict[str, dict]] = {}
    for r in rows:
        if r["expiry"] == expiry and r.get("bid", 0) > 0 and r.get("ask", 0) > 0 \
                and not wide(r["bid"], r["ask"]):
            pairs.setdefault(r["strike"], {})[r["side"]] = r
    both = [k for k, v in pairs.items() if "call" in v and "put" in v
            and abs(k / spot - 1) <= 0.05]
    if not both:
        return None
    k = min(both, key=lambda x: (abs(x - spot), x))
    mid = sum((pairs[k][side]["bid"] + pairs[k][side]["ask"]) / 2 for side in ("call", "put"))
    # Off the money by a little, one side carries the difference as intrinsic
    # value; only the rest is the market's price of movement.
    time_value = mid - abs(spot - k)
    if time_value <= 0:
        return None
    return time_value / (0.8 * spot * (days / 365.0) ** 0.5)


def consistency(quoted: list[dict], expiries: list[OptionExpiry], spot: float,
                as_of: dt.date) -> tuple[list[OptionExpiry], str]:
    """The expiry readings that agree with their own straddles, and the
    chain's verdict. Ported from Market Desk's guard (2026-12-01):

      * a big chain quoted two-sided on under 2% of it is set aside whole;
      * three or more expiries all reading exactly the same is the fill
        Yahoo leaves when quotes are missing, and is set aside whole;
      * an expiry whose reading is not within 0.4 to 2.5 times what its
        straddle implies is dropped, and a chain where most of the expiries
        that could be checked disagree is set aside whole.

    Set aside means no volatility readings: open interest, and the gamma
    built from it, stand."""
    if not expiries:
        return expiries, ""
    if len(quoted) >= BIG_CHAIN:
        two_sided = sum(1 for r in quoted if r.get("bid", 0) > 0 and r.get("ask", 0) > 0)
        if two_sided / len(quoted) < MIN_QUOTED_SHARE:
            return [], "set_aside"
    if len(expiries) >= 3 and len({round(e.implied_volatility, 6) for e in expiries}) == 1:
        return [], "set_aside"
    kept, checked, disagreed = [], 0, 0
    for e in expiries:
        implied = straddle_iv(quoted, e.expiry, spot, as_of)
        if implied is None or implied <= 0:
            kept.append(e)
            continue
        checked += 1
        if AGREE_LOW <= e.implied_volatility / implied <= AGREE_HIGH:
            kept.append(e)
        else:
            disagreed += 1
    if checked and disagreed * 2 > checked:
        return [], "set_aside"
    return kept, "ok"


def join(symbol: str, spot: float, quoted: list[dict],
         book: occ.Book | None, as_of: dt.date | None = None) -> OptionChain | None:
    """The chain from Yahoo's rows and OCC's book. `book` None keeps Yahoo's
    own open interest. Pure: no network, so it can be tested on a table."""
    if not quoted or spot <= 0:
        return None

    # 1. Decide which volatilities are readings.
    for row in quoted:
        row["own_iv"] = row["iv"] if believed(row) else 0.0

    # 2. The per-expiry reading, from quoted volatilities only.
    expiries: list[OptionExpiry] = []
    asked = sorted({row["expiry"] for row in quoted})
    for expiry in asked:
        near: list[float] = []
        for side in ("call", "put"):
            mine = sorted((abs(r["strike"] - spot), r["own_iv"]) for r in quoted
                          if r["expiry"] == expiry and r["side"] == side
                          and abs(r["strike"] / spot - 1) <= NEAR_BAND)
            near.extend(iv for _, iv in mine[:NEAR_THE_MONEY] if iv > 0)
        if near:
            expiries.append(OptionExpiry(expiry, sum(near) / len(near), len(near)))
    expiries, verdict = consistency(quoted, expiries, spot, as_of or today())

    # 3. Open interest: OCC's where there is one, and the series only it has.
    rows = [dict(r) for r in quoted]
    if book is not None:
        seen = set()
        for row in rows:
            key = (row["expiry"], row["side"], row["strike"])
            seen.add(key)
            row["oi"] = book.get(key, 0)
        wanted = set(asked)
        for (expiry, side, strike), held in book.items():
            if held > 0 and expiry in wanted and (expiry, side, strike) not in seen:
                rows.append({"expiry": expiry, "side": side, "strike": strike,
                             "oi": held, "own_iv": 0.0})

    # 4. A contract without a reading borrows the nearest strike's.
    known: dict[tuple[dt.date, str], list[tuple[float, float]]] = {}
    by_expiry: dict[dt.date, list[tuple[float, float]]] = {}
    for row in rows:
        if row["own_iv"] > 0:
            known.setdefault((row["expiry"], row["side"]), []).append(
                (row["strike"], row["own_iv"]))
            by_expiry.setdefault(row["expiry"], []).append(
                (row["strike"], row["own_iv"]))
    contracts: list[OptionContract] = []
    for row in rows:
        held = int(row.get("oi") or 0)
        if held <= 0:
            continue
        iv = row["own_iv"]
        if iv <= 0:
            other = "put" if row["side"] == "call" else "call"
            pool = known.get((row["expiry"], row["side"])) \
                or known.get((row["expiry"], other))
            if not pool and by_expiry:
                nearest = min(by_expiry, key=lambda e: (
                    abs((e - row["expiry"]).days), e))
                pool = by_expiry[nearest]
            if not pool:
                continue
            iv = min(pool, key=lambda p: (abs(p[0] - row["strike"]), p[0]))[1]
        contracts.append(OptionContract(expiry=row["expiry"], side=row["side"],
                                        strike=row["strike"], open_interest=held,
                                        implied_volatility=iv))

    if not expiries and not contracts:
        return None
    return OptionChain(symbol=symbol.upper(), spot=spot, expiries=expiries,
                       rows=contracts,
                       source="occ+yahoo" if book is not None else "yahoo",
                       consistency=verdict)


#: How long one process may spend building chains, in seconds. A full night
#: is about twenty-five minutes: four hundred-odd companies at a couple of
#: seconds each from OCC and Yahoo together. The ceiling is there for the bad
#: night, when one of them answers at twelve seconds a request: without it the
#: options stage would run for hours and take the nightly's timeout with it.
#: Past it, the companies left get no chain tonight and keep their stored
#: books, which are dated. The caller asks in order of size, so the ones
#: left out are the smallest.
TIME_BUDGET_SECONDS = 45 * 60

_started: float | None = None


def reset_budget() -> None:
    """Start the clock again. For a new sweep in the same process, and tests."""
    global _started                                # noqa: PLW0603
    _started = None


def out_of_time(clock=None) -> bool:
    import time                                    # noqa: PLC0415
    now = (clock or time.monotonic)()
    global _started                                # noqa: PLW0603
    if _started is None:
        _started = now
    return now - _started > TIME_BUDGET_SECONDS


def build(symbol: str, as_of: dt.date | None = None) -> OptionChain | None:
    """The chain for one company, or None when it has none worth reading."""
    if out_of_time():
        OUTCOMES["out_of_time"] += 1
        return None
    if yf.chains_standing_down():
        # Yahoo has been left alone for the night, so a book from OCC would
        # have no volatilities to join to. Market Desk found the same: once
        # Yahoo stood down, OCC was still asked for every name, at twelve
        # seconds an answer on a bad night.
        OUTCOMES["yahoo_stood_down"] += 1
        return None
    book = occ.open_interest(symbol)
    if book is not None and not any(held > 0 for held in book.values()):
        # The clearing house answered and holds nothing. Yahoo is not asked:
        # a third of the names the nightly asks about have no listed options,
        # and that is several hundred requests a night not made.
        OUTCOMES["no_listed_options"] += 1
        return None
    spot, quoted = yf.quoted_chain(symbol, as_of or today(),
                                   horizon_days=HORIZON_DAYS,
                                   at_least=MIN_EXPIRIES, at_most=MAX_EXPIRIES)
    chain = join(symbol, spot, quoted, book, as_of or today())
    if chain is None:
        OUTCOMES["yahoo_had_none"] += 1
        return None
    OUTCOMES[chain.source] += 1
    if chain.consistency == "set_aside":
        OUTCOMES["set_aside"] += 1
    # The day's option volume rides on the same rows: no request is made for it.
    try:
        from catalysts import optvol               # noqa: PLC0415 - avoids a cycle
        chain.activity = optvol.summary(symbol, spot, quoted, book)
    except Exception as exc:                       # noqa: BLE001 - never cost the chain
        log.debug("option volume for %s: %s", symbol, exc)
    return chain
