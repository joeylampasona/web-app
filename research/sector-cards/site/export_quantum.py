import json, re, sys
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import quantum as ai2
OUT = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "../../../web/content/sectors")
TONE = {"Platform": "brand", "Pure play": "violet", "Enabler": "teal", "Security": "warn"}
NAMES = {"SUPERCONDUCTING": "Superconducting", "TRAPPED ION": "Trapped Ion", "NEUTRAL ATOM + PHOTONIC": "Neutral Atom + Photonic",
         "OTHER APPROACHES": "Other Approaches", "SOFTWARE + HYBRID": "Software + Hybrid", "ENABLERS": "Enablers", "POST-QUANTUM SECURITY": "Post-Quantum Security"}
def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
def names(lst): return [{"symbol": t, "role": r, "binary": bool(b)} for t, r, b in lst]
layers = [{"slug": slug(NAMES[d["n"]]), "name": NAMES[d["n"]], "tagline": d["s"], "style": d["st"], "tone": TONE[d["st"]],
           "highlight": bool(d.get("hot")), "summary": d["short"], "what": d["what"], "how": d["how"],
           "solid": names(d["solid"]), "speculative": names(d["spec"]), "none_note": d.get("none_note"),
           "catalysts": d["cat"], "risks": d["risk"], "read": d["read"], "next": d.get("next")} for d in ai2.L]
cal = [(None, "IBM", "IBM", "Quantum roadmap inside the report", False, "Late Jan", "earnings"),
       (None, "MSFT", "Microsoft", "Majorana updates, if any", False, "Late Jan", "earnings"),
       (None, "HON", "Honeywell", "Quantinuum's majority owner", False, "Late Jan", "earnings"),
       (None, "GOOGL", "Alphabet", "Willow updates, if any", False, "Early Feb", "earnings"),
       (None, "AMZN", "Amazon", "Ocelot updates, if any", False, "Early Feb", "earnings"),
       (None, "IONQ", "IonQ", "Revenue and backlog", False, "Late Feb", "earnings"),
       (None, "RGTI", "Rigetti", "Superconducting pure play", False, "Late Feb", "earnings"),
       (None, "QBTS", "D-Wave", "Annealing", False, "Late Feb", "earnings"),
       (None, "QUBT", "Quantum Computing Inc", "Photonic chips", False, "Late Feb", "earnings"),
       (None, "NVDA", "Nvidia", "CUDA-Q and NVQLink", False, "Late Feb", "earnings"),
       (None, "QNT", "Quantinuum", "First full-year report", False, "March", "earnings"),
       (None, "INFQ", "Infleqtion", "Neutral atom", False, "March", "earnings"),
       (None, "XNDU", "Xanadu", "Photonic", False, "March", "earnings")]
doc = {"slug": "quantum", "title": "Quantum Computing", "part": None, "written": "2026-12-07",
 "dek": "7 layers: the qubit approaches (superconducting, trapped ion, neutral atom and photonic, the long shots), the software and enablers around them, and post-quantum security.",
 "note": "Quantum rebounded after the NSA told national security systems on Dec 2 to move to post-quantum encryption. Quantinuum (QNT, public since June) was up 60% in a month and the post-quantum security names spiked; most pure plays were still 3-14% under their 50-day. Xanadu fell 76% on the year after registering 294 million shares for resale. Four quantum companies listed in 2026: Infleqtion, Horizon Quantum, Xanadu and Quantinuum.",
 "highlight_label": "Catalyst within 60 days", "highlight_mode": "editorial", "layers": layers,
 "etfs": [{"symbol": s, "issuer": i, "holds": h, "best_for": b} for s, i, h, b in [
   ("QTUM", "Defiance", "About 70 names: quantum plus the chips and cloud behind it.", "Broad, lower-risk exposure"),
   ("QTUP", "Defiance", "Pure-play quantum companies only.", "Pure-play exposure"),
   ("CQTM", "Corgi", "Quantum computing names, concentrated.", "Concentrated quantum exposure"),
   ("CHPX", "Global X", "AI semiconductors plus quantum.", "Chips with a quantum tilt")]],
 "shelf": "QPUX (2x pure quantum, resets daily, down 90% this year), XQBT (very thin volume)",
 "calendar": [{"date": d, "when": w, "symbol": t, "binary": False, "title": ti, "detail": de, "kind": k, "date_firm": f} for d, t, ti, de, f, w, k in cal],
 "calendar_note": "No quantum company has announced its next report date yet; all are estimated from past timing. Until late January quantum trades on headlines: contracts, milestones, policy."}
R = {"NVDA's own selloff": "NVDA's own slide", "every quantum lab buys.": "every quantum lab needs."}
s = json.dumps(doc, indent=1, ensure_ascii=False)
for a, b in R.items(): s = s.replace(a, b)
bad = re.compile(r"\b(buy\w*|sell\w*|bought|sold)\b", re.I)
print("LANG:", sorted(set(bad.findall(s))))
open(f"{OUT}/{doc['slug']}.json", "w").write(s)
idx = json.load(open(f"{OUT}/index.json"))
idx = [r for r in idx if r["slug"] != doc["slug"]]
pos = next(i for i, r in enumerate(idx) if r["slug"] == "defense-space") + 1
idx.insert(pos, {"slug": doc["slug"], "title": doc["title"], "part": doc["part"], "layers": len(layers), "dek": doc["dek"]})
json.dump(idx, open(f"{OUT}/index.json", "w"), indent=1, ensure_ascii=False)
print("ok", [r["slug"] for r in idx])
