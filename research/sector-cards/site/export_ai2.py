import json, re, sys
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import ai2
OUT = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "../../../web/content/sectors")
TONE = {"Leader": "brand", "Optics cycle": "loss", "Cyclical": "warn", "Steady": "gain", "Levered": "violet"}
NAMES = {"SWITCHES + ROUTERS": "Switches + Routers", "NETWORK CHIPS": "Network Chips", "OPTICAL TRANSCEIVERS": "Optical Transceivers",
         "LASERS + OPTICAL CHIPS": "Lasers + Optical Chips", "SILICON PHOTONICS + CPO": "Silicon Photonics + CPO",
         "OPTICAL SYSTEMS": "Optical Systems", "FIBER + CONNECTORS": "Fiber + Connectors", "NETWORK TEST": "Network Test",
         "FIBER NETWORKS": "Fiber Networks"}
def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
def names(lst): return [{"symbol": t, "role": r, "binary": bool(b)} for t, r, b in lst]
layers = [{"slug": slug(NAMES[d["n"]]), "name": NAMES[d["n"]], "tagline": d["s"], "style": d["st"], "tone": TONE[d["st"]],
           "highlight": bool(d.get("hot")), "summary": d["short"], "what": d["what"], "how": d["how"],
           "solid": names(d["solid"]), "speculative": names(d["spec"]), "none_note": d.get("none_note"),
           "catalysts": d["cat"], "risks": d["risk"], "read": d["read"], "next": d.get("next")} for d in ai2.L]
cal = [("2026-12-09", "AVGO", "Broadcom Q4", "Switch chips, co-packaged optics, custom AI chips", True, None),
       ("2026-12-10", "CIEN", "Ciena Q4", "Data center interconnect: the test for the optics group", True, None),
       (None, "GLW", "Corning", "Optical fiber", False, "Late Jan"),
       (None, "APH", "Amphenol", "Connectors and cable", False, "Late Jan"),
       (None, "VIAV", "Viavi", "Network and optical test", False, "Late Jan"),
       ("2027-01-28", "NOK", "Nokia Q4", "Optical networks (Infinera)", False, None),
       (None, "COHR", "Coherent", "Transceivers and lasers", False, "Early Feb"),
       (None, "FN", "Fabrinet", "Optics manufacturing", False, "Early Feb"),
       (None, "LITE", "Lumentum", "Lasers; Marvell deal pending", False, "Early Feb"),
       (None, "MTSI", "MACOM", "Optical drivers and amplifiers", False, "Early Feb"),
       (None, "ALAB", "Astera Labs", "Retimers, UALink", False, "Early Feb"),
       (None, "ANET", "Arista", "AI Ethernet switches", False, "Mid-Feb"),
       (None, "CSCO", "Cisco", "Switches and routers", False, "Mid-Feb"),
       (None, "TSEM", "Tower Semiconductor", "Silicon photonics foundry", False, "Mid-Feb"),
       (None, "KEYS", "Keysight", "Network test", False, "Late Feb"),
       (None, "AAOI", "Applied Optoelectronics", "US-made transceivers", False, "Late Feb"),
       (None, "MRVL", "Marvell", "Optical DSPs, custom chips", False, "Early Mar"),
       (None, "CRDO", "Credo", "Active electrical cables", False, "Early Mar"),
       (None, "HPE", "HPE", "Juniper networking, AI servers", False, "Early Mar")]
doc = {"slug": "ai-connectivity", "title": "AI Connectivity + Photonics", "part": "Part 2 of 4", "written": "2026-12-07",
 "dek": "9 layers of how AI data moves: switches, network chips, transceivers, lasers, silicon photonics, optical systems, fiber, test and the fiber carriers.",
 "note": "Only Arista, Cisco and Extreme held their 50-day; optics names were down 15-67% in three months after Marvell's and Credo's reports failed to lift the group. Marvell agreed on Nov 2 to acquire Lumentum for 4.5 Marvell shares each, closing in the first half of 2028, so LITE now moves with MRVL.",
 "highlight_label": "Report within 60 days", "highlight_mode": "events", "layers": layers,
 "etfs": [{"symbol": s, "issuer": i, "holds": h, "best_for": b} for s, i, h, b in [
   ("LYTE", "Roundhill", "Photonics and optics names. The most traded of the photonics ETFs.", "Pure optics exposure"),
   ("LAZR", "Tema", "Photonics and optical, actively managed, global names included.", "An active optics approach"),
   ("FOTO", "Tuttle", "Pure-play photonics, concentrated.", "Concentrated optics exposure"),
   ("DTCR", "Global X", "Data center and digital infrastructure: REITs, towers, networking.", "Broad infrastructure exposure"),
   ("SMH", "VanEck", "Semiconductors, including AVGO and MRVL. Chips, not optics.", "Network chips through semiconductors")]],
 "shelf": "PHOX (photonics, very thin volume)",
 "calendar": [{"date": d, "when": w, "symbol": t, "binary": False, "title": ti, "detail": de, "kind": "earnings", "date_firm": f} for d, t, ti, de, f, w in cal],
 "calendar_note": "Confirmed dates were announced by the company. The rest are estimated from past timing; Nokia's Jan 28 is tentative."}
R = {"Nvidia selling its own switches": "Nvidia offering its own switches", "Marvell: optical DSPs, buying Lumentum": "Marvell: optical DSPs, acquiring Lumentum",
     "Hyperscalers buy direct, carriers resell": "Hyperscalers contract direct, carriers resell"}
s = json.dumps(doc, indent=1, ensure_ascii=False)
for a, b in R.items(): s = s.replace(a, b)
bad = re.compile(r"\b(buy\w*|sell\w*|bought|sold)\b", re.I)
print("LANG:", sorted(set(bad.findall(s))))
open(f"{OUT}/ai-connectivity.json", "w").write(s)
idx = json.load(open(f"{OUT}/index.json"))
idx = [r for r in idx if r["slug"] != "ai-connectivity"]
pos = next(i for i, r in enumerate(idx) if r["slug"] == "ai-silicon") + 1
idx.insert(pos, {"slug": "ai-connectivity", "title": doc["title"], "part": doc["part"], "layers": len(layers), "dek": doc["dek"]})
json.dump(idx, open(f"{OUT}/index.json", "w"), indent=1, ensure_ascii=False)
print("ok", [r["slug"] for r in idx])
