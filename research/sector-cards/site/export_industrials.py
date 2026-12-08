import json, re, sys
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import industrials as ai2
OUT = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "../../../web/content/sectors")
TONE = {"Quality": "brand", "Cyclical": "warn", "Steady": "gain", "Commodity": "loss", "Growth": "violet"}
NAMES = {"FACTORY AUTOMATION": "Factory Automation", "MACHINERY": "Machinery", "INDUSTRIAL DISTRIBUTION": "Industrial Distribution", "RAILROADS": "Railroads",
         "TRUCKING + LOGISTICS": "Trucking + Logistics", "STEEL": "Steel", "BUILDING MATERIALS": "Building Materials", "ENGINEERING + INFRASTRUCTURE": "Engineering + Infrastructure"}
def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
def names(lst): return [{"symbol": t, "role": r, "binary": bool(b)} for t, r, b in lst]
layers = [{"slug": slug(NAMES[d["n"]]), "name": NAMES[d["n"]], "tagline": d["s"], "style": d["st"], "tone": TONE[d["st"]],
           "highlight": bool(d.get("hot")), "summary": d["short"], "what": d["what"], "how": d["how"],
           "solid": names(d["solid"]), "speculative": names(d["spec"]), "none_note": d.get("none_note"),
           "catalysts": d["cat"], "risks": d["risk"], "read": d["read"], "next": d.get("next")} for d in ai2.L]
cal = [("2026-12-09", "", "Fed rate decision", "A hike was about 95% priced", True, None, "event"),
       (None, "", "December ISM manufacturing", "November read 55.4, an 11th month of growth", False, "Early Jan", "event"),
       (None, "FAST", "Fastenal", "First read on factory activity", False, "Mid-Jan", "earnings"),
       (None, "JBHT", "J.B. Hunt", "Intermodal freight", False, "Mid-Jan", "earnings"),
       (None, "CSX", "CSX", "Rail volumes", False, "Late Jan", "earnings"),
       (None, "UNP", "Union Pacific", "Rail; Norfolk Southern deal update", False, "Late Jan", "earnings"),
       (None, "NSC", "Norfolk Southern", "Rail", False, "Late Jan", "earnings"),
       (None, "ROK", "Rockwell", "Factory automation", False, "Late Jan", "earnings"),
       (None, "CAT", "Caterpillar", "Backlog after the AI unwind", False, "Late Jan", "earnings"),
       (None, "NUE", "Nucor", "Steel pricing", False, "Late Jan", "earnings"),
       (None, "GWW", "Grainger", "Distribution", False, "Early Feb", "earnings"),
       (None, "ODFL", "Old Dominion", "LTL trucking", False, "Early Feb", "earnings"),
       (None, "ACM", "AECOM", "Engineering backlog", False, "Early Feb", "earnings"),
       (None, "DE", "Deere", "Farm and construction", False, "Mid-Feb", "earnings"),
       (None, "VMC", "Vulcan", "Aggregates pricing", False, "Mid-Feb", "earnings")]
doc = {"slug": "industrials", "title": "Reshoring + Industrials", "part": None, "written": "2026-12-07",
 "dek": "8 layers of the US industrial economy: automation, machinery, distribution, railroads, trucking, steel, building materials and engineering.",
 "note": "The ISM manufacturing index read 55.4 in November, an 11th straight month of expansion and near a four-year high, with new orders and hiring rising. 15 of 20 solid names held their 50-day. Caterpillar was the exception, down about 44% since June as the AI-power trade unwound despite a record backlog. Union Pacific's deal for Norfolk Southern was under STB review with no decision date. Data-center builders and grid names live in the AI and Nuclear + Energy series.",
 "highlight_label": "Catalyst within 60 days", "highlight_mode": "editorial", "layers": layers,
 "etfs": [{"symbol": s, "issuer": i, "holds": h, "best_for": b} for s, i, h, b in [
   ("XLI", "SPDR", "S&P 500 industrials: GE, CAT, UNP, RTX.", "Core industrials"),
   ("PAVE", "Global X", "US infrastructure: materials, machinery, construction.", "The infrastructure build"),
   ("AIRR", "First Trust", "US industrial renaissance: small and mid caps.", "Reshoring small caps"),
   ("IYT", "iShares", "Transports: rail, trucking, airlines.", "The freight cycle"),
   ("SLX", "VanEck", "Steel producers worldwide.", "Steel and tariffs")]],
 "shelf": "MADE (US manufacturing); XAR and ITA are covered in Defense + Space",
 "calendar": [{"date": d, "when": w, "symbol": t, "binary": False, "title": ti, "detail": de, "kind": k, "date_firm": f} for d, t, ti, de, f, w, k in cal],
 "calendar_note": "Earnings dates are estimated from past timing. Fastenal is usually the first industrial to report each season."}
R = {"Sell machines through dealers": "Machines reach customers through dealers", "Union Pacific: buying Norfolk Southern": "Union Pacific: acquiring Norfolk Southern"}
s = json.dumps(doc, indent=1, ensure_ascii=False)
for a, b in R.items(): s = s.replace(a, b)
bad = re.compile(r"\b(buy\w*|sell\w*|bought|sold)\b", re.I)
print("LANG:", sorted(set(bad.findall(s))))
open(f"{OUT}/{doc['slug']}.json", "w").write(s)
idx = json.load(open(f"{OUT}/index.json"))
idx = [r for r in idx if r["slug"] != doc["slug"]]
pos = next(i for i, r in enumerate(idx) if r["slug"] == "medtech") + 1
idx.insert(pos, {"slug": doc["slug"], "title": doc["title"], "part": doc["part"], "layers": len(layers), "dek": doc["dek"]})
json.dump(idx, open(f"{OUT}/index.json", "w"), indent=1, ensure_ascii=False)
print("ok", [r["slug"] for r in idx])
