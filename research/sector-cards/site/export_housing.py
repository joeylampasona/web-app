import json, re, sys
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import housing as ai2
OUT = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "../../../web/content/sectors")
TONE = {"Rate-sensitive": "warn", "Steady": "gain", "Quality": "brand", "Levered": "violet"}
NAMES = {"HOMEBUILDERS": "Homebuilders", "BUILDING PRODUCTS": "Building Products", "HOME IMPROVEMENT": "Home Improvement", "MORTGAGE LENDERS": "Mortgage Lenders",
         "TITLE + GSEs": "Title + GSEs", "PORTALS + BROKERS": "Portals + Brokers", "SINGLE-FAMILY RENTAL": "Single-Family Rental"}
def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
def names(lst): return [{"symbol": t, "role": r, "binary": bool(b)} for t, r, b in lst]
layers = [{"slug": slug(NAMES[d["n"]]), "name": NAMES[d["n"]], "tagline": d["s"], "style": d["st"], "tone": TONE[d["st"]],
           "highlight": bool(d.get("hot")), "summary": d["short"], "what": d["what"], "how": d["how"],
           "solid": names(d["solid"]), "speculative": names(d["spec"]), "none_note": d.get("none_note"),
           "catalysts": d["cat"], "risks": d["risk"], "read": d["read"], "next": d.get("next")} for d in ai2.L]
cal = [("2026-12-07", "TOL", "Toll Brothers Q4", "Reported after the close on Dec 7", True, None, "earnings"),
       ("2026-12-09", "", "Fed rate decision", "A hike was about 95% priced", True, None, "event"),
       ("2026-12-10", "", "November CPI", "Inflation report", True, None, "event"),
       ("2026-12-16", "LEN", "Lennar Q4", "Margins and incentives", True, None, "earnings"),
       (None, "KBH", "KB Home Q4", "First-time buyers", False, "Mid-Dec", "earnings"),
       (None, "DHI", "D.R. Horton", "Orders and incentives", False, "Late Jan", "earnings"),
       (None, "PHM", "PulteGroup", "Orders and incentives", False, "Late Jan", "earnings"),
       (None, "SHW", "Sherwin-Williams", "Remodel demand", False, "Late Jan", "earnings"),
       (None, "Z", "Zillow", "Transaction volume", False, "Mid-Feb", "earnings"),
       (None, "RKT", "Rocket", "Mortgages and servicing", False, "Mid-Feb", "earnings"),
       (None, "INVH", "Invitation Homes", "Rent growth", False, "Mid-Feb", "earnings"),
       (None, "HD", "Home Depot", "The remodel read", False, "Late Feb", "earnings"),
       (None, "LOW", "Lowe's", "The remodel read", False, "Late Feb", "earnings")]
doc = {"slug": "housing", "title": "Housing", "part": None, "written": "2026-12-07",
 "dek": "7 layers of the housing market: homebuilders, building products, home improvement, mortgage lenders, title and the GSEs, portals and brokers, and single-family rentals.",
 "note": "Mortgage rates were 7.21% and the 10-year yield near 5%, with a Fed hike expected Dec 9. Even so, 12 of 16 solid names held their 50-day: home improvement and the big builders led as owners remodel instead of moving. Volume-driven names were broken: UWM, Opendoor and the Fannie Mae and Freddie Mac shares (IPOs delayed to 2027) were down 66-82% on the year. Toll Brothers reported after the close on Dec 7, after these figures.",
 "highlight_label": "Catalyst within 60 days", "highlight_mode": "editorial", "layers": layers,
 "etfs": [{"symbol": s, "issuer": i, "holds": h, "best_for": b} for s, i, h, b in [
   ("ITB", "iShares", "Homebuilders, cap-weighted: DHI, LEN, PHM, NVR.", "Pure homebuilders"),
   ("XHB", "SPDR", "Equal-weight: builders, products and retailers.", "Broad housing"),
   ("PKB", "Invesco", "Building and construction: materials and contractors.", "Construction"),
   ("HOMZ", "Hoya", "The whole housing chain: builders to lenders to REITs.", "All of housing"),
   ("REZ", "iShares", "Residential REITs: rentals, apartments.", "Housing through rent")]],
 "shelf": "NAIL (3x homebuilders, resets daily)",
 "calendar": [{"date": d, "when": w, "symbol": t, "binary": False, "title": ti, "detail": de, "kind": k, "date_firm": f} for d, t, ti, de, f, w, k in cal],
 "calendar_note": "Toll Brothers and Lennar dates were announced by the companies; the rest are estimated from past timing."}
R = {"They buy down mortgage rates to sell.": "They subsidize mortgage rates to close deals.",
     "builders win share by paying to buy down buyers' mortgage rates.": "builders win share by subsidizing their customers' mortgage rates.",
     "Buy land, build, deliver the home": "Acquire land, build, deliver the home",
     "Pay mortgage-rate buydowns to close sales": "Subsidize mortgage rates to close deals",
     "first-time buyers": "first-time homeowners", "First-time buyers": "First-time homeowners",
     "Sell to builders and contractors": "Supply builders and contractors",
     "paint makers that sell to homeowners": "paint makers that supply homeowners",
     "Originate loans, sell them to Fannie and Freddie": "Originate loans, pass them to Fannie and Freddie",
     "Listing and selling homes": "Listing homes",
     "Portals sell leads and ads to agents": "Portals charge agents for leads and ads",
     "iBuyers buy and flip homes": "Instant-offer firms flip homes",
     "iBuyers": "instant-offer firms", "iBuyer": "instant-offer firm",
     "would-be buyers renting": "would-be owners renting",
     "how much they pay to buy down rates": "how much they spend subsidizing rates"}
s = json.dumps(doc, indent=1, ensure_ascii=False)
for a, b in R.items(): s = s.replace(a, b)
bad = re.compile(r"\b(buy\w*|sell\w*|bought|sold)\b", re.I)
print("LANG:", sorted(set(bad.findall(s))))
open(f"{OUT}/{doc['slug']}.json", "w").write(s)
idx = json.load(open(f"{OUT}/index.json"))
idx = [r for r in idx if r["slug"] != doc["slug"]]
pos = next(i for i, r in enumerate(idx) if r["slug"] == "industrials") + 1
idx.insert(pos, {"slug": doc["slug"], "title": doc["title"], "part": doc["part"], "layers": len(layers), "dek": doc["dek"]})
json.dump(idx, open(f"{OUT}/index.json", "w"), indent=1, ensure_ascii=False)
print("ok", [r["slug"] for r in idx])
