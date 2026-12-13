"""Does the public tree contain anything the paywall claims to be withholding?

Run against a built `out/` tree, before it is pushed to the data branch, and
against the data branch itself. It is the other half of tools/check_paywall.py:
that one asks the database whether an outsider is refused, this one asks whether
the answer matters, because a policy that refuses perfectly protects nothing if
the same numbers are sitting in a public JSON file.

This is not a hypothetical failure. The gate that was already on this site did
exactly that — the page said "account needed" and the numbers it was withholding
were in the same HTML — and it went unnoticed for weeks because everything
looked right from the outside.

What it knows how to check
--------------------------
Gamma. The deepest few option books are free in full and everything below them
is gated, in both places gamma is published: the board, and each stock page. So
the public board must carry no more than the free sample, and no stock file may
carry a gamma payload for a name outside it. The second is the one worth
having: gating a ranking while publishing every row of it gives the ranking
away to anyone willing to fetch a few hundred files.

Seasonals. The benchmark's grid is free, the sector grids are not.

Analyst estimates. The buy/hold/sell split is free and no price target is,
not even the consensus — so a public forecast may carry ratings and the current
price and nothing else.

Screens. Ten names per stage, and none at all of the forming stage — that one
is the list of bases before they break, which is the thing being sold. And the
aggregate files must not hand back what the lists withheld: the search index
and the industry and theme pages cover the entire universe, so screen
membership on a name outside the free sample is that name's row given back in
a different file. The day's breakouts feed is published whole and counts as
free, since withholding in one file what the home page shows in another is a
contradiction rather than a secret.

One path is left open knowingly. A stock's own page still carries its own
setup, so fetching all five hundred of them rebuilds the lists. Closing it
means emptying the free stock pages, which is a worse trade than the one it
protects against.

The X-ray. The most recent base is free, labelled as one of however many
there are. This is the gate that was decorative for months: the page said
"account needed" while every base sat in the same public file underneath it.

Backtests. The result is free and the trade list and yearly breakdown are not,
so no preset may still carry those keys.

Every rule here is the same shape: something is supposed to be absent from a
public file, and this opens the file and looks. A gate that is only enforced in
a component is a gate on the interface, not on the data — which is what the
X-ray still is, and what the old account gate was for weeks.

Usage: python tools/check_public_data.py [out-directory]
"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from publish.gated import (BACKTEST_GATED_KEYS,  # noqa: E402
                           EARNINGS_MOVE_FREE_KEYS, FREE_GAMMA_ROWS, HOLDER_FREE_KEYS,
                           FREE_POSITIONING_KEYS, FREE_SCREEN_LOCKED_STAGES,
                           FREE_SCREEN_ROWS, FREE_SEASONAL_SYMBOL,
                           FREE_XRAY_BASES, FREE_BREAKOUT_ROWS, FREE_EARLY_ROWS,
                           FREE_EARLY_THEMES, FREE_FUND_PAGES, FREE_FUND_SETUPS,
                           FREE_PAGE_SYMBOLS, FREE_SCREENER_ROWS, FUND_PAID_KEYS,
                           STOCK_PAID_KEYS, FREE_FUND_ROWS, FUND_PAID_FIELDS,
                           FREE_BOARD_ROWS, FREE_BUYBACK_ROWS, FREE_FILING_ROWS)


def _load(path: pathlib.Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as problem:
        return {"__unreadable__": str(problem)}


def check(out: pathlib.Path) -> list[str]:
    failures: list[str] = []

    board_path = out / "market" / "gamma.json"
    if not board_path.exists():
        # Not a failure. A tree built before gamma existed, or a run where no
        # chain returned usable open interest, has no board and nothing to leak.
        print("  market/gamma.json is absent — nothing published, nothing to leak.")
        free: set[str] = set()
    else:
        board = _load(board_path)
        if "__unreadable__" in board:
            failures.append(f"market/gamma.json could not be read: {board['__unreadable__']}")
            return failures
        rows = board.get("rows") or []
        free = {row.get("symbol") for row in rows}
        total = board.get("count", len(rows))
        print(f"  market/gamma.json   {len(rows)} public row(s) of {total}"
              f"   gated={board.get('gated')}")
        if len(rows) > FREE_GAMMA_ROWS:
            failures.append(
                f"the public gamma board carries {len(rows)} rows; the free "
                f"sample is {FREE_GAMMA_ROWS}. The rest belongs in gated_content.")
        if not board.get("gated"):
            failures.append(
                "market/gamma.json is not marked gated, so the page will render "
                "its rows as the whole board and never offer the rest.")
        if any(row.get("levels") is None for row in rows):
            failures.append(
                "a public gamma row has no levels. The free sample is supposed "
                "to be complete rows — a truncated one shows the format and "
                "not the work.")

    seasonal_path = out / "market" / "seasonals.json"
    if seasonal_path.exists():
        seasonals = _load(seasonal_path)
        symbols = [row.get("symbol") for row in (seasonals.get("symbols") or [])]
        total = seasonals.get("count", len(symbols))
        print(f"  market/seasonals.json   {len(symbols)} public grid(s) of {total}"
              f"   gated={seasonals.get('gated')}")
        extra = [s for s in symbols if s != FREE_SEASONAL_SYMBOL]
        if extra:
            failures.append(
                f"the public seasonals file carries grids for "
                f"{', '.join(str(s) for s in extra)}. Only "
                f"{FREE_SEASONAL_SYMBOL} is free.")

    positioning_path = out / "market" / "positioning.json"
    if positioning_path.exists():
        table = _load(positioning_path)
        keys = [m.get("key") for m in (table.get("markets") or [])]
        print(f"  market/positioning.json {len(keys)} public market(s) of "
              f"{table.get('count', len(keys))}   gated={table.get('gated')}")
        extra = [k for k in keys if k not in FREE_POSITIONING_KEYS]
        if extra:
            failures.append(
                f"the public positioning file carries {', '.join(map(str, extra))}. "
                f"Only {', '.join(FREE_POSITIONING_KEYS)} are free.")
        if not table.get("gated"):
            failures.append(
                "market/positioning.json is not marked gated, so the page will "
                "render its rows as the whole table and never offer the rest.")

    forming_path = out / "forming" / "summary.json"
    if forming_path.exists():
        summary = _load(forming_path)
        print(f"  forming/summary.json    {summary.get('stocks')} stock(s) counted, "
              f"{len(summary.get('rows') or [])} named   gated={summary.get('gated')}")
        if summary.get("rows") or "symbol" in json.dumps(summary):
            failures.append(
                "forming/summary.json names stocks. The free half of the "
                "all-forming tab is the counts; the names are the product.")

    screen_paths = [p for p in sorted((out / "screens").glob("*.json"))
                    if p.name != "diff.json"]
    on_screen_free: set[str] = set()
    oversized: list[str] = []
    locked_leak: list[str] = []
    for path in screen_paths:
        payload = _load(path)
        if "__unreadable__" in payload:
            failures.append(f"{path.name} could not be read: {payload['__unreadable__']}")
            continue
        for stage, rows in (payload.get("setups") or {}).items():
            on_screen_free.update(row["symbol"] for row in rows)
            if stage in FREE_SCREEN_LOCKED_STAGES:
                if rows:
                    locked_leak.append(f"{path.stem}/{stage} ({len(rows)})")
                continue
            if len(rows) > FREE_SCREEN_ROWS:
                oversized.append(f"{path.stem}/{stage} ({len(rows)})")
    print(f"  screens/            {len(screen_paths)} screen(s)   "
          f"{len(on_screen_free)} name(s) visible free")
    if oversized:
        failures.append(
            f"{len(oversized)} screen stage(s) publish more than the free "
            f"sample of {FREE_SCREEN_ROWS}: {', '.join(oversized)}.")
    if locked_leak:
        failures.append(
            f"{len(locked_leak)} screen(s) publish rows for a stage that is "
            f"supposed to be withheld entirely: {', '.join(locked_leak)}.")

    # Names the day's feed publishes are free by definition; the aggregates are
    # checked against the union so a fresh breakout past a tab's tenth row does
    # not read as a leak.
    for path in sorted((out / "breakouts").glob("*.json")):
        if path.stem in ("index", "followthrough"):
            continue
        feed = _load(path)
        on_screen_free.update(row.get("symbol") for row in (feed.get("setups") or []))

    # The aggregates, cross-checked against what the screens actually showed.
    # This is the pair that matters: a screen page can be trimmed perfectly and
    # the index next to it still hand back every name it trimmed.
    index = _load(out / "search.json") if (out / "search.json").exists() else {}
    search_leaked = [row.get("symbol") for row in (index.get("rows") or [])
                     if row.get("on_screen") and row.get("symbol") not in on_screen_free]
    if search_leaked:
        failures.append(
            f"{len(search_leaked)} row(s) in search.json carry screen "
            f"membership for names the screen pages withheld "
            f"({', '.join(str(s) for s in sorted(search_leaked)[:8])}…).")

    group_leaked: list[str] = []
    for folder in ("industries", "themes"):
        for path in sorted((out / folder).glob("*.json")):
            payload = _load(path)
            for member in (payload.get("members_detail") or []):
                if (member.get("screens") or member.get("stage")) \
                        and member.get("symbol") not in on_screen_free:
                    group_leaked.append(f"{folder}/{path.stem}:{member.get('symbol')}")
    if group_leaked:
        failures.append(
            f"{len(group_leaked)} member row(s) on industry or theme pages "
            f"carry a screen or stage for names the screen pages withheld "
            f"({', '.join(group_leaked[:6])}…).")

    stocks = sorted((out / "stocks").glob("*.json"))
    leaked: list[str] = []
    forecast_leaked: list[str] = []
    xray_leaked: list[str] = []
    moves_leaked: list[str] = []
    holders_leaked: list[str] = []
    marked = 0
    forecast_marked = 0
    for path in stocks:
        payload = _load(path)
        if "__unreadable__" in payload:
            failures.append(f"{path.name} could not be read: {payload['__unreadable__']}")
            continue
        symbol = payload.get("symbol") or path.stem
        if payload.get("gamma_gated"):
            marked += 1
        if payload.get("gamma") and symbol not in free:
            leaked.append(symbol)
        if payload.get("forecast_gated"):
            forecast_marked += 1
        forecast = payload.get("forecast") or {}
        targets = forecast.get("targets") or {}
        if (any(targets.get(k) is not None for k in ("low", "mean", "median", "high"))
                or forecast.get("eps") or forecast.get("revenue")
                or forecast.get("upside_pct") is not None):
            forecast_leaked.append(symbol)
        if len(payload.get("base_history") or []) > FREE_XRAY_BASES:
            xray_leaked.append(symbol)
        moves = payload.get("earnings_moves") or {}
        if set(moves) - set(EARNINGS_MOVE_FREE_KEYS):
            moves_leaked.append(symbol)
        # Counts and the filing period only: never which funds, or weights.
        held = payload.get("holders") or {}
        if set(held) - set(HOLDER_FREE_KEYS) - {"period", "counted"}:
            holders_leaked.append(symbol)

    print(f"  stocks/             {len(stocks)} file(s)   "
          f"{len(free)} public gamma / {marked} gated   "
          f"{forecast_marked} forecast head(s)   {len(xray_leaked)} oversized x-ray")

    def leak(names: list[str], what: str, why: str) -> None:
        if not names:
            return
        shown = ", ".join(sorted(names)[:12])
        more = f" and {len(names) - 12} more" if len(names) > 12 else ""
        failures.append(f"{len(names)} stock file(s) publish {what} "
                        f"({shown}{more}). {why}")

    leak(holders_leaked, "which tracked funds hold the stock",
         "The count is free; the fund list and weights are the subscriber half.")
    leak(leaked, "gamma for names outside the free sample",
         "The board is gated and its rows are not, which gives the board away "
         "to anyone who fetches the files.")
    leak(forecast_leaked, "analyst price targets or estimates",
         "The free half is the ratings split and the current price. No target "
         "appears in it, not even the consensus.")
    leak(moves_leaked, "dated earnings reports or the largest move",
         "The free half is the average move and how many reports it rests on.")
    leak(xray_leaked, f"more than {FREE_XRAY_BASES} base(s) of history",
         "This is the field that made the old account gate decorative for "
         "months.")

    presets = sorted((out / "backtest" / "presets").glob("*.json"))
    preset_leaked: list[str] = []
    for path in presets:
        if path.name == "index.json":
            continue
        payload = _load(path)
        if "__unreadable__" in payload:
            failures.append(f"{path.name} could not be read: {payload['__unreadable__']}")
            continue
        present = [key for key in BACKTEST_GATED_KEYS if payload.get(key)]
        if present:
            preset_leaked.append(f"{path.stem} ({', '.join(present)})")
    print(f"  backtest/presets/   {max(len(presets) - 1, 0)} preset(s)   "
          f"{len(preset_leaked)} carrying gated keys")
    if preset_leaked:
        failures.append(
            f"{len(preset_leaked)} backtest preset(s) still publish "
            f"{' and '.join(BACKTEST_GATED_KEYS)}: {', '.join(preset_leaked)}.")

    # The screener covers the whole universe, so any screen column in it would
    # hand back every Forming list at once. It carries none by design.
    screener_path = out / "screener.json"
    if screener_path.exists():
        screener = _load(screener_path)
        cols = [str(c).lower() for c in screener.get("cols", [])]
        bad = [c for c in cols if "screen" in c or "stage" in c or "forming" in c]
        print(f"  screener.json       {screener.get('n')} row(s), {len(cols)} column(s)")
        if bad:
            failures.append(
                f"screener.json carries screen columns ({', '.join(bad)}). It covers "
                f"the whole universe, so screen membership there gives away the "
                f"Forming lists the screens withhold.")

    # The staging directory is not part of the tree, and a tree that contains
    # it has had the gated content copied into the thing that gets pushed.
    strays = [p for p in out.rglob("*") if p.is_dir() and p.name == "gated"]
    if strays:
        failures.append(
            f"a directory named 'gated' is inside the published tree: "
            f"{', '.join(str(p) for p in strays)}. That tree is force-pushed to "
            f"a public branch whole.")

    # ---- the tighter split (2026-12) ---------------------------------------
    # Each of these files was published whole before; each is a sample now.
    # A file with no `gated` flag is one from before the change and is checked
    # only once the nightly has rewritten it, which the latest session's has.
    feed = sorted(p for p in (out / "breakouts").glob("????-??-??.json"))
    if feed:
        latest = _load(feed[-1])
        rows = latest.get("setups") or []
        print(f"  breakouts/{feed[-1].name}  {len(rows)} of {latest.get('count')} published")
        if len(rows) > FREE_BREAKOUT_ROWS:
            failures.append(
                f"breakouts/{feed[-1].name} publishes {len(rows)} breakouts; the free "
                f"sample is the strongest {FREE_BREAKOUT_ROWS}.")

    diff_path = out / "screens" / "diff.json"
    if diff_path.exists():
        named = [f"{key}/{len(entry.get('newly_forming') or [])}"
                 for key, entry in (_load(diff_path).get("screens") or {}).items()
                 if entry.get("newly_forming")]
        if named:
            failures.append(
                "screens/diff.json names stocks that started forming "
                f"({', '.join(named)}). Forming is the stage a free reader sees none of.")

    if screener_path.exists():
        screener = _load(screener_path)
        if screener.get("rows"):
            failures.append(
                f"screener.json publishes {len(screener['rows'])} rows. The whole "
                "universe is the subscriber's; the public file is each preset's sample.")
        # Which long-term presets a stock passes, and its gold star, are the
        # subscriber's: the free rows carry both columns empty.
        cols = screener.get("cols") or []
        gold_at = [cols.index(k) for k in ("stars", "passes") if k in cols]
        starred = sorted({str(r[0]) for rows in (screener.get("samples") or {}).values() for r in rows
                          if any(i < len(r) and r[i] not in (None, [], 0) for i in gold_at)})
        if starred or screener.get("gold_since"):
            failures.append(f"screener.json gives away gold stars or preset passes: {', '.join(starred[:10]) or 'gold_since'}.")
        big = [f"{key or 'all'} ({len(rows)})" for key, rows in (screener.get("samples") or {}).items()
               if len(rows) > FREE_SCREENER_ROWS]
        if big:
            failures.append(f"screener.json samples run past {FREE_SCREENER_ROWS} rows: {', '.join(big)}.")

    early_path = out / "market" / "early-leaders.json"
    if early_path.exists():
        early = _load(early_path)
        leaders, watch, themes = (len(early.get(k) or []) for k in ("leaders", "watch", "themes"))
        print(f"  early-leaders.json  {leaders} leader(s), {watch} watched, {themes} theme(s) published")
        if leaders > FREE_EARLY_ROWS or watch or themes > FREE_EARLY_THEMES:
            failures.append(
                f"market/early-leaders.json publishes {leaders} leaders, {watch} watched and "
                f"{themes} themes; free is {FREE_EARLY_ROWS}, none and {FREE_EARLY_THEMES}.")

    board_path = out / "market" / "etfs.json"
    if board_path.exists():
        funds_on_screens = len(_load(board_path).get("screens") or [])
        if funds_on_screens > FREE_FUND_SETUPS:
            failures.append(
                f"market/etfs.json publishes {funds_on_screens} fund setups; free is {FREE_FUND_SETUPS}.")

    funds_path = out / "market" / "funds.json"
    if funds_path.exists():
        funds = _load(funds_path)
        long_lists = [f"{key} ({len(entry.get('rows') or [])})"
                      for key, entry in (funds.get("lists") or {}).items()
                      if len(entry.get("rows") or []) > FREE_FUND_ROWS]
        named = [f.get("name") for f in funds.get("funds") or []
                 if any(f.get(field) for field in FUND_PAID_FIELDS)]
        print(f"  market/funds.json   {len(funds.get('funds') or [])} fund(s), "
              f"{len(named)} with holdings published")
        if long_lists:
            failures.append(f"market/funds.json lists run past {FREE_FUND_ROWS} rows: {', '.join(long_lists)}.")
        if named:
            failures.append(
                f"market/funds.json publishes what {len(named)} fund(s) hold ({', '.join(named[:5])}...). "
                "Which fund holds what is the subscriber's.")

    filings_path = out / "market" / "filings.json"
    if filings_path.exists():
        filed = _load(filings_path)
        long_lists = [f"{key} ({len(entry.get('rows') or [])})"
                      for key, entry in (filed.get("lists") or {}).items()
                      if len(entry.get("rows") or []) > FREE_FILING_ROWS]
        print(f"  market/filings.json   {len(filed.get('lists') or {})} list(s), "
              f"{len(long_lists)} past the free rows")
        if long_lists:
            failures.append(
                f"market/filings.json lists run past {FREE_FILING_ROWS} rows: {', '.join(long_lists)}.")
        on_screen = ((filed.get("lists") or {}).get("setups") or {}).get("rows") or []
        if on_screen:
            failures.append(
                f"market/filings.json names {len(on_screen)} stock(s) as on a screen "
                f"({', '.join(str(r.get('symbol')) for r in on_screen[:5])}). Which stocks are on a "
                "screen is the subscriber's.")

    calendar_path = out / "catalysts" / "upcoming.json"
    if calendar_path.exists():
        calendar = _load(calendar_path)
        supply = calendar.get("supply") or {}
        kinds = set((supply.get("type_labels") or {}))
        loose = [e for e in calendar.get("events") or [] if e.get("type") in kinds]
        print(f"  catalysts/upcoming.json  {len(supply.get('events') or [])} of "
              f"{supply.get('count', 0)} supply date(s) published")
        if len(supply.get("events") or []) > FREE_BOARD_ROWS or loose:
            failures.append(
                f"catalysts/upcoming.json publishes {len(supply.get('events') or []) + len(loose)} "
                "lock-up and buyback dates; the free calendar carries a first few.")

    for board_name in ("levels.json", "analysts.json"):
        board_path = out / "market" / board_name
        if not board_path.exists():
            continue
        board = _load(board_path)
        long_lists = [f"{key} ({len(entry.get('rows') or [])})"
                      for key, entry in (board.get("lists") or {}).items()
                      if len(entry.get("rows") or []) > FREE_BOARD_ROWS]
        print(f"  market/{board_name:<16}{len(board.get('lists') or {})} list(s), "
              f"{len(long_lists)} past the free rows")
        if long_lists:
            failures.append(
                f"market/{board_name} lists run past {FREE_BOARD_ROWS} rows: {', '.join(long_lists)}.")

    buybacks_path = out / "market" / "buybacks.json"
    if buybacks_path.exists():
        buybacks = _load(buybacks_path)
        long_lists = [f"{key} ({len(entry.get('rows') or [])})"
                      for key, entry in (buybacks.get("lists") or {}).items()
                      if len(entry.get("rows") or []) > FREE_BUYBACK_ROWS]
        print(f"  market/buybacks.json   {len(buybacks.get('lists') or {})} list(s), "
              f"{len(long_lists)} past the free rows")
        if long_lists:
            failures.append(
                f"market/buybacks.json lists run past {FREE_BUYBACK_ROWS} rows: {', '.join(long_lists)}.")

    open_pages: list[str] = []
    stock_paths = sorted((out / "stocks").glob("*.json")) if (out / "stocks").is_dir() else []
    for path in stock_paths:
        payload = _load(path)
        if any(payload.get(key) is not None for key in STOCK_PAID_KEYS):
            open_pages.append(path.stem)
    print(f"  stocks/             {len(open_pages)} of {len(stock_paths)} page(s) carry levels or options")
    if len(open_pages) > FREE_PAGE_SYMBOLS:
        failures.append(
            f"{len(open_pages)} stock files carry levels or the options read "
            f"({', '.join(open_pages[:8])}...). Those tabs are the subscriber's on all but "
            f"{FREE_PAGE_SYMBOLS} sample pages.")

    fund_paths = sorted((out / "etfs").glob("*.json")) if (out / "etfs").is_dir() else []
    open_funds = [p.stem for p in fund_paths
                  if any(_load(p).get(key) is not None for key in FUND_PAID_KEYS)]
    stray = [s for s in open_funds if s not in FREE_FUND_PAGES]
    if stray:
        failures.append(
            f"{len(stray)} fund files carry levels ({', '.join(stray[:8])}...); only "
            f"{', '.join(FREE_FUND_PAGES)} keep them.")

    return failures


def main() -> int:
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "out")
    if not out.exists():
        print(f"No tree at {out}. Build one with `python -m cli publish` first.")
        return 1

    print(f"What the public tree at {out} actually contains")
    print("-" * 72)
    failures = check(out)
    print()
    if failures:
        print("FAILED — the public tree carries content the paywall withholds:")
        for line in failures:
            print(f"  - {line}")
        return 1
    print("PASSED — nothing gated appears in the tree that gets published.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
