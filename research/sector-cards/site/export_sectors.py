import json, re, sys, types
sys.path.insert(0,"sector")
def load_cyber():
    src=open("cyber/layers.py").read().split("def card(")[0]
    g={}; exec(src,g); E=[]
    esrc=open("cyber/etf.py").read(); i=esrc.index("E=["); j=esrc.index("fig=plt")
    g2={"NAVY":0,"BLUE":0,"GREEN":0,"GOLD":0,"PURP":0}; exec(esrc[i:j],g2)
    return g["L"],g2["E"]
def slug(s): return re.sub(r"[^a-z0-9]+","-",s.lower()).strip("-")
STYLE_TONE={  # style name -> site tone key
 "Software":"brand","Semis / theme":"violet","Defense":"teal","Value":"gain","Private":"muted",
 "Commodity":"warn","Spec growth":"violet","Industrial":"teal","Power merchant":"brand","Utility":"gain","Yield":"amber","Policy":"loss",
 "Defensive":"gain","Large biotech":"brand","Growth":"warn","Clinical / binary":"loss","AI theme":"violet","Picks + shovels":"teal",
 "Leader":"brand","Cyclical":"warn","Equipment":"teal","Memory cycle":"loss","Steady":"gain"}
def names(lst):
    out=[]
    for it in lst:
        if len(it)==3: t,r,b=it
        else: (t,r),b=it,False
        out.append({"symbol":t,"role":r,"binary":bool(b)})
    return out
def layer(d,keys=("cat","risk")):
    return {"slug":slug(d["n"]),"name":d["n"].title().replace("Smrs","SMRs").replace("Asics","ASICs").replace("Gpus","GPUs").replace("Hbm","HBM").replace("Lng","LNG").replace("Ip","IP").replace("Glp-1","GLP-1").replace("Cros","CROs").replace("Ot /","OT /").replace("Ai ","AI ").replace("Api","API").replace("Edr","EDR"),
      "tagline":d["s"],"style":d["st"],"tone":STYLE_TONE[d["st"]],"highlight":bool(d.get("hot")),
      "summary":d.get("short") or d["what"].split(". ")[0]+".","what":d["what"],"how":d["how"],
      "solid":names(d["solid"]),"speculative":names(d["spec"]),"none_note":d.get("none_note"),
      "catalysts":d["cat"],"risks":d["risk"],"read":d["read"],"next":d.get("next")}
out={}
# CYBER
L,E=load_cyber()
out["cybersecurity"]={"slug":"cybersecurity","title":"Cybersecurity","part":None,"written":"2026-12-06",
 "dek":"14 layers, from endpoint protection to AI security. What each protects, and the established and speculative names in it.",
 "note":"Written Dec 6, when the cyber ETFs were up 55-96% on the year and most names sat at 52-week highs on AI-agent threat fears. The table below recalculates every night; this paragraph does not.",
 "highlight_label":"Hot layer","layers":[layer(d) for d in L],
 "etfs":[{"symbol":e[0],"issuer":e[1],"holds":e[2],"best_for":e[3]} for e in E],
 "shelf":"PSWD (Xtrackers), SPAM (Themes), UCYB (2x leveraged, resets daily)","calendar":[]}
# ENERGY
import energy, biotech, ai1
out["nuclear-energy"]={"slug":"nuclear-energy","title":"Nuclear + Energy","part":None,"written":"2026-12-07",
 "dek":"15 layers of the AI-power trade: uranium, reactors, turbines, the grid, utilities, gas and next-gen power.",
 "note":"Written Dec 7. Uranium ETFs were down a third in three months and SMR names 65-76% on the year; utilities, pipelines, LNG and PWR were the uptrends left. Highlighted layers are the AI-power drivers, a statement about the theme, not about momentum.",
 "highlight_label":"AI-power driver","layers":[layer(d) for d in energy.L],
 "etfs":[{"symbol":s,"issuer":i,"holds":h,"best_for":b} for s,i,h,b in [
  ("URA","Global X","Uranium miners plus nuclear names. The biggest uranium ETF.","Broad uranium exposure"),
  ("URNM","Sprott","Pure uranium miners plus physical uranium.","The purest uranium exposure"),
  ("NLR","VanEck","Nuclear utilities, uranium and reactor builders.","Nuclear as a whole"),
  ("NUKZ","Range","Nuclear renaissance: SMRs, fuel, components.","Next-gen nuclear"),
  ("GRID","First Trust","Grid infrastructure: ETN, PWR, ABB, Schneider.","The grid build-out"),
  ("XLU","SPDR","S&P 500 utilities. Rate-sensitive, dividends.","Defensive AI power")]],
 "shelf":"XLE (oil and gas majors), ICLN (global clean energy)","calendar":[]}
# BIOTECH
cal=[("2026-12-17","CORT",False,"relacorilant","Cushing's syndrome","fda",True),
 ("2026-12-22","MLYS",True,"lorundrostat","Hypertension","fda",True),
 ("2026-12-23","GILD",False,"anito-cel (CAR-T)","Multiple myeloma","fda",True),
 ("2026-12-27","PRAX",True,"relutrigine","Rare epilepsies","fda",True),
 ("2026-12-30","COGT",True,"bezuclastinib","Systemic mastocytosis","fda",True),
 ("2027-01-03","ARGX",False,"efgartigimod","Myasthenia gravis","fda",True),
 ("2027-01-21","DYN",True,"DYNE-251","Duchenne (exon 51)","fda",True),
 ("2027-01-28","INSM",False,"Arikayce","MAC lung disease","fda",True),
 ("2027-01-29","PRAX",True,"PRAX-944","Essential tremor","fda",True),
 ("2027-02-01","AGIO",False,"mitapivat","Sickle cell (delayed)","fda",True),
 ("2027-02-04","BBIO",False,"infigratinib","Achondroplasia","fda",True),
 (None,"RVMD",True,"daraxonrasib","Pancreatic cancer, Phase 3 data","data",False,"Feb 2027"),
 ("2027-02-27","CGEM",True,"zipalertinib","EGFR lung cancer","fda",True),
 ("2027-02-28","BMRN",False,"vosoritide","Achondroplasia (full approval)","fda",True),
 ("2027-03-03","EXEL",False,"zanzalintinib","Cancer","fda",True),
 ("2027-03-10","NTLA",True,"lonvo-z (gene editing)","Hereditary angioedema","fda",True),
 (None,"AMGN",False,"MariTide (est.)","Obesity Phase 3 data","data",False,"Q1 2027"),
 (None,"SRPT",False,"Elevidys","Duchenne data","data",False,"Q1 2027"),
 (None,"NVO",False,"CagriSema REDEFINE 11","Obesity Phase 3 data","data",False,"1H 2027"),
 (None,"SMMT",True,"ivonescimab vs Keytruda","Lung cancer Phase 3 data","data",False,"1H 2027")]
bcal=[]
for c in cal:
    date,t,b,drug,ind,kind,firm=c[:7]; when=c[7] if len(c)>7 else None
    bcal.append({"date":date,"when":when,"symbol":t,"binary":b,"title":drug,"detail":ind,"kind":kind,"date_firm":firm})
out["biotech"]={"slug":"biotech","title":"Biotech","part":None,"written":"2026-12-07",
 "dek":"16 layers, big pharma to gene editing to AI drug discovery, with FDA dates and a flag on every clinical-stage name.",
 "note":"Written Dec 7, when XBI and IBB were up about a third on the year and above their 50-day while the S&P 500 sat below its own. Biotech moves on dated events: a binary name can gap 50% either way on one decision.",
 "highlight_label":"Dated event soon","layers":[layer(d) for d in biotech.L],
 "etfs":[{"symbol":s,"issuer":i,"holds":h,"best_for":b} for s,i,h,b in [
  ("XBI","SPDR","Equal-weight small and mid caps.","Small-cap biotech and takeover exposure"),
  ("IBB","iShares","Cap-weighted, led by the large caps (VRTX, GILD, AMGN).","Core biotech exposure"),
  ("BBH","VanEck","The 25 largest biotechs, concentrated.","Large-cap quality"),
  ("ARKG","ARK","Genomics and AI drug discovery, high beta.","Theme and momentum"),
  ("XLV","SPDR","The whole healthcare sector: pharma, insurers, devices.","Defensive core")]],
 "shelf":"LABU (3x XBI, resets daily), PJP (pharma)","calendar":bcal,
 "calendar_note":"FDA dates from public PDUFA calendars as of Dec 6. Companies can and do move them."}
# AI SILICON
acal=[("2026-12-09","AVGO","Broadcom Q4","Custom AI chips, sets the tone for ASICs",True,None),
 (None,"TSM","TSMC November sales","Monthly revenue",False,"~Dec 10"),
 ("2026-12-17","MU","Micron Q1","HBM pricing, memory cycle check",True,None),
 (None,"JBL","Jabil Q1","AI data center manufacturing",False,"Mid-Dec"),
 (None,"TSM","TSMC Q4","2027 capex guide: the biggest semis event",False,"Mid-Jan"),
 ("2027-01-27","ASML","ASML Q4","EUV orders, sets the equipment tone",True,None),
 (None,"LRCX","Lam Research","Etch, memory capex",False,"Late Jan"),
 (None,"KLAC","KLA","Inspection",False,"Late Jan"),(None,"TER","Teradyne","Chip test",False,"Late Jan"),
 (None,"INTC","Intel","Foundry turnaround",False,"Late Jan"),(None,"CLS","Celestica","AI switches and servers",False,"Late Jan"),
 (None,"AMD","AMD","Data center GPUs",False,"Early Feb"),(None,"ARM","Arm","Royalties",False,"Early Feb"),
 (None,"AMAT","Applied Materials Q1","Equipment",False,"Mid-Feb"),(None,"NVDA","Nvidia Q4","The whole AI trade reacts",False,"Late Feb")]
out["ai-silicon"]={"slug":"ai-silicon","title":"AI Silicon","part":"Part 1 of 4","written":"2026-12-07",
 "dek":"11 layers of the AI chip stack: GPUs, custom chips, foundry, packaging, equipment, test, materials, memory, design IP, power chips and the hardware makers.",
 "note":"Written Dec 7. SMH was down 27% in three months and Nvidia 44% on the China-deal reports; almost every chip name sat below its 50-day. Parts 2 to 4 (connectivity and photonics, the data-center build-out, platforms and physical AI) follow.",
 "highlight_label":"Report within 60 days","layers":[layer(d) for d in ai1.L],
 "etfs":[{"symbol":s,"issuer":i,"holds":h,"best_for":b} for s,i,h,b in [
  ("SMH","VanEck","The 25 largest chip names, heavy in NVDA and TSM.","Core semiconductor exposure"),
  ("SOXX","iShares","30 US chip names, less concentrated than SMH.","Balanced semiconductor exposure"),
  ("SOXQ","Invesco","The PHLX semiconductor index at a low fee.","The cheapest core option"),
  ("PSI","Invesco","A rules-based semiconductor mix.","An equipment tilt"),
  ("XSD","SPDR","Equal-weight semiconductors, more small caps.","Small-cap exposure")]],
 "shelf":"SOXL (3x semiconductors, resets daily)","calendar":[{"date":d,"when":w,"symbol":t,"binary":False,"title":ti,"detail":de,"kind":"earnings","date_firm":f} for d,t,ti,de,f,w in acal],
 "calendar_note":"Confirmed dates were announced by the company. The rest are estimated from past timing."}
# language check: the site never prints buy or sell
bad=re.compile(r"\b(buy\w*|sell\w*|bought|sold)\b",re.I)
for k,v in out.items():
    s=json.dumps(v)
    for m in sorted(set(bad.findall(s))): print("LANG",k,m)
for k,v in out.items():
    json.dump(v,open(f"/home/claude/web-app/web/content/sectors/{k}.json","w"),indent=1,ensure_ascii=False)
print("written",list(out))
# the site never prints buy or sell, even in business descriptions
R={"Sold as full racks, not single chips":"Shipped as full racks, not single chips",
 "The alternative to buying Nvidia.":"The alternative to Nvidia's GPUs.",
 "Sell to Nvidia, AMD and ASIC makers":"Supply Nvidia, AMD and ASIC makers",
 "Global drugmakers. Dividends, and the buyers in biotech M&A.":"Global drugmakers. Dividends, and the acquirers in biotech M&A.",
 "and they are the buyers in biotech M&A.":"and they are the acquirers in biotech M&A.",
 "Sell approved drugs worldwide":"Market approved drugs worldwide","Fund R&D and buy biotechs":"Fund R&D and acquire biotechs",
 "Buybacks and bolt-on acquisitions":"Share repurchases and bolt-on acquisitions",
 "Lower-risk biotech. Owns the cash, buys the innovation.":"Lower-risk biotech. Owns the cash, acquires the innovation.",
 "Kite: Yescarta, owns anito-cel (bought Arcellx)":"Kite: Yescarta, owns anito-cel (acquired Arcellx)",
 "Dec 23 is a GILD event now. Gilead bought Arcellx.":"Dec 23 is a GILD event now. Gilead acquired Arcellx.",
 "Instruments and supplies every lab and drugmaker buys.":"Instruments and supplies every lab and drugmaker uses.",
 "manufacturing services that every lab and drugmaker buys.":"manufacturing services that every lab and drugmaker uses.",
 "Sell instruments, then consumables":"Place instruments, then supply consumables",
 "Laggard catch-up. Mature, buybacks, value":"Laggard catch-up. Mature, repurchases, value",
 "Highest growth, highest multiple. Buy at the 50-day, not at highs.":"Highest growth, highest multiple. Most sensitive to pullbacks toward the 50-day.",
 "The low-beta layer. Stability when software sells off.":"The low-beta layer. Stability when software drops.",
 "Slow industrial buying cycles":"Slow industrial spending cycles","Buying AI-security startups":"Acquiring AI-security startups",
 "Own the platforms buying the startups. No pure play yet.":"The platforms acquiring the startups are the exposure. No pure play yet.",
 "Mining and selling uranium today.":"Mining and shipping uranium today.","Companies already mining and selling uranium.":"Companies already mining and shipping uranium.",
 "Sell to utilities on multi-year contracts":"Supply utilities on multi-year contracts",
 "Trusts that buy and hold uranium.":"Trusts that hold physical uranium.","Trusts that buy and hold physical uranium.":"Trusts that hold physical uranium.",
 "Buys uranium and stores it":"Acquires uranium and stores it","Trust buying lifts the spot price":"Trust purchases lift the spot price",
 "Pure spot exposure. The trust's own buying moves the market.":"Pure spot exposure. The trust's own purchases move the market.",
 "Own existing reactors, sell power directly to tech companies.":"Own existing reactors, supply power directly to tech companies.",
 "own existing nuclear plants and sell carbon-free power":"own existing nuclear plants and supply carbon-free power",
 "Sold out for years.":"Booked out for years.","Order books are sold out for years.":"Order books are full for years.",
 "Unregulated generators selling at market prices.":"Unregulated generators paid market prices.",
 "Unregulated generators that sell power at market prices.":"Unregulated generators paid market prices for their power.",
 "Sell into wholesale markets":"Supply wholesale markets","Sell gas at Henry Hub-linked prices":"Price gas off Henry Hub"}
import glob
for f in glob.glob("/home/claude/web-app/web/content/sectors/*.json"):
    s=open(f).read()
    for a,b in R.items(): s=s.replace(a,b)
    open(f,"w").write(s)
    left=sorted(set(bad.findall(s)))
    print(f.split("/")[-1],"remaining:",left)
