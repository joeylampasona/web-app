import json, re, sys
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import minerals as ai2
OUT = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "../../../web/content/sectors")
TONE = {"Cyclical": "warn", "Precious": "brand", "Steady": "gain", "Strategic": "loss", "Moonshot": "violet"}
NAMES = {"COPPER": "Copper", "DIVERSIFIED + ALUMINUM": "Diversified + Aluminum", "GOLD MINERS": "Gold Miners", "SILVER MINERS": "Silver Miners",
         "ROYALTIES + STREAMING": "Royalties + Streaming", "RARE EARTHS": "Rare Earths", "LITHIUM": "Lithium", "STRATEGIC + DEEP SEA": "Strategic + Deep Sea"}
def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
def names(lst): return [{"symbol": t, "role": r, "binary": bool(b)} for t, r, b in lst]
layers = [{"slug": slug(NAMES[d["n"]]), "name": NAMES[d["n"]], "tagline": d["s"], "style": d["st"], "tone": TONE[d["st"]],
           "highlight": bool(d.get("hot")), "summary": d["short"], "what": d["what"], "how": d["how"],
           "solid": names(d["solid"]), "speculative": names(d["spec"]), "none_note": d.get("none_note"),
           "catalysts": d["cat"], "risks": d["risk"], "read": d["read"], "next": d.get("next")} for d in ai2.L]
cal = [("2026-12-09", "", "Fed rate decision", "A hike pressures every metal", True, None, "event"),
       ("2026-12-10", "", "November CPI", "Inflation report", True, None, "event"),
       ("2027-01-01", "", "US limits on Chinese minerals in defense begin", "Pentagon waivers reported for urgent cases", True, None, "event"),
       (None, "FCX", "Freeport-McMoRan", "Copper output and costs", False, "Late Jan", "earnings"),
       (None, "SCCO", "Southern Copper", "Copper", False, "Late Jan", "earnings"),
       (None, "AEM", "Agnico Eagle", "Gold", False, "Mid-Feb", "earnings"),
       (None, "B", "Barrick", "Gold and copper", False, "Mid-Feb", "earnings"),
       (None, "BHP", "BHP", "Half-year results", False, "Mid-Feb", "earnings"),
       (None, "ALB", "Albemarle", "Lithium", False, "Mid-Feb", "earnings"),
       (None, "SQM", "SQM", "Lithium", False, "Mid-Feb", "earnings"),
       (None, "NEM", "Newmont", "Gold", False, "Late Feb", "earnings"),
       (None, "MP", "MP Materials", "Rare earths", False, "Late Feb", "earnings"),
       (None, "RIO", "Rio Tinto", "Full-year results", False, "Late Feb", "earnings")]
doc = {"slug": "critical-minerals", "title": "Critical Minerals + Metals", "part": None, "written": "2026-12-07",
 "dek": "8 layers: copper, the diversified miners and aluminum, gold and silver miners, royalties, rare earths, lithium and the strategic long shots.",
 "note": "Metals peaked in early 2026 and crashed. Silver hit a record $121.67 on Jan 29 and was near $45; gold was about 32% under its roughly $5,600 peak; copper set a record above $14,800 a tonne in September and fell 17% in November. Only the large gold miners and the royalty companies held their 50-day. Barrick now trades as B. US limits on Chinese minerals in defense procurement start Jan 1, with waivers reported.",
 "highlight_label": "Catalyst within 60 days", "highlight_mode": "editorial", "layers": layers,
 "etfs": [{"symbol": s, "issuer": i, "holds": h, "best_for": b} for s, i, h, b in [
   ("GDX", "VanEck", "Large gold miners: NEM, AEM, B.", "Gold miners"),
   ("SIL", "Global X", "Silver miners: PAAS, WPM, AG, HL.", "Silver miners"),
   ("COPX", "Global X", "Copper miners worldwide.", "Copper miners"),
   ("REMX", "VanEck", "Rare earth and strategic metals.", "Rare earths"),
   ("LIT", "Global X", "Lithium miners and battery makers.", "Lithium and batteries")]],
 "shelf": "GLD and SLV (physical gold and silver), CPER (copper futures), GDXJ (junior gold miners)",
 "calendar": [{"date": d, "when": w, "symbol": t, "binary": False, "title": ti, "detail": de, "kind": k, "date_firm": f} for d, t, ti, de, f, w, k in cal],
 "calendar_note": "Earnings dates are estimated from past timing. Metals move with rates and the dollar between reports."}
R = {"\\\\$": "$", "Mine and sell gold at spot": "Mine gold and realize the spot price", "Sell on contracts tied to spot prices": "Supply on contracts tied to spot prices"}
s = json.dumps(doc, indent=1, ensure_ascii=False)
for a, b in R.items(): s = s.replace(a, b)
bad = re.compile(r"\b(buy\w*|sell\w*|bought|sold)\b", re.I)
print("LANG:", sorted(set(bad.findall(s))))
open(f"{OUT}/{doc['slug']}.json", "w").write(s)
idx = json.load(open(f"{OUT}/index.json"))
idx = [r for r in idx if r["slug"] != doc["slug"]]
pos = next(i for i, r in enumerate(idx) if r["slug"] == "crypto") + 1
idx.insert(pos, {"slug": doc["slug"], "title": doc["title"], "part": doc["part"], "layers": len(layers), "dek": doc["dek"]})
json.dump(idx, open(f"{OUT}/index.json", "w"), indent=1, ensure_ascii=False)
print("ok", [r["slug"] for r in idx])
