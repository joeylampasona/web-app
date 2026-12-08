import json, re, sys
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import fintech as ai2
OUT = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "../../../web/content/sectors")
TONE = {"Bank": "brand", "Cyclical": "warn", "Toll road": "gain", "Spec growth": "violet", "Credit": "loss"}
NAMES = {"MONEY-CENTER BANKS": "Money-Center Banks", "INVESTMENT BANKS": "Investment Banks", "PRIVATE CREDIT + ALTERNATIVES": "Private Credit + Alternatives",
         "REGIONAL BANKS": "Regional Banks", "NEOBANKS + DIGITAL LENDING": "Neobanks + Digital Lending", "CARDS + BUY NOW, PAY LATER": "Cards + Installment Credit",
         "PAYMENT PROCESSORS": "Payment Processors", "EXCHANGES + DATA": "Exchanges + Data"}
def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
def names(lst): return [{"symbol": t, "role": r, "binary": bool(b)} for t, r, b in lst]
layers = [{"slug": slug(NAMES[d["n"]]), "name": NAMES[d["n"]], "tagline": d["s"], "style": d["st"], "tone": TONE[d["st"]],
           "highlight": bool(d.get("hot")), "summary": d["short"], "what": d["what"], "how": d["how"],
           "solid": names(d["solid"]), "speculative": names(d["spec"]), "none_note": d.get("none_note"),
           "catalysts": d["cat"], "risks": d["risk"], "read": d["read"], "next": d.get("next")} for d in ai2.L]
cal = [("2026-12-09", "", "Fed rate decision", "A hike was about 95% priced", True, None, "event"),
       ("2026-12-10", "", "November CPI", "Inflation report", True, None, "event"),
       (None, "JPM", "JPMorgan", "Opens bank earnings season", False, "Mid-Jan", "earnings"),
       (None, "C", "Citigroup", "Restructuring progress", False, "Mid-Jan", "earnings"),
       (None, "WFC", "Wells Fargo", "Lending growth", False, "Mid-Jan", "earnings"),
       (None, "BAC", "Bank of America", "Net interest income", False, "Mid-Jan", "earnings"),
       (None, "GS", "Goldman Sachs", "Trading and deals", False, "Mid-Jan", "earnings"),
       (None, "MS", "Morgan Stanley", "Wealth and trading", False, "Mid-Jan", "earnings"),
       (None, "PNC", "PNC", "Regional lending", False, "Mid-Jan", "earnings"),
       (None, "MA", "Mastercard", "Holiday spending", False, "Late Jan", "earnings"),
       (None, "AXP", "American Express", "Premium spending", False, "Late Jan", "earnings"),
       (None, "COF", "Capital One", "Card credit", False, "Late Jan", "earnings"),
       (None, "BX", "Blackstone", "Private credit", False, "Late Jan", "earnings"),
       (None, "SOFI", "SoFi", "Members and credit", False, "Late Jan", "earnings"),
       (None, "ICE", "ICE", "Volumes and data", False, "Early Feb", "earnings"),
       (None, "FIS", "FIS", "Bank tech outlook", False, "Early Feb", "earnings"),
       (None, "AFRM", "Affirm", "Installment volume", False, "Early Feb", "earnings")]
doc = {"slug": "fintech-banks", "title": "Fintech + Banks", "part": None, "written": "2026-12-07",
 "dek": "8 layers of financials: money-center banks, investment banks, private credit, regional banks, neobanks, cards and installment credit, payment processors, and exchanges and data.",
 "note": "Banks had their worst week since April 2025 in the week to Nov 20: the KBW Bank Index fell 9.5% and Goldman Sachs and Morgan Stanley each dropped more than 13%, on the AI selloff, a third-party vendor breach touching JPMorgan, Visa and Mastercard data, and expectations of another Fed hike. Big banks sat 3-9% under their 50-day and the regional bank ETF was oversold. Exchanges, data providers and Mastercard were the strong corner. Brokers and crypto-linked payments live in the Crypto series.",
 "highlight_label": "Catalyst within 60 days", "highlight_mode": "editorial", "layers": layers,
 "etfs": [{"symbol": s, "issuer": i, "holds": h, "best_for": b} for s, i, h, b in [
   ("XLF", "SPDR", "S&P 500 financials: JPM, BRK, V, MA, BAC.", "Core financials"),
   ("KBE", "SPDR", "Equal-weight US banks.", "Banks broadly"),
   ("KRE", "SPDR", "Equal-weight regional banks.", "Regional banks"),
   ("FINX", "Global X", "Fintech: payments, digital banks, software.", "Fintech"),
   ("ARKF", "ARK", "Fintech and blockchain, high beta.", "High-beta fintech")]],
 "shelf": "FAS (3x financials, resets daily)",
 "calendar": [{"date": d, "when": w, "symbol": t, "binary": False, "title": ti, "detail": de, "kind": k, "date_firm": f} for d, t, ti, de, f, w, k in cal],
 "calendar_note": "Earnings dates are estimated from past timing. JPMorgan usually opens bank earnings season in mid-January."}
R = {"on the AI selloff": "on the AI rout", "Lend directly or buy companies": "Lend directly or acquire companies", "when growth stocks sell off": "when growth stocks slide", "Cross-sell loans, cards and investing": "Add loans, cards and investing", "Sell market data subscriptions": "License market data subscriptions", "BNPL splits purchases into installments": "Installment plans split purchases into payments", "buy now, pay later": "installment credit", "BNPL": "installment"}
s = json.dumps(doc, indent=1, ensure_ascii=False)
for a, b in R.items(): s = s.replace(a, b)
bad = re.compile(r"\b(buy\w*|sell\w*|bought|sold)\b", re.I)
print("LANG:", sorted(set(bad.findall(s))))
open(f"{OUT}/{doc['slug']}.json", "w").write(s)
idx = json.load(open(f"{OUT}/index.json"))
idx = [r for r in idx if r["slug"] != doc["slug"]]
pos = next(i for i, r in enumerate(idx) if r["slug"] == "housing") + 1
idx.insert(pos, {"slug": doc["slug"], "title": doc["title"], "part": doc["part"], "layers": len(layers), "dek": doc["dek"]})
json.dump(idx, open(f"{OUT}/index.json", "w"), indent=1, ensure_ascii=False)
print("ok", [r["slug"] for r in idx])
