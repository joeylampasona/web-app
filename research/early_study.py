"""Does the early-leader test beat picking at random?

Run on the nightly's database (the study workflow restores it), never on the
offline fixture, whose prices are invented. For each test date, a month apart,
it asks the two price signs of rankings/early.py at that date, using only the
bars up to it, and then measures what each flagged stock did over the next
three months against every stock in the universe on the same date.

What it reports, per date and pooled:
  flagged          how many stocks were early leaders that day
  flagged_mean     their average return over the next 63 sessions
  all_mean         the average for every stock with a return that day
  flagged_beat     how many of the flagged beat the universe median
  top_decile_hit   the share of flagged that finished in the top tenth of the
                   universe over the window; picking at random gets 10%

Two limits it states rather than hides. The universe is tonight's, so stocks
that were delisted since are missing (survivorship flatters everything a
little). And the free price plan keeps about two years, while the signs need
about a year and a half of history before they can be asked, so there are only
a handful of test dates; the verdict says how many.

    python -m research.early_study [--out study.json]
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys

from data.market import load
from rankings import early, rs

FORWARD = 63
STEP = 21


def _forward(closes: list[float], offset: int) -> float | None:
    """Return from the close `offset` sessions back to the one FORWARD after it."""
    if offset < FORWARD or len(closes) <= offset:
        return None
    start, end = closes[-1 - offset], closes[-1 - offset + FORWARD]
    return (end / start - 1) * 100 if start else None


def run() -> dict:
    market = load()
    longest = max(len(v) for v in market.series.values())
    # The latest date with a full window ahead of it, back to the earliest
    # date the signs can be asked at.
    offsets = list(range(FORWARD, longest - early.NEED_BARS, STEP))
    dates = []
    pooled_flag, pooled_all, hits, beat, flagged_total = [], [], 0, 0, 0
    for offset in offsets:
        now = rs.ratings(market, offset)
        before = rs.ratings(market, offset + early.LOOKBACK)
        signs = early.price_signs(market, now, before, offset)
        fwd = {s: _forward(list(market.closes(s)), offset) for s in market.universe}
        fwd = {s: v for s, v in fwd.items() if v is not None}
        if len(fwd) < 100:
            continue
        flagged = [s for s, v in signs.items()
                   if v["rs_waking"] and v["new_uptrend"] and s in fwd]
        ranked = sorted(fwd.values())
        cut = ranked[int(len(ranked) * 0.9)]
        median = statistics.median(ranked)
        f_ret = [fwd[s] for s in flagged]
        day = {
            "sessions_back": offset,
            "date": market.calendar[-1 - offset].isoformat() if len(market.calendar) > offset else None,
            "flagged": len(flagged),
            "flagged_mean": round(statistics.mean(f_ret), 2) if f_ret else None,
            "all_mean": round(statistics.mean(ranked), 2),
            "flagged_beat": sum(1 for v in f_ret if v > median),
            "top_decile_hit": round(100 * sum(1 for v in f_ret if v >= cut) / len(f_ret), 1) if f_ret else None,
            "symbols": sorted(flagged)[:40],
        }
        dates.append(day)
        pooled_flag += f_ret
        pooled_all += ranked
        hits += sum(1 for v in f_ret if v >= cut)
        beat += day["flagged_beat"]
        flagged_total += len(flagged)
    summary = {
        "dates": len(dates),
        "flagged": flagged_total,
        "flagged_mean": round(statistics.mean(pooled_flag), 2) if pooled_flag else None,
        "all_mean": round(statistics.mean(pooled_all), 2) if pooled_all else None,
        "beat_median_pct": round(100 * beat / flagged_total, 1) if flagged_total else None,
        "top_decile_hit_pct": round(100 * hits / flagged_total, 1) if flagged_total else None,
        "forward_sessions": FORWARD,
        "universe": len(market.universe),
        "survivorship_safe": False,
    }
    return {"summary": summary, "by_date": dates}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    result = run()
    s = result["summary"]
    print(f"Early leaders, tested on {s['dates']} dates, {s['flagged']} flags, "
          f"{s['forward_sessions']} sessions forward, universe {s['universe']}:")
    print(f"  flagged mean {s['flagged_mean']}%   universe mean {s['all_mean']}%")
    print(f"  beat the median {s['beat_median_pct']}% (random: 50%)   "
          f"top-tenth finish {s['top_decile_hit_pct']}% (random: 10%)")
    for d in result["by_date"]:
        print(f"  {d['date']}  flagged {d['flagged']:>3}  mean {d['flagged_mean']}%  "
              f"all {d['all_mean']}%  top-tenth {d['top_decile_hit']}%")
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=1, default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
