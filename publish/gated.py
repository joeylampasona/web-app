"""What goes behind the paywall, and how it gets there.

Two jobs, kept in one file because they have to agree: deciding which part of
a night's work is free, and putting the rest somewhere the data branch is not.

The rule
--------
For gamma, the free part is the few deepest option books — whole rows, levels
and all — and everything below them is gated. One rule, applied in both places
gamma appears: the board and the individual stock pages.

That last clause is the load-bearing one. An earlier sketch gated the board and
left per-stock gamma public, which reads as a paywall and is not one: the board
is a ranking of the stock pages, so anyone willing to fetch a few hundred files
could rebuild it exactly. Gating the view while publishing its ingredients is
the same fault this site already shipped once, when a page said "account
needed" and the withheld numbers were in the same HTML.

Showing the top few in full rather than showing all of them partially is a
choice about what a sample should be. A truncated row demonstrates the format;
a complete row demonstrates the work. The thing being sold here is the reading,
so the sample has to contain one.

Where it goes
-------------
Never into `out/`. That whole directory is force-pushed to the `data` branch of
a public repository every night, so anything written there is published to the
world no matter what the website does with it afterwards. Gated documents are
written to a sibling directory and uploaded to Postgres, where a policy decides
who may read them.

The upload uses the service-role key, which ignores row-level security. That is
correct here and nowhere else: this is the writer, and there is no insert policy
for anyone else to use. The key lives in the workflow environment; it must never
reach `out/`, a log line, or the browser.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import shutil
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Iterable

# How many option books stay free. Five is enough to show what the reading is
# and what the page does with it, and short enough that the ranking itself —
# which is most of the value — is not given away.
FREE_GAMMA_ROWS = 5

# Seasonals: the benchmark's grid is free, the sector grids are not. The
# benchmark is the one everybody has already seen somewhere else, so it
# demonstrates the format without being the reading — the sector-by-sector
# comparison is what the page is for.
FREE_SEASONAL_SYMBOL = "SPY"

# How many names a screen shows for free, per stage. Five, down from ten
# (2026-12): the free site had grown to the point where a reader could follow
# every screen from the samples alone. Five still shows what a screen finds;
# the list is the subscription. The daily feed in breakouts/ used to carry
# every fresh breakout whatever the tab had room for, and is sampled the same
# way now (FREE_BREAKOUT_ROWS below).
FREE_SCREEN_ROWS = 5

# Stages a free reader sees none of.
#
# Forming is the proposition. It is the list of bases before they break, which
# is the only stage where knowing early is worth anything — the other three
# describe something that has already happened. Ten of those is a fair sample
# of what the site does; ten of these would be giving away the thing itself.
FREE_SCREEN_LOCKED_STAGES = ("forming",)

# How many previous bases the X-ray shows for free. One, labelled as one of
# however many there are — a reader told "the most recent of six" is not being
# misled about the comparison, only shown less of it.
FREE_XRAY_BASES = 1

# What a company's analyst panel shows for free: the buy/hold/sell split and
# the current price, which is public everywhere else on the site anyway. Not a
# price target. This panel's own argument is that a consensus without its
# spread is a worse number than no consensus, so the free half deliberately
# contains no target at all rather than the middle one.
FORECAST_FREE_KEYS = ("symbol", "ratings")

# Analyst estimates have no free sample, and deliberately so. There is no
# ranking here to show the top of — a forecast is a per-company fact, and any
# "sample" would just be an arbitrary list of companies whose page happens to
# be more useful than the next one's. The site samples generously elsewhere;
# this one is whole or not at all.

# CFTC positioning: the two equity index futures everybody watches are free,
# the other six are not. The S&P and Nasdaq rows show what the table is; the
# reading is the comparison across markets -- small caps crowded short while
# the S&P is not, gold long into a bid dollar -- and that needs all of them.
FREE_POSITIONING_KEYS = ("ES", "NQ")

# Earnings moves: the average size of the move is free, the reports behind it
# are not. The average answers "how big a gap should a stop expect", which is
# what the page is for; the dated list and the largest single move are the
# work that answers it properly.
EARNINGS_MOVE_FREE_KEYS = ("count", "avg_abs_pct")

# Tracked-fund holders: how many hold it and what they did last quarter is
# free; which funds, and how much of each book it is, is the work.
HOLDER_FREE_KEYS = ("n", "new", "added", "trimmed", "sold")

# ---- the tighter split (2026-12) ------------------------------------------
#
# One rule: free shows what the market did; paid shows which stocks to act on,
# and the tools. Everything below applies it to a file that used to be
# published whole.

# The day's breakouts across every screen: the strongest few by RS rating are
# free, with the true count; the list is paid.
FREE_BREAKOUT_ROWS = 5

# The screener: each preset's first few rows, in that preset's own order, and
# the first few of the unfiltered table. Filtering the whole universe your own
# way is the tool, and the tool is paid.
FREE_SCREENER_ROWS = 5

# Early leaders: the signs and what the test of them found are free, with the
# first few names. Knowing early is the same proposition as Forming.
FREE_EARLY_ROWS = 3
FREE_EARLY_THEMES = 3

# Funds on a screen, on the Indexes & ETFs page.
FREE_FUND_SETUPS = 3

# A stock page's Levels and Options tabs are paid: support and resistance,
# the anchored VWAPs and last week's range; the options read and the move the
# chain prices. A handful of pages keep both in full, for the same reason the
# gamma board shows its top rows whole — a complete page demonstrates the
# work, a locked one only the format. The largest companies by market value,
# so the sample is the same from night to night and is the pages most readers
# already know.
FREE_PAGE_SYMBOLS = 5
STOCK_PAID_KEYS = ("levels", "avwap", "options_read", "implied_cone", "buyback", "filings",
                   "history", "rating_changes", "supply_dates")
FUND_PAID_KEYS = ("levels", "avwap")
FREE_FUND_PAGES = ("SPY", "QQQ")

# The Hedge funds page: the first few rows of each cross-stock list, and each
# fund's name with its counts. What each fund holds is the subscriber's, the
# same line the stock pages draw between "how many hold it" and "which".
FREE_FUND_ROWS = 5
FUND_PAID_FIELDS = ("top", "opened", "exited")
FUNDS_DOC = "market/funds.json"

# The Buybacks page: the first few rows of each list and the counts. The lists
# in full, and each stock's own block (STOCK_PAID_KEYS), are the subscriber's.
FREE_BUYBACK_ROWS = 5
BUYBACKS_DOC = "market/buybacks.json"

# What a watchlist row reads: each stock's setup, next report, signals,
# lock-up and buyback window in one document, so a list of forty stocks is
# one request and not forty. Subscribers only, whole: it names who is on a
# screen.
WATCH_DOC = "market/watch.json"

# The Filings page, on the same terms.
FREE_FILING_ROWS = 5
FILINGS_DOC = "market/filings.json"

# Prefixes whose rows are dated by the session they describe rather than by
# the night they were written, and for how many days they are kept. The
# nightly sweep deletes everything older than tonight under a prefix it
# wrote; the breakouts of a past session are still that session's breakouts.
KEEP_DAYS = {"breakouts": 60}

TABLE = "gated_content"
# Written last, and only when every document landed. The nightly's gate reads
# it: a session on the public data branch with no matching marker here means
# the subscriber half of that night did not finish, and the run is retried
# rather than every later slot standing down because the public half did.
UPLOAD_MARKER = "status/gated_upload.json"
TIMEOUT = 60
# PostgREST takes an array and upserts it in one statement. Chunked anyway, so
# a night with an unusually deep option universe cannot produce a request body
# large enough to be refused.
CHUNK = 200
# And by size, because a count says nothing about weight. A backtest's trade
# list is hundreds of times the size of a gamma row, and on 2026-10-15 one
# batch of 200 that happened to hold the backtests ran past Supabase's
# statement timeout (Postgres 57014). Everything after it in the night --
# Vercel's rebuild, the run artefact, the Discord summary -- was skipped.
MAX_BATCH_BYTES = 1_500_000
RETRY_PAUSE = 5.0


@dataclass(frozen=True)
class Document:
    """One row of `gated_content`: a path, a payload, and the session it is of."""
    path: str
    payload: Any
    as_of: dt.date

    def row(self) -> dict:
        return {"path": self.path, "payload": self.payload,
                "as_of": self.as_of.isoformat()}


def gated_dir() -> pathlib.Path:
    """Where gated documents are staged. Deliberately not under `out/`."""
    root = pathlib.Path(__file__).resolve().parent.parent
    return pathlib.Path(os.environ.get("GATED_DIR") or (root / "gated"))


# --------------------------------------------------------------- the split

def free_symbols(gamma: dict[str, dict] | None) -> set[str]:
    """The names whose gamma stays public: the deepest books by open interest.

    Ties break on the symbol so two runs over the same data produce the same
    free set. Without that a name could drift in and out of the free tier from
    one night to the next for no reason a reader could see.
    """
    usable = [(symbol, payload) for symbol, payload in (gamma or {}).items()
              if payload and payload.get("levels")]
    usable.sort(key=lambda pair: (-(pair[1].get("open_interest") or 0), pair[0]))
    return {symbol for symbol, _ in usable[:FREE_GAMMA_ROWS]}


def gamma_documents(board_rows: list[dict], gamma: dict[str, dict] | None,
                    free: set[str], as_of: dt.date,
                    total: int | None = None) -> list[Document]:
    """Everything about gamma that a non-subscriber does not get.

    The whole board, including the free rows — a subscriber asks for one
    document and renders the page from it, rather than stitching a public head
    onto a private tail and hoping the two were built from the same run.

    `count` is every name that returned usable open interest, the same thing it
    means in the public file. It was the length of the board here, so the page
    read "129 names carried usable open interest" for a free reader and "60"
    for a subscriber — the same sentence, quietly meaning something else
    depending on who was looking.
    """
    documents = [Document("market/gamma.json",
                          {"as_of": as_of.isoformat(),
                           "count": len(board_rows) if total is None else total,
                           "board_rows": len(board_rows),
                           "partial_rows": sum(1 for row in board_rows
                                               if row.get("book") == "partial"),
                           "rows": board_rows},
                          as_of)]
    for symbol, payload in sorted((gamma or {}).items()):
        if symbol in free or not payload or not payload.get("levels"):
            continue
        # Lower-cased because the path is matched against a strict shape in the
        # route that serves it, and that shape does not admit capitals.
        documents.append(Document(f"stocks/gamma/{symbol.lower()}.json",
                                  payload, as_of))
    return documents


#: How many rows of the option-volume board stay public, in full.
FREE_VOLUME_ROWS = 5


def free_volume_symbols(board_rows: list[dict]) -> set[str]:
    """The names whose option volume stays public: the top of the ranking.
    The board arrives ranked with ties already broken on the symbol."""
    return {row["symbol"] for row in (board_rows or [])[:FREE_VOLUME_ROWS]}


def options_volume_documents(board_rows: list[dict], found: dict[str, dict] | None,
                             free: set[str], as_of: dt.date,
                             total: int | None = None) -> list[Document]:
    """Everything about the day's option volume a non-subscriber does not get:
    the whole board, free rows included, and each company's own summary."""
    documents = [Document("market/options_volume.json",
                          {"as_of": as_of.isoformat(),
                           "count": len(board_rows) if total is None else total,
                           "board_rows": len(board_rows),
                           "rows": board_rows},
                          as_of)]
    for symbol, payload in sorted((found or {}).items()):
        if symbol in free or not payload:
            continue
        documents.append(Document(f"stocks/options_volume/{symbol.lower()}.json",
                                  payload, as_of))
    return documents


def seasonal_documents(symbols: list[dict], as_of: dt.date) -> list[Document]:
    """The whole grid, benchmark included, as one document."""
    if not symbols:
        return []
    return [Document("market/seasonals.json",
                     {"as_of": as_of.isoformat(), "symbols": symbols}, as_of)]


def free_seasonals(symbols: list[dict]) -> list[dict]:
    """The grids that stay public: the benchmark, or the first if it is absent."""
    if not symbols:
        return []
    for row in symbols:
        if row.get("symbol") == FREE_SEASONAL_SYMBOL:
            return [row]
    return symbols[:1]


def forecast_documents(forecasts: dict[str, dict] | None,
                       as_of: dt.date) -> list[Document]:
    """One document per company with estimates."""
    return [Document(f"stocks/forecast/{symbol.lower()}.json", payload, as_of)
            for symbol, payload in sorted((forecasts or {}).items())
            if payload]


def free_forecast(payload: dict | None) -> dict | None:
    """The part of an analyst panel everyone sees: the ratings split."""
    if not payload:
        return None
    head = {key: payload[key] for key in FORECAST_FREE_KEYS if key in payload}
    if not head.get("ratings"):
        return None
    current = (payload.get("targets") or {}).get("current")
    head["targets"] = {"current": current, "low": None, "mean": None,
                       "median": None, "high": None}
    head["upside_pct"] = None
    head["eps"] = []
    head["revenue"] = []
    head["gated"] = True
    return head


def positioning_documents(table: dict | None, as_of: dt.date) -> list[Document]:
    """The whole positioning table as one document."""
    if not (table and table.get("markets")):
        return []
    return [Document("market/positioning.json", table, as_of)]


def free_positioning(table: dict | None) -> dict | None:
    """The public table: the free markets only, history and all."""
    if not (table and table.get("markets")):
        return None
    return {**table, "markets": [m for m in table["markets"]
                                 if m.get("key") in FREE_POSITIONING_KEYS]}


def earnings_move_documents(moves: dict[str, dict] | None,
                            as_of: dt.date) -> list[Document]:
    """One document per company with measured reports."""
    return [Document(f"stocks/earnings/{symbol.lower()}.json", payload, as_of)
            for symbol, payload in sorted((moves or {}).items()) if payload]


def free_earnings_moves(payload: dict | None) -> dict | None:
    """The average and how many reports it rests on. No dates, no largest."""
    if not payload:
        return None
    return {k: payload[k] for k in EARNINGS_MOVE_FREE_KEYS if k in payload}


def holder_documents(holders: dict[str, dict] | None,
                     as_of: dt.date) -> list[Document]:
    """One document per company a tracked fund holds or just sold."""
    return [Document(f"stocks/holders/{symbol.lower()}.json", payload, as_of)
            for symbol, payload in sorted((holders or {}).items()) if payload]


def free_holders(payload: dict | None) -> dict | None:
    """The counts. No fund names, no weights."""
    if not payload:
        return None
    return {k: payload[k] for k in HOLDER_FREE_KEYS if k in payload}


def free_xray(history: list) -> list:
    """The most recent completed base. The rest is the comparison."""
    return list(history or [])[-FREE_XRAY_BASES:]


def split_screen(payload: dict) -> tuple[dict, dict]:
    """(what everyone sees, the whole thing) for one screen.

    Truncates each stage rather than removing it, so the shape of the page is
    the same either way and every stage still says how many names are in it.
    `stage_counts` is untouched on purpose: a paywall that will not say what it
    is withholding is asking to be paid on trust.
    """
    setups = payload.get("setups") or {}
    trimmed = {}
    for stage, rows in setups.items():
        if stage in FREE_SCREEN_LOCKED_STAGES:
            trimmed[stage] = []
        else:
            trimmed[stage] = rows[:FREE_SCREEN_ROWS]
    public = dict(payload)
    public["setups"] = trimmed
    public["gated"] = True
    public["free_rows"] = FREE_SCREEN_ROWS
    public["locked_stages"] = list(FREE_SCREEN_LOCKED_STAGES)
    return public, payload


def screen_documents(screens: dict[str, dict],
                     as_of: dt.date) -> tuple[dict[str, dict], list[Document]]:
    """Public screen files, and the full lists behind them."""
    public: dict[str, dict] = {}
    documents: list[Document] = []
    for key, payload in screens.items():
        head, whole = split_screen(payload)
        public[key] = head
        documents.append(Document(f"screens/{key}.json", whole, as_of))
    return public, documents


FORMING_DOC = "forming/all.json"


def forming_rollup(screens: dict[str, dict], as_of: dt.date) -> dict:
    """Every base forming on any screen, one row per stock and direction.

    One row per stock rather than per screen: a name forming on the VCP and
    the squeeze screens at once is one stock with two readings, and listing it
    twice would make agreement look like volume. The screens it is forming on
    ride along, nearest pivot first, and the row's own figures are the nearest
    reading -- the one closest to deciding something.

    Split by direction, not merged. A rising wedge "forming" is a stock
    setting up to break down; folded into a list of breakout candidates it
    would read as the opposite of what it is. A stock forming both ways (a
    triangle and a descending triangle) appears once in each list.
    """
    rows: dict[tuple[str, str], dict] = {}
    counts: dict[str, dict] = {}
    for key, payload in screens.items():
        forming = (payload.get("setups") or {}).get("forming") or []
        direction = payload.get("direction") or "long"
        counts[key] = {"name": payload.get("name") or key,
                       "direction": direction, "count": len(forming)}
        for setup in forming:
            symbol = setup.get("symbol")
            if not symbol:
                continue
            reading = {
                "screen": key, "name": payload.get("name") or key,
                "pivot": setup.get("pivot"),
                "now_vs_pivot_pct": setup.get("now_vs_pivot_pct"),
                "base_weeks": setup.get("base_weeks"),
            }
            row = rows.setdefault((symbol, direction), {
                "symbol": symbol, "name": setup.get("name"),
                "direction": direction,
                "industry": setup.get("industry"),
                "market_cap": setup.get("market_cap"),
                "rs_rating": setup.get("rs_rating"),
                "close": setup.get("close"),
                "next_earnings_date": (setup.get("catalysts") or {}).get("next_earnings_date"),
                "days_until_earnings": (setup.get("catalysts") or {}).get("days_until_earnings"),
                # What has been filed about it lately, carried from the screen row.
                **({"signals": setup["signals"]} if setup.get("signals") else {}),
                "screens": [],
            })
            row["screens"].append(reading)
    def distance(gap):
        # Nearest means smallest distance either side. A shape can sit a few
        # per cent past its line and still be forming -- the line is fitted,
        # not a price someone has to clear -- and ranking by the signed value
        # put one 10% above its line at the top of "closest". Missing last.
        return abs(gap) if gap is not None else float("inf")

    out = []
    for row in rows.values():
        row["screens"].sort(key=lambda r: distance(r["now_vs_pivot_pct"]))
        lead = row["screens"][0]
        row.update(pivot=lead["pivot"], now_vs_pivot_pct=lead["now_vs_pivot_pct"],
                   base_weeks=lead["base_weeks"], screen=lead["screen"])
        out.append(row)
    out.sort(key=lambda r: (r["direction"] != "long", distance(r["now_vs_pivot_pct"])))
    return {"as_of": as_of.isoformat(), "screens": counts, "rows": out,
            "stocks": {d: sum(1 for r in out if r["direction"] == d)
                       for d in ("long", "short")}}


def free_forming(rollup: dict) -> dict:
    """What a free reader sees: how much is forming, where, and no names."""
    return {"as_of": rollup["as_of"], "screens": rollup["screens"],
            "stocks": rollup["stocks"], "gated": True}


def free_symbols_on_screens(screens: dict[str, dict]) -> set[str]:
    """Every symbol a free reader can see on a screen page.

    Used to keep the aggregate files — the search index, the industry and theme
    pages — from handing back the names the screen lists just withheld. Callers
    add the names in the public breakouts feed, which publishes the day's fresh
    breakouts across every screen whether or not a particular screen's tab had
    room for them; without that union the aggregates would withhold a name the
    home page is showing, which is a contradiction rather than a secret.

    It does not close every path: a stock's own page still carries its own
    setup, so somebody willing to fetch all of them can rebuild the lists. That
    is a deliberate trade, written down in the README, because stripping setups
    from stock pages would empty the free site to protect a list that a
    determined scraper gets anyway.

    The feed is sampled now too, so the caller adds the feed's public rows,
    not all of them.
    """
    free: set[str] = set()
    for payload in screens.values():
        head, _ = split_screen(payload)
        for rows in (head.get("setups") or {}).values():
            free.update(row["symbol"] for row in rows)
    return free


def _rs(row: dict) -> float:
    value = row.get("rs_rating")
    return float(value) if isinstance(value, (int, float)) else -1.0


def split_breakouts(payload: dict) -> tuple[dict, dict]:
    """(what everyone sees, the whole thing) for one session's breakouts.

    The strongest few by RS rating, strongest first, with the true count
    alongside so the page can say how many it is not showing.
    """
    rows = sorted(payload.get("setups") or [], key=lambda r: (-_rs(r), r.get("symbol", "")))
    public = dict(payload)
    public["setups"] = rows[:FREE_BREAKOUT_ROWS]
    public["gated"] = True
    public["free_rows"] = FREE_BREAKOUT_ROWS
    return public, payload


def free_diff(diff: dict, free: set[str]) -> dict:
    """What changed on each screen, naming only what a free reader can see.

    The lists were whole: every name that broke out, every name that started
    forming. That is the screens again, one session at a time. Each list
    keeps the names the public pages show and gains a count of all of them.
    """
    out = dict(diff)
    screens = {}
    for key, entry in (diff.get("screens") or {}).items():
        trimmed = dict(entry)
        for field in ("broke_out_today", "newly_forming", "left"):
            names = list(entry.get(field) or [])
            trimmed[f"{field}_count"] = len(names)
            # Forming is the stage a free reader sees none of. A row in
            # `left` is a record of where the name went, not a bare symbol.
            trimmed[field] = ([] if field == "newly_forming" else
                              [s for s in names
                               if (s.get("symbol") if isinstance(s, dict) else s) in free])
        screens[key] = trimmed
    out["screens"] = screens
    out["gated"] = True
    return out


def _screener_presets(cols: list[str]) -> dict[str, tuple]:
    """Each preset as (keep, sort key). The arithmetic is the page's own —
    web/components/Screener.tsx — and has to stay the same as it: a free
    sample that showed different names from the preset would be a different
    screen with the same label."""
    c = {name: i for i, name in enumerate(cols)}

    def n(row, key):
        value = row[c[key]]
        return value if isinstance(value, (int, float)) else 0

    def liquid(row):
        return n(row, "rvol") >= 1.5 and n(row, "avgvol") >= 500_000

    def has(row, *keys):
        return all(key in c and isinstance(row[c[key]], (int, float)) for key in keys)

    return {
        "": (lambda r: True, "dvol"),
        "fvup": (lambda r: (int(n(r, "ma")) & 3) == 3 and liquid(r) and n(r, "vol") >= 500_000
                 and n(r, "close") >= 3 and n(r, "mcap") >= 300e6, "rvol"),
        "down": (lambda r: (int(n(r, "ma")) & 3) == 0 and liquid(r) and n(r, "vol") >= 500_000
                 and n(r, "close") >= 3 and n(r, "mcap") >= 300e6, "rvol"),
        "up": (lambda r: (int(n(r, "ma")) & 3) == 3 and liquid(r) and r[c["ema"]] == 1
               and n(r, "dvol") >= 1e6, "rvol"),
        "lead": (lambda r: (int(n(r, "ma")) & 6) == 6 and r[c["hi52"]] is not None
                 and r[c["hi52"]] >= -5 and r[c["ema"]] == 1 and n(r, "dvol") >= 5e6, "r21"),
        "early": (lambda r: bool(r[c["early"]]) and bool(r[c["early"]][1]), "rs"),
        # The long-term presets. `has` keeps a stock with no filings out of a
        # screen about its business, where n() would read its nulls as zero.
        "value": (lambda r: has(r, "pe", "fcfy") and r[c["pe"]] <= 15 and r[c["fcfy"]] >= 5
                  and n(r, "mcap") >= 2e9, "fcfy"),
        "growth": (lambda r: has(r, "growth", "opm") and r[c["growth"]] >= 25 and r[c["opm"]] > 0
                   and n(r, "rs") >= 70 and n(r, "mcap") >= 1e9, "growth"),
        "quality": (lambda r: has(r, "opm", "fcfy", "growth") and r[c["opm"]] >= 20
                    and r[c["fcfy"]] >= 3 and r[c["growth"]] >= 5
                    and (int(n(r, "ma")) & 4) == 4 and n(r, "mcap") >= 10e9, "opm"),
        "div": (lambda r: has(r, "div", "pe", "fcfy") and r[c["div"]] >= 3
                and r[c["fcfy"]] >= r[c["div"]] and n(r, "mcap") >= 2e9, "div"),
        "sales": (lambda r: has(r, "ps") and r[c["ps"]] <= 2.5 and n(r, "mcap") >= 2e9, "ps"),
        "fallen": (lambda r: has(r, "ps", "hi52") and r[c["ps"]] <= 2.5 and r[c["hi52"]] <= -40
                   and n(r, "mcap") >= 2e9, "mcap"),
        "turning": (lambda r: has(r, "ps", "hi52", "rs3") and r[c["ps"]] <= 2.5 and r[c["hi52"]] <= -40
                    and n(r, "mcap") >= 2e9 and (int(n(r, "ma")) & 2) == 2 and r[c["rs3"]] >= 15, "rs3"),
        "garp": (lambda r: has(r, "pe", "growth") and r[c["pe"]] <= 20 and r[c["growth"]] >= 15
                 and n(r, "rs") >= 60 and n(r, "mcap") >= 2e9, "growth"),
        "rule40": (lambda r: has(r, "growth", "opm") and r[c["growth"]] + r[c["opm"]] >= 40
                   and n(r, "mcap") >= 1e9, "growth"),
        "cash": (lambda r: has(r, "fcfy", "opm") and r[c["fcfy"]] >= 8 and r[c["opm"]] > 0
                 and n(r, "mcap") >= 5e9, "fcfy"),
        "runup": (lambda r: has(r, "earn") and 10 <= r[c["earn"]] <= 20 and (int(n(r, "ma")) & 2) == 2
                  and n(r, "rs") >= 70, "rs"),
        "insiders": (lambda r: has(r, "insb", "hi52") and r[c["insb"]] >= 100_000 and r[c["hi52"]] <= -30, "insb"),
        "buyback": (lambda r: has(r, "bb", "shr", "hi52") and r[c["bb"]] >= 3 and r[c["shr"]] < 0
                    and r[c["hi52"]] <= -30, "bb"),
        "funds": (lambda r: has(r, "fnd") and r[c["fnd"]] >= 5, "fnd"),
        "squeeze": (lambda r: has(r, "dtc", "rs3") and r[c["dtc"]] >= 5 and (int(n(r, "ma")) & 2) == 2
                    and r[c["rs3"]] >= 10, "dtc"),
        "small": (lambda r: has(r, "ps", "nde", "burn", "insb") and 300e6 <= n(r, "mcap") <= 2e9
                  and r[c["ps"]] <= 2 and r[c["nde"]] <= 50 and not r[c["burn"]]
                  and r[c["insb"]] >= 100_000, "insb"),
    }


# Gold stars: a stock that passes long-term presets built on three or more
# different ideas. Under 2.5x sales, The next Intel and Turning from the
# bottom are one idea, cheap on sales, narrowed twice: a turning stock passes
# all three by construction, and that is one reason to like it, not three.
GOLD_MIN = 3
# Small caps insiders are buying shares its insider buying with Insiders buying
# the dip, so the two count once.
GOLD_IDEA = {"sales": "sales", "fallen": "sales", "turning": "sales", "small": "insiders"}
GOLD_COLS = ("stars", "passes")


def screener_members(cols: list[str], rows: list) -> dict[str, list[int]]:
    """Each named preset's rows (by index), in the preset's own order."""
    c = {name: i for i, name in enumerate(cols)}
    members: dict[str, list[int]] = {}
    for key, (keep, sort) in _screener_presets(cols).items():
        if not key:
            continue
        kept = [i for i, r in enumerate(rows) if keep(r)]
        kept.sort(key=lambda i: (rows[i][c[sort]] is None, -(rows[i][c[sort]] or 0)))
        members[key] = kept
    return members


def gold(members: dict[str, list[int]]) -> dict[int, tuple[int, list[str]]]:
    """row index -> (how many different ideas it passes, the long-term presets
    it passes in the page's order), for every row that passes at least one."""
    passes: dict[int, list[str]] = {}
    for key in LONG_TERM_PRESETS:
        for i in members.get(key, []):
            passes.setdefault(i, []).append(key)
    return {i: (len({GOLD_IDEA.get(k, k) for k in keys}), keys) for i, keys in passes.items()}


def split_screener(payload: dict) -> tuple[dict, dict]:
    """(the free samples, the whole table) for the screener.

    Free is each preset's first rows in the preset's own order and how many
    names it found. The whole universe, and filtering it, is the paid half.
    The whole table also carries two columns the nightly works out from the
    presets themselves: how many different ideas a stock passes (`stars`,
    gold at GOLD_MIN) and which long-term presets (`passes`). The free rows
    carry them empty: which business screens a name passes is the paid half.
    """
    cols = list(payload["cols"])
    rows = payload.get("rows") or []
    members = screener_members(cols, rows)
    starred = gold(members)
    samples: dict[str, list] = {"": [list(r) + [None, None] for r in
                                     sorted(rows, key=lambda r: -(r[cols.index("dvol")] or 0))[:FREE_SCREENER_ROWS]]}
    counts: dict[str, int] = {"": len(rows)}
    for key, kept in members.items():
        counts[key] = len(kept)
        # A long-term preset is the subscriber's whole: counted, not sampled.
        samples[key] = ([] if key in LONG_TERM_PRESETS
                        else [list(rows[i]) + [None, None] for i in kept[:FREE_SCREENER_ROWS]])
    counts["gold"] = sum(1 for stars, _ in starred.values() if stars >= GOLD_MIN)
    samples["gold"] = []
    whole_cols = cols + list(GOLD_COLS)
    whole_rows = [list(r) + (list(starred[i][:1]) + [starred[i][1]] if i in starred else [None, None])
                  for i, r in enumerate(rows)]
    public = {k: v for k, v in payload.items() if k != "rows"}
    public.update({"cols": whole_cols, "samples": samples, "counts": counts, "gated": True,
                   "free_rows": FREE_SCREENER_ROWS, "gold_min": GOLD_MIN})
    # Each preset's names in its own order, and the gold stars most ideas
    # first: what Ask reads, and what the nightly records (data/preset_picks.py).
    sym = cols.index("symbol")
    mcap = cols.index("mcap")
    names = {key: [rows[i][sym] for i in kept] for key, kept in members.items()}
    names["gold"] = [rows[i][sym] for i in sorted(
        (i for i, (stars, _) in starred.items() if stars >= GOLD_MIN),
        key=lambda i: (-starred[i][0], -(rows[i][mcap] or 0)))]
    whole = {**payload, "cols": whole_cols, "rows": whole_rows, "gold_min": GOLD_MIN, "members": names}
    return public, whole


LONG_TERM_PRESETS = ("value", "growth", "quality", "div", "sales", "fallen", "turning", "garp", "rule40",
                     "cash", "insiders", "buyback", "funds", "squeeze", "small", "gold")
SCREENER_DOC = "screener/all.json"
EARLY_DOC = "market/early-leaders.json"
FUND_SCREENS_DOC = "market/etf-screens.json"


def split_early(payload: dict) -> tuple[dict, dict]:
    """(the signs and a first few names, the whole list) for Early leaders."""
    public = dict(payload)
    counts = {key: len(payload.get(key) or []) for key in ("leaders", "watch", "themes")}
    public["leaders"] = list(payload.get("leaders") or [])[:FREE_EARLY_ROWS]
    public["watch"] = []
    public["themes"] = list(payload.get("themes") or [])[:FREE_EARLY_THEMES]
    public.update({"counts": counts, "gated": True, "free_rows": FREE_EARLY_ROWS})
    return public, payload


def free_page_symbols(caps: dict[str, float | None]) -> set[str]:
    """The stock pages whose Levels and Options tabs stay open: the largest
    companies by market value. Ties break on the symbol, so two runs over the
    same data free the same pages."""
    ranked = sorted(((s, v) for s, v in (caps or {}).items() if v),
                    key=lambda pair: (-pair[1], pair[0]))
    return {symbol for symbol, _ in ranked[:FREE_PAGE_SYMBOLS]}


def _split_page(payload: dict, keys: tuple, path: str,
                as_of: dt.date) -> tuple[dict, Document | None]:
    held = {key: payload[key] for key in keys if payload.get(key) is not None}
    public = {k: v for k, v in payload.items() if k not in keys}
    # Says which half is behind the wall, so the page can tell "locked" from
    # "this stock has no option chain".
    public["levels_gated"] = any(k in held for k in ("levels", "avwap"))
    public["options_gated"] = any(k in held for k in ("options_read", "implied_cone"))
    if "buyback" in keys:
        public["buyback_gated"] = "buyback" in held
    if "filings" in keys:
        public["filings_gated"] = "filings" in held
    if "history" in keys:
        public["history_gated"] = "history" in held
    if "rating_changes" in keys:
        public["rating_changes_gated"] = "rating_changes" in held
    if "supply_dates" in keys:
        public["supply_gated"] = "supply_dates" in held
    if not held:
        return public, None
    return public, Document(path, held, as_of)


def split_stock(payload: dict, free: set[str], as_of: dt.date) -> tuple[dict, Document | None]:
    """(the public page, what its Levels and Options tabs need) for one stock."""
    symbol = payload["symbol"]
    if symbol in free:
        return dict(payload, levels_gated=False, options_gated=False, buyback_gated=False,
                    filings_gated=False, history_gated=False,
                    rating_changes_gated=False, supply_gated=False), None
    return _split_page(payload, STOCK_PAID_KEYS, f"stocks/paid/{symbol.lower()}.json", as_of)


def split_fund(payload: dict, as_of: dt.date) -> tuple[dict, Document | None]:
    """The same split for a fund's page. A fund has no option read here."""
    symbol = payload["symbol"]
    if symbol in FREE_FUND_PAGES:
        return dict(payload, levels_gated=False), None
    public, document = _split_page(payload, FUND_PAID_KEYS,
                                   f"etfs/paid/{symbol.lower()}.json", as_of)
    public.pop("options_gated", None)
    return public, document


def split_funds(payload: dict) -> tuple[dict, dict]:
    """(the counts and a first few rows, the whole thing) for the Hedge funds page."""
    public = dict(payload)
    public["lists"] = {key: {"total": entry["total"], "rows": entry["rows"][:FREE_FUND_ROWS]}
                       for key, entry in (payload.get("lists") or {}).items()}
    public["funds"] = [{k: v for k, v in fund.items() if k not in FUND_PAID_FIELDS}
                       for fund in payload.get("funds") or []]
    public.update({"gated": True, "free_rows": FREE_FUND_ROWS})
    return public, payload


def split_buybacks(payload: dict) -> tuple[dict, dict]:
    """(the counts and a first few rows of each list, the whole thing) for the
    Buybacks page."""
    public = dict(payload)
    public["lists"] = {key: {"total": entry["total"], "rows": entry["rows"][:FREE_BUYBACK_ROWS]}
                       for key, entry in (payload.get("lists") or {}).items()}
    public.update({"gated": True, "free_rows": FREE_BUYBACK_ROWS})
    return public, payload


def split_filings(payload: dict) -> tuple[dict, dict]:
    """(the counts and a first few rows of each list, the whole thing) for the
    Filings page."""
    public = dict(payload)
    # Which stocks are on a screen is the subscriber's, so the list that joins
    # the screens to the filings has no sample: its count, and no rows.
    public["lists"] = {key: {"total": entry["total"],
                             "rows": [] if key == "setups" else entry["rows"][:FREE_FILING_ROWS]}
                       for key, entry in (payload.get("lists") or {}).items()}
    public.update({"gated": True, "free_rows": FREE_FILING_ROWS})
    return public, payload


FREE_BOARD_ROWS = 5
BOARD_DOC = "market/levels.json"
ANALYSTS_DOC = "market/analysts.json"
SUPPLY_DOC = "catalysts/supply.json"


def split_board(payload: dict) -> tuple[dict, dict]:
    """(the counts and a first few rows of each list, the whole thing) for the
    At a level page, and for the analyst rating changes: the same shape."""
    public = dict(payload)
    public["lists"] = {key: dict(entry, rows=entry["rows"][:FREE_BOARD_ROWS])
                       for key, entry in (payload.get("lists") or {}).items()}
    public.update({"gated": True, "free_rows": FREE_BOARD_ROWS})
    return public, payload


def split_fund_screens(board: dict, as_of: dt.date) -> tuple[dict, Document]:
    """The Indexes & ETFs board with its fund setups sampled; the list is paid."""
    rows = list(board.get("screens") or [])
    public = dict(board)
    public["screens"] = rows[:FREE_FUND_SETUPS]
    public["screens_gated"] = True
    public["screens_total"] = len(rows)
    return public, Document(FUND_SCREENS_DOC, {"as_of": board.get("as_of"), "screens": rows}, as_of)


def xray_documents(bases: dict[str, list], as_of: dt.date) -> list[Document]:
    """Every base a stock has built, per company.

    The document holds all of them, including the one shown for free, so a
    subscriber renders the chart from one source rather than splicing a public
    base onto a private list.
    """
    return [Document(f"stocks/xray/{symbol.lower()}.json", history, as_of)
            for symbol, history in sorted(bases.items()) if history]


# The parts of a backtest that are the work rather than the claim. The headline
# stays free on purpose: this site's own out-of-sample results are the argument
# that it is honest about itself, and hiding them would be asking to be paid on
# trust by a product whose whole pitch is that it does not ask for that.
BACKTEST_GATED_KEYS = ("trades", "yearly")


def split_backtest(payload: dict) -> tuple[dict, dict | None]:
    """(what everyone sees, what a subscriber sees) for one preset.

    The free half keeps every caveat — provisional, survivorship, the notes —
    because those travel with the number and a version of the result without
    them would be a better-looking lie.
    """
    gated = {key: payload[key] for key in BACKTEST_GATED_KEYS if key in payload}
    if not gated:
        return payload, None
    public = {key: value for key, value in payload.items()
              if key not in BACKTEST_GATED_KEYS}
    public["gated"] = True
    public["gated_counts"] = {key: len(value) if isinstance(value, list) else 1
                              for key, value in gated.items()}
    return public, gated


def backtest_documents(backtests: dict[str, dict] | None,
                       as_of: dt.date) -> tuple[dict[str, dict], list[Document]]:
    """Public presets, and the documents holding what was taken out of them."""
    public: dict[str, dict] = {}
    documents: list[Document] = []
    for key, payload in (backtests or {}).items():
        head, tail = split_backtest(payload)
        public[key] = head
        if tail is not None:
            documents.append(Document(f"backtest/{key}.json", tail, as_of))
    return public, documents


# --------------------------------------------------------------- staging

def stage(documents: Iterable[Document], directory: pathlib.Path | None = None
          ) -> list[pathlib.Path]:
    """Write documents to disk so a run can be inspected before it is uploaded.

    Emptied first. A name that drops out of the gamma universe leaves its file
    behind otherwise, and the next upload sends it again — a document nothing
    produced any more, carrying whatever date it had when it was last real. CI
    checks out fresh every run and would never have shown this; a local one
    would, eventually and confusingly.
    """
    target = directory or gated_dir()
    shutil.rmtree(target, ignore_errors=True)
    written = []
    for document in documents:
        path = target / document.path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(document.row(), separators=(",", ":"),
                                   default=str), encoding="utf-8")
        written.append(path)
    return written


def load(directory: pathlib.Path | None = None) -> list[Document]:
    """Read back what `stage` wrote."""
    target = directory or gated_dir()
    documents = []
    for path in sorted(target.rglob("*.json")):
        row = json.loads(path.read_text(encoding="utf-8"))
        documents.append(Document(row["path"], row["payload"],
                                  dt.date.fromisoformat(row["as_of"])))
    return documents


# --------------------------------------------------------------- upload

def _call(method: str, url: str, key: str, body: Any = None,
          prefer: str | None = None) -> tuple[int, str]:
    headers = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    if prefer:
        headers["Prefer"] = prefer
    payload = json.dumps(body, default=str).encode("utf-8") if body is not None else None
    request = urllib.request.Request(url, data=payload, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return response.status, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")
    except urllib.error.URLError as exc:
        return 0, str(exc.reason)


@dataclass
class Upload:
    configured: bool = False
    written: int = 0
    removed: int = 0
    problems: list[str] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.problems is None:
            self.problems = []

    @property
    def ok(self) -> bool:
        return not self.problems

    def render(self) -> str:
        if not self.configured:
            return ("Gated content was not uploaded: SUPABASE_URL and "
                    "SUPABASE_SERVICE_ROLE_KEY are unset. The site will show "
                    "the free sample to everyone, including subscribers.")
        lines = [f"Gated content: {self.written} document(s) written, "
                 f"{self.removed} stale row(s) removed."]
        lines += [f"  problem: {line}" for line in self.problems]
        return "\n".join(lines)


def fetch(prefix: str) -> dict[str, Any]:
    """Read back gated documents under a path prefix, as the writer.

    For the jobs that need to know what was gated — the intraday sweep has to
    quote the names the public screens no longer list, or a subscriber's own
    rows are the only ones on the page without a live price.
    """
    url = (os.environ.get("SUPABASE_URL")
           or os.environ.get("NEXT_PUBLIC_SUPABASE_URL") or "").rstrip("/")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or ""
    if not url or not key:
        return {}
    status, body = _call(
        "GET",
        f"{url}/rest/v1/{TABLE}?select=path,payload&path=like.{prefix}*",
        key)
    if status != 200:
        return {}
    try:
        rows = json.loads(body)
    except ValueError:
        return {}
    return {row["path"]: row["payload"] for row in rows
            if isinstance(row, dict) and "path" in row}


def _size(row: dict) -> int:
    return len(json.dumps(row, default=str).encode("utf-8"))


def _batches(rows: list[dict]) -> Iterable[list[dict]]:
    """Consecutive runs of rows, at most CHUNK of them and MAX_BATCH_BYTES."""
    batch: list[dict] = []
    weight = 0
    for row in rows:
        size = _size(row)
        if batch and (len(batch) >= CHUNK or weight + size > MAX_BATCH_BYTES):
            yield batch
            batch, weight = [], 0
        batch.append(row)
        weight += size
    if batch:
        yield batch


def _retryable(status: int) -> bool:
    """A failure that a smaller or later request could get past.

    0 is a network error or a client-side timeout, 5xx is the server --
    including Postgres cancelling a statement that ran too long, which is what
    a batch that is too heavy looks like. A 4xx is the request itself being
    wrong, and sending half of it will not make it right.
    """
    return status == 0 or status == 408 or status == 413 or status >= 500


def _write(rest: str, key: str, batch: list[dict], report: Upload) -> None:
    """Upsert one batch, halving it until it fits or is a single document.

    A single document gets one more try after a pause, for the night the
    database is merely busy. One that still fails is a problem reported by
    path, and the rest of the batch it came in with is still written.
    """
    status, body = _call("POST", f"{rest}?on_conflict=path", key, batch,
                         prefer="resolution=merge-duplicates,return=minimal")
    if status in (200, 201, 204):
        report.written += len(batch)
        return
    if _retryable(status) and len(batch) > 1:
        half = len(batch) // 2
        _write(rest, key, batch[:half], report)
        _write(rest, key, batch[half:], report)
        return
    if _retryable(status):
        time.sleep(RETRY_PAUSE)
        status, body = _call("POST", f"{rest}?on_conflict=path", key, batch,
                             prefer="resolution=merge-duplicates,return=minimal")
        if status in (200, 201, 204):
            report.written += 1
            return
    report.problems.append(
        f"writing {len(batch)} document(s) starting at "
        f"{batch[0]['path']}: HTTP {status} {body[:200]}")


def upload(documents: list[Document], as_of: dt.date,
           sweep: bool = True) -> Upload:
    """Upsert tonight's documents and delete anything left over from before.

    The delete is not housekeeping. Without it a name that drops out of the
    gamma universe keeps its last good row for ever, and a subscriber is served
    a reading from a session that may be months old with nothing on the page
    saying so. Everything this writer owns carries tonight's date, so anything
    older under the same prefixes is by definition no longer produced.
    """
    url = (os.environ.get("SUPABASE_URL")
           or os.environ.get("NEXT_PUBLIC_SUPABASE_URL") or "").rstrip("/")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or ""
    if not url or not key:
        return Upload(configured=False)

    report = Upload(configured=True)
    rest = f"{url}/rest/v1/{TABLE}"

    # Stamped at upload rather than at stage, so the column says when the row
    # was last actually written. An upsert does not refresh a default, so
    # without this a document re-uploaded every night for a month would still
    # claim to have been written on the first of them.
    now = dt.datetime.now(dt.timezone.utc).isoformat()

    rows = [dict(document.row(), updated_at=now) for document in documents]
    for batch in _batches(rows):
        _write(rest, key, batch, report)

    if not sweep:
        # For a writer that owns a fixed set of paths and overwrites them in
        # place — the intraday sweep writes one. Letting it sweep would be a
        # quiet disaster: it writes under market/, and the delete is by prefix
        # and date, so a Monday quote run would remove Friday's gamma and
        # seasonals for carrying an older session.
        return report

    # Not after a failed write. The sweep deletes what tonight's upload was
    # supposed to replace, so running it when some of that upload did not land
    # turns "a subscriber sees last night's numbers" into "a subscriber sees
    # nothing" — strictly worse, and for no gain, since a stale row is at least
    # dated.
    if report.problems:
        report.problems.append(
            "stale rows were left in place, because tonight's write did not "
            "fully land and deleting them would leave subscribers with nothing")
        return report

    # Only sweep prefixes this run actually produced. A night where gamma fails
    # to stage at all should leave last night's gamma alone rather than
    # deleting it and emptying the page.
    prefixes = sorted({document.path.split("/")[0] for document in documents})
    for prefix in prefixes:
        before = as_of - dt.timedelta(days=KEEP_DAYS.get(prefix, 0))
        status, body = _call(
            "DELETE",
            f"{rest}?path=like.{prefix}/*&as_of=lt.{before.isoformat()}",
            key, prefer="return=representation")
        if status in (200, 204):
            try:
                report.removed += len(json.loads(body or "[]"))
            except ValueError:
                pass
        else:
            report.problems.append(
                f"sweeping stale {prefix}/ rows: HTTP {status} {body[:200]}")

    return report
