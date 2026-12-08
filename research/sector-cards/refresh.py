"""Weekly refresh of the sector watchlist and ETF cards.

    python refresh.py batches          # TradingView symbol batches to fetch (50 each), plus unresolved tickers
    python refresh.py ingest FILE...   # merge saved get-symbol-data-batch responses into prices.json / symbols.json
    python refresh.py stats            # per-series numbers to check each card's footer lines against
    python refresh.py build LABEL      # redraw every watchlist + ETF card, zip them into out/

Columns to fetch: close Perf.YTD Perf.1M Perf.3M SMA50 RSI price_52_week_high.
A ticker with no entry in symbols.json is tried as NYSE:, then NASDAQ:, then
AMEX:; whatever resolves is saved to symbols.json so later runs skip the search.
"""
from __future__ import annotations
import glob, json, os, re, subprocess, sys, zipfile, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
COLS = ["close", "Perf.YTD", "Perf.1M", "Perf.3M", "SMA50", "RSI", "price_52_week_high"]
SCRIPTS = sorted(glob.glob(os.path.join(HERE, "*_cards.py"))) + [os.path.join(HERE, "build_wl.py")]
# Series built with series_runner.py keep everything in one series_<name>.py file.
SERIES = sorted(p for p in glob.glob(os.path.join(HERE, "series_*.py")) if not p.endswith("series_runner.py"))


def _load(name, default):
    p = os.path.join(HERE, name)
    return json.load(open(p)) if os.path.exists(p) else default


def _save(name, obj):
    json.dump(obj, open(os.path.join(HERE, name), "w"), indent=0, sort_keys=True)


def batches():
    tickers = _load("tickers.json", [])
    sym = _load("symbols.json", {})
    known = [sym[t] for t in tickers if t in sym]
    unknown = [t for t in tickers if t not in sym]
    for i in range(0, len(known), 50):
        print(json.dumps(known[i:i + 50]))
    print("UNRESOLVED", len(unknown), json.dumps(unknown))


def ingest(files):
    sym = _load("symbols.json", {})
    blob = _load("prices.json", {"label": "", "prices": {}})
    n = 0
    for f in files:
        raw = json.load(open(f))
        data = raw.get("data", raw)
        data = data.get("data", data) if isinstance(data, dict) and "data" in data else data
        for full, row in data.items():
            if ":" not in full or not isinstance(row, dict):
                continue
            t = full.split(":", 1)[1]
            vals = [row.get(c) for c in COLS]
            if any(v is None for v in vals):
                continue
            sym[t] = full
            blob["prices"][t] = [round(float(v), 4) for v in vals]
            n += 1
    _save("symbols.json", sym)
    _save("prices.json", blob)
    print(f"ingested {n}; prices for {len(blob['prices'])} of {len(_load('tickers.json', []))} tickers")


def stats():
    blob = _load("prices.json", {"prices": {}})["prices"]
    for path in SCRIPTS + SERIES:
        src = open(path).read()
        names = list(dict.fromkeys(re.findall(r'\("([A-Z0-9.\-]{1,7})", ?"', src)))
        print(f"\n== {os.path.basename(path)}")
        for t in names:
            if t not in blob:
                print(f"  {t:6} (no fresh price)"); continue
            c, ytd, m1, m3, s50, rsi, hi = blob[t]
            print(f"  {t:6} {100*(c/s50-1):+6.1f}% v50  ytd {ytd:+6.1f}  1m {m1:+6.1f}  3m {m3:+6.1f}  rsi {rsi:4.0f}  {100*(c/hi-1):+6.1f}% vs high")


def build(label):
    blob = _load("prices.json", {"label": "", "prices": {}})
    blob["label"] = label
    _save("prices.json", blob)
    made = []
    for path in SCRIPTS:
        src = open(path).read()
        for d in set(re.findall(r'"([a-z0-9]+)/[A-Za-z0-9_]+\.png"', src)):
            os.makedirs(os.path.join(HERE, d), exist_ok=True)
        r = subprocess.run([sys.executable, path], cwd=HERE, capture_output=True, text=True)
        if r.returncode:
            print(f"FAILED {os.path.basename(path)}:\n{r.stderr[-800:]}")
            continue
        made += re.findall(r'"([a-z0-9]+/[A-Za-z0-9_]*(?:Watchlist|ETFs)[A-Za-z0-9_]*\.png)"', src)
    for path in SERIES:
        name = os.path.basename(path)[len("series_"):-3]
        r = subprocess.run([sys.executable, os.path.join(HERE, "series_runner.py"), name, "--cards"], cwd=HERE, capture_output=True, text=True)
        if r.returncode:
            print(f"FAILED series {name}:\n{r.stderr[-800:]}")
            continue
        d = r.stdout.split("cards:", 1)[-1].split()[0] if "cards:" in r.stdout else None
        if d:
            made += [os.path.relpath(f, HERE) for f in glob.glob(os.path.join(HERE, d, "*.png")) if "Watchlist" in f or "ETFs" in f]
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    stamp = dt.date.today().isoformat()
    zpath = os.path.join(HERE, "out", f"Sector_Cards_Refresh_{stamp}.zip")
    with zipfile.ZipFile(zpath, "w") as z:
        for rel in sorted(set(made)):
            p = os.path.join(HERE, rel)
            if os.path.exists(p):
                z.write(p, rel)
    print(f"{len(set(made))} cards -> {zpath}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "batches": batches()
    elif cmd == "ingest": ingest(sys.argv[2:])
    elif cmd == "stats": stats()
    elif cmd == "build": build(" ".join(sys.argv[2:]) or "latest close")
    else: print(__doc__)
