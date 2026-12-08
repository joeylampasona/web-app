import json, re, sys
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import ai3 as ai2
OUT = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "../../../web/content/sectors")
TONE = {"Levered": "violet", "Leader": "brand", "Cyclical": "warn", "Steady": "gain", "Industrial": "teal"}
NAMES = {"AI CLOUDS + NEOCLOUDS": "AI Clouds + Neoclouds", "MINERS TURNED AI HOSTS": "Miners Turned AI Hosts", "DATA CENTER REITs": "Data Center REITs",
         "AI SERVERS": "AI Servers", "STORAGE": "Storage", "COOLING": "Cooling", "ELECTRICAL GEAR": "Electrical Gear", "ON-SITE POWER": "On-Site Power",
         "BUILDERS + ENGINEERING": "Builders + Engineering"}
def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
def names(lst): return [{"symbol": t, "role": r, "binary": bool(b)} for t, r, b in lst]
layers = [{"slug": slug(NAMES[d["n"]]), "name": NAMES[d["n"]], "tagline": d["s"], "style": d["st"], "tone": TONE[d["st"]],
           "highlight": bool(d.get("hot")), "summary": d["short"], "what": d["what"], "how": d["how"],
           "solid": names(d["solid"]), "speculative": names(d["spec"]), "none_note": d.get("none_note"),
           "catalysts": d["cat"], "risks": d["risk"], "read": d["read"], "next": d.get("next")} for d in ai2.L]
cal = [("2026-12-14", "ORCL", "Oracle Q2", "Backlog, capex and debt: the test for the build-out", True, None),
       (None, "APLD", "Applied Digital", "CoreWeave leases", False, "Early Jan"),
       (None, "STX", "Seagate", "Hard drive pricing and AI demand", False, "Late Jan"),
       (None, "WDC", "WD", "Hard drives", False, "Late Jan"),
       (None, "HUBB", "Hubbell", "Electrical gear", False, "Late Jan"),
       (None, "CAT", "Caterpillar", "Gensets and gas turbines", False, "Late Jan"),
       (None, "ETN", "Eaton", "Data center power", False, "Early Feb"),
       (None, "CMI", "Cummins", "Backup generators", False, "Early Feb"),
       (None, "NVT", "nVent", "Liquid cooling", False, "Early Feb"),
       (None, "MOD", "Modine", "Cooling; Samsung talks reported", False, "Early Feb"),
       (None, "SMCI", "Super Micro", "AI servers", False, "Early Feb"),
       (None, "DLR", "Digital Realty", "Hyperscale campuses", False, "Early Feb"),
       (None, "IREN", "IREN", "Miner to AI host", False, "Early Feb"),
       (None, "POWL", "Powell", "Switchgear", False, "Early Feb"),
       (None, "VRT", "Vertiv", "Power and cooling", False, "Mid-Feb"),
       (None, "EQIX", "Equinix", "Interconnection", False, "Mid-Feb"),
       (None, "CRWV", "CoreWeave", "Backlog and financing", False, "Mid-Feb"),
       (None, "NBIS", "Nebius", "Backlog and financing", False, "Mid-Feb"),
       (None, "DELL", "Dell", "AI servers", False, "Late Feb"),
       (None, "P", "Everpure", "Flash storage", False, "Late Feb"),
       (None, "EME", "EMCOR", "Builder backlog", False, "Late Feb"),
       (None, "FIX", "Comfort Systems", "Builder backlog", False, "Late Feb"),
       (None, "BE", "Bloom Energy", "Fuel cells", False, "Late Feb"),
       (None, "STRL", "Sterling", "Site prep", False, "Late Feb")]
doc = {"slug": "ai-data-centers", "title": "AI Data Center Buildout", "part": "Part 3 of 4", "written": "2026-12-07",
 "dek": "9 layers of the physical build-out: AI clouds, miners turned AI hosts, data center landlords, servers, storage, cooling, electrical gear, on-site power and the builders.",
 "note": "Only Modine sat above its 50-day, on reports of Samsung takeover talks. Oracle was down 52% on the year after a report that OpenAI's revenue was running about 20% below plan, with about $125 billion of debt behind its build-out; neoclouds and miners turned AI hosts were down 51-71% in three months. Pure Storage now trades as Everpure (P).",
 "highlight_label": "Report within 60 days", "highlight_mode": "events", "layers": layers,
 "etfs": [{"symbol": s, "issuer": i, "holds": h, "best_for": b} for s, i, h, b in [
   ("DTCR", "Global X", "Data center REITs, towers and digital infrastructure.", "Broad data center exposure"),
   ("SRVR", "Pacer", "Data center and infrastructure REITs, with dividends.", "Landlord exposure"),
   ("AIPO", "Defiance", "AI power and infrastructure: cooling, electrical, power.", "Picks-and-shovels exposure"),
   ("GRID", "First Trust", "Grid and electrical: ETN, PWR, ABB, Schneider.", "The electrical build-out"),
   ("WGMI", "CoinShares", "Bitcoin miners and AI hosts.", "Miners turned AI hosts")]],
 "shelf": "No neocloud ETF yet; CRWV and NBIS trade on their own",
 "calendar": [{"date": d, "when": w, "symbol": t, "binary": False, "title": ti, "detail": de, "kind": "earnings", "date_firm": f} for d, t, ti, de, f, w in cal],
 "calendar_note": "Oracle's date is confirmed. The rest are estimated from past timing. The site's own data lists Seagate and WD for Dec 17; WD reported its last quarter on Oct 22, so late January is the likelier date."}
R = {"Build or buy data center campuses": "Build or acquire data center campuses", "Buy GPUs, memory and networking": "Source GPUs, memory and networking","Nvidia selling its own switches": "Nvidia offering its own switches", "Marvell: optical DSPs, buying Lumentum": "Marvell: optical DSPs, acquiring Lumentum",
     "Hyperscalers buy direct, carriers resell": "Hyperscalers contract direct, carriers resell"}
s = json.dumps(doc, indent=1, ensure_ascii=False)
for a, b in R.items(): s = s.replace(a, b)
bad = re.compile(r"\b(buy\w*|sell\w*|bought|sold)\b", re.I)
print("LANG:", sorted(set(bad.findall(s))))
open(f"{OUT}/{doc['slug']}.json", "w").write(s)
idx = json.load(open(f"{OUT}/index.json"))
idx = [r for r in idx if r["slug"] != doc["slug"]]
pos = next(i for i, r in enumerate(idx) if r["slug"] == "ai-connectivity") + 1
idx.insert(pos, {"slug": doc["slug"], "title": doc["title"], "part": doc["part"], "layers": len(layers), "dek": doc["dek"]})
json.dump(idx, open(f"{OUT}/index.json", "w"), indent=1, ensure_ascii=False)
print("ok", [r["slug"] for r in idx])
