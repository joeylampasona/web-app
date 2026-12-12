"""Backfill, then the liquidity floor — in order, logging survivors at each stage."""
from __future__ import annotations

import datetime as dt
import json
import logging
import pathlib
import re
import sqlite3
from dataclasses import dataclass, field
from zoneinfo import ZoneInfo

from data import classify, settings, store
from data.adapters import DataAdapter, get_adapter
from data.edgar import industries as edgar_industries, shares_outstanding
from data.types import Bar

log = logging.getLogger(__name__)

# The cursor is scoped per provider. One shared cursor meant that switching
# data.provider left the new provider resuming from the old one's position — and
# for a switch away from the fixture, whose cursor was stamped with today, that
# skipped the entire backfill in silence.
CURSOR_PREFIX = "backfill_cursor"
BARS_PROVIDER_KEY = "bars_provider"
HORIZON_PREFIX = "history_horizon"

EASTERN = ZoneInfo("America/New_York")
# A session that comes back empty within this many days of now has probably not
# been published yet. Older than this and an empty day is a market holiday, which
# will never have bars and must not hold the cursor up for ever.
SETTLES_WITHIN_DAYS = 4


def last_settled_session(now: dt.datetime | None = None) -> dt.date:
    """The most recent weekday whose New York close has been and gone.

    `dt.date.today()` is UTC on a CI runner, and UTC rolls over at 8pm Eastern.
    Asking Polygon for "today" at 9pm Eastern therefore asked for tomorrow — a
    day that had not traded — which returned empty and, before this, advanced the
    cursor straight past a session that had not happened yet.
    """
    now = now or dt.datetime.now(EASTERN)
    day = now.date()
    # The close is 4pm; give the provider until 6pm to publish it.
    if now.hour < 18:
        day -= dt.timedelta(days=1)
    while day.weekday() >= 5:
        day -= dt.timedelta(days=1)
    return day


def horizon_key(provider: str) -> str:
    return f"{HORIZON_PREFIX}:{provider}"


def cursor_key(provider: str) -> str:
    return f"{CURSOR_PREFIX}:{provider}"


class ProviderMismatch(RuntimeError):
    """The bars on disk were written by a different provider than the one configured."""


def check_provenance(conn: sqlite3.Connection, provider: str) -> None:
    """Refuse to mix one provider's prices with another's tickers.

    Bars with no recorded provenance are treated as foreign too: they predate
    this check, so they could have come from anywhere.
    """
    bars = conn.execute("SELECT COUNT(*) FROM bars").fetchone()[0]
    if not bars:
        return
    written_by = store.get_kv(conn, BARS_PROVIDER_KEY)
    if written_by == provider:
        return
    whose = f"the '{written_by}' provider" if written_by else "an earlier run, before we recorded which"
    raise ProviderMismatch(
        f"This database already holds {bars:,} bars written by {whose}, but "
        f"data.provider is now '{provider}'. Mixing them builds the universe from "
        f"one provider's ticker list and another's prices, which looks plausible "
        f"and is wrong. Clear them and start this provider's backfill cleanly:\n\n"
        f"    python -m cli universe --refresh --reset")


def clear_bars(conn: sqlite3.Connection) -> int:
    """Drop every bar and every cursor. Used when switching provider."""
    count = conn.execute("SELECT COUNT(*) FROM bars").fetchone()[0]
    conn.execute("DELETE FROM bars")
    conn.execute("DELETE FROM universe")
    conn.execute(
        f"DELETE FROM kv WHERE key LIKE '{CURSOR_PREFIX}%' "
        f"OR key LIKE '{HORIZON_PREFIX}%' OR key = '{BARS_PROVIDER_KEY}'")
    conn.commit()
    return int(count)


@dataclass
class Stage:
    name: str
    survivors: int
    dropped: int


@dataclass
class Funnel:
    stages: list[Stage] = field(default_factory=list)
    final: int = 0
    as_of: dt.date | None = None
    #: Names that fell out of the funnel for a reason that is about us rather
    #: than about them. Kept separate from the stage counts because a count
    #: going down by four is invisible and "Meta is not in the universe" is not.
    lost_leaders: list[str] = field(default_factory=list)
    # Why each of them has no share count. "SEC does not publish this" needs
    # a code change; "SEC refused us tonight" needs nothing but a rerun, and
    # for months both looked like the same blank space.
    lost_leader_reasons: dict[str, str] = field(default_factory=dict)

    def add(self, name: str, survivors: int, previous: int) -> None:
        self.stages.append(Stage(name, survivors, max(0, previous - survivors)))

    def render(self) -> str:
        width = max(len(s.name) for s in self.stages) if self.stages else 10
        lines = [f"Universe funnel — as of {self.as_of or 'n/a'}", ""]
        for s in self.stages:
            lines.append(f"  {s.name.ljust(width)}  {s.survivors:>6,}   (-{s.dropped:,})")
        lines.append("")
        lines.append(f"  {'FINAL'.ljust(width)}  {self.final:>6,}")
        if self.lost_leaders:
            lines.append("")
            lines.append("  ⚠️  Dropped for want of a share count, despite being "
                         "among the most heavily traded names on the market:")
            for symbol in self.lost_leaders:
                reason = self.lost_leader_reasons.get(symbol, "no reason recorded")
                lines.append(f"      {symbol} — {reason}")
        return "\n".join(lines)


# ---------------------------------------------------------------- horizon

def _serves(adapter: DataAdapter, day: dt.date) -> bool:
    """Will the plan return this session at all? A 403 means it will not."""
    from data.adapters.polygon import PolygonError
    try:
        adapter.get_grouped_daily(day)
        return True
    except PolygonError as exc:
        if getattr(exc, "status", None) == 403:
            return False
        raise


def _weekday(day: dt.date) -> dt.date:
    """Snap forward to a weekday. For the old end of a range."""
    while day.weekday() >= 5:
        day += dt.timedelta(days=1)
    return day


def _latest_served(adapter: DataAdapter, latest: dt.date, attempts: int = 8) -> dt.date | None:
    """The most recent session the plan will actually serve, walking backwards.

    Three things make "today" the wrong probe: it can be a weekend, it can be a
    holiday, and a delayed tier may not have published the last session yet.
    Snapping forward to the next weekday — which is what this used to do — can
    land on a date that has not happened, and the provider refuses it.
    """
    day = latest
    for _ in range(attempts):
        while day.weekday() >= 5:
            day -= dt.timedelta(days=1)
        if _serves(adapter, day):
            return day
        day -= dt.timedelta(days=1)
    return None


def find_history_horizon(adapter: DataAdapter, earliest: dt.date, latest: dt.date,
                         notice=None) -> dt.date:
    """The oldest session this plan will serve.

    Free tiers cap how far back grouped aggregates go, and the cap is a 403 on
    the individual date rather than anything you can read off the account.
    Walking backwards a day at a time would burn hundreds of calls at five a
    minute, so bisect: about eleven calls covers four years.
    """
    lo = _weekday(earliest)
    hi = _latest_served(adapter, latest)
    if hi is None:
        raise ProviderMismatch(
            f"This plan served grouped daily aggregates for none of the eight "
            f"sessions before {latest}. That endpoint is the premise of this "
            f"build — check the key and the plan before going further.")
    if _serves(adapter, lo):
        return lo
    if notice:
        notice(f"{lo} is outside this plan's history window — finding the oldest "
               f"session it will serve (about a dozen calls, three minutes).")
    while (hi - lo).days > 1:
        mid = _weekday(lo + dt.timedelta(days=(hi - lo).days // 2))
        if mid >= hi:
            break
        if _serves(adapter, mid):
            hi = mid
        else:
            lo = mid
    return hi


# ---------------------------------------------------------------- backfill

def backfill(conn: sqlite3.Connection, adapter: DataAdapter | None = None,
             days: int | None = None, resume: bool = True,
             progress=None, notice=None) -> int:
    """One grouped-daily call per past session, resumable at the cursor."""
    adapter = adapter or get_adapter()
    days = days or int(settings.get("data.backfill_days", 520))

    check_provenance(conn, adapter.name)
    key = cursor_key(adapter.name)

    if adapter.name == "synthetic":
        bars = adapter.all_bars()               # fixture: no per-session calls
        written = store.upsert_bars(conn, bars)
        refs = adapter.get_universe()
        store.upsert_tickers(conn, refs)
        # Its own last session, never today: stamping today would make a later
        # resume think there is nothing left to fetch.
        store.set_kv(conn, key, max(b.date for b in bars).isoformat() if bars else "")
        store.set_kv(conn, BARS_PROVIDER_KEY, adapter.name)
        return written

    today = last_settled_session()
    start = today - dt.timedelta(days=int(days * 1.45))   # weekends and holidays
    cursor = store.get_kv(conn, key)
    if resume and cursor:
        mark = dt.date.fromisoformat(cursor)
        # A cursor ahead of the newest bar we actually hold is a cursor that was
        # advanced past a session it never fetched. Pull it back to the last day
        # with data so those sessions are asked for again; never push it forward,
        # which would skip the very gap this is here to close.
        newest = store.last_session(conn)
        if newest is not None and mark > newest:
            if notice:
                notice(f"The backfill cursor says {mark} but the newest bar on "
                       f"disk is {newest}. Rewinding to {newest} — the sessions "
                       f"in between were skipped, not fetched.")
            mark = newest
        start = max(start, mark + dt.timedelta(days=1))

    # Respect the plan's history window rather than throwing 403s at it.
    known = store.get_kv(conn, horizon_key(adapter.name))
    horizon = dt.date.fromisoformat(known) if known else None
    if horizon is None:
        horizon = find_history_horizon(adapter, start, today, notice)
        store.set_kv(conn, horizon_key(adapter.name), horizon.isoformat())
    if horizon > start:
        if notice:
            notice(f"This plan serves history back to {horizon}. Backfilling from "
                   f"there — about {(today - horizon).days * 5 // 7:,} sessions.")
        start = horizon

    from data.adapters.polygon import PolygonError

    written = 0
    day = start
    # The first session that came back empty and is too recent to be a holiday.
    # The cursor stops short of it so tomorrow's run asks for it again; later
    # days are still fetched and stored, because upserts are idempotent and a
    # holiday must not block every session behind it.
    pending: dt.date | None = None
    while day <= today:
        if day.weekday() < 5:
            try:
                bars: list[Bar] = adapter.get_grouped_daily(day)
            except PolygonError as exc:
                # The most recent session may not be published on a delayed tier.
                # That is a "come back tomorrow", not a failure of the run.
                if getattr(exc, "status", None) == 403:
                    if notice:
                        notice(f"{day} is not available on this plan yet — stopping "
                               f"here. Re-run tomorrow to pick it up.")
                    break
                raise
            if bars:
                written += store.upsert_bars(conn, bars)
            elif pending is None and (today - day).days <= SETTLES_WITHIN_DAYS:
                # Empty and recent. A holiday and an unpublished session look
                # identical here, so this resolves the ambiguity the safe way:
                # assume it is coming, and do not let the cursor step over it.
                pending = day
                if notice:
                    notice(f"{day} came back empty. Too recent to be a holiday, so "
                           f"the cursor stops before it and tomorrow asks again.")
            if pending is None:
                store.set_kv(conn, key, day.isoformat())
            if progress:
                progress(day, len(bars))
        day += dt.timedelta(days=1)
    store.set_kv(conn, BARS_PROVIDER_KEY, adapter.name)
    return written


def refresh_reference(conn: sqlite3.Connection, adapter: DataAdapter | None = None) -> int:
    adapter = adapter or get_adapter()
    refs = adapter.get_universe()
    return store.upsert_tickers(conn, refs)


# ---------------------------------------------------------------- the floor

# How far down the most-traded ranking still counts as a name whose absence is
# obviously a fault. Every mega cap sits far inside this; so does anything else
# a reader would notice missing.
LEADER_RANK = 150

# Cached share counts fetched before this are not trusted. Until 2026-09-21
# the SEC reader took the newest count however old it was, and the 30-day
# cache kept serving what it took: Mastercard at its October 2010 count of
# 122.5 million shares, a seventh of the real figure, and Visa at its 2010
# count. A cache that outlives a bug fix republishes the bug. Costs one full
# SEC refetch, a few minutes, on the first run after this date.
SHARES_TRUSTED_SINCE = "2026-09-27 00:00:00"

# Names SEC has no current count for, asked of the data provider instead,
# per night, most traded first. The provider's free tier allows five calls a
# minute, so this is about six minutes at most. Found counts are cached like
# SEC's, so the list shortens every night rather than being re-asked.
PROVIDER_SHARES_BUDGET = 60

# A name the provider could not answer is not asked again for this long, so
# the same few unanswerable names cannot take the whole budget every night
# and keep everyone behind them waiting.
PROVIDER_MISS_DAYS = 14
# Versioned: v1 holds misses recorded before the provider could fall back to
# the traded class's count, and those names deserve an immediate second ask.
PROVIDER_MISSES_KEY = "universe.provider_share_misses.v2"
# Symbols whose cached count is one share class rather than the company, so
# the market cap built from it can say so. Kept until a later ask returns a
# whole-company figure.
CLASS_COUNTS_KEY = "universe.share_class_counts"


# A share count that makes the company smaller than a few days of its own
# trading is a wrong count, not a small company. SEC's cover-page figure for
# Tempus AI was 179,404 shares (a $13M company trading $360M a day); for
# Brookfield Renewable 6M units and for Genius Sports 10M shares, each a
# fraction of the real figure. All three passed "has a share count", failed
# the size gate, and refreshed the same wrong count from SEC every month.
# Twenty sessions averaging more than this share of the implied company a day
# sends the count to the data provider instead.
SUSPECT_TURNOVER = 0.15
# A suspect the provider has answered is not asked again for this long: a
# stock that genuinely trades that much would otherwise spend the budget
# every night on the same confirmation.
CONFIRMED_KEY = "universe.provider_confirmed_counts"
CONFIRMED_DAYS = 30


def suspect_counts(priced, shares: dict[str, float]) -> list[str]:
    """Symbols whose count implies they turn over an implausible share of
    themselves every day."""
    out = []
    for row, close, adv in priced:
        symbol = row["symbol"]
        count = shares.get(symbol)
        if count and close and close > 0 and adv / (count * close) > SUSPECT_TURNOVER:
            out.append(symbol)
    return out


def class_share_counts(conn: sqlite3.Connection) -> list[str]:
    """Symbols whose market cap rests on one share class's count."""
    try:
        value = json.loads(store.get_kv(conn, CLASS_COUNTS_KEY, "[]")) or []
    except (TypeError, ValueError):
        return []
    return [s for s in value if isinstance(s, str)]


FOREIGN_TYPES = ("NYRS", "OS", "GDR")


def _is_foreign(row: sqlite3.Row) -> bool:
    """A foreign company's shares listed here, in any wrapper.

    These never take SEC's share count. A foreign issuer reports its home
    market's ordinary shares, and one receipt is often several of them --
    one Alibaba ADS is eight ordinary shares -- so SEC's count times the
    receipt's price would put Alibaba at eight times its size.

    Registry shares and directly listed ordinary shares are one-for-one with
    the home shares, so SEC would usually be right for them. They still go to
    the provider: one rule for every foreign listing is easier to trust than
    a rule per wrapper, and a foreign filer's SEC count is the least reliable
    one it has.
    """
    kind = (row["type"] or "").upper()
    return kind.startswith("ADR") or kind in FOREIGN_TYPES


def _is_common_stock(row: sqlite3.Row, allowed: list[str], fragments: list[str]) -> bool:
    if (row["type"] or "").upper() not in allowed:
        return False
    name = (row["name"] or "").upper()
    return not any(frag.upper() in name for frag in fragments)


#: The research series' companies (web/content/sectors), let in under the
#: price, size and trading floors, which are the screens' floors, not the
#: site's: Ask was asked for uranium stocks and could rate one. They still
#: need a price on the session and this much trading a day, so a listing
#: nobody trades is not a page.
SERIES_SECTORS_DIR = pathlib.Path(__file__).resolve().parent.parent / "web" / "content" / "sectors"
SERIES_MIN_PRICE = 0.5
SERIES_MIN_ADV = 250_000.0
#: The ones that are in only for the series, kept so the screens leave them
#: out (data/market.py, patterns/scan.py).
SERIES_ONLY_KEY = "universe.series_only"


def series_symbols(directory: pathlib.Path = SERIES_SECTORS_DIR) -> set[str]:
    """Every ticker the research series name. Empty when there are none."""
    out: set[str] = set()
    for path in sorted(directory.glob("*.json")):
        if path.name == "index.json":
            continue
        try:
            sector = json.loads(path.read_text())
        except (OSError, ValueError):
            continue
        for layer in sector.get("layers") or []:
            for tier in ("solid", "speculative"):
                for name in layer.get(tier) or []:
                    symbol = str((name or {}).get("symbol") or "")
                    if re.fullmatch(r"[A-Z.]{1,6}", symbol):
                        out.add(symbol)
    return out


def build(conn: sqlite3.Connection, adapter: DataAdapter | None = None,
          notice=None) -> Funnel:
    cfg = settings.get("universe", {}) or {}
    allowed = [t.upper() for t in cfg.get("allowed_types", ["CS"])]
    fragments = cfg.get("exclude_name_fragments", []) or []
    min_price = float(cfg.get("min_price", 5.0))
    min_cap = float(cfg.get("min_market_cap", 3e8))
    min_adv = float(cfg.get("min_avg_dollar_volume", 5e6))
    lookback = int(cfg.get("dollar_volume_lookback", 20))

    as_of = store.last_session(conn)
    funnel = Funnel(as_of=as_of)
    if as_of is None:
        funnel.add("all reference tickers", 0, 0)
        return funnel

    refs = conn.execute("SELECT * FROM tickers").fetchall()
    total = len(refs)
    funnel.add("all reference tickers", total, total)

    commons = [r for r in refs if _is_common_stock(r, allowed, fragments)]
    funnel.add("US common stocks only", len(commons), total)

    symbols = [r["symbol"] for r in commons]
    if notice:
        notice(f"Loading bars for {len(symbols):,} names out of the database — "
               f"a minute or two, no output while it works.")
    series = store.load_many(conn, symbols)

    # Having a bar on the latest session is its own stage. Folded into the price
    # filter it hides the difference between "this stock is cheap" and "we have
    # no prices for this stock at all", which is the failure that actually bites.
    quoted: list[tuple[sqlite3.Row, list]] = []
    for r in commons:
        bars = series.get(r["symbol"]) or []
        if bars and bars[-1].date == as_of:
            quoted.append((r, bars))
    funnel.add(f"has a bar on {as_of}", len(quoted), len(commons))

    curated = series_symbols()
    priced: list[tuple[sqlite3.Row, float, float]] = []
    for r, bars in quoted:
        close = bars[-1].close
        floor = SERIES_MIN_PRICE if r["symbol"] in curated else min_price
        if close <= floor:
            continue
        window = bars[-lookback:]
        adv = sum(b.close * b.volume for b in window) / max(1, len(window))
        priced.append((r, close, adv))
    funnel.add(f"price > ${min_price:,.0f}", len(priced), len(quoted))

    # Share counts move once a quarter, so a cached one is as good as a fresh
    # one and saves the nightly job twenty minutes of SEC requests.
    wanted = [r["symbol"] for r, _, _ in priced]
    cache_days = int(settings.get("edgar.shares_cache_days", 30))
    shares = {s: v for s, v in store.get_shares(conn, cache_days,
                                                 since=SHARES_TRUSTED_SINCE).items()
              if s in set(wanted)}
    stale = [s for s in wanted if s not in shares]
    adrs = {r["symbol"] for r, _, _ in priced if _is_foreign(r)}
    sec_stale = [s for s in stale if s not in adrs]
    if notice:
        notice(f"Shares outstanding: {len(shares):,} cached, {len(sec_stale):,} to fetch"
               + (f" from SEC — roughly {max(1, len(sec_stale) // 350)} minutes."
                  if sec_stale else ".")
               + (f" {len(stale) - len(sec_stale):,} foreign listings go to the "
                  "data provider instead." if len(stale) > len(sec_stale) else ""))

    def edgar_progress(done: int, total: int, found: int) -> None:
        if notice:
            notice(f"  EDGAR {done:,}/{total:,} — {found:,} share counts so far")

    reasons: dict[str, str] = {}
    if sec_stale:
        fetched = shares_outstanding(sec_stale, progress=edgar_progress,
                                     reasons=reasons)
        store.set_shares(conn, fetched)
        shares.update(fetched)

    # What SEC cannot answer. Multi-class filers -- Visa, Berkshire -- tag
    # their cover-page count per share class, and SEC's per-concept API
    # leaves class-dimensioned facts out, so its newest undimensioned count
    # for both is from 2010 or 2011. Reading SEC more carefully does not
    # rescue them; asking someone who publishes a whole-company count does.
    #
    # Foreign listings come here first, not as a fallback: see _is_foreign.
    try:
        misses = json.loads(store.get_kv(conn, PROVIDER_MISSES_KEY, "{}")) or {}
    except (TypeError, ValueError):
        misses = {}
    cutoff = (dt.date.today() - dt.timedelta(days=PROVIDER_MISS_DAYS)).isoformat()
    misses = {s: d for s, d in misses.items() if d >= cutoff}
    for symbol in adrs:
        if symbol in stale and not shares.get(symbol):
            reasons.setdefault(symbol, "foreign listing: waiting for the data "
                                       "provider's count")
    unanswered = [s for s in stale if not shares.get(s) and s not in misses]
    try:
        confirmed = json.loads(store.get_kv(conn, CONFIRMED_KEY, "{}")) or {}
    except (TypeError, ValueError):
        confirmed = {}
    since = (dt.date.today() - dt.timedelta(days=CONFIRMED_DAYS)).isoformat()
    confirmed = {s: d for s, d in confirmed.items() if d >= since}
    suspects = [s for s in suspect_counts(priced, shares)
                if s not in misses and s not in unanswered and s not in confirmed]
    provider = (adapter or get_adapter()) if (unanswered or suspects) else None
    if provider is not None and provider.name != "synthetic":
        adapter = provider
        adv_of = {r["symbol"]: adv for r, _, adv in priced}
        # Names with no count at all first: they are out of the universe
        # until answered, while a suspect at least has a figure to stand on.
        ask = (sorted(unanswered, key=lambda s: -adv_of.get(s, 0.0))
               + sorted(suspects, key=lambda s: -adv_of.get(s, 0.0)))
        ask = ask[:PROVIDER_SHARES_BUDGET]
        if notice:
            notice(f"{len(unanswered):,} names have no current SEC share count and "
                   f"{len(suspects):,} have one too small for how they trade; "
                   f"asking {adapter.name} for the {len(ask)} most traded.")
            for symbol in suspects:
                if symbol in ask:
                    notice(f"  suspect count for {symbol}: "
                           f"{shares[symbol]:,.0f} shares")
        rescued_counts: dict[str, float] = {}
        class_counts = set(class_share_counts(conn))
        for symbol in ask:
            value, basis = adapter.get_share_count_basis(symbol)
            if value:
                rescued_counts[symbol] = value
                reasons.pop(symbol, None)
                if symbol in suspects:
                    confirmed[symbol] = dt.date.today().isoformat()
                if basis == "share_class":
                    class_counts.add(symbol)
                else:
                    class_counts.discard(symbol)
            else:
                misses[symbol] = dt.date.today().isoformat()
        store.set_shares(conn, rescued_counts)
        store.set_kv(conn, PROVIDER_MISSES_KEY, json.dumps(misses))
        store.set_kv(conn, CLASS_COUNTS_KEY, json.dumps(sorted(class_counts)))
        store.set_kv(conn, CONFIRMED_KEY, json.dumps(confirmed))
        shares.update(rescued_counts)
        if notice and rescued_counts:
            notice(f"  {adapter.name} supplied {len(rescued_counts)}: " + ", ".join(
                f"{s} {v/1e6:,.0f}M" for s, v in rescued_counts.items()))
    # "We do not know this company's share count" and "this company is too small"
    # are different answers and they get different lines. Folded together, an SEC
    # outage reads as a market where nothing is big enough — which is how a
    # nightly run published an empty universe and called it a success.
    known = [(r, close, adv, shares[r["symbol"]])
             for r, close, adv in priced if shares.get(r["symbol"])]
    funnel.add("has a share count", len(known), len(priced))

    # A share count we could not get is the one gate that can drop a company
    # for a reason that has nothing to do with the company. Meta, Alphabet and
    # Berkshire all vanished from the universe this way and nothing said so:
    # the stage count went down by a few out of two thousand, which is
    # invisible, and the site simply had no page for Meta.
    #
    # The alarm is on measured trading, not a hand-kept list of important
    # tickers. A list would need maintaining and would be wrong within a
    # quarter; dollar volume ranks the mega caps at the top by itself, every
    # night, for free. Anything in the most-traded names of the whole market
    # that we dropped for want of a share count is a fault on our side.
    ranked = sorted(priced, key=lambda row: -row[2])[:LEADER_RANK]
    funnel.lost_leaders = [r["symbol"] for r, _, _ in ranked
                           if not shares.get(r["symbol"])]
    funnel.lost_leader_reasons = {symbol: reasons.get(symbol, "no reason recorded")
                                  for symbol in funnel.lost_leaders}
    if funnel.lost_leaders and notice:
        notice(f"⚠️  {len(funnel.lost_leaders)} of the {LEADER_RANK} most "
               "heavily traded names on the market were dropped because no "
               "share count came back. That is our failure to read one, not a "
               "fact about the company:")
        for symbol in funnel.lost_leaders:
            notice(f"      {symbol} — {funnel.lost_leader_reasons[symbol]}")

    capped = [row for row in known if row[3] * row[1] > min_cap or row[0]["symbol"] in curated]
    funnel.add(f"market cap > ${min_cap/1e6:,.0f}M (series names at any size)", len(capped), len(known))

    capped = [(r, close, adv, sh * close) for r, close, adv, sh in capped]

    # And the heavily traded names we could not price. A company among the
    # most traded on the entire market is, by construction, not too small to
    # be here — so dropping it at a size gate is answering "is this big
    # enough?" with "we could not look it up", which is not an answer about
    # the company at all.
    #
    # Berkshire's newest share count filed with SEC is from 2011 and Nu's is
    # nearly two years old, so no amount of reading SEC more carefully
    # rescues those two. They carry a null market cap and everything else
    # they have. A page with no market cap on it is a smaller loss than no
    # page.
    # And a series name with no share count, for the same reason: no page
    # is a bigger loss than a page with no market cap on it.
    kept_symbols = {row[0]["symbol"] for row in capped}
    rescued = [(r, close, adv, None) for r, close, adv in priced
               if (r["symbol"] in set(funnel.lost_leaders) or r["symbol"] in curated)
               and r["symbol"] not in kept_symbols]
    if rescued:
        capped.extend(rescued)
        funnel.add(f"kept anyway: top-{LEADER_RANK} by dollar volume, or a series name",
                   len(capped), len(capped))
        if notice:
            notice(f"      kept {len(rescued)} of them anyway, with no market "
                   "cap, because how much they trade already answers the "
                   "question the market-cap gate asks.")
    liquid = [row for row in capped
              if row[2] > (SERIES_MIN_ADV if row[0]["symbol"] in curated else min_adv)]
    funnel.add(f"{lookback}-day avg $ volume > ${min_adv/1e6:,.0f}M (series names > "
               f"${SERIES_MIN_ADV/1e3:,.0f}K)", len(liquid), len(capped))
    funnel.final = len(liquid)
    # The names in only because a series lists them: under a floor the
    # screens were built around. Rated and given pages; not screened.
    series_only = sorted(
        r["symbol"] for r, close, adv, cap in liquid
        if r["symbol"] in curated and (close <= min_price or adv <= min_adv
                                       or (cap is not None and cap <= min_cap)))
    store.set_kv(conn, SERIES_ONLY_KEY, json.dumps(series_only))
    if notice and curated:
        listed = sum(1 for r, _, _, _ in liquid if r["symbol"] in curated)
        notice(f"Research series: {listed:,} of {len(curated):,} named companies in the universe, "
               f"{len(series_only):,} of them only because a series names them.")

    # Industry, for the survivors that do not have one yet. Polygon's ticker list
    # endpoint carries no industry at all, which left every name Unclassified and
    # silently emptied the industry table, the treemap, sector strength and most
    # of the themes. Cached in the tickers table, so this costs nothing tomorrow.
    missing = [r["symbol"] for r, _, _, _ in liquid if not (r["industry"] or "").strip()]
    if missing:
        if notice:
            notice(f"{len(missing):,} names have no industry yet — asking SEC. "
                   f"About four minutes, and only on the first run.")

        def industry_progress(done: int, total: int, found: int) -> None:
            if notice:
                notice(f"  industries {done:,}/{total:,} — {found:,} classified")

        found = edgar_industries(missing, progress=industry_progress)
        store.set_industries(conn, found)
        if notice:
            notice(f"Classified {len(found):,} of {len(missing):,}.")
    else:
        found = {}

    def industry_of(row: sqlite3.Row) -> str:
        return (found.get(row["symbol"]) or row["industry"] or "").strip() or "Unclassified"

    conn.execute("DELETE FROM universe")
    conn.executemany(
        "INSERT INTO universe(symbol, as_of, price, market_cap, adv20, industry, passed)"
        " VALUES (?,?,?,?,?,?,1)",
        [(r["symbol"], as_of.isoformat(), close, cap, adv, industry_of(r))
         for r, close, adv, cap in liquid],
    )
    conn.commit()

    classify.write_theme_members(
        conn, [(r["symbol"], industry_of(r), cap) for r, _, _, cap in liquid])
    return funnel


def refresh(conn: sqlite3.Connection, adapter: DataAdapter | None = None,
            progress=None, reset: bool = False, notice=None) -> Funnel:
    adapter = adapter or get_adapter()
    if reset:
        clear_bars(conn)
    check_provenance(conn, adapter.name)
    refresh_reference(conn, adapter)
    backfill(conn, adapter, progress=progress, notice=notice)
    # Bring the stored history up to date with any split since it was fetched,
    # before anything is measured from it. A failure here leaves the bars as
    # they were, which is what every night before this did.
    if adapter.name != "synthetic":
        from data import splits
        try:
            newest = store.last_session(conn)
            if newest is not None:
                splits.apply(conn, adapter, newest, notice=notice)
        except Exception as exc:                       # noqa: BLE001
            if notice:
                notice(f"Split adjustment skipped: {exc}")
    return build(conn, adapter, notice=notice)
