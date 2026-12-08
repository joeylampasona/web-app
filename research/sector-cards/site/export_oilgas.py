import json, re, sys
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import oilgas as og
OUT = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "../../../web/content/sectors")
TONE = {"Major": "brand", "Oil beta": "warn", "Cyclical": "loss", "Toll road": "gain", "Spec": "violet"}
NAMES = {"INTEGRATED MAJORS": "Integrated Majors", "PERMIAN + SHALE E&Ps": "Permian + Shale E&Ps", "OILFIELD SERVICES": "Oilfield Services",
         "OFFSHORE + SUBSEA": "Offshore + Subsea", "REFINERS": "Refiners", "MIDSTREAM": "Midstream",
         "CANADA + INTERNATIONAL": "Canada + International", "MINERALS + ROYALTIES": "Minerals + Royalties"}
def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
def clean(s): return s.replace("\\$", "$")
def names(lst): return [{"symbol": t, "role": clean(r), "binary": bool(b)} for t, r, b in lst]
layers = [{"slug": slug(NAMES[d["n"]]), "name": NAMES[d["n"]], "tagline": d["s"], "style": d["st"], "tone": TONE[d["st"]],
           "highlight": bool(d.get("hot")), "summary": d["short"], "what": d["what"], "how": d["how"],
           "solid": names(d["solid"]), "speculative": names(d["spec"]), "none_note": d.get("none_note"),
           "catalysts": [clean(x) for x in d["cat"]], "risks": [clean(x) for x in d["risk"]], "read": clean(d["read"]), "next": d.get("next")} for d in og.L]
# The site carries the full name map; the cards keep three a side.
EXTRA = {"permian-shale-e-ps": {"solid": [("DVN", "Devon: multi-basin E&P")], "speculative": [("OVV", "Ovintiv: +58% YTD"), ("SM", "SM Energy: +70% YTD"), ("MTDR", "Matador: Delaware Basin")]},
         "oilfield-services": {"solid": [("NOV", "NOV: rigs and equipment")], "speculative": [("WFRD", "Weatherford: international")]},
         "refiners": {"speculative": [("CVI", "CVR Energy: 36% under its 50-day")]},
         "midstream": {"speculative": [("WES", "Western Midstream: Permian gathering")]}}
for L in layers:
    for side, rows in EXTRA.get(L["slug"], {}).items():
        L[side] += [{"symbol": t, "role": r, "binary": False} for t, r in rows]
cal = [("2026-12-09", "", "EIA weekly crude inventories", "Every Wednesday", True, None, "event"),
       ("2026-12-09", "", "Fed rate decision", "Rates move the dollar and oil", True, None, "event"),
       (None, "", "OPEC and IEA monthly oil reports", "Supply and demand outlook", False, "Mid-Dec", "event"),
       (None, "SLB", "SLB", "Opens energy earnings; 2027 outlook", False, "Mid-Jan", "earnings"),
       (None, "HAL", "Halliburton", "North America activity", False, "Mid-Jan", "earnings"),
       (None, "BKR", "Baker Hughes", "Equipment and LNG orders", False, "Late Jan", "earnings"),
       (None, "VLO", "Valero", "Refining margins", False, "Late Jan", "earnings"),
       (None, "PSX", "Phillips 66", "Refining and midstream", False, "Late Jan", "earnings"),
       (None, "XOM", "Exxon Mobil", "2027 budget and buybacks", False, "Late Jan", "earnings"),
       (None, "CVX", "Chevron", "2027 budget and buybacks", False, "Late Jan", "earnings"),
       (None, "COP", "ConocoPhillips", "Shale budget", False, "Early Feb", "earnings"),
       (None, "EOG", "EOG Resources", "Shale budget", False, "Early Feb", "earnings"),
       (None, "MPC", "Marathon Petroleum", "Refining margins", False, "Early Feb", "earnings"),
       (None, "EPD", "Enterprise Products", "Midstream volumes", False, "Early Feb", "earnings"),
       (None, "TRGP", "Targa Resources", "Permian NGL volumes", False, "Early Feb", "earnings"),
       (None, "FTI", "TechnipFMC", "Subsea backlog", False, "Mid-Feb", "earnings")]
doc = {"slug": "oil-gas", "title": "Oil + Gas", "part": None, "written": "2026-12-07",
 "dek": "8 layers of oil: integrated majors, shale producers, oilfield services, offshore and subsea, refiners, midstream, Canada and international, and royalties.",
 "note": "The US-Iran war and the Hormuz disruption sent WTI crude to about $119 this year. By Dec 7 it was near $81, down 11% in a month and three sessions in a row, as record US output and glut fears outweighed tanker attacks near the UAE. Refiners led the year (MPC +127%, VLO +115%) but are now 9-17% under their 50-day. Oilfield services fell 16-25% in three months. Midstream was the only layer holding its 50-day. Gas producers, gas pipelines and LNG export live in the Nuclear + Energy series.",
 "highlight_label": "Catalyst within 60 days", "highlight_mode": "editorial", "layers": layers,
 "etfs": [{"symbol": s, "issuer": i, "holds": h, "best_for": b} for s, i, h, b in [
   ("XLE", "SPDR", "S&P 500 energy: XOM, CVX, COP, heavy on majors.", "Core energy"),
   ("XOP", "SPDR", "Equal-weight oil and gas producers.", "Oil price beta"),
   ("OIH", "VanEck", "Oilfield services: SLB, BKR, HAL.", "Services"),
   ("AMLP", "Alerian", "Midstream MLPs: EPD, MPLX, WES.", "Income"),
   ("USO", "US Commodity", "WTI crude futures, no stocks.", "Crude itself")]],
 "shelf": "ERX / GUSH (2x energy, resets daily)",
 "calendar": [{"date": d, "when": w, "symbol": t, "binary": False, "title": ti, "detail": de, "kind": k, "date_firm": f} for d, t, ti, de, f, w, k in cal],
 "calendar_note": "Earnings dates are estimated from past timing. SLB usually opens energy earnings in mid-January."}
R = {"They pump, refine and sell,": "They pump, refine and market fuel,", "dividends and buybacks": "dividends and share repurchases",
     "Refine it and sell fuel and chemicals": "Refine it into fuel and chemicals", "Sell oil at the market price": "Get the market price for their oil",
     "Sell drilling tech and data": "License drilling tech and data", "Refiners buy crude and sell gasoline and diesel": "Refiners turn crude into gasoline and diesel",
     "Buy crude, sell gasoline and diesel": "Turn crude into gasoline and diesel", "TPL also sells water and land": "TPL also earns on water and land",
     "budget and buybacks": "budget and repurchases"}
s = json.dumps(doc, indent=1, ensure_ascii=False)
for a, b in R.items(): s = s.replace(a, b)
bad = re.compile(r"\b(buy\w*|sell\w*|bought|sold)\b", re.I)
print("LANG:", sorted(set(bad.findall(s))))
open(f"{OUT}/{doc['slug']}.json", "w").write(s)
idx = json.load(open(f"{OUT}/index.json"))
idx = [r for r in idx if r["slug"] != doc["slug"]]
pos = next(i for i, r in enumerate(idx) if r["slug"] == "fintech-banks") + 1
idx.insert(pos, {"slug": doc["slug"], "title": doc["title"], "part": doc["part"], "layers": len(layers), "dek": doc["dek"]})
json.dump(idx, open(f"{OUT}/index.json", "w"), indent=1, ensure_ascii=False)
print("ok", [r["slug"] for r in idx][-4:])
