"""Ask the outside world what it actually returns, and print it.

Two sections of the site are empty for reasons that cannot be diagnosed from
a development machine, because the sources involved are not reachable from
one. Rather than guess at their shapes and ship an adapter written against
the guess, this probe runs where the nightly runs and reports what comes
back. It writes nothing and changes nothing.

  1. Share counts. Meta, Alphabet and Berkshire are absent from the universe.
     Every one of them is a multi-class filer, and the suspicion is that the
     dei concept we read is reported per share class for those companies and
     so comes back empty. This prints the raw response so the suspicion is
     either confirmed or discarded.

  2. Option open interest. Gamma has never had a single usable row. Implied
     volatility comes off the same chains in the same pass and works fine, so
     the chains arrive and the open-interest field does not. This prints what
     the field actually contains, and tries one alternative source.

Run it from the repository root. It needs EDGAR_USER_AGENT set, and never
prints it.
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request

import requests

# Run as a script, sys.path[0] is tools/ rather than the repository root, so
# `from data import store` fails and the flag sweep quietly reports that it
# cannot import the pipeline. The root is one level up from this file.
_ROOT = str(pathlib.Path(__file__).resolve().parent.parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

TIMEOUT = 30
RULE = "─" * 68
# What every host but SEC is told. The contact agent carries an address and
# goes to SEC, which requires it, and nowhere else.
PLAIN_AGENT = "tape-research"


def _get(url: str, agent: str, as_json: bool = True):
    request = urllib.request.Request(url, headers={
        "User-Agent": agent,
        "Accept": "application/json,text/plain,*/*",
    })
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        raw = response.read()
    return json.loads(raw) if as_json else raw


def probe_shares(agent: str) -> None:
    print(RULE)
    print("1. SHARE COUNTS — why heavily traded names get dropped")
    print(RULE)
    # Driven through data.edgar itself rather than a parallel copy of its
    # logic. The last version of this probe built its own URLs and put the CIK
    # prefix on twice — every company came back 404, including Apple, and the
    # output read as "SEC has nothing for any of these" when what it meant was
    # "this probe cannot spell". A diagnostic that reimplements the thing it is
    # diagnosing is a second thing that can be wrong.
    from data import edgar

    wanted = ["KO", "ABT", "SPGI", "NU", "BE", "BRK.B", "META", "AAPL"]

    session = requests.Session()
    try:
        cik_map = edgar._ticker_to_cik(session)
    except Exception as exc:                          # noqa: BLE001
        print(f"   ticker map unavailable: {exc}")
        return
    print(f"   SEC ticker map: {len(cik_map):,} tickers\n")

    for symbol in wanted:
        tried = edgar._cik_candidates(symbol)
        match = next(((name, cik_map[name]) for name in tried
                      if name in cik_map), None)
        if match is None:
            print(f"{symbol}: no CIK under any of {tried} — this alone drops it")
            continue
        spelling, cik = match
        note = "" if spelling == symbol.upper() else f"  (SEC spells it {spelling})"
        print(f"{symbol}  {cik}{note}")
        found = False

        for taxonomy, concept in edgar._SHARE_CONCEPTS:
            url = (f"https://data.sec.gov/api/xbrl/companyconcept/{cik}"
                   f"/{taxonomy}/{concept}.json")
            try:
                resp = session.get(url, headers={"User-Agent": agent}, timeout=30)
            except Exception as exc:                  # noqa: BLE001
                print(f"   {taxonomy}/{concept} -> {type(exc).__name__}: {exc}")
                continue
            time.sleep(0.15)
            if resp.status_code != 200:
                print(f"   {taxonomy}/{concept} -> HTTP {resp.status_code}")
                continue
            payload = resp.json()
            all_units = payload.get("units", {}) or {}
            units = all_units.get("shares", [])
            newest = max((u for u in units if u.get("end")),
                         key=lambda u: u["end"], default=None)
            if newest is None:
                # "200 with nothing in it" was the answer for four of the six
                # dropped names, and the production code reads one unit key.
                # If the series is filed under another key that is the whole
                # story, so say which keys exist rather than only that ours
                # was empty.
                shapes = {name: len(rows) for name, rows in all_units.items()}
                print(f"   {taxonomy}/{concept} -> 200, units={shapes or '{}'}")
                for name, rows in all_units.items():
                    dated = [r for r in rows if r.get("end")]
                    if not dated:
                        continue
                    latest = max(dated, key=lambda r: r["end"])
                    age = (dt.date.today()
                           - dt.date.fromisoformat(latest["end"])).days
                    print(f"        unit {name!r}: newest {latest['end']} "
                          f"({age}d) val {latest.get('val', 0):,.0f}")
                continue
            age = (dt.date.today() - dt.date.fromisoformat(newest["end"])).days
            verdict = "USABLE" if age <= edgar.SHARES_MAX_AGE_DAYS else \
                      f"TOO OLD (limit {edgar.SHARES_MAX_AGE_DAYS}d)"
            print(f"   {taxonomy}/{concept} -> {len(units)} entries, "
                  f"newest {newest['end']} ({age}d) "
                  f"val {newest.get('val', 0):,.0f} — {verdict}")
            if age <= edgar.SHARES_MAX_AGE_DAYS:
                found = True
                break
        else:
            _sweep_companyfacts(session, cik, agent,
                                edgar.SHARES_MAX_AGE_DAYS)
        print()


def _sweep_companyfacts(session, cik: str, agent: str,
                        max_age: int) -> None:
    """Every share-shaped series this company files, newest first.

    Called only for the companies the fixed list of concepts failed. The point
    is to stop guessing concept names: if a recent share count exists anywhere
    in this filer's facts, this prints its concept, and the fallback can then
    be written against what companies actually tag rather than what they are
    supposed to tag.
    """
    url = f"https://data.sec.gov/api/xbrl/companyfacts/{cik}.json"
    try:
        resp = session.get(url, headers={"User-Agent": agent}, timeout=60)
    except Exception as exc:                          # noqa: BLE001
        print(f"   companyfacts -> {type(exc).__name__}: {exc}")
        return
    time.sleep(0.15)
    if resp.status_code != 200:
        print(f"   companyfacts -> HTTP {resp.status_code}")
        return

    today = dt.date.today()
    hits = []
    for taxonomy, concepts in (resp.json().get("facts", {}) or {}).items():
        for name, body in concepts.items():
            for unit, rows in (body.get("units", {}) or {}).items():
                if "share" not in unit.lower():
                    continue
                dated = [r for r in rows if r.get("end") and (r.get("val") or 0) > 0]
                if not dated:
                    continue
                latest = max(dated, key=lambda r: r["end"])
                age = (today - dt.date.fromisoformat(latest["end"])).days
                hits.append((age, taxonomy, name, unit, latest))
    hits.sort()
    if not hits:
        print("   companyfacts -> no share-unit series at all")
        return
    print(f"   companyfacts -> {len(hits)} share-unit series; freshest:")
    for age, taxonomy, name, unit, latest in hits[:6]:
        flag = "USABLE" if age <= max_age else "too old"
        print(f"        {taxonomy}/{name} [{unit}] {latest['end']} "
              f"({age}d) val {latest.get('val', 0):,.0f} — {flag}")


def probe_open_interest(agent: str) -> None:
    print()
    print(RULE)
    print("2. OPEN INTEREST — why gamma has never had a row")
    print(RULE)
    symbols = ["AAPL", "NVDA", "SPY"]

    print("\n-- Yahoo, via yfinance (the source in use) --")
    try:
        import yfinance as yf
    except Exception as exc:                          # noqa: BLE001
        print(f"   yfinance unavailable: {exc}")
    else:
        for symbol in symbols:
            try:
                ticker = yf.Ticker(symbol)
                expiries = ticker.options
                if not expiries:
                    print(f"   {symbol}: no expiries returned")
                    continue
                chain = ticker.option_chain(expiries[0])
                frame = chain.calls
                print(f"   {symbol}: {len(expiries)} expiries, "
                      f"{len(frame)} calls on {expiries[0]}")
                if "openInterest" not in frame:
                    print("      NO openInterest COLUMN")
                else:
                    series = frame["openInterest"]
                    print(f"      openInterest: non-null {series.notna().sum()}"
                          f"/{len(series)}, sum {series.fillna(0).sum():,.0f}, "
                          f"first five {list(series.head(5))}")
                if "impliedVolatility" in frame:
                    iv = frame["impliedVolatility"]
                    print(f"      impliedVolatility: non-null {iv.notna().sum()}"
                          f"/{len(iv)}  (this is the field that DOES work)")
            except Exception as exc:                  # noqa: BLE001
                print(f"   {symbol}: {type(exc).__name__}: {exc}")

    print("\n-- Yahoo fast_info spot (gamma bails when this is 0) --")
    try:
        import yfinance as yf
    except Exception:                                 # noqa: BLE001
        pass
    else:
        for symbol in symbols:
            try:
                info = yf.Ticker(symbol).fast_info
                raw = info.get("last_price")
                print(f"   {symbol}: type={type(info).__name__} "
                      f"last_price={raw!r} -> float {float(raw or 0.0)}")
                for key in ("lastPrice", "regularMarketPrice", "previousClose"):
                    try:
                        print(f"      {key}: {info.get(key)!r}")
                    except Exception as exc:          # noqa: BLE001
                        print(f"      {key}: {type(exc).__name__}")
            except Exception as exc:                  # noqa: BLE001
                print(f"   {symbol}: {type(exc).__name__}: {exc}")

    print("\n-- Cboe delayed quotes (candidate replacement, no key needed) --")
    for symbol in symbols:
        url = f"https://cdn.cboe.com/api/global/delayed_quotes/options/{symbol}.json"
        try:
            payload = _get(url, agent)
        except urllib.error.HTTPError as exc:
            print(f"   {symbol}: HTTP {exc.code}")
            continue
        except Exception as exc:                      # noqa: BLE001
            print(f"   {symbol}: {type(exc).__name__}: {exc}")
            continue
        data = payload.get("data") or {}
        options = data.get("options") or []
        print(f"   {symbol}: {len(options)} contracts, "
              f"spot fields {[k for k in data if 'close' in k or 'last' in k]}")
        if options:
            print(f"      keys on one contract: {sorted(options[0])}")
            with_oi = [o for o in options if (o.get("open_interest") or 0) > 0]
            total = sum(o.get("open_interest") or 0 for o in options)
            print(f"      open_interest > 0 on {len(with_oi)}/{len(options)}, "
                  f"total {total:,}")
            sample = options[0]
            print(f"      sample: option={sample.get('option')} "
                  f"oi={sample.get('open_interest')} iv={sample.get('iv')}")


def probe_quote_sources(agent: str) -> None:
    """Candidates for a light intraday quote, one request for many names.

    The nightly is end-of-day and should stay that way — a base does not change
    during a session. What does change is where price sits against a pivot, and
    that needs a cheap delayed quote for a few hundred names, not a second
    market-data pipeline.
    """
    print()
    print(RULE)
    print("4. QUOTE SOURCES — for a delayed intraday price")
    print(RULE)
    symbols = ["AAPL", "NVDA", "MSFT"]

    print("\n-- Stooq light CSV, one symbol --")
    url = "https://stooq.com/q/l/?s=aapl.us&f=sd2t2ohlcvn&h&e=csv"
    try:
        raw = _get(url, agent, as_json=False).decode("utf-8", "replace")
        print("   " + "\n   ".join(raw.strip().splitlines()[:3]))
    except Exception as exc:                          # noqa: BLE001
        print(f"   {type(exc).__name__}: {exc}")

    print("\n-- Stooq light CSV, batched (the thing that matters) --")
    joined = "+".join(f"{s.lower()}.us" for s in symbols)
    url = f"https://stooq.com/q/l/?s={joined}&f=sd2t2ohlcv&h&e=csv"
    try:
        raw = _get(url, agent, as_json=False).decode("utf-8", "replace")
        lines = raw.strip().splitlines()
        print(f"   {len(lines)} lines for {len(symbols)} symbols")
        for line in lines[:5]:
            print("   " + line)
    except Exception as exc:                          # noqa: BLE001
        print(f"   {type(exc).__name__}: {exc}")

    print("\n-- Cboe, is there a quote endpoint lighter than the chain? --")
    for path in ("quotes", "equities"):
        url = f"https://cdn.cboe.com/api/global/delayed_quotes/{path}/AAPL.json"
        try:
            payload = _get(url, agent)
            data = payload.get("data") or {}
            print(f"   /{path}/ -> keys {sorted(data)[:12]}")
        except urllib.error.HTTPError as exc:
            print(f"   /{path}/ -> HTTP {exc.code}")
        except Exception as exc:                      # noqa: BLE001
            print(f"   /{path}/ -> {type(exc).__name__}")


def _refusal_line(response) -> str:
    """Status, who answered, and the first of the body. Never a request header."""
    keep = ("server", "content-type", "cf-ray", "cf-mitigated", "cf-cache-status",
            "x-cache", "via", "retry-after", "x-amz-cf-pop", "x-served-by")
    seen = {k: response.headers[k] for k in keep if k in response.headers}
    body = (response.text or "")[:160].replace("\n", " ")
    return f"HTTP {response.status_code} {json.dumps(seen)} body: {body!r}"


def probe_cboe_refusals(agent: str) -> None:
    """Why the intraday quote sweep is refused, and what could replace it.

    Every quote request has come back 403 since the evening of 2026-11-19,
    221 of 221 a run, while the nightly's option chains from the same host
    still partly arrive. The two differ in three ways at once: the path, the
    name the client gives, and the hour. This asks one question at a time so
    the answer is read off rather than guessed, then tries the sources that
    could carry the quote instead.
    """
    print()
    print(RULE)
    print("7. CBOE REFUSALS — why the intraday quotes get 403, and the alternatives")
    print(RULE)
    base = "https://cdn.cboe.com/api/global/delayed_quotes"
    browser = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
               "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
    # Labels only: the contact agent is a secret and is never printed.
    names = (
        ("as the quotes job sends it (tape-research)",
         {"User-Agent": "tape-research", "Accept": "application/json"}),
        ("the library's own default name", {"Accept": "application/json"}),
        ("a browser's name alone", {"User-Agent": browser, "Accept": "application/json"}),
        ("a browser's name, arriving from cboe.com",
         {"User-Agent": browser, "Accept": "application/json, text/plain, */*",
          "Accept-Language": "en-US,en;q=0.9",
          "Referer": "https://www.cboe.com/delayed_quotes/aapl",
          "Origin": "https://www.cboe.com"}),
    )
    works: dict | None = None
    for path in ("quotes/AAPL.json", "options/AAPL.json", "quotes/_SPX.json"):
        print(f"\n-- {path} --")
        for label, headers in names:
            try:
                # A fresh connection each time: a session would carry whatever
                # the first answer set into the next question.
                response = requests.get(f"{base}/{path}", headers=headers, timeout=TIMEOUT)
                print(f"   {label:44} {_refusal_line(response)}")
                if response.status_code == 200 and path.startswith("quotes/") and works is None:
                    works = headers
            except Exception as exc:                  # noqa: BLE001
                print(f"   {label:44} {type(exc).__name__}: {str(exc)[:120]}")
            time.sleep(1.0)

    # Whether an accepted name stays accepted at the sweep's own pace. The
    # job asks four hundred names a third of a second apart on one connection.
    print("\n-- sixty names in a row at the sweep's pace --")
    if works is None:
        print("   no name was accepted for a quote, so there is no pace to test.")
    else:
        sample = ("AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO JPM V XOM UNH MA HD PG COST "
                  "JNJ ABBV BAC KO CRM NFLX AMD CVX MRK WMT PEP TMO ORCL ADBE LIN CSCO "
                  "ACN MCD ABT WFC DHR IBM GE CAT QCOM TXN VZ INTU AMGN NOW PFE DIS "
                  "CMCSA PM UBER SPGI AMAT GS ISRG RTX HON T LOW").split()[:60]
        session = requests.Session()
        tally: dict[int, int] = {}
        first_refusal = None
        for i, symbol in enumerate(sample, 1):
            try:
                code = session.get(f"{base}/quotes/{symbol}.json", headers=works,
                                   timeout=TIMEOUT).status_code
            except Exception:                         # noqa: BLE001
                code = -1
            tally[code] = tally.get(code, 0) + 1
            if code != 200 and first_refusal is None:
                first_refusal = i
            time.sleep(0.3)
        print(f"   outcomes {tally}; first refusal at request {first_refusal}")

    # One request for the whole market, from the provider the nightly already
    # pays for. Whether the plan includes it is the only question.
    print("\n-- Polygon snapshot: every ticker in one request --")
    key = os.environ.get("POLYGON_API_KEY", "").strip()
    if not key:
        print("   POLYGON_API_KEY not set for the probe")
    else:
        for label, url, params in (
            ("all tickers", "https://api.polygon.io/v2/snapshot/locale/us/markets/stocks/tickers", {}),
            ("three tickers", "https://api.polygon.io/v2/snapshot/locale/us/markets/stocks/tickers",
             {"tickers": "AAPL,NVDA,MSFT"}),
        ):
            try:
                started = time.monotonic()
                response = requests.get(url, params={**params, "apiKey": key}, timeout=60)
                took = time.monotonic() - started
                if response.status_code != 200:
                    # The error body names the plan, never the key.
                    print(f"   {label}: HTTP {response.status_code} "
                          f"{(response.text or '')[:200]!r}")
                    continue
                rows = response.json().get("tickers") or []
                print(f"   {label}: HTTP 200, {len(rows):,} tickers, "
                      f"{len(response.content) / 1e6:.1f} MB in {took:.1f}s")
                for row in rows:
                    if row.get("ticker") == "AAPL":
                        print("   AAPL: " + json.dumps({
                            "day": row.get("day"), "min": row.get("min"),
                            "prevDay": row.get("prevDay"),
                            "lastTrade": row.get("lastTrade"),
                            "todaysChangePerc": row.get("todaysChangePerc"),
                            "updated": row.get("updated")})[:700])
            except Exception as exc:                  # noqa: BLE001
                print(f"   {label}: {type(exc).__name__}")

    # Yahoo, through the library the nightly already uses for earnings dates
    # and forecasts. A bare request to it from a runner is refused (429); the
    # library carries the cookie and crumb, which is why the nightly gets 394
    # of 400. Two shapes: its own batch download, and the quote endpoint that
    # answers for a few hundred names in one request.
    print("\n-- Yahoo through yfinance --")
    wanted: list[str] = []
    try:
        from data import store
        wanted = list(store.universe_symbols(store.open_db()))[:400]
    except Exception as exc:                          # noqa: BLE001
        print(f"   no database for a real list ({type(exc).__name__}); using a short one")
    if not wanted:
        wanted = ["AAPL", "NVDA", "MSFT", "SPY", "QQQ", "BRK.B", "XOM", "JPM"]
    try:
        import yfinance as yf
        print(f"   yfinance {getattr(yf, '__version__', '?')}, asking about {len(wanted)} names")
    except Exception as exc:                          # noqa: BLE001
        yf = None
        print(f"   yfinance unavailable: {type(exc).__name__}: {exc}")
    if yf is not None:
        yahoo = [s.replace(".", "-") for s in wanted]
        try:
            started = time.monotonic()
            frame = yf.download(yahoo, period="5d", interval="1d", threads=True,
                                progress=False, auto_adjust=False, group_by="ticker")
            took = time.monotonic() - started
            priced = 0
            for symbol in yahoo:
                try:
                    closes = frame[symbol]["Close"].dropna()
                    priced += 1 if len(closes) >= 2 else 0
                except Exception:                     # noqa: BLE001
                    pass
            print(f"   download: {priced} of {len(yahoo)} with two closes, {took:.0f}s")
            try:
                tail = frame[yahoo[0]]["Close"].dropna().tail(2)
                print(f"   {yahoo[0]}: {[(str(i)[:10], round(float(v), 2)) for i, v in tail.items()]}")
            except Exception as exc:                  # noqa: BLE001
                print(f"   sample unreadable: {type(exc).__name__}")
        except Exception as exc:                      # noqa: BLE001
            print(f"   download: {type(exc).__name__}: {str(exc)[:160]}")

        try:
            from yfinance.data import YfData
            data = YfData()
            got: dict[str, dict] = {}
            started = time.monotonic()
            codes: list[int] = []
            for at in range(0, len(yahoo), 200):
                response = data.get("https://query1.finance.yahoo.com/v7/finance/quote",
                                    params={"symbols": ",".join(yahoo[at:at + 200])})
                codes.append(response.status_code)
                if response.status_code == 200:
                    for row in (response.json().get("quoteResponse") or {}).get("result") or []:
                        got[row.get("symbol")] = row
            took = time.monotonic() - started
            print(f"   quote endpoint: HTTP {codes}, {len(got)} of {len(yahoo)} "
                  f"answered in {took:.1f}s")
            sample = got.get(yahoo[0]) or next(iter(got.values()), {})
            print("   sample: " + json.dumps({k: sample.get(k) for k in (
                "symbol", "regularMarketPrice", "regularMarketPreviousClose",
                "regularMarketChangePercent", "regularMarketTime", "marketState",
                "exchangeDataDelayedBy", "quoteSourceName", "fullExchangeName")}))
            delays: dict = {}
            for row in got.values():
                key = row.get("exchangeDataDelayedBy")
                delays[key] = delays.get(key, 0) + 1
            print(f"   minutes delayed, by count of names: {delays}")
        except Exception as exc:                      # noqa: BLE001
            print(f"   quote endpoint: {type(exc).__name__}: {str(exc)[:160]}")

    # The sweep itself, called the way the quotes job calls it. Everything
    # above asks the sources directly; this is the code that will run, and it
    # publishes nothing and sends nothing from here.
    print("\n-- the sweep itself, as the quotes job runs it --")
    try:
        from catalysts import quotes as sweep
        ordered = ["SPY", "QQQ", "BRK.B"] + [s for s in wanted if s not in ("SPY", "QQQ", "BRK.B")]
        payload = sweep.collect(ordered, notice=lambda m: print(f"   → {m}"))
        print(f"   count {payload['count']}, source {payload['source']!r}, "
              f"by source {payload['sources']}, truncated {payload['truncated']}")
        for symbol in ("SPY", "QQQ", "BRK.B", ordered[3] if len(ordered) > 3 else "SPY"):
            print(f"   {symbol}: {payload['quotes'].get(symbol)}")
    except Exception as exc:                          # noqa: BLE001
        print(f"   {type(exc).__name__}: {str(exc)[:200]}")

    print("\n-- Stooq light CSV, a hundred names in one request --")
    hundred = ("aapl msft nvda amzn googl meta tsla avgo jpm v xom unh ma hd pg cost jnj "
               "abbv bac ko crm nflx amd cvx mrk wmt pep tmo orcl adbe lin csco acn mcd "
               "abt wfc dhr ibm ge cat qcom txn vz intu amgn now pfe dis cmcsa pm uber "
               "spgi amat gs isrg rtx hon t low bkng axp unp nee ms blk pgr c syk etn "
               "tjx vrtx bsx lmt mdt schw adp cb mu panw gild bmy de adi sbux mmc fi "
               "kkr lrcx pld amt so mo nke klac intc ci duk shw").split()[:100]
    try:
        response = requests.get(
            "https://stooq.com/q/l/",
            params={"s": "+".join(f"{s}.us" for s in hundred), "f": "sd2t2ohlcv",
                    "h": "", "e": "csv"},
            headers={"User-Agent": browser}, timeout=TIMEOUT)
        lines = (response.text or "").strip().splitlines()
        priced = [line for line in lines[1:] if "N/D" not in line]
        print(f"   HTTP {response.status_code}, {len(lines) - 1} rows, {len(priced)} priced")
        for line in lines[:4]:
            print("   " + line[:120])
    except Exception as exc:                          # noqa: BLE001
        print(f"   {type(exc).__name__}: {str(exc)[:120]}")


def probe_reporters() -> None:
    """What Yahoo says about a company on the day it reports.

    For a post about who reported before the open and after the close: does
    the quote carry the hour of the report and the price outside the session,
    and does the earnings table carry the reported figure against the estimate.
    """
    print()
    print(RULE)
    print("8. REPORTERS — what Yahoo carries on the day of a report")
    print(RULE)
    symbols = [s.strip().upper() for s in
               (os.environ.get("PROBE_SYMBOLS") or "WSM,WMT,ROST,DKS,ZM,BURL,A").split(",")
               if s.strip()]
    try:
        import yfinance as yf
        from yfinance.data import YfData
        response = YfData().get("https://query1.finance.yahoo.com/v7/finance/quote",
                                params={"symbols": ",".join(symbols)})
        rows = (response.json().get("quoteResponse") or {}).get("result") or []
        print(f"   quote endpoint: HTTP {response.status_code}, {len(rows)} rows")
        wanted = ("marketState", "regularMarketPrice", "regularMarketChangePercent",
                  "preMarketPrice", "preMarketChangePercent", "preMarketTime",
                  "postMarketPrice", "postMarketChangePercent", "postMarketTime",
                  "earningsTimestamp", "earningsTimestampStart", "earningsTimestampEnd",
                  "earningsCallTimestampStart", "isEarningsDateEstimate",
                  "epsTrailingTwelveMonths", "epsForward", "shortName")
        for row in rows:
            print(f"   {row.get('symbol')}: " + json.dumps(
                {k: row.get(k) for k in wanted if row.get(k) is not None}))
        if rows:
            print("   every key on the first row: " + ", ".join(sorted(rows[0])))
    except Exception as exc:                          # noqa: BLE001
        print(f"   quote endpoint: {type(exc).__name__}: {str(exc)[:160]}")
        return
    for symbol in symbols[:3]:
        try:
            frame = yf.Ticker(symbol).get_earnings_dates(limit=6)
            print(f"   {symbol} earnings table columns: {list(frame.columns)}")
            for stamp, row in frame.head(4).iterrows():
                print(f"      {stamp}  " + json.dumps(
                    {k: (None if v != v else v) for k, v in row.items()}, default=str))
        except Exception as exc:                      # noqa: BLE001
            print(f"   {symbol} earnings table: {type(exc).__name__}: {str(exc)[:120]}")


#: Names every chains probe asks about, so two runs at different hours can be
#: laid side by side: the largest books, mid-sized ones, and small companies
#: whose options trade by appointment.
CHAIN_NAMES = ("AAPL", "NVDA", "TSLA", "AMD", "PLTR", "BRK.B", "JPM", "COST",
               "DELL", "ZS", "DLTR", "ANF", "CELH", "DKS", "BURL", "ROST",
               "AVA", "CENTA", "SHOO", "WSM", "IOT", "ONON", "NBIS", "MNDY")


def probe_chains() -> None:
    """Option chains from OCC and Yahoo, measured the way gamma uses them."""
    print()
    print(RULE)
    print("9. OPTION CHAINS — OCC's open interest with Yahoo's quotes")
    print(RULE)
    import zoneinfo
    now = dt.datetime.now(zoneinfo.ZoneInfo("America/New_York"))
    print(f"   New York time: {now:%a %Y-%m-%d %H:%M}. Run it again at another "
          f"hour to see what the hour changes.\n")
    try:
        from catalysts import chains, gamma, occ, yf
    except Exception as exc:                          # noqa: BLE001
        print(f"   cannot import the pipeline: {exc}")
        return

    names = list(CHAIN_NAMES)
    want = int(os.environ.get("PROBE_CHAIN_NAMES", "60") or 60)
    try:
        from data import store
        universe = sorted(store.universe_symbols(store.open_db()))
        step = max(1, len(universe) // max(1, want - len(names)))
        names += [s for s in universe[::step] if s not in names][:want - len(names)]
        print(f"   {len(names)} names: {len(CHAIN_NAMES)} fixed, the rest every "
              f"{step}th of the {len(universe):,} in the database.")
    except Exception as exc:                          # noqa: BLE001
        print(f"   no database here ({exc}); the fixed {len(names)} names only.")

    # What OCC says about a company with no listed options, and about a
    # symbol that does not exist. Both have to be told from a block page.
    print("\n   OCC on a company without options, and on a symbol nobody has:")
    for symbol in ("WINA", "ATLC", "ZZZZQ"):
        try:
            reply = requests.get(occ.URL, params={"symbolType": "U", "symbol": symbol},
                                 headers={"User-Agent": occ.AGENT,
                                          "Accept": "text/plain, */*"}, timeout=45)
            body = " | ".join(line.strip() for line in reply.text.splitlines()
                              if line.strip())[:260]
            print(f"      {symbol}: HTTP {reply.status_code}, "
                  f"{reply.headers.get('content-type')}, {len(reply.text)} chars: {body}")
        except Exception as exc:                      # noqa: BLE001
            print(f"      {symbol}: {type(exc).__name__}: {exc}")
        time.sleep(0.3)

    today = chains.today()
    horizon = today + dt.timedelta(days=90)

    def near(spot, strike):
        return spot > 0 and abs(strike - spot) / spot <= gamma.MAX_MONEYNESS

    print("\n   Per name, inside gamma's window (90 days, strikes within 30%):")
    print("   name    occ   exp  yahoo  own-OI>0  IV-ok  wide  no-quote "
          "| OI yahoo -> OI occ | gamma: yahoo-only -> joined")
    total = dict(names=0, occ_ok=0, occ_none=0, occ_silent=0, yahoo_ok=0,
                 contracts=0, iv_ok=0, wide=0, unquoted=0, oi_yahoo=0, oi_occ=0,
                 gamma_old=0, gamma_new=0, conc_old=0.0, conc_new=0.0,
                 held_old=0, held_new=0, peak_same=0, peak_both=0)
    occ_seconds = yahoo_seconds = 0.0
    for symbol in names:
        total["names"] += 1
        started = time.monotonic()
        book = occ.open_interest(symbol)
        occ_seconds += time.monotonic() - started
        if book is None:
            total["occ_silent"] += 1
            tag = "none!"
        elif not any(v > 0 for v in book.values()):
            total["occ_none"] += 1
            print(f"   {symbol:<7} no listed options with open interest at OCC")
            continue
        else:
            total["occ_ok"] += 1
            tag = "ok"
        started = time.monotonic()
        spot, quoted = yf.quoted_chain(symbol, today,
                                       horizon_days=chains.HORIZON_DAYS,
                                       at_least=chains.MIN_EXPIRIES,
                                       at_most=chains.MAX_EXPIRIES)
        yahoo_seconds += time.monotonic() - started
        if not quoted or spot <= 0:
            print(f"   {symbol:<7} {tag:<5} Yahoo gave no chain "
                  f"(standing down: {yf.chains_standing_down()})")
            continue
        total["yahoo_ok"] += 1
        asked = {r["expiry"] for r in quoted}
        window = [r for r in quoted if r["expiry"] <= horizon and near(spot, r["strike"])]
        iv_ok = [r for r in window if chains.believed(r)]
        too_wide = [r for r in window if chains.wide(r["bid"], r["ask"])]
        unquoted = [r for r in window if r["bid"] <= 0 and r["ask"] <= 0]
        oi_yahoo = sum(r["oi"] for r in window)
        oi_occ = sum(v for (e, _, k), v in (book or {}).items()
                     if e in asked and e <= horizon and near(spot, k))
        alone = gamma.profile(chains.join(symbol, spot, [dict(r) for r in quoted], None), today)
        joined = gamma.profile(chains.join(symbol, spot, [dict(r) for r in quoted], book), today)

        def peak(found):
            return max(found.levels, key=lambda l: l.concentration).strike if found else None

        def said(found):
            return (f"{found.contracts:>4} rows {found.open_interest:>9,} held "
                    f"${found.total_concentration / 1e6:>8,.1f}m peak {peak(found):g}"
                    if found else "nothing")
        print(f"   {symbol:<7} {tag:<5} {len(asked):>3} {len(window):>6} "
              f"{sum(1 for r in window if r['oi'] > 0):>9} {len(iv_ok):>6} "
              f"{len(too_wide):>5} {len(unquoted):>9} | {oi_yahoo:>9,} -> {oi_occ:>9,} "
              f"| {said(alone)} -> {said(joined)}")
        total["contracts"] += len(window)
        total["iv_ok"] += len(iv_ok)
        total["wide"] += len(too_wide)
        total["unquoted"] += len(unquoted)
        total["oi_yahoo"] += oi_yahoo
        total["oi_occ"] += oi_occ
        if alone:
            total["gamma_old"] += 1
            total["conc_old"] += alone.total_concentration
            total["held_old"] += alone.open_interest
        if joined:
            total["gamma_new"] += 1
            total["conc_new"] += joined.total_concentration
            total["held_new"] += joined.open_interest
        if alone and joined:
            total["peak_both"] += 1
            total["peak_same"] += peak(alone) == peak(joined)

    print("\n   Totals")
    print(f"      names asked {total['names']}: OCC answered with a book for "
          f"{total['occ_ok']}, holds nothing for {total['occ_none']}, was "
          f"silent for {total['occ_silent']}; Yahoo gave a chain for "
          f"{total['yahoo_ok']}.")
    if total["contracts"]:
        share = 100.0 / total["contracts"]
        print(f"      Yahoo contracts in the window {total['contracts']:,}: a "
              f"believed implied volatility on {total['iv_ok'] * share:.0f}%, a "
              f"quote too wide on {total['wide'] * share:.0f}%, no quote at all "
              f"on {total['unquoted'] * share:.0f}%.")
    print(f"      open interest in the window: Yahoo {total['oi_yahoo']:,}, "
          f"OCC {total['oi_occ']:,}.")
    print(f"      gamma from Yahoo alone: {total['gamma_old']} names, "
          f"{total['held_old']:,} contracts held, "
          f"${total['conc_old'] / 1e9:,.2f}bn per 1%.")
    print(f"      gamma from the two joined: {total['gamma_new']} names, "
          f"{total['held_new']:,} contracts held, "
          f"${total['conc_new'] / 1e9:,.2f}bn per 1%.")
    print(f"      the peak strike is the same either way on "
          f"{total['peak_same']} of {total['peak_both']}.")
    print(f"      seconds: OCC {occ_seconds:.0f}, Yahoo {yahoo_seconds:.0f}.")
    print(f"      OCC outcomes: {dict(occ.OUTCOMES)}")
    print(f"      Yahoo chain requests: {dict(yf.CHAIN_OUTCOMES)}")

    print("\n   What the nightly's current reader makes of the first twelve "
          "(Yahoo alone, first eight expiries):")
    for symbol in names[:12]:
        try:
            found = gamma.profile(yf.option_chain(symbol), today)
        except Exception as exc:                      # noqa: BLE001
            print(f"      {symbol}: {type(exc).__name__}: {exc}")
            continue
        print(f"      {symbol:<7} "
              + (f"{found.contracts:>4} rows {found.open_interest:>9,} held "
                 f"${found.total_concentration / 1e6:>8,.1f}m" if found else "nothing"))


def probe_finnhub() -> None:
    """Finnhub's earnings calendar for the last few sessions: is the key
    there, does it answer, and how soon are the figures in."""
    print()
    print(RULE)
    print("10. FINNHUB — the day's earnings figures")
    print(RULE)
    try:
        from catalysts import finnhub
    except Exception as exc:                          # noqa: BLE001
        print(f"   cannot import the pipeline: {exc}")
        return
    if not finnhub.enabled():
        print("   FINNHUB_API_KEY is not set in this repository's secrets. The "
              "reporters run reads Yahoo alone until it is.")
        return
    print("   key configured: yes (never printed)")
    import zoneinfo
    today = dt.datetime.now(zoneinfo.ZoneInfo("America/New_York")).date()
    for back in range(0, 6):
        day = today - dt.timedelta(days=back)
        if day.weekday() >= 5:
            continue
        rows = finnhub.calendar(day)
        with_eps = [s for s, r in rows.items() if r["eps"] is not None]
        with_revenue = [s for s, r in rows.items() if r["revenue"]]
        timed = sum(1 for r in rows.values() if r["hour"] is not None)
        print(f"   {day}: {len(rows):,} companies, {timed:,} with a time of day, "
              f"{len(with_eps):,} with reported EPS, {len(with_revenue):,} with "
              f"reported revenue")
        for symbol in sorted(with_revenue, key=lambda s: -(rows[s]["revenue"] or 0))[:4]:
            r = rows[symbol]
            print(f"      {symbol:<6} EPS {r['eps']} vs {r['estimate']} "
                  f"({r['surprise_pct']}%), revenue {r['revenue']:,.0f} vs "
                  f"{r['revenue_estimate']} ({r['revenue_surprise_pct']}%)")
        time.sleep(1.2)
    print(f"   outcomes: {dict(finnhub.OUTCOMES)}")


def probe_congress() -> None:
    """Where trades by members of Congress can be read from, free.

    Four candidates: Finnhub's endpoint (which may be a paid one), the two
    community feeds that republish the disclosures as JSON, and the House
    Clerk's own yearly index with one of its filings.
    """
    print()
    print(RULE)
    print("11. CONGRESS — where members' trades can be read from")
    print(RULE)
    import io
    import re
    import zipfile
    import zoneinfo
    year = dt.datetime.now(zoneinfo.ZoneInfo("America/New_York")).year
    plain = {"User-Agent": PLAIN_AGENT, "Accept": "*/*"}

    print("\n-- Finnhub /stock/congressional-trading --")
    token = (os.environ.get("FINNHUB_API_KEY") or "").strip()
    if not token:
        print("   no FINNHUB_API_KEY here")
    else:
        try:
            reply = requests.get("https://finnhub.io/api/v1/stock/congressional-trading",
                                 params={"symbol": "NVDA", "from": f"{year}-01-01",
                                         "to": f"{year}-12-31"},
                                 headers={"X-Finnhub-Token": token, **plain}, timeout=30)
            body = reply.text[:300].replace("\n", " ")
            print(f"   HTTP {reply.status_code}, {len(reply.text):,} chars: {body}")
        except Exception as exc:                      # noqa: BLE001
            print(f"   {type(exc).__name__}: {exc}")

    feeds = (
        ("House Stock Watcher", "https://house-stock-watcher-data.s3-us-west-2."
                                "amazonaws.com/data/all_transactions.json"),
        ("Senate Stock Watcher", "https://senate-stock-watcher-data.s3-us-west-2."
                                 "amazonaws.com/aggregate/all_transactions.json"),
    )
    for label, url in feeds:
        print(f"\n-- {label} --")
        try:
            reply = requests.get(url, headers=plain, timeout=90)
            print(f"   HTTP {reply.status_code}, {len(reply.content):,} bytes, "
                  f"last-modified {reply.headers.get('last-modified')}")
            if reply.status_code == 200:
                rows = reply.json()
                print(f"   {len(rows):,} rows; keys {sorted(rows[0])}")

                def when(row):
                    text = str(row.get("transaction_date") or "")
                    for fmt in ("%Y-%m-%d", "%m/%d/%Y"):
                        try:
                            return dt.datetime.strptime(text, fmt).date()
                        except ValueError:
                            continue
                    return dt.date.min
                newest = sorted(rows, key=when)[-3:]
                for row in newest:
                    print(f"   newest: {json.dumps(row)[:330]}")
        except Exception as exc:                      # noqa: BLE001
            print(f"   {type(exc).__name__}: {str(exc)[:200]}")

    print("\n-- House Clerk: the year's index of filings --")
    try:
        url = f"https://disclosures-clerk.house.gov/public_disc/financial-pdfs/{year}FD.zip"
        reply = requests.get(url, headers=plain, timeout=90)
        print(f"   HTTP {reply.status_code}, {len(reply.content):,} bytes, "
              f"{reply.headers.get('content-type')}")
        if reply.status_code == 200:
            archive = zipfile.ZipFile(io.BytesIO(reply.content))
            print(f"   files: {archive.namelist()}")
            name = next(n for n in archive.namelist() if n.lower().endswith(".txt"))
            lines = archive.read(name).decode("utf-8", "replace").splitlines()
            print(f"   {name}: {len(lines):,} lines; header: {lines[0][:160]}")
            cells = [line.split("\t") for line in lines[1:] if line.strip()]
            head = lines[0].split("\t")
            kind = head.index("FilingType") if "FilingType" in head else 4
            ptrs = [c for c in cells if len(c) > kind and c[kind].strip() == "P"]
            print(f"   periodic transaction reports this year: {len(ptrs):,}")
            for c in ptrs[-3:]:
                print(f"   a recent one: {c}")
    except Exception as exc:                          # noqa: BLE001
        print(f"   {type(exc).__name__}: {str(exc)[:200]}")

    # The parser the nightly uses, on the newest reports: what it reads off
    # each, and every line that looks like a transaction and was not read.
    print("\n-- The nightly's own reader on the newest reports --")
    try:
        from data import congress
    except Exception as exc:                          # noqa: BLE001
        print(f"   cannot import the reader: {exc}")
        return
    want = int(os.environ.get("PROBE_CONGRESS_FILINGS", "60") or 60)
    listed = congress.fetch_index(year) or []
    newest = sorted(listed, key=lambda f: (f["filed"], f["doc_id"]), reverse=True)[:want]
    print(f"   {len(listed):,} reports in the {year} index; reading the newest {len(newest)}")
    total = collections.Counter()
    longest = {"n": 0}
    shown = 0
    started = time.monotonic()
    for filing in newest:
        try:
            reply = congress._get(congress.url_of(filing["year"], filing["doc_id"]))
        except Exception as exc:                      # noqa: BLE001
            print(f"   {filing['doc_id']}: {type(exc).__name__}")
            total["failed"] += 1
            continue
        text = congress.text_of(reply.content) if reply.status_code == 200 else ""
        lines = congress.lines_of(text)
        rows, misses = congress.parse(text)
        stocks = [r for r in rows if r["kind"] == "ST"]
        with_ticker = [r for r in stocks if r["ticker"]]
        total["filings"] += 1
        total["no_text"] += len(lines) < 5
        total["rows"] += len(rows)
        total["stocks"] += len(stocks)
        total["stocks_with_ticker"] += len(with_ticker)
        total["owner_known"] += sum(1 for r in rows if r["owner"])
        total["misses"] += len(misses)
        kinds = collections.Counter(r["kind"] for r in rows)
        owners = collections.Counter(str(r["owner"]) for r in rows)
        print(f"   {filing['doc_id']} filed {filing['filed']} {filing['member']} "
              f"({filing['district']}): HTTP {reply.status_code}, {len(reply.content):,} "
              f"bytes, {len(lines)} lines, {len(rows)} rows {dict(kinds)} owners "
              f"{dict(owners)}, {len(misses)} unread")
        for row in rows[:1]:
            print(f"      row: {row['owner']} | {row['asset'][:50]} | {row['ticker']} "
                  f"[{row['kind']}] {row['type']} {row['traded']} {row['notified']} "
                  f"{row['amount_text']} amended={row['amended']}")
        # Anything odd, said per row: no ticker on a stock, an owner that
        # could not be told, one figure where a band was expected.
        for row in rows:
            odd = []
            if row["kind"] == "ST" and not row["ticker"]:
                odd.append("stock without a ticker")
            if row["owner"] is None:
                odd.append("owner unknown")
            if row["amount_low"] is not None and row["amount_low"] == row["amount_high"]:
                odd.append("one figure, not a band")
            if not (row["traded"] and row["notified"]):
                odd.append("a date did not read")
            if odd:
                total["odd"] += 1
                if total["odd"] <= 25:
                    print(f"      ODD ({', '.join(odd)}): {row['asset'][-90:]!r} "
                          f"{row['ticker']} [{row['kind']}] {row['amount_text']!r}")
        for miss in misses[:4]:
            print(f"      UNREAD: {miss!r}")
        # How long a free-text detail line gets before the form breaks it,
        # and what the line after a long one looks like.
        for at, line in enumerate(lines):
            if re.match(r"^[DC]: ", line):
                total["detail_lines"] += 1
                longest["n"] = max(longest["n"], len(line))
                if len(line) >= 95 and total["long_shown"] < 12:
                    total["long_shown"] += 1
                    nxt = lines[at + 1] if at + 1 < len(lines) else ""
                    print(f"      LONG DETAIL ({len(line)}): {line[:150]!r} THEN {nxt[:70]!r}")
        # The raw lines of a filing that has text and gave no rows at all.
        if lines and not rows and shown < 3:
            shown += 1
            for line in lines[:50]:
                print(f"         | {line[:140]}")
        time.sleep(congress.PAUSE)
    print(f"   totals: {dict(total)}; longest detail line {longest['n']}; "
          f"{time.monotonic() - started:.0f}s")


def probe_press(agent: str = "") -> None:
    """Whether a results press release can be found at SEC and read as text,
    and, with a key, what the model makes of one."""
    print()
    print(RULE)
    print("12. PRESS RELEASES — the 8-K exhibit, found and read")
    print(RULE)
    try:
        from data import edgar, press_release
    except Exception as exc:                          # noqa: BLE001
        print(f"   cannot import the pipeline: {exc}")
        return
    agent = agent or os.environ.get("EDGAR_USER_AGENT", "").strip()
    session = requests.Session()
    try:
        cik_map = edgar._ticker_to_cik(session)
    except Exception as exc:                          # noqa: BLE001
        print(f"   SEC's ticker file: {type(exc).__name__}: {str(exc)[:120]}")
        return
    cases = [s.split(":") for s in (os.environ.get("PROBE_PRESS") or
             "DE:2026-11-25,DELL:2026-11-24,BBY:2026-11-24,ZS:2026-11-24,"
             "HPQ:2026-11-24,ADI:2026-11-24").split(",")]
    texts = {}
    for symbol, day in cases:
        cik = next((cik_map[c] for c in edgar._cik_candidates(symbol) if c in cik_map), None)
        if not cik:
            print(f"   {symbol}: not in SEC's ticker file")
            continue
        try:
            where = press_release.find(session, cik, dt.date.fromisoformat(day), agent)
            if not where:
                print(f"   {symbol} {day}: no 8-K with item 2.02 and an exhibit 99 found")
                continue
            text = press_release.fetch(session, where["url"], agent)
            print(f"   {symbol} {day}: {where['url'].rsplit('/', 1)[-1]}, accepted "
                  f"{where['accepted']}, {len(text or ''):,} characters of text")
            head = " / ".join(line for line in (text or "").splitlines() if line.strip())[:260]
            print(f"      begins: {head}")
            texts[symbol] = (text, where)
        except Exception as exc:                      # noqa: BLE001
            print(f"   {symbol}: {type(exc).__name__}: {str(exc)[:160]}")
    if not press_release.enabled():
        print("\n   ANTHROPIC_API_KEY is not set here, so no release was sent to a "
              "model. The reads stay off until it is.")
        return
    # One line a release a model, so models can be laid side by side on the
    # same documents: the figures, the seconds, and what the API charged.
    models = [m.strip() for m in (os.environ.get("PROBE_PRESS_MODELS")
                                  or press_release.model()).split(",") if m.strip()]
    limit = int(os.environ.get("PROBE_PRESS_READS") or (2 if len(models) == 1 else 6))
    spent = {m: 0.0 for m in models}
    for symbol in list(texts)[:limit]:
        text, where = texts[symbol]
        print(f"\n   {symbol}")
        for using in models:
            started = time.monotonic()
            found = press_release.read(text, symbol, "", using=using)
            took = time.monotonic() - started
            if not found:
                print(f"      {using:<18} nothing came back ({took:.0f}s)")
                continue
            dollars = press_release.cost(found.get("usage"), using)
            spent[using] += dollars
            print(f"      {using:<18} rev {found.get('revenue')} prior "
                  f"{found.get('revenue_prior_year')} | gaap {found.get('eps_gaap')} / "
                  f"{found.get('eps_gaap_prior_year')} | adj {found.get('eps_adjusted')} / "
                  f"{found.get('eps_adjusted_prior_year')} | {found.get('guidance_direction')} "
                  f"| {found.get('period_label')} | {took:.0f}s, "
                  f"{found['usage']['input_tokens']:,} in + "
                  f"{found['usage']['output_tokens']:,} out = ${dollars:.4f}")
            print(f"         led with: {press_release.clean(found.get('led_with'))}")
            print(f"         outlook: {press_release.clean(found.get('guidance_detail'), 200)}")
    print("\n   spent: " + ", ".join(f"{m} ${v:.4f}" for m, v in spent.items()))


def probe_option_volume() -> None:
    """The VIX and its three-month version from Yahoo's quote endpoint, and
    what the option chains say about the day's volume."""
    print()
    print(RULE)
    print("13. OPTION VOLUME AND THE VIX — what Yahoo carries")
    print(RULE)
    try:
        from catalysts import chains, occ, optvol, volatility, yf
    except Exception as exc:                          # noqa: BLE001
        print(f"   cannot import the pipeline: {exc}")
        return
    import zoneinfo
    now = dt.datetime.now(zoneinfo.ZoneInfo("America/New_York"))
    print(f"   New York time: {now:%a %Y-%m-%d %H:%M}\n")

    print("-- ^VIX and ^VIX3M from the quote endpoint --")
    try:
        found = yf.quotes(list(volatility.SYMBOLS))
        for symbol in volatility.SYMBOLS:
            print(f"   {symbol}: {found.get(symbol)}")
        print(f"   outcomes: {dict(yf.QUOTE_OUTCOMES)}")
        print(f"   reading: {volatility._fetch()}")
    except Exception as exc:                          # noqa: BLE001
        print(f"   {type(exc).__name__}: {str(exc)[:200]}")

    print("\n-- option volume off the chains the nightly already reads --")
    today = chains.today()
    total = dict(names=0, rows=0, with_volume=0, fresh_volume=0, stale_volume=0)
    started = time.monotonic()
    for symbol in CHAIN_NAMES[:12]:
        try:
            book = occ.open_interest(symbol)
            spot, quoted = yf.quoted_chain(symbol, today,
                                           horizon_days=chains.HORIZON_DAYS,
                                           at_least=chains.MIN_EXPIRIES,
                                           at_most=chains.MAX_EXPIRIES)
            if not quoted:
                print(f"   {symbol}: no chain")
                continue
            traded = [r for r in quoted if r.get("volume")]
            fresh = [r for r in traded if r.get("fresh")]
            total["names"] += 1
            total["rows"] += len(quoted)
            total["with_volume"] += len(traded)
            total["fresh_volume"] += sum(r["volume"] for r in fresh)
            total["stale_volume"] += sum(r["volume"] for r in traded if not r.get("fresh"))
            said = optvol.summary(symbol, spot, quoted, book)
            if not said:
                print(f"   {symbol}: {len(quoted)} rows, no summary")
                continue
            top = said["top"][0] if said["top"] else {}
            print(f"   {symbol:<6} session {said['session']} | {len(quoted):>5} rows, "
                  f"{len(traded):>4} with volume, {len(fresh):>4} of them fresh | "
                  f"calls {said['call_volume']:>9,} puts {said['put_volume']:>9,} "
                  f"p/c {said['put_call']} | OI {said['open_interest']:>10,} "
                  f"({said['oi_source']}) vol/OI {said['volume_oi']} | unusual "
                  f"{said['unusual']:>3} | busiest {top.get('expiry')} "
                  f"{top.get('side')} {top.get('strike')} {top.get('volume'):,} "
                  f"x{top.get('multiple')}")
        except Exception as exc:                      # noqa: BLE001
            print(f"   {symbol}: {type(exc).__name__}: {str(exc)[:160]}")
    print(f"\n   totals: {total}; {time.monotonic() - started:.0f}s for the chains "
          f"themselves (the volume adds no request)")
    if total["fresh_volume"] + total["stale_volume"]:
        share = 100.0 * total["stale_volume"] / (total["fresh_volume"] + total["stale_volume"])
        print(f"   volume on contracts that did not trade on the latest session: "
              f"{share:.1f}% of all volume Yahoo shows, and not counted.")


def main() -> int:
    agent = os.environ.get("EDGAR_USER_AGENT", "").strip()
    if not agent:
        print("EDGAR_USER_AGENT is not set. SEC refuses anonymous requests and "
              "Cboe is happier with a named agent. Set it and run again.")
        return 2
    # Never print the agent itself: it is a contact address kept in a secret.
    print(f"Contact agent configured: yes ({len(agent)} characters)\n")
    # PROBE_ONLY narrows the run to the named sections, so a question about
    # one source does not wait behind five others.
    only = {s.strip().lower() for s in os.environ.get("PROBE_ONLY", "").split(",")
            if s.strip()}
    sections = (
        ("shares", lambda: probe_shares(agent)),
        ("open_interest", lambda: probe_open_interest(PLAIN_AGENT)),
        ("flags", probe_flag_gates),
        ("quotes", lambda: probe_quote_sources(PLAIN_AGENT)),
        ("universe", probe_universe_trace),
        ("splits", probe_splits),
        ("cboe", lambda: probe_cboe_refusals(PLAIN_AGENT)),
        ("reporters", probe_reporters),
        ("chains", probe_chains),
        ("finnhub", probe_finnhub),
        ("congress", probe_congress),
        ("press", probe_press),
        ("optvol", probe_option_volume),
        ("reclaim", probe_reclaim_screen),
        ("desk", probe_desk),
    )
    unknown = only - {name for name, _ in sections}
    if unknown:
        print(f"PROBE_ONLY names no section: {sorted(unknown)}. "
              f"Sections: {[name for name, _ in sections]}")
        return 2
    for name, run in sections:
        if not only or name in only:
            run()
    print()
    print(RULE)
    print("Probe complete. Nothing was written.")
    return 0


def probe_desk() -> None:
    """Whether the Market Desk token still reads the desk's files, and when it
    expires. GitHub sends a fine-grained token's expiry back on every answer;
    the token itself is never printed."""
    import datetime as dt                           # noqa: PLC0415
    import requests                                 # noqa: PLC0415
    from data import marketdesk                     # noqa: PLC0415
    print()
    print(RULE)
    print("MARKET DESK — the token that reads the desk's export")
    print(RULE)
    repo, token = marketdesk._config()               # noqa: SLF001
    print(f"   repo configured: {'yes' if repo else 'no'}; "
          f"token configured: {'yes' if token else 'no'} (never printed)")
    if not (repo and token):
        return
    today = dt.date.today()
    for back in range(0, 8):
        day = today - dt.timedelta(days=back)
        resp = requests.get(
            f"https://api.github.com/repos/{repo}/contents/signals/{day.isoformat()}.json",
            timeout=30, headers={"Authorization": f"Bearer {token}",
                                 "Accept": "application/vnd.github.raw",
                                 "X-GitHub-Api-Version": "2022-11-28"})
        expiry = resp.headers.get("github-authentication-token-expiration")
        if resp.status_code == 404:
            continue
        print(f"   signals/{day}.json: HTTP {resp.status_code}")
        if expiry:
            print(f"   token expires: {expiry}")
        if resp.ok:
            try:
                payload = resp.json()
                print(f"   schema {payload.get('schema_version')}, "
                      f"{len(payload.get('signals') or []):,} signals, "
                      f"generated {payload.get('generated_at_utc')}")
            except ValueError:
                print("   the answer was not JSON")
        else:
            print("   refused: the token needs read access to the desk's contents, "
                  "and may have expired")
        return
    print("   no signals file in the last week answered (every date was 404)")


def probe_reclaim_screen() -> None:
    """What each of the reclaim screen's dials costs, on live prices.

    Its thresholds were first set off the synthetic fixture, which is invented
    names on a random walk: good for counting, useless for saying whether a
    reclaim is followed by anything. This prints the same sweep on real bars.
    """
    print()
    print(RULE)
    print("RECLAIM — under last week's low and back above it, on the live database")
    print(RULE)
    try:
        import probe_reclaim
        probe_reclaim.main()
    except Exception as exc:                          # noqa: BLE001
        print(f"   could not be measured here: {type(exc).__name__}: {exc}")


def probe_flag_gates() -> None:
    """How each bull-flag gate cuts the field, on live prices.

    The channel width was chosen off the synthetic fixture, which is 523
    invented names and not a market. This prints the same sweep against
    whatever the database actually holds, so the number can be picked from
    real prices instead.
    """
    print()
    print(RULE)
    print("3. BULL FLAG — what each gate costs, on the live database")
    print(RULE)
    try:
        from data import store
        from patterns import shapes
    except Exception as exc:                          # noqa: BLE001
        print(f"   cannot import the pipeline: {exc}")
        return
    try:
        conn = store.open_db()
        symbols = store.universe_symbols(conn)
        series = {s: b for s, b in store.load_many(conn, symbols).items()
                  if len(b) >= 120}
    except Exception as exc:                          # noqa: BLE001
        print(f"   no usable database here: {exc}")
        return
    if not series:
        print("   the database has no bars — nothing to measure.")
        return
    print(f"   {len(series):,} names with enough history\n")

    spec = dict(max_flag_sessions=7, min_flag_sessions=3, min_pole_pct=10.0,
                max_pole_sessions=5, min_pole_sessions=3, max_retrace=0.50,
                min_pole_volume=1.0, ema_window=20)

    def count(**over):
        kw = dict(spec)
        kw.update(over)
        return sum(1 for bars in series.values() if shapes.find_flag(bars, **kw))

    print("   one gate at a time, channel held open")
    for label, over in (
            ("pole >=10% in 3-5 sessions, flag 3-7",
             dict(max_channel_pct=100.0, min_pole_volume=0.0, ema_window=0)),
            ("+ pole volume >= 1x normal", dict(max_channel_pct=100.0, ema_window=0)),
            ("+ close above the 20-day EMA", dict(max_channel_pct=100.0)),
    ):
        print(f"      {label:40} {count(**over):4d}")

    print()
    print("   then the channel, everything else at spec")
    for width in (3, 4, 5, 6, 8, 10, 12, 15, 20):
        print(f"      pause may wander {width:>2}% high-to-low          "
              f"{count(max_channel_pct=float(width)):4d}")


def probe_universe_trace() -> None:
    """Where named tickers fall out of the universe, gate by gate.

    BEP, GENI and TEM pass every published filter on any public screener and
    are still absent, and never reach the share-count step in the nightly
    log. This prints, for each, what the cached database holds and what
    Polygon's reference endpoint says, so the gate that drops them is read
    off rather than guessed. PROBE_SYMBOLS overrides the list.
    """
    print()
    print(RULE)
    print("5. UNIVERSE TRACE — where named tickers drop out")
    print(RULE)
    symbols = [s.strip().upper() for s in
               (os.environ.get("PROBE_SYMBOLS") or "CABO,ITA").split(",") if s.strip()]
    try:
        from data import settings, store
        from data.universe import PROVIDER_MISSES_KEY, CLASS_COUNTS_KEY
        conn = store.open_db()
    except Exception as exc:                          # noqa: BLE001
        print(f"   no usable database here: {exc}")
        return
    cfg = settings.get("universe", {}) or {}
    print(f"   allowed types {cfg.get('allowed_types')}")
    # How many cached counts the turnover rule would send to the provider.
    try:
        from data.universe import SUSPECT_TURNOVER
        last_day = store.last_session(conn)
        rows = conn.execute(
            "SELECT b.symbol, AVG(b.close * b.volume) adv, "
            "  (SELECT close FROM bars x WHERE x.symbol=b.symbol AND x.date=?) close, "
            "  f.shares_outstanding sh "
            "FROM bars b JOIN fundamentals f ON f.symbol=b.symbol "
            "WHERE b.date > date(?, '-30 days') GROUP BY b.symbol",
            (str(last_day), str(last_day))).fetchall()
        flagged = sorted(((r["adv"] / (r["sh"] * r["close"]), r["symbol"])
                          for r in rows if r["close"] and r["close"] > 5 and r["sh"]
                          and r["adv"] / (r["sh"] * r["close"]) > SUSPECT_TURNOVER),
                         reverse=True)
        print(f"   counts the turnover rule flags (>{SUSPECT_TURNOVER:.0%} a day): "
              f"{len(flagged)} of {len(rows)}")
        print("   " + ", ".join(f"{s} {t:.0%}" for t, s in flagged[:40]))
    except Exception as exc:                          # noqa: BLE001
        print(f"   turnover count unavailable: {exc}")
    misses = json.loads(store.get_kv(conn, PROVIDER_MISSES_KEY, "{}") or "{}")
    classes = set(json.loads(store.get_kv(conn, CLASS_COUNTS_KEY, "[]") or "[]"))
    last = store.last_session(conn)
    key = os.environ.get("POLYGON_API_KEY", "").strip()
    for sym in symbols:
        print(f"\n   {sym}")
        row = conn.execute("SELECT * FROM tickers WHERE symbol=?", (sym,)).fetchone()
        print("     reference row: " + ("none" if row is None else
              json.dumps({k: row[k] for k in row.keys()}, default=str)))
        bar = conn.execute("SELECT date, close, volume FROM bars WHERE symbol=? "
                           "ORDER BY date DESC LIMIT 1", (sym,)).fetchone()
        print(f"     newest bar: {None if bar is None else tuple(bar)} (session {last})")
        try:
            sh = conn.execute("SELECT shares_outstanding, fetched_at FROM fundamentals "
                              "WHERE symbol=?", (sym,)).fetchone()
            print(f"     cached share count: {None if sh is None else tuple(sh)}")
        except Exception as exc:                      # noqa: BLE001
            print(f"     cached share count: unreadable ({exc})")
        print(f"     parked as a provider miss: {misses.get(sym)}; "
              f"class count: {sym in classes}")
        uni = conn.execute("SELECT * FROM universe WHERE symbol=?", (sym,)).fetchone()
        print("     universe row: " + ("none" if uni is None else
              json.dumps({k: uni[k] for k in uni.keys()}, default=str)))
        # Sessions where the stored close moved more than 35%: a split the
        # stored history was never adjusted for, or a bad bar.
        closes = conn.execute("SELECT date, close FROM bars WHERE symbol=? ORDER BY date",
                              (sym,)).fetchall()
        jumps = [(closes[i]["date"], round(closes[i - 1]["close"], 2), round(closes[i]["close"], 2))
                 for i in range(1, len(closes)) if closes[i - 1]["close"]
                 and abs(closes[i]["close"] / closes[i - 1]["close"] - 1) > 0.35]
        print(f"     {len(closes)} bars; one-session moves over 35%: {jumps[-6:]}")
        try:
            done = conn.execute("SELECT execution_date, factor, outcome FROM splits_applied "
                                "WHERE symbol=?", (sym,)).fetchall()
            print(f"     splits handled: {[tuple(r) for r in done]}")
        except Exception:                             # noqa: BLE001
            pass
        if key:
            # What the provider lists as this symbol's splits, asked by ticker:
            # the nightly asks by date range, and a split missing from one
            # listing but present in the other is the thing to know.
            try:
                resp = requests.get("https://api.polygon.io/v3/reference/splits",
                                    params={"ticker": sym, "limit": 10, "apiKey": key}, timeout=30)
                listed = [(r.get("execution_date"), r.get("split_from"), r.get("split_to"))
                          for r in (resp.json().get("results") or [])]
                print(f"     splits the provider lists for it ({resp.status_code}): {listed}")
            except Exception as exc:                  # noqa: BLE001
                print(f"     splits lookup failed: {type(exc).__name__}")
            try:
                near = conn.execute("SELECT date, close, volume FROM bars WHERE symbol=? "
                                    "ORDER BY date DESC LIMIT 8", (sym,)).fetchall()
                print(f"     newest stored closes: {[(r[0], round(r[1], 2)) for r in near]}")
            except Exception:                         # noqa: BLE001
                pass
            try:
                resp = requests.get(f"https://api.polygon.io/v3/reference/tickers/{sym}",
                                    params={"apiKey": key}, timeout=30)
                res = (resp.json() or {}).get("results") or {}
                print(f"     polygon {resp.status_code}: " + json.dumps(
                    {k: res.get(k) for k in ("type", "market", "locale", "active",
                                             "primary_exchange", "name",
                                             "weighted_shares_outstanding",
                                             "share_class_shares_outstanding")}))
            except Exception as exc:                  # noqa: BLE001
                print(f"     polygon: request failed ({type(exc).__name__})")
        else:
            print("     polygon: POLYGON_API_KEY not set for the probe")



def probe_splits() -> None:
    """What the split adjustment would do to the stored bars. Changes nothing."""
    print()
    print(RULE)
    print("6. SPLITS — stored history against the splits since it was fetched")
    print(RULE)
    try:
        from data import splits, store
        from data.adapters.polygon import PolygonGroupedAdapter
        conn = store.open_db()
        last = store.last_session(conn)
        out = splits.apply(conn, PolygonGroupedAdapter(), last, dry_run=True,
                           notice=lambda m: print(f"   {m}"))
        universe = {r[0] for r in conn.execute("SELECT symbol FROM universe WHERE passed=1")}
        hit = [a["symbol"] for a in out["adjusted"] if a["symbol"] in universe]
        print(f"   {len(out['adjusted'])} to adjust in all; {len(hit)} are in the universe: "
              + ", ".join(hit[:60]))
    except Exception as exc:                          # noqa: BLE001
        print(f"   could not run: {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    sys.exit(main())
