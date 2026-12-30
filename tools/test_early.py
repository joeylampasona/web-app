"""Offline: the Early leaders signs and the screener's row arithmetic.

    python tools/test_early.py
"""
from __future__ import annotations

import datetime as dt
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from data.types import Bar                        # noqa: E402
from publish import screener                      # noqa: E402
from rankings import early                        # noqa: E402

FAILED: list[str] = []


def check(label: str, got, want) -> None:
    ok = got == want
    print(f"  {'ok ' if ok else 'FAIL'} {label:<64} {got!r}"
          + ("" if ok else f"   want {want!r}"))
    if not ok:
        FAILED.append(label)


def line(*legs: tuple[float, float, int]) -> list[float]:
    out: list[float] = []
    for a, b, n in legs:
        out += [a + (b - a) * i / n for i in range(n)]
    return out


print("A new uptrend starting:")
# A year falling, months flat, then a turn: the shape the sign is for.
turn = line((110, 60, 340), (60, 60, 80), (60, 90, 80))
got = early.new_uptrend(turn)
check("a fall, a flat stretch, then a turn up", got["ok"], True)
check("it spent that stretch under its 200-day", got["share_below"] >= 50, True)
steady = line((40, 120, 420))
check("a stock that never left its uptrend is not one", early.new_uptrend(steady)["ok"], False)
falling = line((120, 40, 420))
check("nor one still falling", early.new_uptrend(falling)["ok"], False)
check("too little history is unknown, not no", early.new_uptrend(turn[-200:]), None)
check("asked 80 sessions earlier, before the turn, it was not there",
      early.new_uptrend(turn, offset=80)["ok"], False)

print("\nThe other signs:")
check("RS from 45 to 85 is waking", early.rs_waking(85, 45), True)
check("RS from 75 to 85 was already strong", early.rs_waking(85, 75), False)
check("an unranked stock is unknown", early.rs_waking("not ranked yet", 40), None)
q = lambda *rev: [{"revenue": r} for r in rev]     # noqa: E731
check("sales growth 10%, 20%, 30% is speeding up",
      early.sales_accelerating(q(100, 100, 100, 100, 110, 120, 130)), True)
check("growth 30%, 20%, 10% is slowing",
      early.sales_accelerating(q(100, 100, 100, 100, 130, 120, 110)), False)
check("rising growth that is still negative does not count",
      early.sales_accelerating(q(100, 100, 100, 100, 70, 80, 90)), False)
check("too few quarters is unknown", early.sales_accelerating(q(100, 110, 120)), None)
check("a missing quarter is unknown",
      early.sales_accelerating(q(100, 100, None, 100, 110, 120, 130)), None)
check("more funds adding than selling", early.funds_buying({"new": 2, "added": 3, "trimmed": 1, "sold": 0}), True)
check("more selling", early.funds_buying({"new": 0, "added": 1, "trimmed": 2, "sold": 2}), False)
check("no fund data is unknown", early.funds_buying(None), None)
check("a group up over one and three months", early.group_turning({"rs_change_m1": 3.0, "rs_change_m3": 8.0}), True)
check("a one-month bounce is not a turn", early.group_turning({"rs_change_m1": 3.0, "rs_change_m3": -4.0}), False)

print("\nThe screener's rows:")
C = {c: i for i, c in enumerate(screener.COLS)}
check("no screen, stage or forming column",
      [c for c in screener.COLS if "screen" in c or "stage" in c or "forming" in c], [])
D0 = dt.date(2025, 1, 1)


def bars(closes: list[float], volume: float = 1_000_000, last_volume: float | None = None) -> list[Bar]:
    out = [Bar("X", D0 + dt.timedelta(days=i), c, c, c, c, volume) for i, c in enumerate(closes)]
    if last_volume is not None:
        b = out[-1]
        out[-1] = Bar(b.symbol, b.date, b.open, b.high, b.low, b.close, last_volume)
    return out


def row(closes, **kw):
    base = dict(name="X Corp", industry="Software", cap=5e9, rs=91, rs3=12, sp500=True,
                sigs=["GAP"], earn=9, early={"met": 3, "core": True})
    base.update(kw)
    return screener.row("X", bars(closes, last_volume=kw.pop("last_volume", None) if "last_volume" in kw else None), **base)


up = line((50, 100, 260))
r = screener.row("X", bars(up, last_volume=2_000_000), name="X Corp", industry="Software", cap=5e9,
                 rs=91, rs3=12, sp500=True, sigs=["GAP"], earn=9, early={"met": 3, "core": True})
check("above the 20, 50 and 200-day: all three bits", r[C["ma"]], 7)
check("8-day over the 21-day", r[C["ema"]], 1)
check("at its 52-week high", r[C["hi52"]], 0.0)
check("twice its usual volume", r[C["rvol"]], 2.0)
check("a new 20-session high with the trend up is a breakout", r[C["setup"]], "breakout")
check("a day's return", r[C["r1"]], round((up[-1] / up[-2] - 1) * 100, 2))
check("the early signs ride along as [met, core]", r[C["early"]], [3, 1])
check("and The Tape's RS with its three-month change", (r[C["rs"]], r[C["rs3"]]), (91, 12))
down = line((100, 50, 260))
r = screener.row("X", bars(down), name="X", industry="", cap=None, rs="not ranked yet", rs3=None,
                 sp500=False, sigs=[], earn=None, early=None)
check("below all three averages", r[C["ma"]], 0)
check("a new 20-session low with the trend down is a breakdown", r[C["setup"]], "breakdown")
check("an unranked stock has no RS, not zero", r[C["rs"]], None)
check("an unknown cap stays unknown", r[C["mcap"]], None)
check("under 30 bars there is no row", screener.row("X", bars(up[:20]), name="X", industry="", cap=None,
      rs=None, rs3=None, sp500=False, sigs=[], earn=None, early=None), None)
# A break above the prior high eight sessions ago, now resting just above it.
base = [50.0] * 40 + [52.0] * 3 + [51.0] * 5
check("a pullback to just above the old high is a retest",
      screener.setup_flag(base, ma=1, ema=1), "retest")
check("the desk's four presets, Early leaders, and the six long-term ones", sorted(screener.PRESETS),
      ["buyback", "cash", "div", "down", "early", "fallen", "funds", "fvup", "garp", "gold", "growth", "insiders", "lead",
       "quality", "rule40", "runup", "sales", "small", "squeeze", "turning", "up", "value"])

print()
if FAILED:
    print(f"{len(FAILED)} failed")
    sys.exit(1)
print("all passed")
