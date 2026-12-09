from prices_semicap import P as PRICES
def p(t, r, b=False): return (t, r, b)
SLUG, TITLE, AFTER, PREFIX = "semicap-equipment", "Semiconductor Equipment", "reits", "Semicap"
MAP_TITLE, SERIES = "SEMICAP EQUIPMENT", "SEMICAP MAP"
DEK = "7 layers of the machines and parts that make chips: lithography, deposition and etch, process control, test, subsystems, materials, and packaging."
NOTE = ("The AI chip rout of November took the equipment makers down hardest: LRCX -41% and AMAT -32% in three months, and most of the group "
        "sits 45-75% under its 52-week high. Every name here is under its 50-day; ENTG and NVMI sit just under it. SMH is 18% under "
        "its 50-day. AI Silicon covers the chips themselves; this series is the tools.")
STYLES = {"Monopoly": "NAVY", "Cyclical": "GOLD", "High beta": "RED", "Materials": "GREEN"}
TONE = {"Monopoly": "brand", "Cyclical": "warn", "High beta": "loss", "Materials": "gain"}
FLAG = ("Holding up best", "GOLD")
FOOT1 = "Washed out: LRCX -41%, AMAT -32% in 3 months; most names 45-75% off highs. ENTG and NVMI sit closest to the 50-day."
FOOT2 = "Equipment leads the chip cycle in both directions."
L = [
dict(n="LITHOGRAPHY", s="Printing the circuits", st="Monopoly", short="The machines that print chip patterns.",
 what="Lithography machines print each chip's pattern onto the wafer. ASML alone makes the EUV machines every leading-edge chip needs.",
 how=["EUV machines at $200M+ each", "Service revenue on the installed base", "Photomasks hold the patterns (PLAB)"],
 solid=[p("ASML", "ASML: EUV monopoly")], spec=[p("PLAB", "Photronics: photomasks")],
 cat=["Late-Jan earnings and 2027 orders", "High-NA EUV shipments"], risk=["China export limits", "AI capex cuts"],
 read="ASML is 14% under the 50-day, 34% off its high.", next="Late Jan: ASML earnings and orders (est.)"),
dict(n="DEPOSITION + ETCH", s="Building the layers", st="Cyclical", short="Tools that lay down and carve the layers.",
 what="Tools that deposit thin films and etch them away, layer by layer. The biggest slice of every fab budget.",
 how=["Tools sold per fab build-out", "Memory and logic both need them", "Service contracts on installed tools"],
 solid=[p("AMAT", "Applied Materials"), p("LRCX", "Lam Research: etch leader")], spec=[p("ACMR", "ACM Research: China"), p("VECO", "Veeco")],
 cat=["Memory spending (HBM)", "Mid-Feb earnings (AMAT)"], risk=["China is a large share of sales", "Capex pullback"],
 read="LRCX is 23% under the 50-day, AMAT 21%. Both are 57% off their highs.", next="Late Jan: LRCX (est.)  |  Mid-Feb: AMAT (est.)"),
dict(n="PROCESS CONTROL", s="Inspection and metrology", st="Monopoly", short="Tools that find defects on the wafer.",
 what="Inspection and measurement tools that catch defects before they cost a wafer. KLA dominates; the smaller names niche down.",
 how=["Higher share of spend at each new node", "Software and service attached", "Advanced packaging needs inspection too"],
 solid=[p("KLAC", "KLA: inspection leader")], spec=[p("NVMI", "Nova: metrology"), p("ONTO", "Onto Innovation"), p("CAMT", "Camtek: packaging inspection")],
 cat=["Late-Jan earnings (KLAC)", "Advanced packaging demand"], risk=["Capex pullback", "China limits"],
 read="NVMI sits 2% under the 50-day, the best here. KLAC is 13% under, ONTO 19%.", next="Late Jan: KLAC (est.)  |  Mid-Feb: NVMI, ONTO, CAMT (est.)"),
dict(n="TEST", s="Checking every chip", st="High beta", short="Testers and probe cards.",
 what="Testers and probe cards check every chip before it ships. AI chips need far more test time, which drove the run-up.",
 how=["Testers per chip line", "Probe cards are consumables", "AI chips need longer test"],
 solid=[p("TER", "Teradyne")], spec=[p("FORM", "FormFactor: probe cards"), p("AEHR", "Aehr: burn-in"), p("COHU", "Cohu")],
 cat=["AI chip volumes", "Late-Jan earnings"], risk=["AI order pauses", "AEHR 71% off its high"],
 read="TER is 26% under the 50-day. AEHR is 32% under after a 52% drop in 3 months.", next="Late Jan: TER (est.)  |  Early Feb: FORM, COHU (est.)"),
dict(n="SUBSYSTEMS + COMPONENTS", s="Parts inside the tools", st="High beta", short="Parts suppliers to the toolmakers.",
 what="Power supplies, gas and fluid systems, and lasers that go inside every tool. They swing harder than the toolmakers.",
 how=["Sell parts to AMAT, LRCX and others", "Paid on tool shipments", "Swing hardest in the cycle"],
 solid=[p("MKSI", "MKS: lasers + vacuum"), p("AEIS", "Advanced Energy: power")], spec=[p("UCTT", "Ultra Clean"), p("ICHR", "Ichor")],
 cat=["Tool orders recover", "Early-Feb earnings"], risk=["UCTT and ICHR 76-77% off highs", "Customer concentration"],
 read="MKSI is 10% under the 50-day, AEIS 12%. UCTT and ICHR are 33-36% under.", next="Early Feb: MKSI, AEIS, UCTT, ICHR (est.)"),
dict(n="MATERIALS + WAFERS", s="What goes into the fab", st="Materials", hot=True, short="Chemicals, filters and wafers.",
 what="Specialty chemicals, filters and compound wafers used up in every fab run. Paid per wafer made, not per tool shipped.",
 how=["Consumed with every wafer", "Steadier than tools", "Compound wafers for lasers (AXTI)"],
 solid=[p("ENTG", "Entegris: +13% in a month")], spec=[p("AXTI", "AXT: compound wafers")],
 cat=["Fab utilization", "Mid-Feb earnings"], risk=["Fab output cuts", "AXTI 77% off its high"],
 read="ENTG sits on its 50-day after a 13% month, the strongest here. AXTI is 36% under.", next="Mid-Feb: ENTG (est.)"),
dict(n="PACKAGING + ASSEMBLY", s="Putting chips together", st="Cyclical", short="Packaging tools and assembly houses.",
 what="Bonding tools and the assembly houses that package chips, including the advanced packaging AI chips need.",
 how=["Bonding tools per line (KLIC)", "Assembly and test services (AMKR, ASX)", "Advanced packaging for AI"],
 solid=[p("AMKR", "Amkor: US assembly"), p("ASX", "ASE: largest OSAT")], spec=[p("KLIC", "Kulicke & Soffa"), p("ASYS", "Amtech")],
 cat=["Advanced packaging capacity", "Early-Feb earnings"], risk=["AI order pauses", "AMKR -38% in 3 months"],
 read="AMKR and KLIC are 21% under the 50-day. ASX is 16% under, +92% YTD.", next="Early Feb: AMKR, KLIC (est.)"),
]
EXTRA = {"process-control": {"speculative": [("PDFS", "PDF Solutions: yield software")]}}
WL_SOL = [("ASML", "Lithography"), ("AMAT", "Deposition"), ("LRCX", "Etch"), ("KLAC", "Inspection"), ("TER", "Test"), ("MKSI", "Subsystems"),
          ("AEIS", "Power"), ("ENTG", "Materials"), ("AMKR", "Assembly"), ("ASX", "Assembly")]
WL_SPC = [("PLAB", "Photomasks"), ("ACMR", "Cleaning"), ("VECO", "Deposition"), ("NVMI", "Metrology"), ("ONTO", "Inspection"), ("CAMT", "Inspection"),
          ("FORM", "Probe cards"), ("AEHR", "Burn-in"), ("COHU", "Test"), ("UCTT", "Subsystems"), ("ICHR", "Subsystems"), ("AXTI", "Wafers"),
          ("KLIC", "Bonding"), ("ASYS", "Packaging tools")]
WL_FOOT_SOL = ("All ten are under the 50-day. ENTG (1%) is the only one near it.", "LRCX is 23% under, TER 25%. No base yet: wait for one.")
WL_FOOT_SPC = ("NVMI (2% under) holds up best. VECO and PLAB are 9-10% under.", "ICHR, AXTI, UCTT and AEHR are 32-36% under.")
ETFS = [("SMH", "VanEck", "Top chipmakers: NVDA, TSM, AVGO, ASML.", "Core semis", "NAVY"),
        ("SOXX", "iShares", "30 US-listed chip companies.", "Broad semis", "GOLD"),
        ("PSI", "Invesco", "Chip and equipment momentum.", "Equipment tilt", "RED"),
        ("XSD", "SPDR", "Equal-weight semis.", "Breadth", "GREEN"),
        ("FTXL", "First Trust", "Semis, smart beta.", "Factor tilt", "PURP")]
SHELF = "SOXL (3x semis: trade only, never hold)"
ETF_FOOT = ("SMH is 18% under its 50-day and 37% off its high.", "XSD (equal weight) is down least: 14% under.")
CAL_SUB = "Orders and earnings, Dec 2026 to Feb 2027"
CAL_SECTIONS = [("THIS MONTH", [("Mid-Dec", "MU", "Memory spending read (see AI Silicon)", False), ("Mid-Dec", "", "SEMI year-end equipment forecast", False)]),
                ("JANUARY 2027", [("Mid-Jan", "TSM", "2027 capex budget", False), ("Late Jan", "ASML", "Orders: the cycle's tell", False),
                                  ("Late Jan", "LRCX  KLAC  TER", "Equipment earnings", False)]),
                ("FEBRUARY 2027", [("Early Feb", "MKSI  AEIS  AMKR", "Subsystems and assembly", False), ("Mid-Feb", "AMAT  ENTG  NVMI", "Deposition and materials", False)])]
CAL_FOOT = ("TSM's 2027 capex in January sets every equipment budget.", "ASML orders are the first sign of a turn.", "All dates estimated from past timing.")
SITE_CAL = [(None, "TSM", "TSMC 2027 capex", "Sets equipment budgets", "earnings", False, "Mid-Jan"),
            (None, "ASML", "ASML", "Orders", "earnings", False, "Late Jan"),
            (None, "LRCX", "Lam Research", "Etch demand", "earnings", False, "Late Jan"),
            (None, "KLAC", "KLA", "Process control", "earnings", False, "Late Jan"),
            (None, "AMAT", "Applied Materials", "Deposition demand", "earnings", False, "Mid-Feb")]
CAL_NOTE = "All dates estimated from past timing."
R = {"Tools sold per fab build-out": "Tools shipped per fab build-out", "Sell parts to AMAT, LRCX and others": "Parts for AMAT, LRCX and others"}

NOTE_PRICES = "Prices: Tue Dec 8 close."
