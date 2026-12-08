import json, re, sys
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import ai4 as ai2
OUT = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "../../../web/content/sectors")
TONE = {"Platform": "brand", "Software": "teal", "Industrial": "warn", "Moonshot": "violet"}
NAMES = {"HYPERSCALERS": "Hyperscalers", "AI ADS + CONSUMER": "AI Ads + Consumer", "AI SOFTWARE": "AI Software", "DATA INFRASTRUCTURE": "Data Infrastructure",
         "ROBOTICS + AUTOMATION": "Robotics + Automation", "AUTONOMOUS VEHICLES": "Autonomous Vehicles", "DRONES + DEFENSE AI": "Drones + Defense AI"}
def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
def names(lst): return [{"symbol": t, "role": r, "binary": bool(b)} for t, r, b in lst]
layers = [{"slug": slug(NAMES[d["n"]]), "name": NAMES[d["n"]], "tagline": d["s"], "style": d["st"], "tone": TONE[d["st"]],
           "highlight": bool(d.get("hot")), "summary": d["short"], "what": d["what"], "how": d["how"],
           "solid": names(d["solid"]), "speculative": names(d["spec"]), "none_note": d.get("none_note"),
           "catalysts": d["cat"], "risks": d["risk"], "read": d["read"], "next": d.get("next")} for d in ai2.L]
cal = [("2026-12-08", "AVAV", "AeroVironment Q2", "Drones: the defense AI test", True, None),
       ("2026-12-09", "ADBE", "Adobe Q4", "Creative software and the AI-disruption debate", True, None),
       (None, "MSFT", "Microsoft", "Capex guide, Azure growth", False, "Late Jan"),
       (None, "META", "Meta", "Capex guide, AI ads", False, "Late Jan"),
       (None, "TSLA", "Tesla", "Robotaxi, Optimus", False, "Late Jan"),
       (None, "AAPL", "Apple", "On-device AI", False, "Late Jan"),
       (None, "ISRG", "Intuitive Surgical", "Surgical robots", False, "Late Jan"),
       (None, "ROK", "Rockwell", "Factory automation", False, "Late Jan"),
       (None, "MBLY", "Mobileye", "Driver-assist chips", False, "Late Jan"),
       (None, "AMZN", "Amazon", "AWS growth, capex", False, "Early Feb"),
       (None, "GOOGL", "Alphabet", "Google Cloud growth, capex", False, "Early Feb"),
       (None, "PLTR", "Palantir", "AI software", False, "Early Feb"),
       (None, "UBER", "Uber", "Robotaxi partners", False, "Early Feb"),
       (None, "RDDT", "Reddit", "Data licensing", False, "Early Feb"),
       (None, "SYM", "Symbotic", "Warehouse robots", False, "Early Feb"),
       (None, "APP", "AppLovin", "AI ads", False, "Mid-Feb"),
       (None, "DDOG", "Datadog", "Monitoring", False, "Mid-Feb"),
       ("2027-02-17", "BABA", "Alibaba", "China cloud (tentative)", False, None),
       (None, "SNOW", "Snowflake", "Data platform", False, "Late Feb"),
       (None, "KTOS", "Kratos", "Drone jets", False, "Late Feb")]
doc = {"slug": "ai-platforms", "title": "AI Platforms + Physical AI", "part": "Part 4 of 4", "written": "2026-12-07",
 "dek": "7 layers where AI meets customers and the real world: hyperscalers, AI ads and consumer, AI software, data infrastructure, robotics, autonomous vehicles and defense drones.",
 "note": "Only Apple and AppLovin sat above their 50-day. Software was in a selloff on fears that AI agents shrink per-seat revenue: Salesforce fell 10.5% on Dec 3 after weak guidance, and C3.ai withdrew its forecast. Microsoft was down about 13% in a month on capex, a November outage and new AI office tools from AWS and Anthropic. This part completes the four-part AI map.",
 "highlight_label": "Report within 60 days", "highlight_mode": "events", "layers": layers,
 "etfs": [{"symbol": s, "issuer": i, "holds": h, "best_for": b} for s, i, h, b in [
   ("AIQ", "Global X", "AI and tech: hyperscalers, chips, software.", "Broad AI exposure"),
   ("CHAT", "Roundhill", "Generative AI: model builders and AI platforms.", "The generative AI theme"),
   ("IGV", "iShares", "Software: MSFT, CRM, NOW, PLTR, ADBE.", "A software rebound"),
   ("BOTZ", "Global X", "Robotics and AI: ISRG, automation.", "Robotics exposure"),
   ("ARKQ", "ARK", "Autonomy and robotics: TSLA, drones, robotaxis.", "High-beta autonomy exposure")]],
 "shelf": "ROBO (robotics index)",
 "calendar": [{"date": d, "when": w, "symbol": t, "binary": False, "title": ti, "detail": de, "kind": "earnings", "date_firm": f} for d, t, ti, de, f, w in cal],
 "calendar_note": "AeroVironment and Adobe dates were announced by the companies. The rest are estimated from past timing; Alibaba's Feb 17 is tentative. The site's own data lists C3.ai for Dec 9, but C3.ai already reported on Dec 2."}
R = {"Software was in a selloff on fears": "Software was falling on fears", "Bundle AI into products they already sell": "Bundle AI into products they already offer", "\"Software selloff\"": "\"Software slump\"", "Sold as systems plus service contracts": "Delivered as systems plus service contracts", "C3.ai: pulled its guidance Dec 3": "C3.ai: withdrew its guidance"}
s = json.dumps(doc, indent=1, ensure_ascii=False)
for a, b in R.items(): s = s.replace(a, b)
bad = re.compile(r"\b(buy\w*|sell\w*|bought|sold)\b", re.I)
print("LANG:", sorted(set(bad.findall(s))))
open(f"{OUT}/{doc['slug']}.json", "w").write(s)
idx = json.load(open(f"{OUT}/index.json"))
idx = [r for r in idx if r["slug"] != doc["slug"]]
pos = next(i for i, r in enumerate(idx) if r["slug"] == "ai-data-centers") + 1
idx.insert(pos, {"slug": doc["slug"], "title": doc["title"], "part": doc["part"], "layers": len(layers), "dek": doc["dek"]})
json.dump(idx, open(f"{OUT}/index.json", "w"), indent=1, ensure_ascii=False)
print("ok", [r["slug"] for r in idx])
