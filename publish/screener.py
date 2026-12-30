"""The screener: every stock in the universe as one compact row.

Market Desk's EQS screen, carried to The Tape with the same arithmetic so a
preset finds the same names on both: the last close; returns over 1, 5, 21
and 63 sessions; distance from the 52-week high and low; volume against the
prior 30 sessions; median dollar volume over 20; which of the 20, 50 and
200-day averages the close is above; the 8-day EMA against the 21-day; a
breakout or retest flag; market cap. The Tape adds its own RS rating and its
three-month change, the industry, S&P 500 membership, the night's desk
signals, days to the next report and the Early leaders signs.

Nothing here comes from the paid screens. A stock's place in a screen's
Forming list is the subscriber half of those screens, so this table carries
no screen membership at all; its breakout flag is the desk's own price test
(a new 20-session high with the 8-day over the 21-day), not The Tape's bases.

Written as arrays with a header, because two and a half thousand rows of
named keys is most of a megabyte of key names.
"""
from __future__ import annotations

import datetime as dt
from typing import Any

COLS = ["symbol", "name", "industry", "close", "r1", "r5", "r21", "r63", "hi52", "lo52",
        "rvol", "dvol", "ma", "ema", "avgvol", "vol", "setup", "mcap", "rs", "rs3",
        "sp500", "sigs", "earn", "early",
        # The business, for the long-term presets (2026-12): price to earnings
        # and to sales, sales growth, operating margin, free cash flow as a
        # share of market value, and the dividend yield. From the filings the
        # stock page already reads; null where a company has not filed them.
        "pe", "ps", "growth", "opm", "fcfy", "div",
        # Who is buying (2026-12): insiders' open-market purchases over six
        # months in dollars; the last four quarters' buyback spend as a share of
        # market value; the share count's change on a year; how many tracked
        # hedge funds opened or added a position last quarter; and short
        # interest in days to cover, for the names the Market Desk reads it on.
        "insb", "bb", "shr", "fnd", "dtc",
        # The balance sheet (2026-12): net debt as a percent of shareholders'
        # equity, negative when the company holds more cash than debt; and 1
        # when it is spending cash fast enough to use up what it holds inside
        # two years, 0 when it is not.
        "nde", "burn"]

PRESETS = {
    "fvup": "Finviz upside: above 20d & 50d, rel vol ≥ 1.5, avg & today vol > 500K, > $3, cap ≥ $300M",
    "down": "Finviz downside: below 20d & 50d, rel vol ≥ 1.5, avg & today vol > 500K, > $3, cap ≥ $300M",
    "up": "Upside with trend: above 20d & 50d, 8 > 21, rel vol ≥ 1.5, avg vol > 500K, $ vol ≥ $1M",
    "lead": "Leaders: above 50d & 200d, within 5% of the 52-week high, 8 > 21, $ vol ≥ $5M",
    "early": "Early leaders: RS waking up and a new uptrend starting",
    "value": "Value: P/E of 15 or less on positive earnings, free cash flow yield ≥ 5%, cap ≥ $2B",
    "growth": "Growth: sales up 25% or more on the year, operating at a profit, RS ≥ 70, cap ≥ $1B",
    "quality": "Quality: operating margin ≥ 20%, free cash flow yield ≥ 3%, sales growing, above the 200-day, cap ≥ $10B",
    "div": "Dividend: yield ≥ 3%, profitable, and the payout covered by free cash flow, cap ≥ $2B",
    "sales": "Under 2.5x sales: market value at most 2.5 times the last four quarters' revenue, cap ≥ $2B, cheapest first",
    "turning": "Turning from the bottom: the next Intel with a turn under way, back above its 50-day and RS up 15+ points in three months",
    "garp": "Growth at a reasonable price: P/E of 20 or less, sales up 15%+, RS ≥ 60, cap ≥ $2B",
    "rule40": "Rule of 40: sales growth plus operating margin of 40 or more, cap ≥ $1B",
    "cash": "Cash machines: free cash flow yield ≥ 8%, profitable, cap ≥ $5B",
    "runup": "Earnings run-up: reports in 10 to 20 days, above its 50-day, RS ≥ 70",
    "insiders": "Insiders buying the dip: 30%+ below the 52-week high, insiders bought $100K or more on the open market in six months",
    "buyback": "Buying back while beaten down: 30%+ below the high, a year's buybacks worth 3%+ of its value, and the share count falling",
    "funds": "Hedge funds piling in: five or more tracked funds opened or added to a position last quarter",
    "squeeze": "Squeeze setup: short interest of 5+ days to cover, back above its 50-day, RS up 10+ points in three months",
    "fallen": "The next Intel: under 2.5x sales and 40% or more below the 52-week high, as Intel was in 2024 before it ran, cap ≥ $2B, largest first",
    "small": "Small caps insiders are buying: $300M to $2B, at most 2x sales, net debt no more than half of equity and not running through its cash, and insiders bought $100K or more on the open market in six months, most bought first",
    "gold": "Gold stars: stocks passing long-term presets built on three or more different ideas (the three cheap-on-sales presets count as one), most first",
}

# The presets that read the business rather than the tape. They are the
# subscriber's whole: the public file counts what each finds and samples none.
LONG_TERM = ("value", "growth", "quality", "div", "sales", "fallen", "turning", "garp", "rule40", "cash",
             "insiders", "buyback", "funds", "squeeze", "small", "gold")


def business(fund: dict | None, cap: float | None, dividend: dict | None,
             close: float | None) -> list:
    """[pe, ps, growth, opm, fcfy, div] for one stock, the same arithmetic the
    stock page's fundamentals block uses. A multiple on a loss is null."""
    fund = fund or {}
    revenue, income, fcf = fund.get("revenue_ttm"), fund.get("net_income_ttm"), fund.get("fcf_ttm")
    annual = (dividend or {}).get("annual")
    return [
        round(cap / income, 1) if cap and income and income > 0 else None,
        round(cap / revenue, 1) if cap and revenue and revenue > 0 else None,
        fund.get("revenue_growth"), fund.get("op_margin"),
        round(100.0 * fcf / cap, 1) if cap and fcf is not None else None,
        round(annual / close * 100, 2) if annual and close else None,
    ]


def buyers(symbol: str, insiders: dict | None, buybacks: dict | None, holders: dict | None,
           short: dict | None) -> list:
    """[insb, bb, shr, fnd, dtc] for one stock. Null where the site has no
    reading, never zero: a company nobody has filed on is not one nobody buys."""
    ins = (insiders or {}).get(symbol) or {}
    block = (buybacks or {}).get(symbol) or {}
    held = (holders or {}).get(symbol) or {}
    si = (short or {}).get(symbol) or {}
    shares = block.get("shares") or {}
    return [
        round(float(ins.get("buy_value") or 0)) if ins else None,
        block.get("pct_cap") if block.get("spent_ttm") is not None else None,
        shares.get("change_pct"),
        int((held.get("new") or 0) + (held.get("added") or 0)) if held else None,
        si.get("days_to_cover"),
    ]


#: With no debt line on the latest balance sheet, a year's interest above this
#: share of equity says there is debt all the same (at 7% a year, about a
#: seventh of equity), filed under a name data/fundamentals.py does not read.
HIDDEN_DEBT = 0.01


def balance(fund: dict | None) -> list:
    """[nde, burn] for one stock, from its latest quarter's own balance sheet.

    `nde` is null where it would mislead: no cash or equity on file, equity at
    or below zero, or no debt line while the company is paying real interest.
    That last one is common (a revolver, convertible notes), and reading it as
    debt-free would put indebted companies at the top of a balance-sheet screen.
    """
    fund = fund or {}
    quarters = fund.get("quarters") or []
    last = quarters[-1] if quarters else {}
    cash, debt, equity, fcf = last.get("cash"), last.get("debt"), fund.get("equity"), fund.get("fcf_ttm")
    burn = None if cash is None or fcf is None else int(fcf < 0 and cash < -2 * fcf)
    if cash is None or not equity or equity <= 0:
        return [None, burn]
    if debt is None:
        interest = sum(abs(q.get("interest") or 0.0) for q in quarters[-4:])
        if interest > HIDDEN_DEBT * equity:
            return [None, burn]
    return [round(100.0 * ((debt or 0.0) - cash) / equity), burn]


def _ret(c: list[float], n: int) -> float | None:
    if len(c) <= n or not c[-1 - n]:
        return None
    return round((c[-1] / c[-1 - n] - 1) * 100, 2)


def _ema(c: list[float], span: int) -> float:
    k = 2 / (span + 1)
    e = c[0]
    for x in c[1:]:
        e = x * k + e * (1 - k)
    return e


def ema_state(c: list[float]) -> int | None:
    """1 when the 8-day EMA is above the 21-day, -1 below, None without 25 bars."""
    if len(c) < 25:
        return None
    return 1 if _ema(c[-60:], 8) > _ema(c[-60:], 21) else -1


def setup_flag(c: list[float], ma: int, ema: int | None, look: int = 20, within: float = 3.0) -> str | None:
    """The desk's pattern flag: 'breakout' on a new `look`-session closing high
    with the trend up, 'retest' when a recent break above the prior high has
    pulled back to within `within`% above it, and the mirrors downward."""
    if len(c) < look + 12:
        return None
    last = c[-1]
    prior_hi, prior_lo = max(c[-look - 1:-1]), min(c[-look - 1:-1])
    if last > prior_hi and ema == 1:
        return "breakout"
    if last < prior_lo and ema == -1:
        return "breakdown"
    for k in range(2, 11):
        win = c[:-k]
        if len(win) < look + 1:
            break
        hi_k, lo_k = max(win[-look - 1:-1]), min(win[-look - 1:-1])
        if win[-1] > hi_k and hi_k < last <= hi_k * (1 + within / 100) and (ma & 1):
            return "retest"
        if win[-1] < lo_k and lo_k * (1 - within / 100) <= last < lo_k and not (ma & 1):
            return "retest-down"
    return None


def row(symbol: str, bars, *, name: str, industry: str, cap: float | None,
        rs: Any, rs3: int | None, sp500: bool, sigs: list[str], earn: int | None,
        early: dict | None, fund: dict | None = None, dividend: dict | None = None,
        who: list | None = None) -> list | None:
    c = [b.close for b in bars if b.close and b.close > 0]
    v = [b.volume or 0 for b in bars if b.close and b.close > 0]
    if len(c) < 30:
        return None
    last = c[-1]
    year = c[-252:]
    hi, lo = max(year), min(year)
    prior = v[-31:-1]
    avg = sum(prior) / len(prior) if prior else 0
    ma = 0
    for bit, n in ((1, 20), (2, 50), (4, 200)):
        if len(c) >= n and last > sum(c[-n:]) / n:
            ma |= bit
    dv = sorted(c[i] * v[i] for i in range(-20, 0)) if len(c) >= 20 else []
    ema = ema_state(c)
    return [
        symbol, name, industry, round(last, 2), _ret(c, 1), _ret(c, 5), _ret(c, 21), _ret(c, 63),
        round((last / hi - 1) * 100, 1) if hi else None,
        round((last / lo - 1) * 100, 1) if lo else None,
        round(v[-1] / avg, 2) if avg > 0 else None,
        round(dv[len(dv) // 2]) if dv else None,
        ma, ema, round(avg) if avg else None, round(v[-1]),
        setup_flag(c, ma, ema), round(cap) if cap else None,
        rs if isinstance(rs, int) else None, rs3, 1 if sp500 else 0,
        sigs, earn,
        # [met, core]: how many of the five early signs, and whether both price
        # signs are there. Null for a name that shows none worth listing.
        [early["met"], 1 if early["core"] else 0] if early else None,
        *business(fund, cap, dividend, last),
        *(who or [None, None, None, None, None]),
        *balance(fund),
    ]


def build(market, bundle, *, pretty_industry, sp500: set, desk: dict | None,
          calendar, early: dict | None, fundamentals: dict | None = None,
          dividends: dict | None = None, insiders: dict | None = None,
          buybacks: dict | None = None, holders: dict | None = None,
          short: dict | None = None) -> dict:
    as_of = market.as_of
    early_by = {r["symbol"]: r for r in (early or {}).get("leaders", []) + (early or {}).get("watch", [])}
    # The desk's latest run, whatever night it is dated: it sweeps after the
    # close and can stamp its rows with the next morning.
    runs = [str(s.get("as_of")) for rows_ in (desk or {}).values() for s in rows_ if s.get("as_of")]
    latest = max(runs) if runs else None
    rows = []
    for symbol in market.universe:
        ref = market.refs.get(symbol)
        sigs = sorted({str(s.get("reason")) for s in (desk or {}).get(symbol) or []
                       if latest and str(s.get("as_of")) == latest and s.get("reason")})
        nxt = calendar.next_earnings(symbol) if calendar is not None else None
        earn = (nxt.date - as_of).days if nxt and nxt.date >= as_of else None
        r = row(symbol, market.series.get(symbol) or [],
                name=ref.name if ref else symbol,
                industry=pretty_industry(market.industries.get(symbol, "")),
                cap=market.caps.get(symbol), rs=bundle.now.get(symbol),
                rs3=bundle.change(symbol, "m3"), sp500=symbol in sp500,
                sigs=sigs, earn=earn, early=early_by.get(symbol),
                fund=(fundamentals or {}).get(symbol), dividend=(dividends or {}).get(symbol),
                who=buyers(symbol, insiders, buybacks, holders, short))
        if r:
            rows.append(r)
    rows.sort(key=lambda r: -(r[COLS.index("dvol")] or 0))
    return {"as_of": as_of.isoformat(), "cols": COLS, "presets": PRESETS,
            "rows": rows, "n": len(rows)}
