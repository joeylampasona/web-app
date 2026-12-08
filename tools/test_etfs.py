"""Offline: the Indexes & ETFs page's funds, and the index levels from Yahoo.

    python tools/test_etfs.py
"""
from __future__ import annotations

import datetime as dt
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from data import index_levels, settings          # noqa: E402
from data.market import Market                    # noqa: E402
from data.types import Bar                        # noqa: E402
from rankings import etfs                         # noqa: E402

FAILED: list[str] = []


def check(label: str, got, want) -> None:
    ok = got == want
    print(f"  {'ok ' if ok else 'FAIL'} {label:<64} {got!r}"
          + ("" if ok else f"   want {want!r}"))
    if not ok:
        FAILED.append(label)


def sessions(end: dt.date, n: int) -> list[dt.date]:
    out, d = [], end
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d -= dt.timedelta(days=1)
    return out[::-1]


AS_OF = dt.date(2026, 12, 4)
DATES = sessions(AS_OF, 300)


def bars(symbol: str, closes: list[float]) -> list[Bar]:
    dates = DATES[-len(closes):]
    return [Bar(symbol=symbol, date=d, open=c, high=c, low=c, close=c, volume=1_000_000)
            for d, c in zip(dates, closes)]


def market(series: dict[str, list[Bar]], universe: list[str]) -> Market:
    return Market(as_of=AS_OF, calendar=DATES, universe=universe, series=series, refs={})


print("The configured list:")
symbols = settings.etf_symbols()
check("about a hundred funds", 80 <= len(symbols) <= 110, True)
check("each listed once", len(symbols), len(set(symbols)))
check("no leveraged or inverse funds",
      [s for s in symbols if s in {"TQQQ", "SQQQ", "SOXL", "SOXS", "UVXY", "SPXL", "SH"}], [])
check("the VIX is an index, not a fund", "VIX" in symbols or "^VIX" in symbols, False)
check("five indexes from Yahoo", [s for s, _, _ in index_levels.configured()],
      ["^GSPC", "^IXIC", "^DJI", "^RUT", "^VIX"])

print("\nOne fund's reading:")
rising = [100 * (1.001 ** i) for i in range(300)]
row = etfs.read(market({"SPY": bars("SPY", rising)}, []), "SPY", "S&P 500")
check("the close", row["close"], round(rising[-1], 2))
check("a day's return", row["d1"], round((rising[-1] / rising[-2] - 1) * 100, 2))
check("three months", row["m3"], round((rising[-1] / rising[-64] - 1) * 100, 2))
check("at its high", row["from_high"], 0.0)
check("above its 200-day", row["vs200"] > 0, True)
check("a 63-point shape, 0 to 100", (len(row["spark"]), min(row["spark"]), max(row["spark"])), (63, 0, 100))
check("year to date from the last 2025 close",
      row["ytd"], round((rising[-1] / [b.close for b in bars("SPY", rising) if b.date.year == 2025][-1] - 1) * 100, 2))

short = etfs.read(market({"NEW": bars("NEW", rising[-40:])}, []), "NEW", "New fund")
check("a young fund has no 200-day reading", short["vs200"], None)
check("and no three-month return", short["m3"], None)

broken = rising[:]
broken[-10:] = [c * 2 for c in broken[-10:]]            # an unadjusted 2-for-1 in reverse
bad = etfs.read(market({"BAD": bars("BAD", broken)}, []), "BAD", "Bad print")
check("a one-day doubling is flagged, not measured", (bad.get("suspect"), "m1" in bad), (True, False))

print("\nThe board, and the stocks kept out of it:")
series = {s: bars(s, [100 * ((1 + k / 1000) ** i) for i in range(300)])
          for k, s in enumerate(symbols[:6])}
series["AAPL"] = bars("AAPL", rising)                    # a stock in the universe
board, files = etfs.compute(market(series, universe=["AAPL"]))
listed = [r["symbol"] for g in board["groups"] for r in g["rows"]]
check("only configured funds, never a universe stock", "AAPL" in listed, False)
check("funds with no bars are named as missing", len(board["missing"]), len(symbols) - 6)
ranks = {r["symbol"]: r["rs"] for g in board["groups"] for r in g["rows"]}
check("RS ranks the funds 1-99, strongest highest",
      (ranks[symbols[0]], ranks[symbols[5]]), (1, 99))
check("a file per fund, with bars and the 200-day aligned",
      (len(files), len(files[symbols[0]]["bars"]), len(files[symbols[0]]["sma200"])), (6, 300, 300))
check("its group's other funds ride along as peers",
      symbols[1] in [p["symbol"] for p in files[symbols[0]]["peers"]], True)

sector = next(s for s in settings.sector_funds() if s not in symbols)
series[sector] = bars(sector, rising)
board, files = etfs.compute(market(series, universe=["AAPL"]))
check("a Sectors-page fund is read, off the map",
      (sector in [r["symbol"] for r in board["others"]],
       sector in [r["symbol"] for g in board["groups"] for r in g["rows"]]), (True, False))
check("and gets a page, unranked", (sector in files, files[sector]["rs"]), (True, None))

print("\nLevels and screens:")
spy_file = files[symbols[0]]
check("levels ride on every fund file", "levels" in spy_file and "avwap" in spy_file, True)
check("a year's VWAP anchor", [a["anchor"] for a in spy_file["avwap"]].count("year"), 1)
check("no IPO screen for funds", "ipo" in etfs.FUND_SCREENS, False)
check("the board lists only building or fresh setups",
      all(r["stage"] in ("forming", "fresh_breakout") for r in board["screens"]), True)
check("screens never run on a stock", all(r["symbol"] != "AAPL" for r in board["screens"]), True)

print("\nIndex levels:")
closes = [(d, 5000 + i) for i, d in enumerate(DATES)]
ok = index_levels.fetch(AS_OF, download=lambda syms: {s: closes for s in syms})
check("all five read", ok["available"], 5)
check("the level", ok["rows"][0]["close"], float(5000 + len(DATES) - 1))
stale = [(d, c) for d, c in closes if d < AS_OF]
old = index_levels.fetch(AS_OF, download=lambda syms: {s: stale for s in syms})
check("an old close is missing, not printed", (old["available"], "close" in old["rows"][0]), (0, False))
check("and says which day Yahoo had", "2026-12-03" in old["rows"][0]["why"], True)


def refuse(_):
    raise ConnectionError("blocked")


down = index_levels.fetch(AS_OF, download=refuse)
check("a refusal never raises", down["available"], 0)
check("and says Yahoo did not answer", down["rows"][4]["why"], "Yahoo did not answer tonight")
check("the VIX tracks no fund", down["rows"][4]["tracks"], None)

print()
if FAILED:
    print(f"{len(FAILED)} failed")
    sys.exit(1)
print("all passed")
