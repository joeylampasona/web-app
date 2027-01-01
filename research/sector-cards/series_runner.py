"""Build one sector series from a single series file.

    python series_runner.py software           # cards into <prefix>/, site JSON into web/content/sectors/
    python series_runner.py software --cards   # cards only
    python series_runner.py software --site    # site JSON only

A series file (series_<name>.py) defines: SLUG TITLE AFTER DEK NOTE PREFIX MAP_TITLE SERIES
STYLES TONE FLAG FOOT1 FOOT2 L EXTRA ETFS SHELF ETF_FOOT WL_SOL WL_SPC WL_FOOT_SOL WL_FOOT_SPC
CAL_SUB CAL_SECTIONS CAL_FOOT SITE_CAL CAL_NOTE R PRICES. Layers use the engine's dict(n=..., ...)
shape, plus an optional title= for the site name.
"""
from __future__ import annotations
import importlib, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SITE = os.path.join(HERE, "../../web/content/sectors")
from engine import *                      # noqa: F401,F403
from engine import _fig, _box
import cards as C
from data import D
from matplotlib.patches import FancyBboxPatch

COL = {"NAVY": NAVY, "BLUE": BLUE, "GOLD": GOLD, "RED": RED, "GREEN": GREEN, "PURP": PURP}


def site_name(d):
    if d.get("title"):
        return d["title"]
    small = {"AND", "OF", "THE"}
    words = d["n"].split()
    return " ".join(w if (w.isupper() and len(w) <= 4 and w not in small and not w.isalpha()) or w in ("AI", "EV", "EVs", "GLP-1", "ADRs", "SaaS", "REITs", "BDCs")
                    else w.capitalize() for w in words)


def cards(M):
    os.makedirs(os.path.join(HERE, M.PREFIX.lower()), exist_ok=True)
    d = M.PREFIX.lower()
    cfg = dict(layers=M.L, styles={k: COL[v] for k, v in M.STYLES.items()}, series=M.SERIES, map_title=M.MAP_TITLE,
               flag=(M.FLAG[0], COL[M.FLAG[1]]), map_foot1=M.FOOT1, map_foot2=M.FOOT2)
    build_map(cfg, f"{d}/{M.PREFIX}_Map.png")
    for i, x in enumerate(M.L):
        build_layer(cfg, i, f"{d}/{M.PREFIX}_Layer_{i+1:02d}_{slug(x['n'])}.png")
    D.update(M.PRICES)
    N = getattr(M, "NOTE_PRICES", "Prices: Tue Dec 8, midday.")
    C.watchlist(f"{M.MAP_TITLE} WATCHLIST", "Solid picks: status vs the 50-day", M.WL_SOL, "SOLID", NAVY, M.WL_FOOT_SOL, f"{d}/{M.PREFIX}_Watchlist_Solid.png", note=N)
    C.watchlist(f"{M.MAP_TITLE} WATCHLIST", "Speculative picks: status vs the 50-day", M.WL_SPC, "SPECULATIVE", PURP, M.WL_FOOT_SPC, f"{d}/{M.PREFIX}_Watchlist_Spec.png", note=N)
    C.etf_card(f"{M.MAP_TITLE} ETFs", "Ways to own the whole theme", [(a, b, c, e, COL[f]) for a, b, c, e, f in M.ETFS], M.SHELF, M.ETF_FOOT, f"{d}/{M.PREFIX}_ETFs.png", note=N)
    calendar_card(M, f"{d}/{M.PREFIX}_Catalyst_Calendar.png")
    return d


def calendar_card(M, fn):
    fig = _fig(); T = lambda x, y, s, **k: fig.text(x, y, s, **k); B = lambda *a, **k: _box(fig, *a, **k)
    T(0.05, 0.957, f"{M.MAP_TITLE} CATALYST CALENDAR", fontsize=13.5, weight="bold", color=INK)
    T(0.05, 0.931, M.CAL_SUB, fontsize=7.2, color=INK2)
    T(0.95, 0.960, "Joey_Trades", fontsize=7.5, color=MUTED, ha="right", weight="bold")
    B(0.05, 0.902, 0.050, 0.014, fc=NAVY, r=0.003, z=-1); T(0.075, 0.909, "SET", fontsize=4.6, color="white", ha="center", va="center", weight="bold"); T(0.108, 0.909, "Date is set or already happened", fontsize=5.4, color=INK2, va="center")
    B(0.40, 0.902, 0.050, 0.014, fc=GOLD, r=0.003, z=-1); T(0.425, 0.909, "EST.", fontsize=4.8, color="white", ha="center", va="center", weight="bold"); T(0.458, 0.909, "Estimated from past timing; confirm before trading", fontsize=5.4, color=INK2, va="center")
    rows_total = sum(len(r) for _, r in M.CAL_SECTIONS)
    rh = min(0.043, 0.60 / max(rows_total, 1)); y = 0.885
    for sec, rows in M.CAL_SECTIONS:
        hh = 0.024 + len(rows) * rh; B(0.05, y - hh, 0.90, hh)
        T(0.07, y - 0.016, sec, fontsize=6.6, weight="bold", color=NAVY)
        for k, (dt, tk, ev, conf) in enumerate(rows):
            yy = y - 0.024 - k * rh - rh / 2 + 0.002
            if k % 2 == 0:
                fig.patches.append(FancyBboxPatch((0.06, yy - rh / 2), 0.88, rh, boxstyle="round,pad=0,rounding_size=0.003", transform=fig.transFigure, fc="#C6B9A3", ec="none", zorder=-4))
            T(0.075, yy, dt, fontsize=6.2, weight="bold", color=INK, va="center")
            T(0.20, yy, tk, fontsize=7.0, weight="bold", color=NAVY, va="center")
            T(0.43, yy, ev, fontsize=5.9, color=INK, va="center")
            lb, c = ("SET", NAVY) if conf else ("EST.", GOLD); w = 0.05
            B(0.93 - w, yy - 0.0065, w, 0.013, fc=c, r=0.003, z=-1); T(0.93 - w / 2, yy, lb, fontsize=4.4, color="white", ha="center", va="center", weight="bold")
        y -= hh + 0.008
    B(0.05, 0.045, 0.90, y - 0.045, fc=NAVY); fh = y - 0.045
    a, b, c = M.CAL_FOOT
    T(0.5, 0.045 + fh * 0.70, a, fontsize=6.8, color="white", ha="center", weight="bold")
    T(0.5, 0.045 + fh * 0.45, b, fontsize=6, color=SUB, ha="center")
    T(0.5, 0.045 + fh * 0.22, c, fontsize=6, color=SUB, ha="center")
    T(0.05, 0.018, "@SpareTimeEquity", fontsize=6.3, color=INK2, weight="bold")
    T(0.95, 0.018, f"Dates as of {getattr(M, 'AS_OF', 'Dec 8')}. Not financial advice.", fontsize=5.4, color=MUTED, ha="right")
    fig.savefig(fn, dpi=200, facecolor=BG); plt.close(fig)


def site(M):
    clean = lambda s: s.replace("\\$", "$")
    sl = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    nm = lambda lst: [{"symbol": t, "role": clean(r), "binary": bool(b)} for t, r, b in lst]
    layers = []
    for d in M.L:
        name = site_name(d)
        layers.append({"slug": sl(name), "name": name, "tagline": d["s"], "style": d["st"], "tone": M.TONE[d["st"]],
                       "highlight": bool(d.get("hot")), "summary": d["short"], "what": d["what"], "how": d["how"],
                       "solid": nm(d["solid"]), "speculative": nm(d["spec"]), "none_note": d.get("none_note"),
                       "catalysts": [clean(x) for x in d["cat"]], "risks": [clean(x) for x in d["risk"]],
                       "read": clean(d["read"]), "next": clean(d.get("next") or "") or None})
    # Keep the date on a read that sync-reads updated, while it still says the same thing.
    existing = os.path.join(SITE, f"{M.SLUG}.json")
    if os.path.exists(existing):
        prior = {x["slug"]: x for x in json.load(open(existing))["layers"]}
        for x in layers:
            old = prior.get(x["slug"])
            if old and old.get("read_date") and old.get("read") == x["read"]:
                x["read_date"] = old["read_date"]
    slugs = {x["slug"] for x in layers}
    bad = [k for k in M.EXTRA if k not in slugs]
    assert not bad, f"EXTRA keys not layer slugs: {bad} (have {sorted(slugs)})"
    for x in layers:
        have = {n["symbol"] for n in x["solid"] + x["speculative"]}
        for side, rows in M.EXTRA.get(x["slug"], {}).items():
            x[side] += [{"symbol": t, "role": r, "binary": False} for t, r in rows if t not in have]
    doc = {"slug": M.SLUG, "title": M.TITLE, "part": None, "written": getattr(M, "WRITTEN", "2026-12-08"), "dek": M.DEK, "note": M.NOTE,
           "highlight_label": M.FLAG[0], "highlight_mode": "editorial", "layers": layers,
           "etfs": [{"symbol": a, "issuer": b, "holds": c, "best_for": e} for a, b, c, e, _ in M.ETFS],
           "shelf": M.SHELF.replace(": trade only, never hold", ", resets daily"),
           "calendar": [{"date": d, "when": w, "symbol": t, "binary": False, "title": ti, "detail": de, "kind": k, "date_firm": f}
                        for d, t, ti, de, k, f, w in M.SITE_CAL],
           "calendar_note": M.CAL_NOTE}
    s = json.dumps(doc, indent=1, ensure_ascii=False)
    for a, b in getattr(M, "R", {}).items():
        s = s.replace(a, b)
    hits = sorted(set(m.group(0) for m in re.finditer(r"[^\"]{0,30}\b(?:buy\w*|sell\w*|bought|sold)\b[^\"]{0,20}", s, re.I)))
    if hits:
        print("LANGUAGE (fix with R):", hits); sys.exit(2)
    open(os.path.join(SITE, f"{M.SLUG}.json"), "w").write(s)
    idx = json.load(open(os.path.join(SITE, "index.json")))
    idx = [r for r in idx if r["slug"] != M.SLUG]
    pos = next(i for i, r in enumerate(idx) if r["slug"] == M.AFTER) + 1
    idx.insert(pos, {"slug": M.SLUG, "title": M.TITLE, "part": None, "layers": len(layers), "dek": M.DEK})
    json.dump(idx, open(os.path.join(SITE, "index.json"), "w"), indent=1, ensure_ascii=False)
    print(f"site: {M.SLUG} with {len(layers)} layers, {sum(len(x['solid']) + len(x['speculative']) for x in layers)} names")


if __name__ == "__main__":
    os.chdir(HERE)
    M = importlib.import_module(f"series_{sys.argv[1]}")
    only = sys.argv[2] if len(sys.argv) > 2 else ""
    if only != "--site":
        print("cards:", cards(M))
    if only != "--cards" and not getattr(M, "CARDS_ONLY", False):
        site(M)
