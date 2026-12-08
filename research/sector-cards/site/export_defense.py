import json, re, sys
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import defense as ai2
OUT = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "../../../web/content/sectors")
TONE = {"Prime": "brand", "Services": "gain", "Growth": "warn", "Space": "teal", "Moonshot": "violet"}
NAMES = {"DEFENSE PRIMES": "Defense Primes", "MISSILES + MISSILE DEFENSE": "Missiles + Missile Defense", "SHIPBUILDING + NAVAL": "Shipbuilding + Naval",
         "DEFENSE ELECTRONICS": "Defense Electronics", "DEFENSE IT + SERVICES": "Defense IT + Services", "DRONES + AUTONOMY": "Drones + Autonomy",
         "AEROSPACE ENGINES + PARTS": "Aerospace Engines + Parts", "LAUNCH": "Launch", "SATELLITE COMMS": "Satellite Comms",
         "EARTH OBSERVATION": "Earth Observation", "SPACE INFRASTRUCTURE": "Space Infrastructure"}
def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
def names(lst): return [{"symbol": t, "role": r, "binary": bool(b)} for t, r, b in lst]
layers = [{"slug": slug(NAMES[d["n"]]), "name": NAMES[d["n"]], "tagline": d["s"], "style": d["st"], "tone": TONE[d["st"]],
           "highlight": bool(d.get("hot")), "summary": d["short"], "what": d["what"], "how": d["how"],
           "solid": names(d["solid"]), "speculative": names(d["spec"]), "none_note": d.get("none_note"),
           "catalysts": d["cat"], "risks": d["risk"], "read": d["read"], "next": d.get("next")} for d in ai2.L]
cal = [("2026-12-08", "AVAV", "AeroVironment Q2", "Drones: the defense AI test", True, None, "earnings"),
       ("2026-12-08", "SPCX", "Final IPO lockup tranche ends", "More insider shares can trade", True, None, "event"),
       ("2026-12-10", "PL", "Planet Labs Q3", "Earth imaging", True, None, "earnings"),
       ("2026-12-11", "", "Stopgap funding expires", "Shutdown risk; contract awards slow during a lapse", True, None, "event"),
       ("2026-12-15", "HEI", "HEICO Q4", "Aerospace aftermarket", True, None, "earnings"),
       (None, "SPCX", "SpaceX-Tesla merger terms", "Targeted before Christmas, per CNBC; not guaranteed", False, "Before Christmas", "event"),
       (None, "", "FY27 NDAA final text", "Topline around $1.14-1.15 trillion", False, "December", "event"),
       ("2027-01-03", "", "New Congress sits", "Democratic majorities in both chambers", True, None, "event"),
       (None, "LMT", "Lockheed Martin", "Backlog and 2027 guide", False, "Late Jan", "earnings"),
       (None, "NOC", "Northrop Grumman", "B-21, Sentinel", False, "Late Jan", "earnings"),
       (None, "GD", "General Dynamics", "Subs, Gulfstream", False, "Late Jan", "earnings"),
       (None, "RTX", "RTX", "Missiles and missile defense", False, "Late Jan", "earnings"),
       (None, "LHX", "L3Harris", "Rocket motors, space", False, "Late Jan", "earnings"),
       (None, "BA", "Boeing", "Defense and jets", False, "Late Jan", "earnings"),
       (None, "GE", "GE Aerospace", "Jet engines", False, "Late Jan", "earnings"),
       (None, "BAH", "Booz Allen", "Defense IT", False, "Late Jan", "earnings"),
       (None, "CACI", "CACI", "Defense IT", False, "Late Jan", "earnings"),
       (None, "HII", "Huntington Ingalls", "Shipbuilding", False, "Early Feb", "earnings"),
       (None, "TDG", "TransDigm", "Aerospace parts", False, "Early Feb", "earnings"),
       (None, "VSAT", "Viasat", "Satellite comms", False, "Early Feb", "earnings"),
       (None, "IRDM", "Iridium", "Satellite phones", False, "Mid-Feb", "earnings"),
       (None, "LDOS", "Leidos", "Defense IT", False, "Mid-Feb", "earnings"),
       (None, "RKLB", "Rocket Lab", "Launch; Neutron now 2027", False, "Late Feb", "earnings"),
       (None, "KTOS", "Kratos", "Drone jets, hypersonics", False, "Late Feb", "earnings")]
doc = {"slug": "defense-space", "title": "Defense + Space", "part": None, "written": "2026-12-07",
 "dek": "11 layers from the defense primes and missile defense to launch, satellites and space infrastructure.",
 "note": "15 of 20 solid names held their 50-day, the opposite of the AI groups. Democrats won both chambers on Nov 3 and defense fell the next day before recovering; the FY2027 budget fight runs from about $1 trillion to the $1.5 trillion request, and stopgap funding expires Dec 11. Defense IT rallied on raised guidance. SpaceX has traded as SPCX since its June IPO and is in merger talks with Tesla; space small caps were 7-32% under their 50-day.",
 "highlight_label": "Report or deadline within 60 days", "highlight_mode": "events", "layers": layers,
 "etfs": [{"symbol": s, "issuer": i, "holds": h, "best_for": b} for s, i, h, b in [
   ("ITA", "iShares", "US aerospace and defense, cap-weighted: GE, RTX, BA, LMT.", "Core US defense"),
   ("XAR", "SPDR", "Equal-weight aerospace and defense, more mid caps.", "Mid-cap defense"),
   ("SHLD", "Global X", "Defense tech worldwide: primes, electronics, cyber.", "Global defense tech"),
   ("EUAD", "Select STOXX", "European aerospace and defense: Rheinmetall, BAE, Safran.", "European rearmament"),
   ("UFO", "Procure", "Space companies: satellites, launch, ground systems.", "Space exposure")]],
 "shelf": "PPA (aerospace and defense), ARKX (ARK space), ROKT (SPDR space)",
 "calendar": [{"date": d, "when": w, "symbol": t, "binary": False, "title": ti, "detail": de, "kind": k, "date_firm": f} for d, t, ti, de, f, w, k in cal],
 "calendar_note": "Earnings dates marked set were announced by the company; the rest are estimated from past timing. The SpaceX-Tesla timing is a reported target, not a commitment."}
R = {"The Nov 4 drop got bought.": "The Nov 4 drop has been recovered.", "Sold to primes and directly to the Pentagon": "Supplied to primes and directly to the Pentagon",
     "Sell the engine or part at a thin margin": "Deliver the engine or part at a thin margin", "Sell rides to orbit per launch": "Charge per launch to orbit",
     "Sell service to carriers, militaries and ships": "Provide service to carriers, militaries and ships", "image the Earth and sell the data.": "image the Earth and license the data.",
     "selling the images and data to": "licensing the images and data to", "Sell data and analytics subscriptions": "Offer data and analytics subscriptions",
     "Defense and intelligence are the anchor buyers": "Defense and intelligence are the anchor customers"}
s = json.dumps(doc, indent=1, ensure_ascii=False)
for a, b in R.items(): s = s.replace(a, b)
bad = re.compile(r"\b(buy\w*|sell\w*|bought|sold)\b", re.I)
print("LANG:", sorted(set(bad.findall(s))))
open(f"{OUT}/{doc['slug']}.json", "w").write(s)
idx = json.load(open(f"{OUT}/index.json"))
idx = [r for r in idx if r["slug"] != doc["slug"]]
pos = next(i for i, r in enumerate(idx) if r["slug"] == "ai-platforms") + 1
idx.insert(pos, {"slug": doc["slug"], "title": doc["title"], "part": doc["part"], "layers": len(layers), "dek": doc["dek"]})
json.dump(idx, open(f"{OUT}/index.json", "w"), indent=1, ensure_ascii=False)
print("ok", [r["slug"] for r in idx])
