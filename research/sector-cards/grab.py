"""Turn the TradingView batch results from this session's transcript into a prices module.
    python grab.py out_module.py TICKER ...
"""
import glob, json, sys
D = {}
for f in sorted(glob.glob("/root/.claude/projects/-home-claude/*.jsonl"), key=lambda p: __import__("os").path.getmtime(p)):
    for line in open(f):
        try: o = json.loads(line)
        except Exception: continue
        c = (o.get("message") or {}).get("content")
        if not isinstance(c, list): continue
        for part in c:
            if not isinstance(part, dict) or part.get("type") != "tool_result": continue
            cc = part.get("content")
            txt = cc if isinstance(cc, str) else "".join(x.get("text", "") for x in cc if isinstance(x, dict))
            if '"price_52_week_high"' not in txt: continue
            try: j = json.loads(txt)
            except Exception: continue
            for k, v in j.get("data", {}).items():
                try: D[k.split(":")[1]] = tuple(round(v[c], 4) for c in ("close", "Perf.YTD", "Perf.1M", "Perf.3M", "SMA50", "RSI", "price_52_week_high"))
                except Exception: pass
want = sys.argv[2:]
miss = [t for t in want if t not in D]
with open(sys.argv[1], "w") as f:
    f.write("# Mon Dec 7 close (TradingView): close, ytd, m1, m3, sma50, rsi, hi52\nP = {\n")
    for t in want:
        if t in D: f.write(f'"{t}": {D[t]},\n')
    f.write("}\n")
print("missing:", miss)
for t in want:
    if t in D:
        c, y, m1, m3, s, r, h = D[t]
        print(f"{t:6} {100*(c/s-1):+6.1f} v50  ytd{y:+7.1f} 1m{m1:+6.1f} 3m{m3:+6.1f} rsi{r:3.0f} hi{100*(c/h-1):+6.1f}")
