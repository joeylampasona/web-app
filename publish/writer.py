"""Writes the out/ tree. Local only — wiring R2 or a CDN is a stop condition."""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import shutil
from typing import Any

from catalysts import events as ev
from catalysts import iv as ivmod
from catalysts import news as newsmod
from data import classify, earnings_read, settings
from data.market import Market
from patterns import detectors, flags as flagsmod, params as param_module
from publish import history as history_mod
from patterns import avwap as avwap_mod
from publish import board as board_mod
from patterns import gaps as gaps_mod, levels as levels_mod, rsline as rsline_mod, scan, stages
from publish import gated as gatedmod
from publish import schema
from rankings import breadth, groups, indexes as index_rows
from rankings import spark
from backtest.settings import OPTIONS, BacktestSettings
from rankings import early as early_mod, etfs as etfs_mod, leadership as leadership_mod, radar as radar_mod
from publish import funds as funds_mod, screener as screener_mod
from rankings import rotation, rs, seasonals, treemap

VERSION = 1

# How many names the gamma page carries. Deep option books are concentrated in
# a few hundred names, and the tail is mostly one stale expiry.
GAMMA_LEADERBOARD = 60

# How many names the relative-volume page carries.
VOLUME_LEADERBOARD = 120

SEASONAL_COPY = {
    "header": "What each month actually did, year by year. A grid rather than an "
              "average, so you can see how many months are behind every number.",
    "subhead": "Close to close, compounded within the year.",
    "footer": "This is a record of what happened, not a base rate. Real seasonal "
              "work uses decades; this site holds under four years, because that "
              "is what its data tier serves. The average row carries the number of "
              "months behind it for that reason — an average of three Septembers "
              "and an average of eighty are different objects, and only the n "
              "tells them apart. Four observations cannot tell you what the fifth "
              "will do.",
}

INSIDER_COPY = {
    "header": "Open-market purchases and sales by officers, directors and 10% "
              "owners, day by day. Only the decisions — grants, option exercises "
              "and shares withheld to pay tax are left out, because those happen "
              "on a vesting schedule nobody chose the date of.",
    "subhead": "From Form 4, filed within two business days and under penalty of perjury.",
    "footer": "A purchase is somebody spending their own money on their own company, "
              "which is the most interesting thing in this file. It is still not a "
              "recommendation, and insiders are wrong as often as anyone else. "
              "Institutional dark-pool blocks are not shown: there is no free, "
              "automatic source for them, and a number with nothing behind it is "
              "worse than an absence.",
}

# The colour bands. Stated here rather than in the web layer so the thresholds
# the page draws and the thresholds anything else reads can never disagree.
VOLUME_BANDS = [
    {"key": "extreme", "min": 5.0, "label": "5x and above"},
    {"key": "heavy", "min": 3.0, "label": "3 to 5x"},
    {"key": "elevated", "min": 2.0, "label": "2 to 3x"},
    {"key": "above", "min": 1.5, "label": "1.5 to 2x"},
    {"key": "normal", "min": 0.0, "label": "under 1.5x"},
]

VOLUME_COPY = {
    "header": "Each name's volume in the session that just closed, against its own "
              "average over the fifty before it. 3x means three times its normal "
              "day.",
    "subhead": "Measured on the last completed session, not intraday.",
    "footer": "Heavy volume says a lot of shares changed hands. It does not say who "
              "was buying, and a heavy down day looks identical to a heavy up day "
              "in this column — the change beside it is what separates them.",
}

GAMMA_COPY = {
    "header": "Where open interest concentrates option gamma, for the names with "
              "the deepest option books. Bigger numbers mean more optionality "
              "anchored at a strike — not a forecast of anything.",
    "subhead": "Ranked by contracts outstanding, not by the size of the gamma figure.",
    "footer": "Open interest is published once a day and reaches us with a lag, so "
              "these describe the previous session's book. The signed column "
              "assumes market makers are long calls and short puts, which is the "
              "usual convention and is not in the data.",
}

DISCLAIMER = (
    "A screening and market-analytics tool. Not investment advice. We are not a "
    "registered investment adviser. A stock on a screen matches a shape; that is "
    "not a prediction. Prices are end-of-day, not live.")

TRADE_STEPS = [
    {"step": 1, "title": "Buy the breakout", "text": "As it pushes through the pivot.",
     "tone": "gain"},
    {"step": 2, "title": "Set a safety net",
     "text": "An automatic exit if it drops about 8% from where you got in.",
     "tone": "loss"},
    {"step": 3, "title": "Lock in \"no loss\"",
     "text": "Once it is up enough, move that net to where you started.", "tone": "gain"},
    {"step": 4, "title": "Ride the trend", "text": "Raise the net as it climbs.",
     "tone": "gain"},
    {"step": 5, "title": "Step off", "text": "When the trend breaks.", "tone": "flat"},
]
TRADE_STEPS_PREFACE = ("Risk is decided before entry — about 1.5% of capital on any one "
                       "trade.")


# The Earnings page: reads shown in full, and the ratio of priced to usual move
# that reads "rich" (its inverse reads "cheap"), as Market Desk's dashboard.
READS_SHOWN = 60
EARNINGS_RICH = 1.5


#: Fund names kept per change in a watchlist row's hedge-fund line.
WATCH_FUNDS = 3


def _watch_rows(market: Market, calendar, screen_files: dict, signals: dict[str, list[dict]],
                buybacks: dict[str, dict], lockups: list[dict], as_of: dt.date,
                holders: dict[str, dict] | None = None,
                ratings: dict[str, list] | None = None) -> dict:
    """What a watchlist row says about each stock beyond its price: where it
    is on the screens, when it next reports, what has been filed about it,
    and a lock-up or a buyback window coming up. Only the stocks with any of
    these are in it.

    And the paid half of each stock's flows (added 2026-12): its buyback
    (spent over a year, as a share of its value, what is authorised, the
    latest announcement), which tracked funds opened, added to or sold it,
    and the latest analyst action. The free half (insiders, Congress, how
    many funds hold it) is on the public stock pages and read from there."""
    stocks: dict[str, dict] = {}

    def entry(symbol: str) -> dict:
        return stocks.setdefault(symbol, {})
    for key, payload in screen_files.items():
        for stage, rows in (payload.get("setups") or {}).items():
            for row in rows:
                entry(row["symbol"]).setdefault("setups", []).append({
                    "screen": key, "name": payload.get("name") or key, "stage": stage,
                    "direction": payload.get("direction") or "long",
                    "pivot": row.get("pivot"), "gap_pct": row.get("now_vs_pivot_pct")})
    for symbol in market.universe:
        nxt = calendar.next_earnings(symbol)
        if nxt:
            entry(symbol)["earnings"] = nxt.date.isoformat()
    for symbol, found in signals.items():
        if found:
            entry(symbol)["signals"] = found
    for row in lockups:
        entry(row["symbol"])["lockup"] = {"ends": row["effective"], "days_left": row["days_left"]}
    for symbol, block in buybacks.items():
        window = block.get("window")
        if window and (block.get("spent_ttm") or 0) > 0:
            entry(symbol)["window"] = window
        announced = sorted(block.get("announced") or [], key=lambda e: str(e.get("filed") or ""))
        if (block.get("spent_ttm") or 0) > 0 or announced:
            last = announced[-1] if announced else None
            entry(symbol)["buyback"] = {
                "spent_ttm": block.get("spent_ttm"), "pct_cap": block.get("pct_cap"),
                "authorized": (block.get("authorized") or {}).get("amount")
                if isinstance(block.get("authorized"), dict) else block.get("authorized"),
                "last": {k: last.get(k) for k in ("filed", "kind", "amount", "pct_cap")}
                if last else None}
    universe = set(market.universe)
    for symbol, payload in (holders or {}).items():
        if symbol not in universe:
            continue
        moves: dict[str, list[str]] = {}
        for held in sorted(payload.get("funds") or [], key=lambda f: -(f.get("pct") or 0.0)):
            key = {"new": "opened", "increased": "added", "sold": "sold"}.get(held.get("change"))
            if key and held.get("name") and len(moves.get(key, [])) < WATCH_FUNDS:
                moves.setdefault(key, []).append(held["name"])
        if moves:
            entry(symbol)["funds"] = {**moves, "period": payload.get("period")}
    for symbol, actions in (ratings or {}).items():
        if actions and symbol in universe:
            latest = max(actions, key=lambda a: str(a.get("day") or ""))
            entry(symbol)["analyst"] = {k: latest.get(k) for k in
                                        ("day", "firm", "action", "to_grade", "target")}
    return {"as_of": as_of.isoformat(), "stocks": stocks}


def _setups_by_symbol(screens: dict, params) -> dict[str, list[dict]]:
    """{symbol: [{"screen", "name", "stage"}]} for stocks forming or freshly
    broken out on a screen that reads upward."""
    from publish import filings as filings_mod
    out: dict[str, list[dict]] = {}
    for key, setups in screens.items():
        if detectors.direction_of(key) != "long":
            continue
        for s in setups:
            if s.stage in filings_mod.SETUP_STAGES:
                out.setdefault(s.symbol, []).append(
                    {"screen": key, "name": params.SCREENS[key].name, "stage": s.stage})
    return out


def _write(path: pathlib.Path, payload: Any) -> pathlib.Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, separators=(",", ":"), sort_keys=False,
                               default=str), encoding="utf-8")
    return path


# Bars are the whole weight of this tree: as objects they were 24KB a stock and
# 54MB overall, which is not something you commit every weeknight. As rows they
# are under half that, and the web layer expands them back at its own boundary
# so no component knows the difference.
BAR_FORMAT = ["time", "open", "high", "low", "close", "volume"]


def _sma_tail(market: Market, symbol: str, window: int, limit: int) -> list[float | None]:
    """The last `limit` values of one moving average, aligned to the bars.

    None where the average does not exist yet — the line starts where the
    history does, rather than being drawn from a number we do not have.
    """
    from patterns.indicators import sma
    if limit <= 0:
        return []
    bars = market.series.get(symbol) or []
    if len(bars) < window:
        return []
    line = sma([b.close for b in bars], window)[-limit:]
    return [round(v, 2) if v is not None else None for v in line]


def _bars_for(market: Market, symbol: str, limit: int) -> list[list]:
    if limit <= 0:          # [-0:] is the whole list, not none of it
        return []
    return [[b.date.isoformat(), b.open, b.high, b.low, b.close, b.volume]
            for b in (market.series.get(symbol) or [])[-limit:]]


def publish(market: Market, bundle: rs.Bundle, result: scan.ScanResult,
            calendar: ev.Calendar, iv_rows: list, diff_payload: dict,
            backtests: dict[str, dict] | None = None,
            follow: dict | None = None,
            insiders: dict[str, dict] | None = None,
            news: dict[str, list[dict]] | None = None,
            desk: dict[str, list[dict]] | None = None,
            desk_run: dict | None = None,
            sources: list[dict] | None = None,
            releases: list | None = None,
            gamma: dict[str, dict] | None = None,
            insider_recent: list[dict] | None = None,
            forecasts: dict[str, dict] | None = None,
            lost_leaders: list[str] | None = None,
            lost_leader_reasons: dict[str, str] | None = None,
            positioning: dict | None = None,
            earnings_moves: dict[str, dict] | None = None,
            market_context: dict | None = None,
            earnings_iv: dict | None = None,
            holders: dict | None = None,
            desk_extras: dict | None = None,
            sources_history: list | None = None,
            sp500: tuple[set, str | None] | None = None,
            options_volume: dict[str, dict] | None = None,
            volatility: dict | None = None,
            congress: dict | None = None,
            fundamentals: dict[str, dict] | None = None,
            dividends: dict[str, dict] | None = None,
            earnings_reads: list[dict] | None = None,
            eps_records: dict[str, dict] | None = None,
            reported_dates: dict[str, list] | None = None,
            buybacks: dict | None = None,
            filings: list[dict] | None = None,
            rating_changes: dict | None = None,
            insider_window: dict[str, dict] | None = None,
            filing_record: dict | None = None,
            ipo_deals: list[dict] | None = None,
            index_levels: dict | None = None,
            rates: dict | None = None,
            out: pathlib.Path | None = None) -> list[pathlib.Path]:
    out = out or settings.out_dir()
    written: list[pathlib.Path] = []
    gated_documents: list[gatedmod.Document] = []
    as_of = market.as_of
    sp500_members, sp500_on = sp500 if sp500 else (set(), None)
    breakout_symbols = result.fresh_breakout_symbols()
    theme_names = classify.theme_names()

    # Which option books stay public. Decided once, here, because gamma is
    # published in two places — the board and each stock page — and the two
    # disagreeing is precisely how a paywall comes to leak: gating the ranking
    # while publishing every row it ranks gives the whole thing away to anyone
    # willing to fetch a few hundred files.
    gamma_free = gatedmod.free_symbols(gamma)
    gamma_public = {symbol: payload for symbol, payload in (gamma or {}).items()
                    if symbol in gamma_free}
    gamma_locked = {symbol for symbol, payload in (gamma or {}).items()
                    if symbol not in gamma_free and payload and payload.get("levels")}
    # The cone is volatility, which the High IV page already publishes in
    # full, not the option book: public on every stock page that has one.
    cones = {symbol: {"spot": payload.get("spot"), "as_of": payload.get("as_of"),
                      "stale": bool(payload.get("stale")), "points": payload["cone"]}
             for symbol, payload in (gamma or {}).items()
             if payload and payload.get("cone")}

    # The day's option volume, split the same way and for the same reason:
    # the first few rows of the ranking are public in full, on the board and
    # on their own stock pages, and every other company's is not, in both
    # places. Ranked once, here, so the two cannot disagree.
    from catalysts import optvol as optvolmod
    volume_board = optvolmod.board(options_volume)
    for row in volume_board:
        ref = market.refs.get(row["symbol"])
        row["name"] = ref.name if ref else row["symbol"]
        row["market_cap"] = market.caps.get(row["symbol"])
    volume_free = gatedmod.free_volume_symbols(volume_board)
    volume_public = {symbol: payload for symbol, payload in (options_volume or {}).items()
                     if symbol in volume_free}
    volume_locked = {symbol for symbol, payload in (options_volume or {}).items()
                     if symbol not in volume_free and payload}

    # Analyst estimates: the buy/hold/sell split is free, the targets and the
    # estimates are not. No price target appears in the free half, not even the
    # consensus — this panel's own argument is that a middle number without its
    # spread is worse than no number, and a free tier showing exactly that
    # would be publishing the thing the page spends a paragraph warning about.
    gated_documents.extend(gatedmod.forecast_documents(forecasts, as_of))
    forecast_locked = {symbol for symbol, payload in (forecasts or {}).items()
                       if payload}
    forecast_public = {symbol: gatedmod.free_forecast(payload)
                       for symbol, payload in (forecasts or {}).items()}
    forecast_public = {symbol: payload for symbol, payload
                       in forecast_public.items() if payload}

    # How each company has moved on its reports: the average is free, the
    # dated reports are not. Same shape as the forecast split above.
    gated_documents.extend(gatedmod.earnings_move_documents(earnings_moves, as_of))
    moves_locked = {symbol for symbol, payload in (earnings_moves or {}).items()
                    if payload}
    moves_public = {symbol: gatedmod.free_earnings_moves(payload)
                    for symbol, payload in (earnings_moves or {}).items()
                    if payload}

    # ---- CFTC positioning ---------------------------------------------
    #
    # From the Market Desk, weekly. Written only when the desk has supplied a
    # table: a page reading "no positioning" because a feed has not caught up
    # is better than an empty file that looks like a quiet week.
    public_positioning = gatedmod.free_positioning(positioning)
    if public_positioning:
        gated_documents.extend(gatedmod.positioning_documents(positioning, as_of))
        written.append(_write(out / "market" / "positioning.json", {
            **public_positioning,
            "count": len(positioning["markets"]),
            "gated": True,
        }))

    # ---- Market Desk: holders, priced earnings moves, market context ----
    #
    # Holders: how many tracked funds hold a name is free; which ones is not,
    # split exactly like the earnings moves above.
    holder_rows = {symbol.upper(): payload for symbol, payload
                   in ((holders or {}).get("by_ticker") or {}).items()}
    holder_meta = {"period": (holders or {}).get("period"),
                   "counted": (holders or {}).get("counted")}
    gated_documents.extend(gatedmod.holder_documents(
        {s: {**p, **holder_meta} for s, p in holder_rows.items()
         if s in set(market.universe)}, as_of))
    holders_public = {symbol: {**gatedmod.free_holders(payload), **holder_meta}
                      for symbol, payload in holder_rows.items()}
    # The same table turned round, for Stocks › Flows › Hedge funds: across
    # stocks and fund by fund. Sampled for the public tree like the rest.
    funds_whole = funds_mod.build(
        holders, {s: r.name for s, r in market.refs.items()}, set(market.universe))
    if funds_whole:
        funds_public, _ = gatedmod.split_funds(funds_whole)
        written.append(_write(out / "market" / "funds.json", funds_public))
        gated_documents.append(gatedmod.Document(gatedmod.FUNDS_DOC, funds_whole, as_of))

    # Priced moves: the latest read per name, upcoming first. A settled read
    # is kept beside it so a page can say whether the last priced move held.
    #
    # Each read is marked stale when it is older than it should be. A coming
    # report is re-read every night, so its read should be a session or two
    # behind this edition; a settled one was last read the night before the
    # print. The week the desk's chains went dark it kept sending the last
    # read it had, and a move "priced" eight days before the report went out
    # as tonight's.
    priced_next: dict[str, dict] = {}
    priced_last: dict[str, dict] = {}
    upcoming_rows = [{**row, "stale": _read_is_stale(row.get("d"), as_of)}
                     for row in (earnings_iv or {}).get("upcoming") or []]
    settled_rows = [{**row, "stale": _read_is_stale(row.get("d"), row.get("report_date"))}
                    for row in (earnings_iv or {}).get("settled") or []]
    for row in upcoming_rows:
        symbol = str(row.get("ticker") or "").upper()
        if symbol and row.get("implied_pct") and symbol not in priced_next:
            priced_next[symbol] = {k: row.get(k) for k in
                                   ("report_date", "hour", "expiry", "implied_pct",
                                    "d", "stale")}
    for row in settled_rows:
        symbol = str(row.get("ticker") or "").upper()
        if symbol and row.get("implied_pct") and symbol not in priced_last:
            priced_last[symbol] = {k: row.get(k) for k in
                                   ("report_date", "implied_pct", "realised_pct",
                                    "inside", "d", "stale")}

    # Put/call and the desk's regime label, and the running record of how
    # often the options market's priced earnings move has held. Free: market
    # level, and the record is the honest half of the priced-move feature.
    if market_context or (earnings_iv or {}).get("tally") or volatility:
        written.append(_write(out / "market" / "context.json", {
            "as_of": as_of.isoformat(),
            "put_call": (market_context or {}).get("put_call"),
            "regime": (market_context or {}).get("regime"),
            # The VIX against its three-month version, read by this site from
            # Yahoo, with the day it is of. Not the desk's: its own source.
            "volatility": volatility,
            "earnings_priced": ({**earnings_iv["tally"],
                                 "as_of": earnings_iv.get("as_of")}
                                if (earnings_iv or {}).get("tally") else None),
            # Scheduled macro releases inside a five-session hold taken
            # tonight. Often empty, and empty is an answer.
            "events_crossing": (desk_extras or {}).get("events_crossing") or [],
            "source": "Market Desk",
        }))

    # ---- Market Desk: dealer gamma for the index and sectors, squeeze ----
    #
    # Both arrive in the desk's file and were dropped at the door. Free:
    # market level, and the squeeze read is FINRA's public short volume.
    desk_gamma = (desk_extras or {}).get("gamma") or None
    if desk_gamma:
        read_on = desk_gamma.get("d")
        written.append(_write(out / "market" / "dealer_gamma.json", {
            "as_of": as_of.isoformat(),
            "read_on": read_on,
            "stale": _read_is_stale(read_on, as_of),
            "index": desk_gamma.get("index") or [],
            "sectors": desk_gamma.get("sectors") or [],
            "source": "Market Desk",
        }))
    squeeze_by_symbol = {s.upper(): row for s, row in
                         ((desk_extras or {}).get("squeeze") or {}).items()}
    short_by_symbol = {s.upper(): row for s, row in
                       ((desk_extras or {}).get("short_interest") or {}).items()}
    # From desk schema 1.8: the options read and the day's short volume, per
    # name, each with the night it is from. A name absent from either was
    # not read; it is never shown as zero.
    options_block = (desk_extras or {}).get("options_read") or {}
    options_by_symbol = {
        s.upper(): {**row, "d": options_block.get("d"),
                    "stale": _read_is_stale(options_block.get("d"), as_of)}
        for s, row in (options_block.get("by_ticker") or {}).items()
        if isinstance(row, dict)}
    volume_block = (desk_extras or {}).get("short_volume") or {}
    short_volume_by_symbol = {}
    for s, row in (volume_block.get("by_ticker") or {}).items():
        if isinstance(row, (list, tuple)) and len(row) >= 3 and row[0] is not None:
            short_volume_by_symbol[s.upper()] = {
                "ratio": row[0], "ratio_20d": row[1], "sessions": row[2],
                "d": volume_block.get("d")}
    # From desk schema 1.9: the sentence the desk's brief leads each ranked
    # name with, dated by the run it came in, and the gap fade watch.
    desk_night = (desk_run or {}).get("as_of")
    story_by_symbol = {
        s.upper(): {"text": line, "d": desk_night,
                    "stale": _read_is_stale(desk_night, as_of)}
        for s, line in ((desk_extras or {}).get("stories") or {}).items()
        if isinstance(line, str) and line}
    fade = (desk_extras or {}).get("gap_fade")
    if fade:
        def fade_rows(side: str) -> list[dict]:
            return [{**row,
                     "name": (market.refs[row["ticker"]].name
                              if row["ticker"] in market.refs else row["ticker"]),
                     "in_universe": row["ticker"] in market.refs}
                    for row in fade.get(side) or []]
        written.append(_write(out / "market" / "gap_fade.json", {
            "as_of": as_of.isoformat(),
            "read_on": fade.get("d"),
            "stale": _read_is_stale(fade.get("d"), as_of),
            "up": fade_rows("up"), "down": fade_rows("down"),
            "n_up": fade.get("n_up"), "n_down": fade.get("n_down"),
            "floor": fade.get("floor"),
            "record": fade.get("record") or {},
            "source": "Market Desk",
        }))
    if squeeze_by_symbol:
        squeeze_rows = [{"symbol": symbol,
                         "name": (market.refs[symbol].name
                                  if symbol in market.refs else symbol),
                         "in_universe": symbol in market.refs,
                         **row,
                         "short_interest": short_by_symbol.get(symbol)}
                        for symbol, row in squeeze_by_symbol.items()]
        squeeze_rows.sort(key=lambda r: (-(r.get("met") or 0),
                                         -(r.get("short_ratio") or 0.0), r["symbol"]))
        written.append(_write(out / "market" / "squeeze.json", {
            "as_of": as_of.isoformat(),
            "count": len(squeeze_rows),
            "rows": squeeze_rows,
            "source": "Market Desk",
        }))

    # ---- earnings: priced against realised, and the reads -------------
    # The Market page's Earnings tab, in Market Desk's shape: this week's
    # reporters with the move the chain prices beside their usual move, the
    # settled prints and the tally, then a read of every recent reporter's
    # filed quarter. The reads are newest first and the page shows the first
    # READS_SHOWN in full; the rest are listed by name and open on the
    # stock's own page, which carries the same card.
    reads = earnings_reads or []
    # Each reporter's record against the estimate rides on its read, for
    # the Earnings page as well as the stock page.
    for r in reads:
        r["eps_record"] = (eps_records or {}).get(r["symbol"])
    reads_by_symbol = {r["symbol"]: r for r in reads}
    for r in reads:
        ref = market.refs.get(r["symbol"])
        r["name"] = ref.name if ref else r["symbol"]
    written.append(_write(out / "market" / "earnings.json", {
        "as_of": as_of.isoformat(),
        "priced": ({"as_of": earnings_iv.get("as_of"),
                    "upcoming": upcoming_rows,
                    "settled": settled_rows,
                    "tally": earnings_iv.get("tally") or {},
                    "rich": EARNINGS_RICH}
                   if earnings_iv else None),
        "reads": reads[:READS_SHOWN],
        "more": [{"symbol": r["symbol"], "name": r["name"],
                  "report_date": r["report_date"],
                  "growth": r["verdict"]["growth"], "proof": r["verdict"]["proof"]}
                 for r in reads[READS_SHOWN:]],
        "read_days": earnings_read.READ_DAYS,
    }))

    # ---- strength radar and leadership layers --------------------------
    # Both read the bars already loaded: the radar the group funds against
    # SPY, the layers every stock against its own industry. Each stock's
    # layer also rides on its page and on every screen row it appears in.
    layers = leadership_mod.compute(market)
    layer_of = layers["stocks"]
    radar_payload = radar_mod.compute(market)
    if radar_payload:
        written.append(_write(out / "market" / "radar.json", radar_payload))
    written.append(_write(out / "market" / "leadership.json", layers["summary"]))

    # ---- indexes and ETFs ----------------------------------------------
    # The hand-picked funds of config/etfs.yaml, from bars loaded beside the
    # universe, and the indexes themselves where Yahoo answered tonight. A page
    # of their own: nothing here touches a screen or a stock's rating.
    # The Treasury curve, as fetched. Written even when it did not arrive, so
    # the Macro page can say why there is no curve rather than show last
    # night's under tonight's date.
    if rates is not None:
        written.append(_write(out / "market" / "rates.json", rates))
    etf_result = etfs_mod.compute(market)
    if etf_result:
        etf_board, etf_files = etf_result
        etf_board, fund_screens = gatedmod.split_fund_screens(etf_board, as_of)
        gated_documents.append(fund_screens)
        etf_board["indexes"] = index_levels or {"as_of": as_of.isoformat(), "rows": [],
                                                "available": 0}
        written.append(_write(out / "market" / "etfs.json", etf_board))
        for symbol, payload in etf_files.items():
            fund_public, fund_paid = gatedmod.split_fund(payload, as_of)
            if fund_paid is not None:
                gated_documents.append(fund_paid)
            written.append(_write(out / "etfs" / f"{symbol}.json", fund_public))

    # What has been filed about each company lately, as short signals a setup
    # row carries beside it: insiders buying, a buyback, a red flag, the
    # company selling stock. Worked out before the screens so each row has its
    # own; the Filings page below is built from the same events.
    filing_signals: dict[str, list[dict]] = {}
    if filings is not None:
        from publish import filings as filings_signal_mod
        filing_signals = filings_signal_mod.signals_by_symbol(
            filings, {s: r.name for s, r in market.refs.items()}, set(market.universe), as_of,
            listed={s: r.list_date for s, r in market.refs.items() if r.list_date},
            insiders=insider_window,
            buybacks=(buybacks or {}).get("events") if buybacks else None,
            ipos=ipo_deals)

    # ---- screens ------------------------------------------------------
    screen_files: dict[str, dict] = {}
    for key, setups in result.screens.items():
        spec = param_module.SCREENS[key]
        # Market cap on every row, so a screen can be sorted by size. Null
        # where the share count is unknown (the heavily traded names kept
        # without one), which sorts last rather than as zero.
        # And the stock's leadership layer, and how many nights running it has
        # been on this screen.
        on_screen = result.nights.get(key, {})
        grouped = {stage: [{**s.to_json(), "market_cap": market.caps.get(s.symbol),
                            # Present only once the list is on file, so a
                            # filter cannot empty a screen on a night it is not.
                            **({"sp500": s.symbol in sp500_members}
                               if sp500_members else {}),
                            "layer": (layer_of.get(s.symbol) or {}).get("layer"),
                            "nights": on_screen.get(s.symbol),
                            **({"signals": filing_signals[s.symbol]}
                               if filing_signals.get(s.symbol) else {})}
                           for s in setups if s.stage == stage]
                   for stage in stages.ORDER}
        screen_files[key] = {
            "screen": key,
            "name": spec.name,
            "description": spec.description,
            "as_of": as_of.isoformat(),
            "total": len(setups),
            "stage_counts": {stage: len(rows) for stage, rows in grouped.items()},
            # Per screen, not global: a screen that reads downward says
            # "Fresh breakdowns" and "Falling" where the others say "Fresh
            # breakouts" and "Climbing". Same stage keys underneath, so every
            # count and filter on the site keeps working.
            "direction": detectors.direction_of(key),
            # Whether the follow-through page has anything to say about this
            # screen. It replays history through the base engine, which cannot
            # reconstruct a fitted trendline, so the shape screens are absent
            # from it and must not link to it.
            "has_followthrough": key in param_module.FOLLOWTHROUGH_KEYS,
            # A screen may name the four stages in its own words: the reclaim's
            # first bucket is names under a level, not bases forming.
            "stage_labels": (spec.stage_labels
                             or stages.labels_for(detectors.direction_of(key))),
            "stage_help": ({stage: text.replace("{year}", str(as_of.year))
                            for stage, text in spec.stage_help.items()}
                           if spec.stage_help
                           else stages.help_for(detectors.direction_of(key), as_of.year)),
            "setups": grouped,
        }

    # Five names per stage, and none at all of the forming stage. Forming is the
    # list of bases before they break, which is the only stage where knowing
    # early is worth anything; the other three describe something that already
    # happened, so a sample of them shows what the site does without being it.
    # Every stage keeps its true count regardless, because a paywall that will
    # not say what it is withholding is asking to be paid on trust.
    public_screens, screen_gated = gatedmod.screen_documents(screen_files, as_of)
    gated_documents.extend(screen_gated)

    # Every forming base on every screen, in one list. Subscribers get the
    # names; the public file is the counts, because forming is the stage the
    # free tier sees none of on the screens themselves. Not under screens/:
    # everything that globs that directory reads each file as a screen.
    forming = gatedmod.forming_rollup(screen_files, as_of)
    gated_documents.append(gatedmod.Document(gatedmod.FORMING_DOC, forming, as_of))
    written.append(_write(out / "forming" / "summary.json",
                          gatedmod.free_forming(forming)))
    for key, payload in public_screens.items():
        written.append(_write(out / "screens" / f"{key}.json", payload))

    # ---- breakouts by session ----------------------------------------
    # Long screens only: this file is read as "what broke out today" by the
    # home page and the market pages, and a bear flag's fresh bucket is the
    # opposite event.
    fresh = [s for s in result.all_setups()
             if s.stage == stages.FRESH and s.direction != stages.SHORT]
    seen: dict[str, dict] = {}
    for setup in sorted(fresh, key=lambda s: -(s.breakout_metrics.get(
            "breakout_day_gain_pct") or 0)):
        seen.setdefault(setup.symbol, setup.to_json())
    # The strongest few by RS are public, with the true count; the whole
    # session is the subscriber's. The gated row is dated by its session and
    # kept (gated.KEEP_DAYS), so a subscriber can still page back.
    feed_public, feed_whole = gatedmod.split_breakouts({
        "date": as_of.isoformat(),
        "count": len(seen),
        "metric_set": ["breakout_day_gain_pct", "one_day_gain_pct", "now_vs_pivot_pct",
                       "breakout_volume_multiple", "close_in_range", "rs_rating",
                       "price_vs_50ma_pct"],
        "setups": list(seen.values()),
    })
    written.append(_write(out / "breakouts" / f"{as_of.isoformat()}.json", feed_public))
    gated_documents.append(gatedmod.Document(
        f"breakouts/{as_of.isoformat()}.json", feed_whole, as_of))
    _retain_breakouts(out / "breakouts")

    # What a free reader can see on a screen page, plus what the public half
    # of the day's breakouts feed names. The feed draws the same cards, so a
    # name on it is public no matter which screen's tab ran out of room — and
    # the aggregates below must not withhold what the home page is already
    # showing. Computed here, after both are built, because the search index
    # and the group pages are written further down and both read it.
    screen_free_symbols = (gatedmod.free_symbols_on_screens(screen_files)
                           | {row["symbol"] for row in feed_public["setups"]})
    # What changed on each screen. Written after the free set is known: it
    # names only what the public pages show, and counts the rest.
    written.append(_write(out / "screens" / "diff.json",
                          gatedmod.free_diff(diff_payload, screen_free_symbols)))
    written.append(_write(out / "breakouts" / "index.json", {
        "dates": sorted(p.stem for p in (out / "breakouts").glob("*.json")
                        if _is_session_file(p))[::-1]}))

    # ---- market-wide --------------------------------------------------
    breadth_payload = breadth.compute(market)
    written.append(_write(out / "breadth.json", breadth_payload))
    # Every ranked stock as one tick, strongest first, coloured by trend.
    strip = breadth.barcode(market, bundle.now)
    if strip:
        written.append(_write(out / "market" / "barcode.json", strip))
    written.append(_write(out / "rotation.json",
                          rotation.compute(market, bundle, breakout_symbols)))
    written.append(_write(out / "treemap.json",
                          treemap.compute(market, bundle, breakout_symbols)))

    industries = groups.aggregate(market, bundle, "industry", breakout_symbols)
    themes = groups.aggregate(market, bundle, "theme", breakout_symbols)
    written.append(_write(out / "sectors.json", {
        "as_of": as_of.isoformat(),
        "strongest": industries[:12],
        "weakest": list(reversed(industries[-12:])),
        "themes_strongest": themes[:12],
        "themes_weakest": list(reversed(themes[-12:])),
        "heating_cooling": rotation.heating_cooling(industries),
        "themes_heating_cooling": rotation.heating_cooling(themes),
        "sector_etfs": rs.etf_ratings(market),
    }))

    # Recent headlines across every name the site follows, deduplicated from
    # the per-symbol map the catalysts stage already filled. No extra fetch:
    # the news endpoint is queried market-wide once a night regardless.
    written.append(_write(out / "news.json", {
        "as_of": as_of.isoformat(),
        "articles": _news_articles(newsmod.market_wide(news or {}), market, result),
        # The largest companies by value, which the hourly headline run needs
        # to mark an article "prominent" the way this one does.
        "prominent_tickers": sorted(
            s for s, _ in sorted(market.caps.items(),
                                 key=lambda kv: -(kv[1] or 0.0))[:NEWS_LARGE_CAP_RANK]),
    }))

    # Broad-market indexes and the regime check, for the home page. Both are
    # read straight off bars already in the database, so this adds no requests.
    written.append(_write(out / "indexes.json", {
        "as_of": as_of.isoformat(),
        "benchmark": market.benchmark,
        "regime": index_rows.regime(market),
        "rows": index_rows.rows(market),
        # What the indexes disagree about at a 20-session extreme, as one
        # sentence, or null when they agree. Says who disagrees, not who is right.
        "divergence": index_rows.divergence_for(market),
    }))

    setups_by_symbol: dict[str, list] = {}
    for setup in result.all_setups():
        setups_by_symbol.setdefault(setup.symbol, []).append(setup)

    for row in industries:
        written.append(_write(out / "industries" / f"{row['slug']}.json",
                              _group_payload(row, setups_by_symbol, market, bundle,
                                             screen_free_symbols)))
    for row in themes:
        written.append(_write(out / "themes" / f"{row['slug']}.json",
                              _group_payload(row, setups_by_symbol, market, bundle,
                                             screen_free_symbols)))

    # ---- buybacks -----------------------------------------------------
    # What each company spent on its own stock, the programmes announced and
    # an estimate of when its window to buy is open. The page's lists are
    # sampled for the public tree; each stock's own block goes with its paid
    # half below.
    buyback_blocks: dict[str, dict] = {}
    coming: dict[str, str | None] = {}
    if buybacks is not None:
        from publish import buybacks as buybacks_mod
        for symbol in market.universe:
            nxt = calendar.next_earnings(symbol)
            coming[symbol] = nxt.date.isoformat() if nxt else None
        buybacks_whole, buyback_blocks = buybacks_mod.build(
            buybacks.get("facts") or {}, buybacks.get("events") or [], market.caps,
            {s: r.name for s, r in market.refs.items()}, set(market.universe),
            reported_dates or {}, coming, as_of)
        if buybacks_whole:
            buybacks_public, _ = gatedmod.split_buybacks(buybacks_whole)
            written.append(_write(out / "market" / "buybacks.json", buybacks_public))
            gated_documents.append(
                gatedmod.Document(gatedmod.BUYBACKS_DOC, buybacks_whole, as_of))

    # ---- filings ------------------------------------------------------
    # Red flags, senior changes and restructurings from the last few days'
    # 8-Ks. Sampled for the public tree; each stock's own goes with its paid
    # half below.
    filing_blocks: dict[str, list[dict]] = {}
    if filings is not None:
        from publish import filings as filings_mod
        filings_whole, filing_blocks = filings_mod.build(
            filings, {s: r.name for s, r in market.refs.items()}, set(market.universe), as_of,
            caps=market.caps,
            # For the lock-up list and the cross-reference: when each stock
            # began trading, what its insiders did on the open market in the
            # last month, and the buybacks announced.
            listed={s: r.list_date for s, r in market.refs.items() if r.list_date},
            insiders=insider_window,
            buybacks=(buybacks or {}).get("events") if buybacks else None,
            # Long screens only, and only the stages still being decided: a
            # warning beside a breakdown reads the other way round.
            setups=_setups_by_symbol(result.screens, param_module),
            ipos=ipo_deals)
        if filings_whole:
            # What stocks went on to do after each kind of event. Counts and
            # medians, no names: public in full.
            if filing_record:
                filings_whole["record"] = filing_record
            filings_public, _ = gatedmod.split_filings(filings_whole)
            written.append(_write(out / "market" / "filings.json", filings_public))
            gated_documents.append(
                gatedmod.Document(gatedmod.FILINGS_DOC, filings_whole, as_of))

    # ---- dates the share supply is expected to change ---------------------
    # Lock-ups ending, buyback windows opening and shutting, programmes
    # running out: for the Calendar and each stock's roadmap, as far ahead
    # as they go. Worked out each night from what is kept, so a date a year
    # off needs nothing remembered. The lists they come from are sampled
    # for the public tree, so these are too.
    from publish import supply as supply_mod
    supply_whole, supply_blocks = supply_mod.build(
        (buybacks or {}).get("facts") or {}, buyback_blocks, reported_dates or {}, coming,
        {s: r.list_date for s, r in market.refs.items() if r.list_date}, ipo_deals,
        set(market.universe), as_of, filed=filings or [])
    supply_public, _ = supply_mod.split(supply_whole)
    gated_documents.append(gatedmod.Document(gatedmod.SUPPLY_DOC, supply_whole, as_of))

    # ---- analyst rating changes -----------------------------------------
    # Upgrades, downgrades, new coverage and targets moved, as lists for the
    # Flows page and a block on each stock's own. Somebody else's opinion,
    # attributed and dated (catalysts/analysts.py).
    rating_blocks: dict[str, list] = {}
    if rating_changes is not None:
        from publish import analysts as analysts_page
        ratings_whole, rating_blocks = analysts_page.build(
            rating_changes.get("actions") or [], {s: r.name for s, r in market.refs.items()},
            set(market.universe), as_of,
            {s: market.last_close(s) for s in market.universe},
            rating_changes.get("asked"))
        if ratings_whole:
            ratings_public, _ = gatedmod.split_board(ratings_whole)
            written.append(_write(out / "market" / "analysts.json", ratings_public))
            gated_documents.append(
                gatedmod.Document(gatedmod.ANALYSTS_DOC, ratings_whole, as_of))

    # ---- the watchlist's reading -----------------------------------------
    # After the ratings, which it carries a line of for each stock.
    gated_documents.append(gatedmod.Document(gatedmod.WATCH_DOC, _watch_rows(
        market, calendar, screen_files, filing_signals, buyback_blocks,
        (filings_whole or {}).get("lists", {}).get("lockups", {}).get("rows", [])
        if filings is not None else [], as_of,
        holders={s: {**p, **holder_meta} for s, p in holder_rows.items()},
        ratings=rating_blocks), as_of))

    # ---- stocks -------------------------------------------------------
    bar_limit = int(settings.get("publish.stocks_bars", 180))
    free_pages = gatedmod.free_page_symbols(market.caps)
    xray_bases: dict[str, list] = {}
    whole_pages: list[dict] = []
    for symbol in market.universe:
        # Every name in the universe gets its price history, not only the ones
        # currently on a screen. Search reaches all of them, and a page reached
        # by searching for a company and then showing no chart reads as broken —
        # the stock still has a price, it just has no pivot drawn over it. This
        # was the other way round, and it cost about 27MB to put right.
        limit = bar_limit
        primary_setup = (setups_by_symbol.get(symbol) or [None])[0]
        if primary_setup is not None and primary_setup.base_history:
            xray_bases[symbol] = primary_setup.base_history
        # Levels and options leave the public file for all but a few pages
        # kept whole as the sample; a subscriber's page fetches them.
        stock_whole = (
                              _stock_payload(market, bundle, symbol, setups_by_symbol,
                                             calendar, limit, insiders, news, desk,
                                             gamma_public, forecast_public,
                                             gamma_locked=gamma_locked,
                                             cone=cones.get(symbol),
                                             options_volume=volume_public.get(symbol),
                                             options_volume_locked=symbol in volume_locked,
                                             forecast_locked=forecast_locked,
                                             moves=moves_public,
                                             moves_locked=moves_locked,
                                             holders=holders_public,
                                             holders_locked=set(holder_rows),
                                             priced=(priced_next.get(symbol),
                                                     priced_last.get(symbol)),
                                             sp500=(symbol in sp500_members
                                                    if sp500_members else None),
                                             congress=(None if congress is None else
                                                       congress["by_symbol"].get(symbol, [])),
                                             short_interest=short_by_symbol.get(symbol),
                                             options_read=options_by_symbol.get(symbol),
                                             short_volume=short_volume_by_symbol.get(symbol),
                                             squeeze=squeeze_by_symbol.get(symbol),
                                             desk_story=story_by_symbol.get(symbol),
                                             fundamentals=(fundamentals or {}).get(symbol),
                                             fundamentals_known=symbol in (fundamentals or {}),
                                             dividend=(dividends or {}).get(symbol),
                                             leadership=layer_of.get(symbol),
                                             earnings_read=reads_by_symbol.get(symbol),
                                             eps_record=(eps_records or {}).get(symbol),
                                             buyback=buyback_blocks.get(symbol),
                                             filings=filing_blocks.get(symbol),
                                             rating_changes=rating_blocks.get(symbol),
                                             supply_dates=supply_blocks.get(symbol),
                                             reported=(reported_dates or {}).get(symbol)))
        whole_pages.append({key: stock_whole.get(key) for key in board_mod.READS})
        stock_public, stock_paid = gatedmod.split_stock(stock_whole, free_pages, as_of)
        if stock_paid is not None:
            gated_documents.append(stock_paid)
        written.append(_write(out / "stocks" / f"{symbol}.json", stock_public))

    # ---- at a level tonight -----------------------------------------------
    # The universe read against its own levels, gaps and relative strength
    # line. Sampled for the public tree; the lists whole are the subscriber's,
    # since a stock's levels are.
    board_public, board_whole = gatedmod.split_board(board_mod.build(whole_pages, as_of))
    written.append(_write(out / "market" / "levels.json", board_public))
    gated_documents.append(gatedmod.Document(gatedmod.BOARD_DOC, board_whole, as_of))

    # ---- early leaders and the screener ----------------------------------
    # The early signs (rankings/early.py) and the whole-universe table the
    # Screener page filters in the browser. Neither carries screen membership:
    # the Forming lists are the paid half of the screens.
    early_payload = early_mod.compute(market, bundle, industries, fundamentals,
                                      holder_rows, theme_names)
    # Both are sampled for the public tree and published whole to subscribers:
    # the first few early leaders, and each screener preset's first few rows.
    early_public, early_whole = gatedmod.split_early(early_payload)
    written.append(_write(out / "market" / "early-leaders.json", early_public))
    gated_documents.append(gatedmod.Document(gatedmod.EARLY_DOC, early_whole, as_of))
    screener_public, screener_whole = gatedmod.split_screener(screener_mod.build(
        market, bundle, pretty_industry=classify.pretty_industry, sp500=sp500_members,
        desk=desk, calendar=calendar, early=early_payload,
        fundamentals=fundamentals, dividends=dividends, insiders=insiders,
        buybacks=buyback_blocks if buybacks is not None else None,
        holders=holder_rows, short=short_by_symbol))
    written.append(_write(out / "screener.json", screener_public))
    gated_documents.append(gatedmod.Document(gatedmod.SCREENER_DOC, screener_whole, as_of))

    # One search index, so the web layer never opens two thousand files to
    # answer a keystroke.
    written.append(_write(out / "search.json", {
        "as_of": as_of.isoformat(),
        "rows": [{
            "symbol": symbol,
            "name": market.refs[symbol].name if symbol in market.refs else symbol,
            "industry": classify.pretty_industry(market.industries.get(symbol, "")),
            "rs_rating": bundle.now.get(symbol),
            "themes": market.themes.get(symbol, []),
            # Same reason as the industry pages: this index covers the whole
            # universe, so screen membership for every name is the screen lists
            # with the detail stripped. Search by name and ticker is untouched.
            "on_screen": (sorted({s.screen for s in setups_by_symbol.get(symbol, [])})
                          if symbol in screen_free_symbols else []),
            # A normalised price shape for list rows that have no room for a
            # chart -- the watchlist and search results. Null when the window
            # is too short or dead flat, so the row can say which.
            "spark": spark.shape(market.closes(symbol)),
            "spark_change_pct": spark.change_pct(market.closes(symbol)),
            # The last close and the session's move, so a list of names (the
            # tape's watchlist) can show a price without opening each file.
            **_last_move(market.closes(symbol)),
            # Where it sits against its own industry, so a search result can
            # say so without opening the stock's file.
            "layer": (layer_of.get(symbol) or {}).get("layer"),
        } for symbol in market.universe],
    }))

    # ---- catalysts ----------------------------------------------------
    upcoming = sorted((e for rows in calendar.by_ticker.values() for e in rows
                       if e.date >= as_of), key=lambda e: (e.date, e.ticker))
    written.append(_write(out / "catalysts" / "upcoming.json", {
        "as_of": as_of.isoformat(),
        "count": len(upcoming),
        "owned": sum(1 for e in upcoming if not e.readthrough),
        "readthrough": sum(1 for e in upcoming if e.readthrough),
        "events": [_with_priced(e.to_json(as_of), priced_next) for e in upcoming],
        "type_labels": ev.TYPE_LABELS,
        # Lock-ups and buyback dates: the counts and a first few. The rest
        # is the subscriber's (catalysts/supply.json behind the wall).
        "supply": supply_public,
    }))
    # Handed in from the cache the catalysts stage fills, like news and insiders:
    # publish never reaches the network. The file is written either way, so the
    # page can tell "not switched on" from "nothing scheduled".
    from catalysts import fomc as fomcmod, releases as rel
    release_rows = releases or []
    fomc_status = fomcmod.status(as_of)
    written.append(_write(out / "catalysts" / "releases.json", {
        "as_of": as_of.isoformat(),
        "configured": rel.configured(),
        "count": len(release_rows),
        "source": "Federal Reserve Bank of St. Louis (FRED)",
        "releases": [r.to_json(as_of) for r in release_rows],
        # Hand-kept, so it carries its own expiry — see catalysts/fomc.
        "fomc": {
            **fomc_status,
            "meetings": [m.to_json(as_of) for m in fomcmod.meetings(as_of)],
        },
    }))
    written.append(_write(out / "catalysts" / "high_iv.json", {
        "as_of": as_of.isoformat(),
        "copy": ivmod.COPY,
        "band_labels": ivmod.BAND_LABELS,
        "dots": settings.get("iv.dots", 5),
        "rows": [r.to_json() for r in iv_rows],
    }))

    # ---- seasonals ----------------------------------------------------
    #
    # The benchmark and the sector ETFs, because a month-by-month grid is a
    # market-level reading and these are the eleven slices the rest of the site
    # already ranks. Individual stocks are not here: with under four years of
    # history a single company's "March" is one or two observations, and a grid
    # of those would look like a finding.
    season_symbols = [settings.get("universe.benchmark", "SPY"),
                      *(settings.get("rankings.sector_etfs", []) or [])]
    season_rows = []
    for symbol in season_symbols:
        bars = market.series.get(symbol) or []
        grid = seasonals.build(
            symbol,
            market.refs[symbol].name if symbol in market.refs else symbol,
            bars)
        if grid is not None:
            season_rows.append(grid.to_json())
    # The benchmark's grid stays public; the eleven sector grids are the
    # reading and go behind the wall. Whole grids either way — a year-count
    # matters more here than anywhere else on the site, and half a grid would
    # be worse than none.
    gated_documents.extend(gatedmod.seasonal_documents(season_rows, as_of))
    written.append(_write(out / "market" / "seasonals.json", {
        "as_of": as_of.isoformat(),
        "copy": SEASONAL_COPY,
        "symbols": gatedmod.free_seasonals(season_rows),
        "count": len(season_rows),
        "gated": True,
    }))

    # ---- insider decisions, by day ------------------------------------
    #
    # Open-market buys and sells only. The grants, option exercises and
    # tax-withholding sales are stored and shown on the stock page, where there
    # is room to explain that they happen on a vesting schedule nobody chose.
    # In a scannable grid they would be most of the rows and none of the signal.
    #
    # The dark-pool half of this request has no free, automatic source. FINRA's
    # ATS data is weekly and delayed by weeks, and inventing a "block" from
    # daily bars would be a number with nothing behind it.
    insider_days: dict[str, dict] = {}
    for row in (insider_recent or []):
        day = insider_days.setdefault(row["traded_at"], {
            "date": row["traded_at"], "buys": 0, "sells": 0,
            "buy_value": 0.0, "sell_value": 0.0, "rows": [],
        })
        value = float(row.get("value") or 0.0)
        if row["code"] == "P":
            day["buys"] += 1
            day["buy_value"] += value
        else:
            day["sells"] += 1
            day["sell_value"] += value
        day["rows"].append({
            **row,
            "name": (market.refs[row["symbol"]].name
                     if row["symbol"] in market.refs else row["symbol"]),
        })
    for day in insider_days.values():
        day["buy_value"] = round(day["buy_value"], 2)
        day["sell_value"] = round(day["sell_value"], 2)
        # Biggest first inside a day: a $4m purchase and a $9,000 one are not
        # the same event and the order should not be an accident of filing.
        day["rows"].sort(key=lambda r: -(r.get("value") or 0.0))
    written.append(_write(out / "market" / "insiders.json", {
        "as_of": as_of.isoformat(),
        "copy": INSIDER_COPY,
        "days": sorted(insider_days.values(), key=lambda d: d["date"], reverse=True),
    }))

    # ---- trades by members of the House --------------------------------
    #
    # From the Clerk's periodic transaction reports. Free to every reader
    # and never gated: the statute that makes the reports public allows
    # their use by news media for dissemination to the general public and
    # for no other commercial purpose. Not written at all before the first
    # fetch, so a page can tell "not read yet" from "none".
    if congress is not None:
        from data import congress as congress_mod
        recent_trades = [{**row, "name": (market.refs[row["symbol"]].name
                                          if row["symbol"] in market.refs else row["symbol"])}
                         for row in congress_mod.recent(congress, as_of)]
        written.append(_write(out / "market" / "congress.json", {
            "as_of": as_of.isoformat(),
            "days": congress_mod.RECENT_DAYS,
            "count": len(recent_trades),
            "rows": recent_trades,
            # How many transactions each name has had in the last year.
            "by_ticker": {symbol: len(rows) for symbol, rows
                          in sorted(congress["by_symbol"].items())},
            "filings_read": congress.get("filings_read"),
            "filings_unread": congress.get("filings_unread"),
            "newest_filed": congress.get("newest_filed"),
            "copy": congress_mod.COPY,
            "source": "Clerk of the House",
        }))

    # ---- relative volume, across the whole universe -------------------
    #
    # Not limited to names on a screen. "Which stocks are unusually active
    # today" is a question about the market, and answering it from the ~800
    # names that happen to be in a base would answer a different one.
    volume_rows = []
    for symbol in market.universe:
        bars = market.series.get(symbol) or []
        if len(bars) < 30:
            continue
        rvol = detectors.relative_volume(bars)
        if rvol is None:
            continue
        last, prev = bars[-1], bars[-2]
        volume_rows.append({
            "symbol": symbol,
            "name": (market.refs[symbol].name if symbol in market.refs else symbol),
            "industry": classify.pretty_industry(
                market.industries.get(symbol, "Unclassified")),
            "rvol": round(rvol, 2),
            "volume": last.volume,
            "close": round(last.close, 2),
            "change_pct": (round(100.0 * (last.close / prev.close - 1.0), 2)
                           if prev.close else None),
            "close_in_range": round(flagsmod.close_in_range(last), 2),
            "market_cap": market.caps.get(symbol),
            "rs_rating": bundle.now.get(symbol),
        })
    volume_rows.sort(key=lambda row: -row["rvol"])
    written.append(_write(out / "market" / "volume.json", {
        "as_of": as_of.isoformat(),
        "count": len(volume_rows),
        "bands": VOLUME_BANDS,
        "copy": VOLUME_COPY,
        "rows": volume_rows[:VOLUME_LEADERBOARD],
    }))

    # ---- gamma, where the option book is deepest ----------------------
    #
    # Ranked by open interest rather than by the size of the gamma number.
    # Dollar gamma scales with price and with contract count, so ranking on it
    # would mostly sort the list by share price and put every expensive stock
    # at the top regardless of how many contracts were actually open. Open
    # interest is the thing being asked for — where the option book is deep.
    gamma_rows = []
    for symbol, payload in (gamma or {}).items():
        if not payload or not payload.get("levels"):
            continue
        levels = payload["levels"]
        peak = max(levels, key=lambda level: level["concentration"])
        gamma_rows.append({
            "symbol": symbol,
            "name": (market.refs[symbol].name if symbol in market.refs else symbol),
            "market_cap": market.caps.get(symbol),
            "spot": payload["spot"],
            "open_interest": payload["open_interest"],
            "expiries": payload["expiries"],
            "total_concentration": payload["total_concentration"],
            "total_net": payload["total_net"],
            "flip": payload["flip"],
            "stale": payload.get("stale", False),
            "book": payload.get("book"),
            # The single strike carrying the most gamma, and where it sits
            # relative to spot. That pair is the whole reading at a glance.
            "peak_strike": peak["strike"],
            "peak_concentration": peak["concentration"],
            "peak_vs_spot_pct": (round(100.0 * (peak["strike"] / payload["spot"] - 1.0), 2)
                                 if payload["spot"] else None),
            "levels": levels,
        })
    gamma_rows.sort(key=lambda row: (-(row["open_interest"] or 0), row["symbol"]))
    board = gamma_rows[:GAMMA_LEADERBOARD]

    # The whole board goes behind the wall; the deepest few books also stay
    # public, in full. A subscriber renders the page from the gated document
    # alone rather than stitching a public head onto a private tail, which
    # would let the two halves come from different runs.
    gated_documents.extend(gatedmod.gamma_documents(board, gamma, gamma_free, as_of,
                                                    total=len(gamma_rows)))

    written.append(_write(out / "market" / "gamma.json", {
        "as_of": as_of.isoformat(),
        # The real total, not the number of rows below it. Saying how much is
        # being withheld is the honest version of a paywall, and the page needs
        # the figure to say it.
        "count": len(gamma_rows),
        # How many of them were built from the shorter book, so the page can
        # say so once at the top as well as on each row.
        "partial_rows": sum(1 for row in gamma_rows if row.get("book") == "partial"),
        "rows": [row for row in board if row["symbol"] in gamma_free],
        "gated": True,
        "free_rows": gatedmod.FREE_GAMMA_ROWS,
        "board_rows": len(board),
        "copy": GAMMA_COPY,
    }))

    # ---- option volume, where the day's trading was large ---------------
    #
    # The board was ranked at the top, where the free set was decided. The
    # whole of it goes behind the wall and the first few rows also stay
    # public, as with gamma, so a subscriber renders from one document.
    if options_volume is not None:
        volume_rows = volume_board[:optvolmod.BOARD_ROWS]
        gated_documents.extend(gatedmod.options_volume_documents(
            volume_rows, options_volume, volume_free, as_of, total=len(volume_board)))
        written.append(_write(out / "market" / "options_volume.json", {
            "as_of": as_of.isoformat(),
            # Every name that cleared the floor, and every name read at all.
            "count": len(volume_board),
            "read": len(options_volume),
            "rows": [row for row in volume_rows if row["symbol"] in volume_free],
            "gated": True,
            "free_rows": gatedmod.FREE_VOLUME_ROWS,
            "board_rows": len(volume_rows),
            "thresholds": {"board_min_volume": optvolmod.BOARD_MIN_VOLUME,
                           "unusual_multiple": optvolmod.UNUSUAL_MULTIPLE,
                           "unusual_min_volume": optvolmod.UNUSUAL_MIN_VOLUME},
            "copy": optvolmod.COPY,
        }))

    # ---- learn --------------------------------------------------------
    for key, spec in param_module.SCREENS.items():
        written.append(_write(out / "learn" / f"{key}.json", {
            "screen": key,
            "name": spec.name,
            "shape": spec.shape,
            "description": spec.description,
            "concepts": [c.__dict__ for c in spec.concepts],
            "funnel": param_module.funnel_steps(key),
            "funnel_preface": "Every number below is a dial you can move in Filters.",
            "params": [p.to_json() for p in spec.params],
            "trade_steps": TRADE_STEPS,
            "trade_steps_preface": TRADE_STEPS_PREFACE,
        }))

    # ---- backtest presets ---------------------------------------------
    written.append(_write(out / "backtest" / "options.json", {
        "options": OPTIONS,
        "defaults": BacktestSettings.defaults().to_json(),
        "years": sorted({d.year for d in market.calendar}),
    }))
    # The result stays free; the trade list and the year-by-year breakdown are
    # the work behind it and do not. Every caveat travels with the free half —
    # provisional, survivorship, the notes — because a result shown without
    # them would be a better-looking lie than the one this site set out to tell.
    public_backtests, backtest_gated = gatedmod.backtest_documents(backtests, as_of)
    gated_documents.extend(backtest_gated)
    for key, payload in public_backtests.items():
        written.append(_write(out / "backtest" / "presets" / f"{key}.json", payload))
    if backtests:
        # The settings of every preset, not just its hash. A custom run on a host
        # without Python has to know whether the combination it was asked for has
        # already been computed, and it cannot recompute this hash to find out —
        # that would be a second implementation of the key, in another language,
        # free to drift. Matching on the settings themselves cannot drift.
        written.append(_write(out / "backtest" / "presets" / "index.json",
                              {"default_by_screen": {
                                  s: BacktestSettings.parse({"screen": s}).hash()
                                  for s in param_module.BASE_SCREEN_KEYS},
                               "as_of": market.as_of.isoformat() if market.as_of else None,
                               "presets": {key: payload.get("settings", {})
                                           for key, payload in backtests.items()}}))

    # ---- what happened to the breakouts we showed ---------------------
    if follow:
        written.append(_write(out / "breakouts" / "followthrough.json", follow))

    # ---- the record: one scoreboard, and which screens are on watch ----
    # Counted from the follow-through above and nothing else, so the two
    # cannot disagree. Every screen gets a row, including the ones whose
    # past cannot be rebuilt, which say so. Aggregate and public: counts
    # and rates, never a name.
    from publish import record as record_mod       # noqa: PLC0415
    written.append(_write(out / "market" / "record.json", record_mod.build(
        follow,
        [(key, spec.name) for key, spec in param_module.SCREENS.items()],
        replayable=set(param_module.BASE_SCREEN_KEYS))))

    # ---- the research ledger: every question tested, failures kept -----
    # The file in the repository is the source of truth; this checks it and
    # copies it. A ledger that does not validate is a broken build here,
    # where someone will see it, and not a blank page later.
    from publish import ledger as ledger_mod       # noqa: PLC0415
    written.append(_write(out / "research" / "ledger.json",
                          {"as_of": as_of.isoformat(), **ledger_mod.load()}))

    # ---- meta ---------------------------------------------------------
    provider = settings.get("data.provider", "polygon")
    meta = {
        "version": VERSION,
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "as_of": as_of.isoformat(),
        "provider": provider,
        "data_source": "synthetic_demo" if provider == "synthetic" else "live",
        "data_source_note": (
            "Prices on this build are a deterministic fixture, not real market data. "
            "Tickers and company names are invented." if provider == "synthetic" else ""),
        "universe_count": len(market.universe),
        # Heavily traded names that fell out of the universe because no share
        # count came back for them — our failure to read one, not a fact about
        # the company. Carried here so the nightly's own summary can shout
        # about it: Meta, Alphabet and Berkshire all went missing this way and
        # the only trace was a stage count dropping by four out of two
        # thousand, which nobody can see.
        "lost_leaders": list(lost_leaders or []),
        # Why each one was lost. The list alone told somebody to go and look;
        # this tells them whether looking is worth it, because "SEC refused us
        # tonight" clears itself and "SEC does not publish this" does not.
        "lost_leader_reasons": dict(lost_leader_reasons or {}),
        "survivorship_safe": bool(settings.get("backtest.survivorship_safe", False)),
        # Which of the desk's scanners worked. An empty signal set means
        # nothing at all if the scanner that produces it failed.
        "desk_run": desk_run,
        # What each source did tonight: one row apiece, with a status and a
        # sentence. The colophon page, the log and the nightly's own message
        # all read this list, so a source that fails says so in three places.
        "sources": list(sources or []),
        # The same report for the last three weeks of sessions, statuses and
        # sentences only, so the week's wrap can say how each source did
        # without the database.
        "sources_history": list(sources_history or []),
        # How many of the universe are S&P 500 members and the day the list
        # was fetched; null before the first fetch.
        "sp500": ({"members_in_universe": sum(1 for s in market.universe
                                              if s in sp500_members),
                   "listed": len(sp500_members), "fetched_on": sp500_on}
                  if sp500_members else None),
        # The one hand-kept list on the site, and how much runway it has left.
        # Carried in meta so the nightly's own summary can shout about it: a
        # list that runs out quietly is indistinguishable from a quiet calendar.
        "fomc": {"stale": fomc_status["stale"],
                 "runway_days": fomc_status["runway_days"],
                 "listed": fomc_status["listed"],
                 "message": fomc_status["message"]},
        "benchmark": market.benchmark,
        "market_wide_breakouts": int(next(
            (c["value"] for c in breadth_payload.get("cards", [])
             if c["key"] == "breakouts"), 0)),
        "screens": [{"key": k, "name": param_module.SCREENS[k].name,
                     "total": len(v), "stages": result.counts(k)}
                    for k, v in result.screens.items()],
        "themes": _theme_index(market, theme_names),
        "disclaimer": DISCLAIMER,
    }
    problems = schema.validate(meta)
    meta["schema_valid"] = not problems
    if problems:
        meta["schema_problems"] = problems
    written.append(_write(out / "meta.json", meta))

    # Staged outside out/, which is force-pushed to a public branch whole. The
    # upload happens in the publish command, after this tree has been checked;
    # staging it as files first means a night's gated content can be looked at
    # before it goes anywhere, and re-uploaded without re-running the scan.
    gated_documents.extend(gatedmod.xray_documents(xray_bases, as_of))
    gatedmod.stage(gated_documents)
    return written


def _is_session_file(path: pathlib.Path) -> bool:
    """A dated breakout file, not a neighbour that happens to share the folder.

    Both the index and the retention sweep used to take every *.json in
    breakouts/ except index.json. followthrough.json lives there too, so it was
    listed as a DATE: getBreakoutDates()[0] returned "followthrough", the
    search page read breakouts/followthrough.json looking for setups, found a
    file with none, and showed "Nothing broke out in the last session" on every
    build since follow-through started writing there. It also counted toward
    the retention limit, quietly costing one real session.
    """
    stem = path.stem
    if len(stem) != 10 or stem[4] != "-" or stem[7] != "-":
        return False
    try:
        dt.date.fromisoformat(stem)
    except ValueError:
        return False
    return True


def _retain_breakouts(folder: pathlib.Path) -> None:
    keep = int(settings.get("publish.breakouts_retained", 30))
    files = sorted(p for p in folder.glob("*.json") if _is_session_file(p))
    for path in files[:-keep] if len(files) > keep else []:
        path.unlink()


def _group_payload(row: dict, setups_by_symbol: dict, market: Market,
                   bundle: rs.Bundle,
                   screen_free_symbols: set[str] | None = None) -> dict:
    # An industry page lists its members with which screens they are on and at
    # what stage, which for a few dozen files is the screen lists again in
    # another order. So a name the screen pages withheld is listed here without
    # that pair — it keeps its rating and its sector, which is what the page is
    # for, and gives nothing back that was just held.
    free = screen_free_symbols
    members = []
    for symbol in row["symbols"]:
        rating = bundle.now.get(symbol)
        visible = free is None or symbol in free
        members.append({
            "symbol": symbol,
            "name": market.refs[symbol].name if symbol in market.refs else symbol,
            "rs_rating": rating,
            "rs_change_m1": bundle.change(symbol, "m1"),
            "market_cap": market.caps.get(symbol),
            "industry": market.industries.get(symbol),
            "themes": market.themes.get(symbol, []),
            "screens": (sorted({s.screen for s in setups_by_symbol.get(symbol, [])})
                        if visible else []),
            "stage": (next((s.stage for s in setups_by_symbol.get(symbol, [])), None)
                      if visible else None),
        })
    payload = dict(row)
    payload["members_detail"] = members
    return payload


# How far down the market-cap ranking still counts as a name most readers
# recognise. Not a hardcoded list of tickers: that would need maintaining and
# would be wrong within a quarter.
NEWS_LARGE_CAP_RANK = 25


def _structure_check(market: Market, bundle: rs.Bundle, symbol: str) -> list[dict] | None:
    """Why a stock is on no screen, measured rather than described.

    The page used to say "no base, so no pivot to draw", which is true for some
    of these names and wrong for the rest — plenty have a perfectly good base
    that is two weeks short, or sit 30% under a pivot that is really there.
    Those are different situations and a reader watching the name wants to know
    which one they are in.

    Measured against the VCP defaults, named on the page as the reference,
    because the alternative is running five screens' worth of thresholds and
    printing a matrix nobody reads.
    """
    from patterns import bases                     # noqa: PLC0415

    bars = market.series.get(symbol) or []
    if len(bars) < 30:
        return None
    params = param_module.Params("vcp")
    structure = bases.find(
        bars, int(params.base_lookback_weeks) * 5,
        float(params.swing_threshold_pct),
        min_base_sessions=int(params.min_base_weeks) * 5)

    rows: list[dict] = []

    def add(label: str, met: bool | None, detail: str) -> None:
        rows.append({"label": label, "met": met, "detail": detail})

    if structure is None:
        add("A base has formed", False,
            f"No pause of {params.min_base_weeks} weeks or more inside the last "
            f"{params.base_lookback_weeks} weeks.")
        # The rest cannot be judged without one, and reporting them as failures
        # would be inventing four more verdicts out of one absence.
        add("Long enough to count", None, "Needs a base first.")
        add("Shallow enough", None, "Needs a base first.")
        add("Close to its pivot", None, "Needs a base first.")
    else:
        weeks = structure.weeks
        depth = structure.depth_pct
        close = bars[-1].close
        gap = 100.0 * (close / structure.pivot - 1.0) if structure.pivot else None
        add("A base has formed", True,
            f"{weeks:.1f} weeks, from {structure.low:,.2f} to "
            f"{structure.pivot:,.2f}.")
        add("Long enough to count", weeks >= float(params.min_base_weeks),
            f"{weeks:.1f} weeks against {params.min_base_weeks} needed.")
        add("Shallow enough", depth <= float(params.max_base_depth_pct),
            f"{depth:.1f}% deep against {params.max_base_depth_pct}% allowed.")
        if gap is None:
            add("Close to its pivot", None, "No pivot to measure against.")
        else:
            add("Close to its pivot", gap >= -float(params.max_from_pivot_pct),
                f"{gap:+.1f}% from the pivot; listed down to "
                f"-{params.max_from_pivot_pct}%.")

    rating = bundle.now.get(symbol)
    if isinstance(rating, int):
        add("Relative strength", rating >= int(params.min_rs),
            f"RS {rating} against {params.min_rs} needed.")
    else:
        add("Relative strength", None, "Not ranked yet — too little history.")
    return rows


def _theme_index(market: Market, theme_names: dict[str, str]) -> list[dict]:
    """Every theme, with how many names are in it and how many are holding up.

    Participation is the share of the theme's members trading above their own
    50-day line. It is a blunt measure and a deliberately plain one: "eleven of
    sixteen are above their 50-day" is checkable from the same bars the rest of
    the site uses, where anything cleverer would need a weighting nobody could
    verify from the page.
    """
    from patterns.indicators import sma            # noqa: PLC0415 - as elsewhere here

    closes_by_symbol = market.series
    members: dict[str, list[str]] = {}
    for symbol in market.universe:
        for slug in market.themes.get(symbol, []):
            members.setdefault(slug, []).append(symbol)

    out: list[dict] = []
    for slug, name in sorted(theme_names.items()):
        names = members.get(slug, [])
        above = 0
        judged = 0
        for symbol in names:
            bars = closes_by_symbol.get(symbol) or []
            if len(bars) < 50:
                continue
            line = sma([b.close for b in bars], 50)[-1]
            if not line:
                continue
            judged += 1
            if bars[-1].close > line:
                above += 1
        out.append({
            "slug": slug,
            "name": name,
            "members": len(names),
            # Judged rather than members: a name without fifty sessions has no
            # 50-day line, and counting it as "below" would be a claim about a
            # line that does not exist.
            "judged": judged,
            "above_50ma": above,
            "participation_pct": (round(100.0 * above / judged, 1)
                                  if judged else None),
        })
    return out

def _news_articles(articles: list[dict], market: Market,
                   result: scan.ScanResult) -> list[dict]:
    """Headlines, with the context the site already knows about their tickers.

    Three additions, all of them facts this site holds anyway:

      kind          analysis, a law firm's wire, or the company's own release
      status        per ticker: setting up, broke down, or neither
      prominent     the article names one of the largest companies we track

    None of this ranks or scores the articles. The order stays the order they
    were published, which remains the only ordering here that is a fact.
    """
    live = {stages.FORMING, stages.FRESH, stages.CLIMBING}
    setting_up: set[str] = set()
    failing: set[str] = set()
    for setup in result.all_setups():
        if setup.direction == stages.SHORT:
            # A short setup resolving is a breakdown; it belongs with failing
            # rather than with names that are setting up to rise.
            if setup.stage in live:
                failing.add(setup.symbol)
            continue
        if setup.stage in live:
            setting_up.add(setup.symbol)
        elif setup.stage == stages.PLAYED_OUT:
            failing.add(setup.symbol)
        if "failed_poke" in (setup.flags or []):
            failing.add(setup.symbol)
    # A name doing both is setting up: the live structure is the current state
    # and the played-out one is history.
    failing -= setting_up

    ranked = sorted(market.caps.items(), key=lambda kv: -(kv[1] or 0.0))
    prominent = {symbol for symbol, _ in ranked[:NEWS_LARGE_CAP_RANK]}

    out: list[dict] = []
    for article in articles:
        tickers = article.get("tickers") or []
        out.append({
            **article,
            "kind": newsmod.classify_headline(article.get("title", "")),
            "status": {t: ("setting_up" if t in setting_up
                           else "failing" if t in failing else None)
                       for t in tickers},
            "prominent": any(t in prominent for t in tickers),
        })
    return out

def _with_priced(event: dict, priced: dict[str, dict]) -> dict:
    """An earnings event with the move the options price into it, when the
    desk read that name's chain for this same report."""
    hit = priced.get(str(event.get("ticker") or "").upper())
    if (hit and event.get("type") == "earnings" and not event.get("readthrough")
            and hit.get("report_date") == event.get("date")):
        return {**event, "priced_move_pct": hit.get("implied_pct"),
                "priced_read_on": hit.get("d"),
                "priced_stale": bool(hit.get("stale"))}
    return event


#: How many weekdays old a priced-move read may be before it is called stale.
READ_MAY_TRAIL = 2


def _read_is_stale(read_on, against) -> bool:
    """Whether a desk options read is older than it should be: more than
    READ_MAY_TRAIL weekdays before the date it is held against. Weekdays, not
    sessions, so a holiday reads as one day staler than it is; the margin
    covers it. False when either date is missing or unreadable."""
    try:
        start = dt.date.fromisoformat(str(read_on)[:10])
        end = (against if isinstance(against, dt.date)
               else dt.date.fromisoformat(str(against)[:10]))
    except (TypeError, ValueError):
        return False
    days, day = 0, start
    while day < end:
        day += dt.timedelta(days=1)
        if day.weekday() < 5:
            days += 1
    return days > READ_MAY_TRAIL


def _last_move(closes) -> dict:
    """{"close", "change_pct"} for the last session; change None on one bar."""
    if not closes:
        return {"close": None, "change_pct": None}
    last = closes[-1]
    prior = closes[-2] if len(closes) > 1 else None
    return {"close": round(last, 2),
            "change_pct": round((last / prior - 1) * 100, 2) if prior else None}


def _range_52w(market: Market, symbol: str) -> dict | None:
    """Lowest low and highest high over the last 252 sessions, with the close."""
    bars = [b for b in (market.series.get(symbol) or [])[-252:] if b.close and b.close > 0]
    if len(bars) < 20:
        return None
    return {"low": round(min(b.low or b.close for b in bars), 2),
            "high": round(max(b.high or b.close for b in bars), 2),
            "sessions": len(bars)}


def _dividend_view(dividend: dict | None, market, symbol: str) -> dict | None:
    from data import dividends as dividends_mod
    bars = market.series.get(symbol) or []
    return dividends_mod.view(dividend, bars[-1].close if bars else None)


def _fundamentals_view(payload: dict | None, cap: float | None,
                       latest_read: dict | None = None,
                       symbol: str | None = None) -> dict | None:
    """The filed figures plus the multiples a market cap makes of them.

    A multiple on a loss is not a number anyone should read, so P/E is null
    when earnings are not positive; the margin beside it says the rest.
    """
    if not payload:
        return None
    view = dict(payload)
    # The quarters themselves stay in the cache; the page gets the read of
    # them, which carries the eight quarters it draws.
    # A recent reporter gets the same read as the Earnings page, with its
    # report date and Market Desk's line; anyone else, a read of the latest
    # quarter on file.
    quarters = view.pop("quarters", None)
    view["quarterly"] = latest_read or earnings_read.read(quarters, symbol=symbol)
    revenue, income, fcf = (payload.get("revenue_ttm"), payload.get("net_income_ttm"),
                            payload.get("fcf_ttm"))
    view["price_to_sales"] = round(cap / revenue, 2) if cap and revenue and revenue > 0 else None
    view["price_to_earnings"] = round(cap / income, 2) if cap and income and income > 0 else None
    view["fcf_yield"] = round(100.0 * fcf / cap, 1) if cap and fcf is not None else None
    return view


def _avwap_rows(market: Market, symbol: str, primary, reported: list | None,
                bar_limit: int) -> list[dict]:
    """The anchors this stock has, in the order the page lists them."""
    bars = market.series.get(symbol) or []
    if len(bars) < 2:
        return []
    report = next((day for day in (reported or []) if day <= bars[-1].date), None)
    cleared = None
    if primary is not None and primary.breakout_date:
        cleared = avwap_mod.index_on_or_after(
            bars, dt.date.fromisoformat(primary.breakout_date))
    return avwap_mod.summary(bars, [
        ("earnings", avwap_mod.earnings_session(bars, report) if report else None),
        ("breakout", cleared),
        ("year", avwap_mod.year_session(bars)),
    ], bar_limit)


def _stock_payload(market: Market, bundle: rs.Bundle, symbol: str,
                   setups_by_symbol: dict, calendar: ev.Calendar, bar_limit: int,
                   insiders: dict[str, dict] | None = None,
                   news: dict[str, list[dict]] | None = None,
                   desk: dict[str, list[dict]] | None = None,
                   gamma: dict[str, dict] | None = None,
                   forecasts: dict[str, dict] | None = None,
                   gamma_locked: set[str] | None = None,
                   cone: dict | None = None,
                   options_volume: dict | None = None,
                   options_volume_locked: bool = False,
                   forecast_locked: set[str] | None = None,
                   moves: dict[str, dict] | None = None,
                   moves_locked: set[str] | None = None,
                   holders: dict[str, dict] | None = None,
                   holders_locked: set[str] | None = None,
                   priced: tuple[dict | None, dict | None] = (None, None),
                   sp500: bool | None = None,
                   congress: list | None = None,
                   buyback: dict | None = None,
                   filings: list | None = None,
                   rating_changes: list | None = None,
                   supply_dates: list | None = None,
                   short_interest: dict | None = None,
                   options_read: dict | None = None,
                   short_volume: dict | None = None,
                   squeeze: dict | None = None,
                   desk_story: dict | None = None,
                   fundamentals: dict | None = None,
                   fundamentals_known: bool = False,
                   dividend: dict | None = None,
                   leadership: dict | None = None,
                   earnings_read: dict | None = None,
                   eps_record: dict | None = None,
                   reported: list | None = None) -> dict:
    ref = market.refs.get(symbol)
    setups = setups_by_symbol.get(symbol, [])
    primary = setups[0] if setups else None
    industry = market.industries.get(symbol, "Unclassified")
    themes = market.themes.get(symbol, [])

    def peer_rows(candidates: list[str]) -> list[dict]:
        rows = []
        for peer in candidates:
            if peer == symbol:
                continue
            rating = bundle.now.get(peer)
            rows.append({"symbol": peer,
                         "name": market.refs[peer].name if peer in market.refs else peer,
                         "rs_rating": rating})
        rows.sort(key=lambda r: -(r["rs_rating"] if isinstance(r["rs_rating"], int) else -1))
        return rows[:8]

    same_industry = [s for s in market.universe if market.industries.get(s) == industry]
    same_theme = [s for s in market.universe
                  if set(market.themes.get(s, [])) & set(themes)] if themes else []

    events = calendar.sorted_for(symbol)
    return {
        "symbol": symbol,
        "name": ref.name if ref else symbol,
        "industry": classify.pretty_industry(industry),
        "industry_slug": classify.slugify(industry),
        "themes": themes,
        "list_date": ref.list_date.isoformat() if ref and ref.list_date else None,
        # The latest regular payout and its yield at tonight's close; null
        # for a company that pays none or has not been asked yet.
        "dividend": _dividend_view(dividend, market, symbol),
        "as_of": market.as_of.isoformat(),
        "rs_rating": bundle.now.get(symbol),
        "rs_change_m1": bundle.change(symbol, "m1"),
        "market_cap": market.caps.get(symbol),
        # Whether it is in the S&P 500. Null until the list has been
        # fetched once, which is not the same as false.
        "sp500": sp500,
        # "share_class" when the cap is one class's count times its price: a
        # floor for a multi-class company, labelled on the page.
        "market_cap_basis": ("share_class" if symbol in market.class_caps
                             else "company"),
        # Where it sits against its own industry, and the industry against
        # the S&P 500. A description, not a call.
        "leadership": leadership,
        "quadrant": (primary.quadrant if primary else
                     rotation.quadrant_for(bundle.now.get(symbol)
                                           if isinstance(bundle.now.get(symbol), int) else None,
                                           bundle.change(symbol, "m1"))),
        "bars_format": BAR_FORMAT,
        "bars": _bars_for(market, symbol, bar_limit),
        # The year's range for the header's bar. From the full history, since
        # the bars shipped above stop short of a year.
        "range_52w": _range_52w(market, symbol),
        # Prices tested three or more times in the last 120 sessions, and the
        # nearest either side of the close. Where they sit, not a forecast.
        "levels": levels_mod.summary(market.series.get(symbol) or [], reported),
        # The stock against the S&P 500, one value a bar above, set to 100 at
        # the first; the sessions it closed at a year's high; and what the
        # line is doing tonight (patterns/rsline.py).
        "rs_line": rsline_mod.line(market.series.get(symbol) or [], market.bench_bars(), bar_limit),
        "rs_line_highs": rsline_mod.new_high_marks(market.series.get(symbol) or [],
                                                   market.bench_bars(), bar_limit),
        "rs_line_read": rsline_mod.reading(market.series.get(symbol) or [], market.bench_bars()),
        # The last report it gapped up on, and whether it has held the low of
        # that day since (patterns/gaps.py). Null when it did not gap.
        "earnings_gap": gaps_mod.earnings_gap(market.series.get(symbol) or [], reported),
        # The average price paid since the last report, since the breakout
        # and since the year began, from daily bars. One row an anchor the
        # stock has; the browser draws the line from the bars above.
        "avwap": _avwap_rows(market, symbol, primary, reported, bar_limit),
        # Only the 200. The 9, 21 and 50 need at most fifty prior bars, and the
        # hundred and eighty we ship contain them, so the browser derives those
        # three itself. Publishing all four would add about 11MB to every
        # nightly for three lines that can be worked out from data already here.
        "sma200": _sma_tail(market, symbol, 200, bar_limit),
        "setups": [s.to_json() for s in setups],
        "primary_setup": primary.to_json() if primary else None,
        # The most recent completed base, and a count of how many there are.
        # The rest is fetched by anyone entitled to it. This field used to hold
        # every base in full while the page above it said "account needed" —
        # a gate on the interface with the data lying underneath it.
        "base_history": gatedmod.free_xray(primary.base_history if primary else []),
        "base_history_total": len(primary.base_history) if primary else 0,
        "xray_gated": bool(primary
                           and len(primary.base_history) > gatedmod.FREE_XRAY_BASES),
        "catalyst_roadmap": [e.to_json(market.as_of) for e in events],
        "insiders": (insiders or {}).get(symbol),
        # Trades in this stock by members of the House over the last year,
        # newest first. Null before the reports have ever been read, which
        # is not the same as an empty list.
        "congress": congress,
        # What it has spent on its own stock, the programmes it has announced
        # and whether its window to buy is likely open. Null when its filings
        # show none of that.
        "buyback": buyback,
        # Red flags and senior changes it has filed in the last few months,
        # newest first. Null when there are none.
        "filings": filings,
        # Where open interest concentrates gamma. Absent for any name with
        # no listed options, which is most of the universe, and absent
        # rather than zeroed so the page can tell the two apart.
        #
        # Now three states rather than two, because "we have this and you
        # cannot see it" is a different thing to say than "there is nothing to
        # see", and a page that conflated them would either advertise a
        # subscription over names that have no options or stay silent over
        # names that do. Only the free sample carries a payload here; the rest
        # is fetched from the gated store by anyone entitled to it.
        "gamma": (gamma or {}).get(symbol),
        "gamma_gated": symbol in (gamma_locked or set()),
        # The move the options price by each expiry, drawn as a cone on the
        # chart. Null for a company whose chain was not read or not believed.
        "implied_cone": cone,
        # The day's option trading for the company: contracts, calls against
        # puts, the busiest strikes. Gated like gamma: the payload is here
        # for the free sample only, and `_gated` says one exists behind the
        # wall. Both absent for a name whose chain was not read.
        "options_volume": options_volume,
        "options_volume_gated": options_volume_locked,
        # Analyst price targets and estimates. Somebody else's opinion, not a
        # reading of ours, which is why it is labelled as such on the page.
        # The ratings split only. Targets and estimates are fetched by anyone
        # entitled; the flag says whether there is anything to ask for, because
        # a company nobody covers and a company whose coverage is paid for are
        # different things to tell a reader.
        "forecast": (forecasts or {}).get(symbol),
        "forecast_gated": symbol in (forecast_locked or set()),
        # What analysts changed in the last three months: one firm's action
        # a row, newest first. Null when none is on file. The subscriber's,
        # as the targets are.
        "rating_changes": rating_changes or None,
        # The days its share supply is expected to change: a lock-up ending,
        # its buyback window opening or shutting, a programme running out
        # (publish/supply.py). Null when none is ahead. The subscriber's.
        "supply_dates": supply_dates or None,
        # How far the stock has moved across its recent reports: the average
        # and the count, free. The dated reports are fetched by subscribers.
        "earnings_moves": (moves or {}).get(symbol),
        "earnings_moves_gated": symbol in (moves_locked or set()),
        # The last four reported quarters against the estimate.
        "eps_record": eps_record,
        # Each month's change for every year on file, and how it has run
        # into its past reports (publish/history.py). The subscriber's.
        "history": history_mod.block(market.series.get(symbol) or [], reported, market.as_of),
        # The days it has reported, oldest first, for the marks on its chart.
        "reported": sorted(d.isoformat() if hasattr(d, "isoformat") else str(d)
                           for d in (reported or []))[-16:],
        # The move the options price into the next report, from the Market
        # Desk's chain read, and whether the last priced move held.
        "earnings_priced": priced[0],
        "earnings_priced_last": priced[1],
        # FINRA's short interest, and the desk's squeeze read, for the names
        # the desk flagged or ranked that night. Null for everyone else,
        # which says the desk did not look and not that nobody is short.
        "short_interest": short_interest,
        "squeeze": squeeze,
        # The desk's options read for the name (IV30 and its rank, the move
        # priced to the next monthly, put/call, walls) with the night it was
        # read, and FINRA's short volume on the last session against its
        # twenty-session mean. Null when the desk did not read the name.
        "options_read": options_read,
        "short_volume": short_volume,
        # How many of the desk's tracked funds hold it. Which funds is fetched
        # by subscribers.
        # Absent entirely until the desk has sent a holders table, so a page
        # does not say "no tracked fund holds it" about every company on a
        # night when the feed simply has not arrived.
        **({"holders": holders.get(symbol),
            "holders_gated": symbol in (holders_locked or set())} if holders else {}),
        # Absent until the fundamentals step has asked SEC about the company;
        # null once it has and there was nothing in US GAAP to read.
        **({"fundamentals": _fundamentals_view(fundamentals, market.caps.get(symbol),
                                               earnings_read, symbol)}
           if fundamentals_known else {}),
        # Only for names on no screen: what is and is not in place. A stock
        # already on one has its own card saying the same thing better.
        "structure_check": (None if setups
                            else _structure_check(market, bundle, symbol)),
        "news": (news or {}).get(symbol) or [],
        "desk_signals": (desk or {}).get(symbol) or [],
        # The one sentence the desk's brief led this name with, when its brief
        # ranked it. Null for every other name, which says nothing about it.
        "desk_story": desk_story,
        "peers": {"industry": peer_rows(same_industry), "theme": peer_rows(same_theme)},
    }
