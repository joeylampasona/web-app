from cards import *
NAVYc=NAVY
# ENERGY
es=[("CCJ","Uranium producer"),("NXE","Uranium developer"),("SRUUF","Physical uranium"),("LEU","Enrichment + fuel"),("GEV","Turbines + SMRs"),
    ("BWXT","Reactor components"),("CW","Reactor components"),("CEG","Nuclear operator"),("ETN","Grid + electrical"),("PWR","Grid + electrical"),
    ("HUBB","Grid + electrical"),("VST","Independent power"),("NRG","Independent power"),("NEE","Regulated utility"),("SO","Regulated utility"),
    ("DUK","Regulated utility"),("EQT","Gas producer"),("EXE","Gas producer"),("WMB","Pipelines"),("KMI","Pipelines"),("LNG","LNG export"),
    ("FSLR","Solar"),("NXT","Solar trackers"),("ORA","Geothermal")]
esp=[("UEC","Uranium producer"),("UUUU","Uranium + rare earths"),("URG","Uranium producer"),("DNN","Uranium developer"),("ASPI","Laser enrichment"),
     ("OKLO","SMR"),("SMR","SMR"),("NNE","Microreactors"),("MIR","Radiation detection"),("TLN","Nuclear operator"),("SMEGF","Gas turbines (OTC)"),
     ("POWL","Switchgear"),("D","Utility, VA data centers"),("AR","Gas producer"),("VG","LNG export"),("ENPH","Residential solar"),("FLNC","Grid batteries"),("BE","Fuel cells")]
watchlist("NUCLEAR + ENERGY WATCHLIST","Solid picks: status vs the 50-day",es,"SOLID",NAVYc,
  ("Uptrends: utilities, pipelines, LNG, PWR. Uranium, nuclear and solar are below.","Below the 50-day means wait for a reclaim. Don't catch the knife."),"energy/Energy_Watchlist_Solid.png")
watchlist("NUCLEAR + ENERGY WATCHLIST","Speculative picks: status vs the 50-day",esp,"SPECULATIVE",PURP,
  ("SMRs and uranium juniors are down 50-75% this year.","Above the 50-day: TLN, MIR, ASPI, POWL, D. Size small, trade the reclaim."),"energy/Energy_Watchlist_Spec.png")
# BIOTECH
cat={"GILD","PRAX","COGT","ARGX","DYN","INSM","AGIO","BBIO","RVMD"}
binv={"VKTX","RVMD","SMMT","COGT","NTLA","BEAM","RGNX","DYN","ABVX","MLTX","PRAX","RXRX","ABSI"}
bs=[("LLY","Big pharma / obesity"),("ABBV","Big pharma"),("MRK","Big pharma"),("NVO","Obesity"),("VRTX","Large-cap biotech"),("GILD","Large-cap / cell therapy"),
    ("REGN","Large-cap biotech"),("EXEL","Oncology"),("CRSP","Gene editing"),("ALNY","RNA medicines"),("IONS","RNA medicines"),("ARGX","Immunology"),
    ("AXSM","Neuroscience"),("ACAD","Neuroscience"),("BMRN","Rare disease"),("INSM","Rare disease"),("BBIO","Rare disease"),("BNTX","Vaccines"),
    ("SDGR","AI drug discovery"),("TMO","Tools + lab"),("DHR","Tools + lab"),("IQV","CRO"),("MEDP","CRO"),("NTRA","Diagnostics")]
bsp=[("PFE","Big pharma, value"),("BMY","Big pharma, value"),("AMGN","Obesity (MariTide)"),("VKTX","Obesity"),("BIIB","Large-cap turnaround"),("RVMD","Oncology"),
     ("SMMT","Oncology"),("COGT","Oncology"),("NTLA","Gene editing"),("BEAM","Gene editing"),("SRPT","Gene therapy"),("RGNX","Gene therapy"),
     ("ARWR","RNA medicines"),("DYN","RNA / Duchenne"),("LEGN","Cell therapy"),("IOVA","Cell therapy"),("ABVX","Immunology"),("MLTX","Immunology"),
     ("PRAX","Neuroscience"),("AGIO","Rare disease"),("MRNA","Vaccines"),("NVAX","Vaccines"),("RXRX","AI drug discovery"),("ABSI","AI drug discovery"),
     ("ILMN","Sequencing"),("ICLR","CRO"),("GH","Diagnostics"),("TEM","Diagnostics")]
watchlist("BIOTECH WATCHLIST","Solid picks: status vs the 50-day, plus catalyst flags",bs,"SOLID",NAVYc,
  ("Biotech is holding up while the market sits below its 50-day.","Entry zone: LLY, VRTX, GILD, ABBV, TMO.  Wait: ARGX, INSM, BBIO after big runs."),"biotech/Biotech_Watchlist_Solid.png",catalyst=cat,binary=binv)
watchlist("BIOTECH WATCHLIST","Speculative picks: status, catalysts and binary risk",bsp,"SPECULATIVE",PURP,
  ("Binary + catalyst = size it like a lottery ticket.","Options price the event in. Decide before the date, not after the gap."),"biotech/Biotech_Watchlist_Spec.png",catalyst=cat,binary=binv)
# ETFs
etf_card("NUCLEAR + ENERGY ETFs","Broad ways to own the AI-power theme",
 [("URA","Global X","Uranium miners plus nuclear names. The biggest uranium ETF.","Broad uranium exposure",GOLD),
  ("URNM","Sprott","Pure uranium miners plus physical uranium.","Purest uranium bet",BROWN),
  ("NLR","VanEck","Nuclear utilities, uranium and reactor builders.","Nuclear as a whole",PURP),
  ("NUKZ","Range","Nuclear renaissance: SMRs, fuel, components.","Next-gen nuclear",RED),
  ("GRID","First Trust","Grid infrastructure: ETN, PWR, ABB, Schneider.","Grid build-out",TEAL),
  ("XLU","SPDR","S&P 500 utilities. Rate-sensitive, dividends.","Defensive AI power",GREEN)],
 "XLE (oil + gas majors, +41% YTD)  •  ICLN (global clean energy)",
 ("Uranium ETFs are down 30%+ in 3 months. Utilities are the only uptrend.","Wait for URA and NLR to reclaim the 50-day. XLU and GRID are the steady holds."),"energy/Energy_ETFs.png")
etf_card("BIOTECH ETFs","Broad ways to own biotech and pharma",
 [("XBI","SPDR","Equal-weight small and mid caps. The real biotech trade.","Small-cap upside, M&A",RED),
  ("IBB","iShares","Cap-weighted, led by the large caps (VRTX, GILD, AMGN).","Core biotech holding",BLUE),
  ("BBH","VanEck","25 largest biotechs, concentrated.","Large-cap quality",NAVY),
  ("ARKG","ARK","Genomics and AI drug discovery, high beta.","Theme and momentum",PURP),
  ("XLV","SPDR","Whole healthcare sector: pharma, insurers, devices.","Defensive core",GREEN)],
 "LABU (3x XBI, trade only, never hold)  •  PJP (pharma)",
 ("XBI, IBB and BBH are +34-43% YTD and above the 50-day. SPY is below it.","XBI and IBB are in the entry zone. Catalysts cluster Dec 22-30 and late Jan."),"biotech/Biotech_ETFs.png")
print("ok")
