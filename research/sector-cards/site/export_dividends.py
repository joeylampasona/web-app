import json, re, sys
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import dividends as dv
OUT = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "../../../web/content/sectors")
TONE = {"Defensive": "brand", "High yield": "gain", "Div growth": "warn", "Rate-sensitive": "loss"}
NAMES = {"STAPLES KINGS": "Staples Kings", "TOBACCO": "Tobacco", "HEALTHCARE": "Healthcare", "UTILITIES": "Utilities", "REITs": "REITs",
         "TELECOM": "Telecom", "ENERGY + PIPELINES": "Energy + Pipelines", "BANKS + ASSET MANAGERS": "Banks + Asset Managers",
         "INSURERS": "Insurers", "DIVIDEND GROWTH TECH": "Dividend Growth Tech", "INDUSTRIAL ARISTOCRATS": "Industrial Aristocrats",
         "RETAIL + RESTAURANTS": "Retail + Restaurants", "BDCs + MORTGAGE REITs": "BDCs + Mortgage REITs"}
def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
def clean(s): return s.replace("\\$", "$")
def names(lst): return [{"symbol": t, "role": clean(r), "binary": bool(b)} for t, r, b in lst]
layers = [{"slug": slug(NAMES[d["n"]]), "name": NAMES[d["n"]], "tagline": d["s"], "style": d["st"], "tone": TONE[d["st"]],
           "highlight": bool(d.get("hot")), "summary": d["short"], "what": d["what"], "how": d["how"],
           "solid": names(d["solid"]), "speculative": names(d["spec"]), "none_note": d.get("none_note"),
           "catalysts": [clean(x) for x in d["cat"]], "risks": [clean(x) for x in d["risk"]], "read": clean(d["read"]), "next": d.get("next")} for d in dv.L]
# The site carries the full name map; the cards keep three a side.
EXTRA = {"staples-kings": {"solid": [("CL", "Colgate: 63 yrs of raises")], "speculative": [("SYY", "Sysco: 2.6%, 57 yrs"), ("HRL", "Hormel: 60 yrs, in a downtrend")]},
         "healthcare": {"solid": [("AMGN", "Amgen: biotech payer"), ("ABT", "Abbott: 54 yrs")], "speculative": [("GILD", "Gilead: 1.9%")]},
         "utilities": {"solid": [("XEL", "Xcel Energy")], "speculative": [("WEC", "WEC Energy: 3.4%"), ("SRE", "Sempra: 3.2%")]},
         "reits": {"solid": [("PSA", "Public Storage: 3.5%"), ("SPG", "Simon Property: 4.0%")], "speculative": [("STAG", "STAG: warehouses"), ("WPC", "W. P. Carey: net lease")]},
         "energy-pipelines": {"solid": [("KMI", "Kinder Morgan: gas pipelines"), ("WMB", "Williams: 2.9%")]},
         "banks-asset-managers": {},
         "dividend-growth-tech": {"speculative": [("ADI", "Analog Devices: 1.3%")]},
         "industrial-aristocrats": {"solid": [("UNP", "Union Pacific: 1.9%"), ("EMR", "Emerson: 69 yrs"), ("LMT", "Lockheed Martin")], "speculative": [("GPC", "Genuine Parts: 3.4%, 70 yrs"), ("DOV", "Dover: 71 yrs")]},
         "retail-restaurants": {"solid": [("WMT", "Walmart: 53 yrs")]},
         "bdcs-mortgage-reits": {"speculative": [("FSK", "FS KKR"), ("NLY", "Annaly: mortgage REIT")]}}
for L in layers:
    for side, rows in EXTRA.get(L["slug"], {}).items():
        L[side] += [{"symbol": t, "role": r, "binary": False} for t, r in rows]
assert set(EXTRA) <= {L["slug"] for L in layers}, [k for k in EXTRA if k not in {L["slug"] for L in layers}]
E = lambda d, t, ti, de, k="event", f=True, w=None: (d, t, ti, de, f, w, k)
cal = [E("2026-12-08", "BLK", "BlackRock ex-dividend", "$5.73 a share"), E("2026-12-08", "MAIN", "Main Street ex-dividend", "Monthly payout"),
       E("2026-12-09", "", "Fed rate decision", "Moves every yield stock"),
       E("2026-12-10", "SPG", "Simon Property ex-dividend", "$2.30 a share"), E("2026-12-10", "TRV", "Travelers ex-dividend", "$1.25 a share"),
       E("2026-12-11", "ADP", "ADP ex-dividend", "$1.90 a share"), E("2026-12-11", "CB", "Chubb ex-dividend", "$1.02 a share"),
       E(None, "AVGO", "Broadcom", "Earnings and the yearly dividend raise", "earnings", False, "Mid-Dec"),
       E("2026-12-15", "MRK", "Merck ex-dividend", "$0.88 a share"), E("2026-12-15", "ARCC", "Ares Capital ex-dividend", "$0.48 a share"),
       E("2026-12-15", "CCI", "Crown Castle ex-dividend", "$1.0625 a share"), E("2026-12-16", "PLD", "Prologis ex-dividend", "$1.07 a share"),
       E("2026-12-16", "VICI", "VICI ex-dividend", "$0.46 a share"), E("2026-12-23", "MDT", "Medtronic ex-dividend", "$0.72 a share"),
       E("2026-12-29", "AMT", "American Tower ex-dividend", "$1.79 a share"), E("2026-12-31", "ITW", "Illinois Tool Works ex-dividend", "$1.72 a share"),
       E("2027-01-08", "VZ", "Verizon ex-dividend", "$0.7075 a share"), E("2027-01-15", "ABBV", "AbbVie ex-dividend", "$1.82 a share"),
       E("2027-01-15", "GD", "General Dynamics ex-dividend", "$1.59 a share"), E("2027-01-20", "LOW", "Lowe's ex-dividend", "$1.25 a share"),
       E(None, "KO", "Coca-Cola", "Yearly dividend raise", "event", False, "Feb"), E(None, "PEP", "PepsiCo", "Yearly dividend raise", "event", False, "Feb")]
doc = {"slug": "dividend-stocks", "title": "Dividend Stocks", "part": None, "written": "2026-12-07",
 "dek": "13 layers of income: staples, tobacco, healthcare, utilities, REITs, telecom, energy, banks, insurers, tech, industrials, retail and high-yield lenders.",
 "note": "Yields are the last declared payout times its frequency, over the Dec 7 close. Defensives led into December: utilities, staples and insurers sat near their highs while dividend tech (MSFT, AVGO, QCOM) and banks (JPM, BAC) were under their 50-day. The highest yields (AGNC near 19%, the BDCs at 10-12%) come with the most risk of a cut.",
 "highlight_label": "Leading: near highs", "highlight_mode": "editorial", "layers": layers,
 "etfs": [{"symbol": s, "issuer": i, "holds": h, "best_for": b} for s, i, h, b in [
   ("SCHD", "Schwab", "100 quality payers: cash flow + dividend growth.", "Core income"),
   ("VIG", "Vanguard", "Stocks with 10+ years of raises.", "Dividend growth"),
   ("VYM", "Vanguard", "Broad high-yield US stocks.", "Higher yield"),
   ("HDV", "iShares", "75 high-yield, financially strong payers.", "Defensive yield"),
   ("JEPI", "JPMorgan", "Large caps plus covered calls. Monthly.", "Monthly income")]],
 "shelf": "NOBL, SDY (aristocrats), DGRO, SPYD (top 80 yielders)",
 "calendar": [{"date": d, "when": w, "symbol": t, "binary": False, "title": ti, "detail": de, "kind": k, "date_firm": f} for d, t, ti, de, f, w, k in cal],
 "calendar_note": "Ex-dividend dates are as declared, from The Tape's catalyst feed. Own the stock before the ex-date to get that payout."}
R = {"Sell everyday brands worldwide": "Everyday brands worldwide", "Sell patented drugs and devices": "Patented drugs and devices",
     "Sell tools, payroll, defense and shipping": "Tools, payroll, defense and shipping", "Sell everyday goods and meals": "Everyday goods and meals",
     "people buy in any economy": "people use in any economy", "Borrow to buy more property": "Borrow to add more property"}
s = json.dumps(doc, indent=1, ensure_ascii=False)
for a, b in R.items(): s = s.replace(a, b)
bad = re.compile(r"\b(buy\w*|sell\w*|bought|sold)\b", re.I)
print("LANG:", sorted(set(bad.findall(s))))
open(f"{OUT}/{doc['slug']}.json", "w").write(s)
idx = json.load(open(f"{OUT}/index.json"))
idx = [r for r in idx if r["slug"] != doc["slug"]]
pos = next(i for i, r in enumerate(idx) if r["slug"] == "oil-gas") + 1
idx.insert(pos, {"slug": doc["slug"], "title": doc["title"], "part": doc["part"], "layers": len(layers), "dek": doc["dek"]})
json.dump(idx, open(f"{OUT}/index.json", "w"), indent=1, ensure_ascii=False)
print("ok", [r["slug"] for r in idx][-3:], sum(len(L["solid"])+len(L["speculative"]) for L in layers))
