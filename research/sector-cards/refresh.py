"""Weekly refresh of the sector watchlist and ETF cards.

    python refresh.py batches          # TradingView symbol batches to fetch (50 each), plus unresolved tickers
    python refresh.py ingest FILE...   # merge saved get-symbol-data-batch responses into prices.json / symbols.json
    python refresh.py yields           # current dividend yields from the data branch
    python refresh.py reads            # every layer card's read line beside fresh numbers
    python refresh.py layers NAME...   # redraw map + layer cards for those series, zipped
    python refresh.py sync-reads NAME... # copy those series' card reads onto the site, dated today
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
# The older series keep their layers in <name>.py, drawn by running the file.
LAYER_SCRIPTS = ["ai1", "ai2", "ai3", "ai4", "biotech", "crypto", "defense", "dividends", "energy", "fintech",
                 "housing", "industrials", "medtech", "minerals", "oilgas", "quantum"]
#: Where each older series lives on the site. Series files carry their own SLUG.
SITE_SLUGS = {"ai1": "ai-silicon", "ai2": "ai-connectivity", "ai3": "ai-data-centers", "ai4": "ai-platforms",
              "biotech": "biotech", "crypto": "crypto", "defense": "defense-space", "dividends": "dividend-stocks",
              "energy": "nuclear-energy", "fintech": "fintech-banks", "housing": "housing", "industrials": "industrials",
              "medtech": "medtech", "minerals": "critical-minerals", "oilgas": "oil-gas", "quantum": "quantum"}
SITE_DIR = os.path.join(HERE, "../../web/content/sectors")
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


def _layer_modules():
    """(name, module) for every series with layer cards: the older files and the series files."""
    import importlib
    sys.path.insert(0, HERE)
    out = []
    for name in LAYER_SCRIPTS:
        out.append((name, importlib.import_module(name)))
    for path in SERIES:
        name = os.path.basename(path)[:-3]
        out.append((name, importlib.import_module(name)))
    return out


def reads():
    """Each layer's read line beside fresh numbers for the names it lists.

    The read on a layer card is a dated sentence ("PG is 9% over the 50-day").
    This prints every one next to tonight's figures so a stale claim is easy to
    spot; the fix is an edit to the read= line in the file named, then
    `refresh.py layers <name>` to redraw that series' map and layer cards.
    """
    blob = _load("prices.json", {"prices": {}})["prices"]
    for name, mod in _layer_modules():
        print(f"\n#### {name}.py")
        for d in mod.L:
            print(f"  [{d['n']}] read: {d['read']}")
            for t, _, _ in list(d.get("solid", [])) + list(d.get("spec", [])):
                if t in blob:
                    c, ytd, m1, m3, s50, rsi, hi = blob[t]
                    print(f"      {t:6} {100*(c/s50-1):+6.1f}% v50  ytd {ytd:+6.1f}  1m {m1:+6.1f}  3m {m3:+6.1f}  {100*(c/hi-1):+6.1f}% vs high")


def layers(names):
    """Redraw the map and layer cards for the named series and zip them."""
    made = []
    for name in names:
        if name in LAYER_SCRIPTS:
            src = open(os.path.join(HERE, f"{name}.py")).read()
            for d in set(re.findall(r'"([a-z0-9]+)/[A-Za-z0-9_]+\.png"', src)):
                os.makedirs(os.path.join(HERE, d), exist_ok=True)
            r = subprocess.run([sys.executable, f"{name}.py"], cwd=HERE, capture_output=True, text=True)
            out_dir = (re.findall(r'build_map\(cfg,"([a-z0-9]+)/', src) or [name])[0]
        else:
            short = name[len("series_"):] if name.startswith("series_") else name
            r = subprocess.run([sys.executable, "series_runner.py", short, "--cards"], cwd=HERE, capture_output=True, text=True)
            out_dir = r.stdout.split("cards:", 1)[-1].split()[0] if "cards:" in r.stdout else short
        if r.returncode:
            print(f"FAILED {name}:\n{r.stderr[-800:]}")
            continue
        made += [os.path.relpath(f, HERE) for f in glob.glob(os.path.join(HERE, out_dir, "*.png"))
                 if "_Map" in f or "_Layer_" in f]
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    zpath = os.path.join(HERE, "out", f"Layer_Cards_{dt.date.today().isoformat()}.zip")
    with zipfile.ZipFile(zpath, "w") as z:
        for rel in sorted(set(made)):
            z.write(os.path.join(HERE, rel), rel)
    print(f"{len(set(made))} map and layer cards -> {zpath}")


def _committed_reads(name):
    """The layer reads as the file stood at the last commit, or None."""
    import importlib.util, tempfile
    r = subprocess.run(["git", "show", f"HEAD:./{name}.py"], cwd=HERE, capture_output=True, text=True)
    if r.returncode:
        return None
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, f"{name}.py")
        open(path, "w").write(r.stdout)
        spec = importlib.util.spec_from_file_location(f"_committed_{name}", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return [d["read"] for d in mod.L]


def sync_reads(names):
    """Copy each edited card read onto the site, dated today.

    Layers line up by position: the cards and the site list them in the same
    order. A read that would put the words buy or sell on the site is skipped
    with a warning, since the site never uses them (DECISIONS.md).
    """
    import importlib
    sys.path.insert(0, HERE)
    today = dt.date.today().isoformat()
    bad = re.compile(r"\b(buy\w*|sell\w*|bought|sold)\b", re.I)
    for name in names:
        mod = importlib.import_module(name)
        slug = getattr(mod, "SLUG", None) or SITE_SLUGS.get(name)
        path = os.path.join(SITE_DIR, f"{slug}.json")
        if not slug or not os.path.exists(path):
            print(f"  {name}: no site page found"); continue
        doc = json.load(open(path))
        before = _committed_reads(name)
        changed = 0
        for i, (card, layer) in enumerate(zip(mod.L, doc["layers"])):
            text = card["read"].replace("\\$", "$")
            # Only reads edited since the last commit: the site's own wording
            # differs from the cards' on purpose and is otherwise left alone.
            if before is not None and i < len(before) and before[i] == card["read"]:
                continue
            if text == layer.get("read"):
                continue
            if bad.search(text):
                print(f"  {name} [{layer['name']}]: skipped, uses buy/sell wording: {text}"); continue
            layer["read"], layer["read_date"] = text, today
            changed += 1
        json.dump(doc, open(path, "w"), indent=1, ensure_ascii=False)
        print(f"  {name} -> {slug}.json: {changed} read(s) updated")


def yields():
    """Current dividend yields from the published data branch, into yields.json.

    The nightly writes each paying company's latest regular dividend and its
    yield at the close into stocks/<SYM>.json. The dividend cards read this file
    and fall back to the yield written when the series was researched.
    """
    tickers = _load("tickers.json", [])
    subprocess.run(["git", "fetch", "-q", "origin", "data"], cwd=HERE, check=False)
    out = {}
    for t in tickers:
        r = subprocess.run(["git", "show", f"origin/data:stocks/{t}.json"], cwd=HERE,
                           capture_output=True, text=True)
        if r.returncode:
            continue
        try:
            div = json.loads(r.stdout).get("dividend") or {}
        except ValueError:
            continue
        if div.get("yield_pct"):
            out[t] = div["yield_pct"]
    _save("yields.json", out)
    print(f"yields for {len(out)} payers")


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
    elif cmd == "yields": yields()
    elif cmd == "reads": reads()
    elif cmd == "sync-reads": sync_reads(sys.argv[2:])
    elif cmd == "layers": layers(sys.argv[2:] or LAYER_SCRIPTS + [os.path.basename(p)[:-3] for p in SERIES])
    elif cmd == "build": build(" ".join(sys.argv[2:]) or "latest close")
    else: print(__doc__)
