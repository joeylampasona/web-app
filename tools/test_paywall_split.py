"""Offline: the tighter free/paid split (2026-12).

Each file that used to be published whole is a sample now, and the whole of
it goes to subscribers. These check the sample is what the page promises and
that nothing paid is left in the public half.

    python tools/test_paywall_split.py
"""
from __future__ import annotations

import datetime as dt
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from publish import gated, screener               # noqa: E402

FAILED: list[str] = []
DAY = dt.date(2026, 12, 8)


def check(label: str, got, want) -> None:
    ok = got == want
    print(f"  {'ok ' if ok else 'FAIL'} {label:<66} {got!r}"
          + ("" if ok else f"   want {want!r}"))
    if not ok:
        FAILED.append(label)


print("screens")
check("a screen's free sample is five a stage", gated.FREE_SCREEN_ROWS, 5)
public, whole = gated.split_screen({"setups": {
    "forming": [{"symbol": f"F{i}"} for i in range(8)],
    "fresh_breakout": [{"symbol": f"B{i}"} for i in range(8)]}})
check("forming publishes no names", public["setups"]["forming"], [])
check("fresh publishes five", len(public["setups"]["fresh_breakout"]), 5)
check("the subscriber's copy is whole", len(whole["setups"]["fresh_breakout"]), 8)

print("\nbreakouts by session")
feed = {"date": "2026-12-08", "count": 9, "metric_set": [],
        "setups": [{"symbol": f"S{i}", "rs_rating": rs} for i, rs in
                   enumerate([40, 99, 71, "n/a", 88, 95, 60, 97, 12])]}
public, whole = gated.split_breakouts(feed)
check("the strongest five by RS, strongest first",
      [r["rs_rating"] for r in public["setups"]], [99, 97, 95, 88, 71])
check("the true count stays", public["count"], 9)
check("the public file says it is a sample", (public["gated"], public["free_rows"]), (True, 5))
check("the subscriber's copy is whole", len(whole["setups"]), 9)
check("the original is not trimmed in place", len(feed["setups"]), 9)

print("\nwhat changed on each screen")
diff = {"as_of": "2026-12-08", "screens": {"vcp": {
    "broke_out_today": ["AAA", "BBB", "CCC"], "newly_forming": ["DDD", "EEE"],
    "left": [{"symbol": "AAA", "from": "fresh_breakout", "to": "climbing", "reason": ""},
             {"symbol": "ZZZ", "from": "forming", "to": None, "reason": ""}], "total": 9}}}
free = gated.free_diff(diff, {"AAA", "DDD"})["screens"]["vcp"]
check("breakouts name only what the public pages show", free["broke_out_today"], ["AAA"])
check("and count all of them", free["broke_out_today_count"], 3)
check("newly forming names nobody, even a free name", free["newly_forming"], [])
check("and counts them", free["newly_forming_count"], 2)
check("a name that moved on is named only if it is public",
      ([r["symbol"] for r in free["left"]], free["left_count"]), (["AAA"], 2))
check("the total is untouched", free["total"], 9)

print("\nthe screener")
C = screener.COLS


def stock(symbol, **over):
    base = dict(symbol=symbol, name=symbol, industry="x", close=50, r1=0, r5=0, r21=0, r63=0, hi52=-20,
                lo52=10, rvol=1.0, dvol=2e6, ma=0, ema=-1, avgvol=600_000, vol=600_000, setup=None,
                mcap=1e9, rs=50, rs3=0, sp500=0, sigs=[], earn=None, early=None,
                pe=None, ps=None, growth=None, opm=None, fcfy=None, div=None,
                insb=None, bb=None, shr=None, fnd=None, dtc=None, nde=None, burn=None)
    base.update(over)
    return [base[c] for c in C]


rows = ([stock(f"UP{i}", ma=3, rvol=1.5 + i, ema=1) for i in range(7)]
        + [stock(f"DN{i}", ma=0, rvol=2.0 + i) for i in range(2)]
        + [stock(f"LD{i}", ma=7, hi52=-2, ema=1, dvol=6e6, r21=i) for i in range(6)]
        + [stock("EARLY", early=[4, 1], rs=91), stock("WATCH", early=[2, 0], rs=95)]
        + [stock("THIN", ma=3, rvol=9, avgvol=100_000)]
        + [stock("CHEAP", pe=9.0, fcfy=8.0, mcap=5e9), stock("LOSS", pe=None, fcfy=9.0, mcap=5e9),
           stock("FAST", growth=40.0, opm=12.0, rs=85, mcap=3e9), stock("FASTLOSS", growth=60.0, opm=-5.0, rs=90, mcap=3e9),
           stock("FORT", opm=31.0, fcfy=4.0, growth=9.0, ma=7, mcap=50e9),
           stock("PAYER", div=4.2, pe=22.0, fcfy=6.0, mcap=9e9), stock("STRETCH", div=7.0, pe=22.0, fcfy=2.0, mcap=9e9),
           stock("ONSALE", ps=1.4, mcap=3e9), stock("SMALLSALE", ps=0.8, mcap=1.5e9), stock("RICH", ps=6.0, mcap=40e9),
           stock("FALLEN", ps=1.6, hi52=-58.0, mcap=90e9),
           stock("TURNING", ps=1.2, hi52=-45.0, mcap=20e9, ma=2, rs3=22),
           stock("GARP", pe=14.0, growth=20.0, rs=72, mcap=8e9),
           stock("R40", growth=30.0, opm=15.0, mcap=2e9),
           stock("CASHY", fcfy=11.0, opm=9.0, mcap=30e9),
           stock("RUNUP", earn=14, ma=2, rs=80),
           stock("INSIDE", insb=450_000, hi52=-35.0),
           stock("BUYER", bb=4.2, shr=-3.1, hi52=-33.0),
           stock("CROWD", fnd=7),
           stock("SHORTY", dtc=6.5, ma=2, rs3=12),
           # Small, cheap on sales, a sound balance sheet and insiders buying; then
           # the same company failing one test at a time.
           *[stock(name, **{**dict(ps=1.1, nde=20, burn=0, insb=300_000, mcap=8e8), **over}) for name, over in (
               ("TINY", {}), ("NETCASH", {"nde": -40, "insb": 900_000}), ("OWES", {"nde": 51}),
               ("BURNS", {"burn": 1}), ("NOSHEET", {"nde": None}), ("NOBUYS", {"insb": 0}),
               ("PRICY", {"ps": 2.1}), ("TOOBIG", {"mcap": 2.1e9}), ("MICRO", {"mcap": 2e8}))],
           stock("BOTH", ps=1.1, nde=0, burn=0, insb=200_000, mcap=8e8, hi52=-40.0),
           # Value, a cash machine and funds piling in: three different ideas, a gold star.
           stock("GOLDY", pe=10.0, fcfy=9.0, opm=12.0, mcap=6e9, fnd=6)])
public, whole = gated.split_screener({"as_of": "2026-12-08", "cols": C, "presets": screener.PRESETS,
                                      "rows": rows, "n": len(rows)})
check("the public file has no table", "rows" in public, False)
check("the subscriber's has all of it", len(whole["rows"]), len(rows))
check("every preset has an entry, and the unfiltered table",
      sorted(public["samples"]), sorted(["", *screener.PRESETS]))
check("the long-term presets are counted", all(public["counts"][k] >= 1 for k in screener.LONG_TERM), True)
check("and sampled not at all", [public["samples"][k] for k in screener.LONG_TERM], [[]] * len(screener.LONG_TERM))
found = {k: [r[C.index("symbol")] for r in whole["rows"] if gated._screener_presets(C)[k][0](r)]
         for k in screener.LONG_TERM if k != "gold"}
check("value wants positive earnings, not just cash flow", sorted(found["value"]), ["CHEAP", "GOLDY"])
check("growth wants the growth at a profit", found["growth"], ["FAST"])
check("quality", found["quality"], ["FORT"])
check("a dividend its free cash flow does not cover is left out", found["div"], ["PAYER"])
check("under 2.5x sales, at $2B and up", sorted(found["sales"]), ["FALLEN", "ONSALE", "TOOBIG", "TURNING"])
check("fallen and cheap: an Intel, not a cheap stock near its high", sorted(found["fallen"]), ["FALLEN", "TURNING"])
check("turning: the one back over its 50-day with RS rising", found["turning"], ["TURNING"])
check("GARP", found["garp"], ["GARP"])
check("rule of 40 adds growth and margin, so fast growth at a small loss counts",
      sorted(found["rule40"]), ["FAST", "FASTLOSS", "FORT", "R40"])
check("cash machines", sorted(found["cash"]), ["CASHY", "GOLDY"])
check("insiders buying the dip", sorted(found["insiders"]), ["BOTH", "INSIDE"])
check("small caps insiders are buying: one failed test is out, and so is an unknown balance sheet",
      sorted(found["small"]), ["BOTH", "NETCASH", "TINY"])
check("most bought first", whole["members"]["small"], ["NETCASH", "TINY", "BOTH"])
check("buying back with the count falling", found["buyback"], ["BUYER"])
check("funds piling in", sorted(found["funds"]), ["CROWD", "GOLDY"])
check("squeeze setup", found["squeeze"], ["SHORTY"])
runup = [r[C.index("symbol")] for r in whole["rows"] if gated._screener_presets(C)["runup"][0](r)]
check("earnings run-up, a tape preset sampled in public", (runup, public["samples"]["runup"][0][0]), (["RUNUP"], "RUNUP"))
check("the two lists of long-term presets agree", gated.LONG_TERM_PRESETS, screener.LONG_TERM)
check("no sample runs past five", max(len(v) for v in public["samples"].values()), 5)
sym = C.index("symbol")
check("Finviz upside: highest relative volume first, thin names out",
      [r[sym] for r in public["samples"]["fvup"]], ["UP6", "UP5", "UP4", "UP3", "UP2"])
check("and it counts every match", public["counts"]["fvup"], 7)
check("Finviz downside finds the names under both averages",
      [r[sym] for r in public["samples"]["down"]], ["DN1", "DN0"])
check("Leaders: near the high, by the month's return",
      [r[sym] for r in public["samples"]["lead"]], ["LD5", "LD4", "LD3", "LD2", "LD1"])
check("Early leaders wants the core signs, not just some",
      [r[sym] for r in public["samples"]["early"]], ["EARLY"])
check("the same presets the page offers", sorted(k for k in public["samples"] if k), sorted(screener.PRESETS))
WC = whole["cols"]
gold_of = {r[WC.index("symbol")]: (r[WC.index("stars")], r[WC.index("passes")]) for r in whole["rows"]}
check("the gold columns join the end of both tables", (WC[-2:], public["cols"][-2:]), (["stars", "passes"],) * 2)
check("three different ideas is a gold star", gold_of["GOLDY"], (3, ["value", "cash", "funds"]))
check("the three cheap-on-sales presets are one idea", gold_of["TURNING"], (1, ["sales", "fallen", "turning"]))
check("the two insider presets are one idea", gold_of["BOTH"], (1, ["insiders", "small"]))
check("two ideas is not gold", gold_of["FAST"][0], 2)
check("a stock passing no long-term preset carries nothing", gold_of["UP0"], (None, None))
check("the gold stars, counted in public", public["counts"]["gold"], 1)
check("and named only for the subscriber", (whole["members"]["gold"], "members" in public), (["GOLDY"], False))
check("each preset's names in its own order, for Ask and the record",
      whole["members"]["fvup"][:3], ["UP6", "UP5", "UP4"])
check("no free row carries a star or a pass",
      {tuple(r[-2:]) for rows_ in public["samples"].values() for r in rows_}, {(None, None)})
check("the business columns: a multiple on a loss is null",
      screener.business({"revenue_ttm": 100.0, "net_income_ttm": -5.0, "fcf_ttm": 10.0, "revenue_growth": 12.0,
                         "op_margin": 8.0}, 1000.0, {"annual": 2.0}, 50.0), [None, 10.0, 12.0, 8.0, 1.0, 4.0])

print("\nearly leaders")
early = {"as_of": "2026-12-08", "labels": {}, "rules": {},
         "leaders": [{"symbol": f"L{i}"} for i in range(7)],
         "watch": [{"symbol": f"W{i}"} for i in range(4)],
         "themes": [{"slug": f"t{i}"} for i in range(6)]}
public, whole = gated.split_early(early)
check("three leaders", [r["symbol"] for r in public["leaders"]], ["L0", "L1", "L2"])
check("none of the watch list", public["watch"], [])
check("three themes", len(public["themes"]), 3)
check("the counts say what is behind it", public["counts"], {"leaders": 7, "watch": 4, "themes": 6})
check("the subscriber's copy is whole", (len(whole["leaders"]), len(whole["watch"])), (7, 4))

print("\nstock and fund pages")
caps = {"AAA": 5e12, "BBB": 4e12, "CCC": 3e12, "DDD": 2e12, "EEE": 1e12, "FFF": 9e11, "GGG": None}
free = gated.free_page_symbols(caps)
check("the five largest companies keep their page whole", sorted(free), ["AAA", "BBB", "CCC", "DDD", "EEE"])
page = {"symbol": "FFF", "name": "F", "levels": {"close": 1}, "avwap": [1], "options_read": {"iv30": 40},
        "implied_cone": [1, 2], "buyback": {"spent_ttm": 1}, "filings": {"rows": [1]}, "history": {"months": [1]}, "rating_changes": [{"firm": "X"}], "supply_dates": [{"type": "lockup_end"}], "bars": [1], "setups": []}
public, paid = gated.split_stock(page, free, DAY)
check("a locked page publishes none of the four", [k for k in gated.STOCK_PAID_KEYS if k in public], [])
check("and says both tabs are locked", (public["levels_gated"], public["options_gated"]), (True, True))
check("the rest of the page is untouched", (public["bars"], public["name"]), ([1], "F"))
check("the subscriber's row holds them all", sorted(paid.payload), sorted(gated.STOCK_PAID_KEYS))
check("at a path the gate's route accepts", paid.path, "stocks/paid/fff.json")
public, paid = gated.split_stock(dict(page, symbol="AAA"), free, DAY)
check("a sample page keeps everything", (public["levels"], paid, public["levels_gated"]), ({"close": 1}, None, False))
public, paid = gated.split_stock({"symbol": "GGG", "levels": None, "avwap": None, "options_read": None,
                                  "implied_cone": None}, free, DAY)
check("a stock with nothing to lock is not called locked",
      (public["levels_gated"], public["options_gated"], paid), (False, False, None))
public, paid = gated.split_stock(dict(page, symbol="HHH", options_read=None, implied_cone=None), free, DAY)
check("no option chain: levels locked, options not", (public["levels_gated"], public["options_gated"]), (True, False))

fund = {"symbol": "XLK", "levels": {"close": 1}, "avwap": [1], "bars": [1]}
public, paid = gated.split_fund(fund, DAY)
check("a fund page locks its levels", ("levels" in public, public["levels_gated"], paid.path),
      (False, True, "etfs/paid/xlk.json"))
public, paid = gated.split_fund(dict(fund, symbol="SPY"), DAY)
check("SPY keeps them", ("levels" in public, paid), (True, None))
board = {"as_of": "2026-12-08", "screens": [{"symbol": f"E{i}"} for i in range(9)], "groups": []}
public, paid = gated.split_fund_screens(board, DAY)
check("three fund setups are free", len(public["screens"]), 3)
check("all of them go to subscribers", len(paid.payload["screens"]), 9)

print("\nhedge funds")
from publish import funds as funds_mod            # noqa: E402
desk = {"period": "2026-09-30", "counted": 3, "tracked": 4, "by_ticker": {
    "AAA": {"n": 3, "new": 2, "added": 1, "trimmed": 0, "sold": 0, "value": 9e9, "funds": [
        {"name": "Alpha", "change": "new", "pct": 5.0}, {"name": "Beta", "change": "new", "pct": 1.0},
        {"name": "Gamma", "change": "increased", "pct": 2.0}]},
    "BBB": {"n": 1, "new": 0, "added": 0, "trimmed": 1, "sold": 2, "value": 1e9, "funds": [
        {"name": "Alpha", "change": "decreased", "pct": 9.0}, {"name": "Beta", "change": "sold", "pct": 0.0},
        {"name": "Gamma", "change": "sold", "pct": 0.0}]},
    **{f"X{i}": {"n": 1, "new": 1, "added": 0, "trimmed": 0, "sold": 0, "value": 1e6 * (i + 1), "funds": [
        {"name": "Alpha", "change": "new", "pct": 0.1}]} for i in range(8)}}}
whole = funds_mod.build(desk, {"AAA": "Triple A", "BBB": "Triple B"}, {"AAA"})
check("nothing before the desk sends a table", funds_mod.build(None, {}, set()), None)
check("most widely held: most funds first, then the larger holding", [r["symbol"] for r in whole["lists"]["held"]["rows"]][:2], ["AAA", "BBB"])
check("most new positions", whole["lists"]["new"]["rows"][0]["symbol"], "AAA")
check("most sold out of", [(r["symbol"], r["sold"]) for r in whole["lists"]["sold"]["rows"]], [("BBB", 2)])
check("a stock outside the universe has no page to link", [r["page"] for r in whole["lists"]["held"]["rows"]][:2], [True, False])
alpha = next(f for f in whole["funds"] if f["name"] == "Alpha")
check("a fund's counts", (alpha["positions"], alpha["new"], alpha["trimmed"], alpha["sold"]), (10, 9, 1, 0))
check("its largest positions, by share of its book", [p["symbol"] for p in alpha["top"]][:2], ["BBB", "AAA"])
check("what it opened", alpha["opened"][0]["symbol"], "AAA")
beta = next(f for f in whole["funds"] if f["name"] == "Beta")
check("what a fund sold out of is not a position", (beta["positions"], [p["symbol"] for p in beta["exited"]]), (1, ["BBB"]))
public, kept = gated.split_funds(whole)
check("free is five rows a list, with the true total",
      (len(public["lists"]["new"]["rows"]), public["lists"]["new"]["total"]), (5, 9))
check("and every fund's name and counts, with no holdings",
      sorted(public["funds"][0]), ["added", "name", "new", "positions", "sold", "trimmed"])
check("the subscriber's copy keeps them", len(kept["funds"][0]["top"]) > 0, True)

print("\nthe sweep")
check("past sessions' breakouts are kept, not swept nightly", gated.KEEP_DAYS.get("breakouts", 0) >= 30, True)

print()
if FAILED:
    print(f"{len(FAILED)} failed")
    sys.exit(1)
print("all passed")
