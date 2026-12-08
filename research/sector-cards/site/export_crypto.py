import json, re, sys
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import crypto as ai2
OUT = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "../../../web/content/sectors")
TONE = {"Exchange": "brand", "Payments": "gain", "Levered": "violet", "Miner": "warn", "Infrastructure": "teal"}
NAMES = {"CRYPTO EXCHANGES": "Crypto Exchanges", "BROKERS + TRADING APPS": "Brokers + Trading Apps", "STABLECOINS + PAYMENTS": "Stablecoins + Payments",
         "TREASURY COMPANIES": "Treasury Companies", "BITCOIN MINERS": "Bitcoin Miners", "MARKET INFRASTRUCTURE": "Market Infrastructure"}
def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
def names(lst): return [{"symbol": t, "role": r, "binary": bool(b)} for t, r, b in lst]
layers = [{"slug": slug(NAMES[d["n"]]), "name": NAMES[d["n"]], "tagline": d["s"], "style": d["st"], "tone": TONE[d["st"]],
           "highlight": bool(d.get("hot")), "summary": d["short"], "what": d["what"], "how": d["how"],
           "solid": names(d["solid"]), "speculative": names(d["spec"]), "none_note": d.get("none_note"),
           "catalysts": d["cat"], "risks": d["risk"], "read": d["read"], "next": d.get("next")} for d in ai2.L]
cal = [("2026-12-09", "", "Fed rate decision", "A quarter-point hike was about 95% priced", True, None, "event"),
       ("2026-12-10", "", "November CPI", "Inflation report", True, None, "event"),
       (None, "SCHW", "Schwab", "Retail volumes", False, "Mid-Jan", "earnings"),
       (None, "IBKR", "Interactive Brokers", "Retail volumes", False, "Mid-Jan", "earnings"),
       (None, "V", "Visa", "Stablecoin settlement", False, "Late Jan", "earnings"),
       (None, "HOOD", "Robinhood", "Crypto revenue", False, "Early Feb", "earnings"),
       (None, "PYPL", "PayPal", "PYUSD", False, "Early Feb", "earnings"),
       (None, "CME", "CME Group", "Crypto futures volume", False, "Early Feb", "earnings"),
       (None, "CBOE", "Cboe", "Options and crypto volume", False, "Early Feb", "earnings"),
       (None, "MSTR", "Strategy", "Bitcoin holdings and debt", False, "Early Feb", "earnings"),
       (None, "COIN", "Coinbase", "Exchange volume", False, "Mid-Feb", "earnings"),
       (None, "CRCL", "Circle", "USDC reserves and income", False, "Mid-Feb", "earnings"),
       (None, "MARA", "MARA", "Mining margins", False, "Late Feb", "earnings"),
       (None, "RIOT", "Riot", "Mining and AI deals", False, "Late Feb", "earnings")]
doc = {"slug": "crypto", "title": "Crypto Equities", "part": None, "written": "2026-12-07",
 "dek": "6 layers of the public crypto trade: exchanges, brokers, stablecoins and payments, treasury companies, miners and market infrastructure.",
 "note": "Bitcoin was near $47,500, about 62% under its October 2025 record, after a roughly 30% slide that followed a Dec 2 US notice urging a faster move to post-quantum encryption; it touched about $40,800 on Dec 5 amid some $4 billion of forced liquidations. The Fear and Greed index read 6. Treasury companies and miners fell harder than bitcoin; CME, Cboe and Visa held up. A Fed rate hike was widely expected Dec 9.",
 "highlight_label": "Catalyst within 60 days", "highlight_mode": "editorial", "layers": layers,
 "etfs": [{"symbol": s, "issuer": i, "holds": h, "best_for": b} for s, i, h, b in [
   ("IBIT", "iShares", "Spot bitcoin. The largest bitcoin ETF.", "Bitcoin itself"),
   ("ETHA", "iShares", "Spot ether.", "Ether itself"),
   ("BKCH", "Global X", "Crypto stocks: miners, exchanges, treasuries.", "A crypto equity basket"),
   ("BLOK", "Amplify", "Blockchain companies, actively managed, broader mix.", "Diversified blockchain exposure"),
   ("WGMI", "CoinShares", "Bitcoin miners and AI hosts.", "Miners")]],
 "shelf": "FBTC and BITB (spot bitcoin), BITO (futures-based), leveraged crypto funds (reset daily)",
 "calendar": [{"date": d, "when": w, "symbol": t, "binary": False, "title": ti, "detail": de, "kind": k, "date_firm": f} for d, t, ti, de, f, w, k in cal],
 "calendar_note": "Earnings dates are estimated from past timing. Crypto trades around the clock, so weekend moves show up at Monday's open."}
R = {"Cross-sell options, margin and cash": "Offer options, margin and cash alongside", "bought with stock sales and debt": "funded with new shares and debt",
     "Premium to holdings shrinks in selloffs": "Premium to holdings shrinks in drawdowns", "Treasury buying resumes": "Treasury accumulation resumes",
     "Forced selling if premiums vanish": "Forced liquidation if premiums vanish", "Selloffs often lift volume": "Sharp drops often lift volume"}
s = json.dumps(doc, indent=1, ensure_ascii=False)
for a, b in R.items(): s = s.replace(a, b)
bad = re.compile(r"\b(buy\w*|sell\w*|bought|sold)\b", re.I)
print("LANG:", sorted(set(bad.findall(s))))
open(f"{OUT}/{doc['slug']}.json", "w").write(s)
idx = json.load(open(f"{OUT}/index.json"))
idx = [r for r in idx if r["slug"] != doc["slug"]]
pos = next(i for i, r in enumerate(idx) if r["slug"] == "quantum") + 1
idx.insert(pos, {"slug": doc["slug"], "title": doc["title"], "part": doc["part"], "layers": len(layers), "dek": doc["dek"]})
json.dump(idx, open(f"{OUT}/index.json", "w"), indent=1, ensure_ascii=False)
print("ok", [r["slug"] for r in idx])
