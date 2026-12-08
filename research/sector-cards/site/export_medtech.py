import json, re, sys
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import medtech as ai2
OUT = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "../../../web/content/sectors")
TONE = {"Growth": "brand", "Steady": "gain", "Turnaround": "warn", "Spec growth": "violet"}
NAMES = {"SURGICAL ROBOTICS": "Surgical Robotics", "HEART + VASCULAR": "Heart + Vascular", "DIABETES TECH": "Diabetes Tech", "ORTHOPEDICS + SPINE": "Orthopedics + Spine",
         "IMAGING": "Imaging", "SLEEP, NEURO + EYE": "Sleep, Neuro + Eye", "HOSPITAL SUPPLIES": "Hospital Supplies"}
def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
def names(lst): return [{"symbol": t, "role": r, "binary": bool(b)} for t, r, b in lst]
layers = [{"slug": slug(NAMES[d["n"]]), "name": NAMES[d["n"]], "tagline": d["s"], "style": d["st"], "tone": TONE[d["st"]],
           "highlight": bool(d.get("hot")), "summary": d["short"], "what": d["what"], "how": d["how"],
           "solid": names(d["solid"]), "speculative": names(d["spec"]), "none_note": d.get("none_note"),
           "catalysts": d["cat"], "risks": d["risk"], "read": d["read"], "next": d.get("next")} for d in ai2.L]
cal = [(None, "", "JPM Healthcare conference", "Companies often preview full-year sales", False, "Mid-Jan", "event"),
       (None, "ISRG", "Intuitive Surgical", "Procedure growth", False, "Late Jan", "earnings"),
       (None, "ABT", "Abbott", "Libre, diversified medtech", False, "Late Jan", "earnings"),
       (None, "SYK", "Stryker", "Mako, orthopedics", False, "Late Jan", "earnings"),
       (None, "EW", "Edwards", "Heart valves", False, "Late Jan", "earnings"),
       (None, "RMD", "ResMed", "CPAP", False, "Late Jan", "earnings"),
       (None, "BSX", "Boston Scientific", "2027 guide after a -54% year", False, "Early Feb", "earnings"),
       (None, "ZBH", "Zimmer Biomet", "Orthopedics", False, "Early Feb", "earnings"),
       (None, "GEHC", "GE HealthCare", "Imaging", False, "Early Feb", "earnings"),
       (None, "BDX", "Becton Dickinson", "Hospital supplies", False, "Early Feb", "earnings"),
       (None, "DXCM", "Dexcom", "Glucose sensors", False, "Mid-Feb", "earnings"),
       (None, "PODD", "Insulet", "Type 2 adoption", False, "Mid-Feb", "earnings"),
       (None, "MDT", "Medtronic", "Fiscal Q3", False, "Mid-Feb", "earnings"),
       (None, "GKOS", "Glaukos", "Glaucoma", False, "Late Feb", "earnings"),
       (None, "INSP", "Inspire", "Sleep apnea implant", False, "Late Feb", "earnings")]
doc = {"slug": "medtech", "title": "Medtech", "part": None, "written": "2026-12-07",
 "dek": "7 layers of medical devices: surgical robotics, heart and vascular, diabetes tech, orthopedics, imaging, specialty devices and hospital supplies.",
 "note": "Medtech was the healthy corner of the market: 11 of 15 solid names sat at or over their 50-day and XLV was up about 20% on the year. The exceptions were Boston Scientific, down 54% on slowing Watchman referrals and AFib share losses, and Insulet, down 53% after its type 2 diabetes push stumbled. Boston Scientific's $374-a-share deal for Penumbra was still pending, so PEN is left out of the picks.",
 "highlight_label": "Catalyst within 60 days", "highlight_mode": "editorial", "layers": layers,
 "etfs": [{"symbol": s, "issuer": i, "holds": h, "best_for": b} for s, i, h, b in [
   ("IHI", "iShares", "US medical devices, cap-weighted: ISRG, ABT, SYK, BSX.", "Core medtech"),
   ("XHE", "SPDR", "Equal-weight healthcare equipment, more mid caps.", "Mid-cap medtech"),
   ("XLV", "SPDR", "All of healthcare: pharma, insurers, devices.", "A defensive core"),
   ("IBB", "iShares", "Biotech, for pairing with medtech.", "Pairing with biotech")]],
 "shelf": "XHS (healthcare services); BBH and XBI are covered in the Biotech series",
 "calendar": [{"date": d, "when": w, "symbol": t, "binary": False, "title": ti, "detail": de, "kind": k, "date_firm": f} for d, t, ti, de, f, w, k in cal],
 "calendar_note": "All dates are estimated from past timing. The JPM Healthcare conference in mid-January is where many device makers first preview full-year sales."}
R = {"Place the robot (sell or lease)": "Place the robot (outright or leased)", "Boston Sci: -54% YTD, buying Penumbra": "Boston Sci: -54% YTD, acquiring Penumbra", "Implants sold per surgery": "Implants paid per surgery", "Sell scanners to hospitals": "Install scanners in hospitals", "Sell consumables used every day": "Supply consumables used every day"}
s = json.dumps(doc, indent=1, ensure_ascii=False)
for a, b in R.items(): s = s.replace(a, b)
bad = re.compile(r"\b(buy\w*|sell\w*|bought|sold)\b", re.I)
print("LANG:", sorted(set(bad.findall(s))))
open(f"{OUT}/{doc['slug']}.json", "w").write(s)
idx = json.load(open(f"{OUT}/index.json"))
idx = [r for r in idx if r["slug"] != doc["slug"]]
pos = next(i for i, r in enumerate(idx) if r["slug"] == "critical-minerals") + 1
idx.insert(pos, {"slug": doc["slug"], "title": doc["title"], "part": doc["part"], "layers": len(layers), "dek": doc["dek"]})
json.dump(idx, open(f"{OUT}/index.json", "w"), indent=1, ensure_ascii=False)
print("ok", [r["slug"] for r in idx])
