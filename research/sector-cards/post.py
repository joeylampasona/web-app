"""Refresh one series' prices to the latest close from this session's batch results, redraw its cards, print numbers.
    python post.py software"""
import glob, json, os, sys, importlib, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
name = sys.argv[1]
COLS = ("close", "Perf.YTD", "Perf.1M", "Perf.3M", "SMA50", "RSI", "price_52_week_high")
D = {}
f = max(glob.glob("/root/.claude/projects/*/*.jsonl"), key=os.path.getmtime)
for line in open(f):
    if "price_52_week_high" not in line: continue
    try: o = json.loads(line)
    except Exception: continue
    c = (o.get("message") or {}).get("content")
    if not isinstance(c, list): continue
    for part in c:
        if not isinstance(part, dict) or part.get("type") != "tool_result": continue
        cc = part.get("content")
        txt = cc if isinstance(cc, str) else "".join(x.get("text", "") for x in cc if isinstance(x, dict))
        try: j = json.loads(txt)
        except Exception: continue
        for k, v in (j.get("data") or {}).items():
            try: D[k.split(":")[1]] = tuple(round(v[c], 4) for c in COLS)
            except Exception: pass
mod, var = (name.split(":") if ":" in name else ("prices_" + name, "P"))
P = getattr(importlib.import_module(mod), var)
stale = [t for t in P if t not in D]
new = {t: D.get(t, P[t]) for t in P}
with open(mod + ".py", "w") as fh:
    fh.write(f"# Tue Dec 8 close (TradingView): close, ytd, m1, m3, sma50, rsi, hi52\n{var} = {{\n")
    for t, v in new.items(): fh.write(f'"{t}": {v},\n')
    fh.write("}\n")
print("not refreshed:", stale)
for t, (c, y, m1, m3, s, r, h) in new.items():
    print(f"{t:6} {100*(c/s-1):+6.1f} v50  ytd{y:+7.1f} 1m{m1:+6.1f} 3m{m3:+6.1f} rsi{r:3.0f} hi{100*(c/h-1):+6.1f}")
