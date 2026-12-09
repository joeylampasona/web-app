from prices_small import P as PRICES
def p(t, r, b=False): return (t, r, b)
SLUG, TITLE, AFTER, PREFIX = "small-cap-leaders", "Small-Cap Leaders", "transportation", "SmallCaps"
MAP_TITLE, SERIES = "SMALL-CAP LEADERS", "SMALL-CAP LEADERS MAP"
DEK = "5 layers of the strongest Russell 2000 names over three months: software and cyber, biotech, medtech and care, consumer comebacks, and industrials and fintech."
NOTE = ("Picked on Dec 8 from the Russell 2000's best three-month moves among companies worth $1B+ that trade 500K+ shares a day. "
        "The index itself is weak: IWM is -8% in three months and under its 50-day. The leaders are not: most of these are "
        "10-40% over their 50-day and within 10% of highs. That is narrow leadership, and extended names pull back. Small caps already in "
        "another series (TENB, QLYS, ATEN, RPD in Cybersecurity) are repeated here on purpose.")
STYLES = {"Momentum": "GREEN", "Binary": "PURP", "Comeback": "GOLD", "Cyclical": "NAVY"}
TONE = {"Momentum": "gain", "Binary": "violet", "Comeback": "warn", "Cyclical": "brand"}
FLAG = ("Within 3% of highs", "GOLD")
FOOT1 = "IWM -8% in 3 months, under its 50-day. Its leaders are mostly 10-40% over theirs. Narrow leadership."
FOOT2 = "Extended names pull back: wait for a base."
L = [
dict(n="SOFTWARE + CYBER", s="Small-cap tech leaders", st="Momentum", hot=True, short="Security and app software on the move.",
 what="Small software companies, mostly security and data tools, that broke out while big software fell.",
 how=["Subscriptions with high gross margins", "Security budgets hold up", "Small enough to be taken over"],
 solid=[p("TENB", "Tenable: +143% YTD"), p("QLYS", "Qualys"), p("BOX", "Box: content cloud")], spec=[p("ATEN", "A10 Networks: +61% in a month"), p("BRZE", "Braze: marketing"), p("AMPL", "Amplitude: analytics")],
 cat=["Takeover interest", "Early-Feb earnings"], risk=["Extended: 15-39% over the 50-day", "Software drawdowns"],
 read="TENB, QLYS and BRZE are within 2% of highs. ATEN is 39% over the 50-day.", next="Early Feb: TENB, QLYS, BOX (est.)"),
dict(n="SMALL-CAP BIOTECH", s="Data-driven runs", st="Binary", short="Clinical-stage biotechs after big data.",
 what="Small drug developers that ran on trial data. One readout can double or halve them.",
 how=["Trial data moves the stock", "Partnerships and takeovers", "Raise cash after a run"],
 solid=[p("XERS", "Xeris: selling drugs, +135% YTD")], spec=[p("KOD", "Kodiak: eye drugs, +307% YTD", True), p("REPL", "Replimune: cancer", True), p("VRDN", "Viridian: thyroid eye", True)],
 cat=["Trial readouts", "Takeovers"], risk=["Stock offerings after runs", "Failed data"],
 read="REPL is 40% over the 50-day, VRDN 44%. KOD is +307% YTD.", next="Readout dates vary"),
dict(n="MEDTECH + CARE", s="Devices and services", st="Momentum", hot=True, short="Small device makers and care providers.",
 what="Small medical device makers and care providers with fast growth: eye, nerve repair, fertility benefits and surgery centers.",
 how=["Device revenue per procedure", "Surgery centers paid per case", "Employer benefits (PGNY)"],
 solid=[p("GKOS", "Glaukos: eye, +133% YTD"), p("SGRY", "Surgery Partners")], spec=[p("VCEL", "Vericel: at its high"), p("AXGN", "Axogen: nerve repair"), p("PGNY", "Progyny: fertility")],
 cat=["Late-Feb earnings", "New product launches"], risk=["Reimbursement changes", "Extended charts"],
 read="VCEL, AXGN and PGNY are within 2.5% of highs. GKOS is 25% over the 50-day.", next="Late Feb: GKOS, VCEL, AXGN (est.)"),
dict(n="CONSUMER COMEBACKS", s="Turnarounds that turned", st="Comeback", short="Consumer brands bouncing off lows.",
 what="Consumer brands that fell hard and came back: salads, dating, watches, crafting, uniforms, supplements and expedition cruises.",
 how=["Cost cuts lift margins", "Short covering", "New products or new owners"],
 solid=[p("SG", "Sweetgreen: +103% YTD"), p("FIGS", "FIGS: scrubs")], spec=[p("BMBL", "Bumble: at its high"), p("FOSL", "Fossil: +150% YTD"), p("BRBR", "BellRing: +86% in a month")],
 cat=["Holiday sales", "Short covering"], risk=["Comebacks stall", "BRBR still -34% YTD"],
 read="BMBL is at its high. BRBR is 59% over the 50-day after an 86% month.", next="Late Feb: SG, BMBL, FIGS earnings (est.)"),
dict(n="INDUSTRIALS + FINTECH", s="Glass, transit, freight, loans", st="Cyclical", short="Small industrial, transport and lending names.",
 what="Small industrial, transit-software, freight brokerage and consumer-lending names breaking out.",
 how=["Building products (TGLS)", "Transit software (VIA)", "Freight brokerage (RXO)"],
 solid=[p("TGLS", "Tecnoglass: windows"), p("RXO", "RXO: freight broker")], spec=[p("VIA", "Via: transit tech"), p("UPBD", "Upbound: lease-to-own"), p("OPRT", "Oportun: loans")],
 cat=["Rate cuts help housing and lenders", "Freight recovery"], risk=["Credit losses (OPRT, UPBD)", "Housing slowdown"],
 read="RXO is 2% from its high. TGLS is 31% over the 50-day, UPBD 36%.", next="Early Feb: RXO (est.)  |  Late Feb: TGLS (est.)"),
]
EXTRA = {"software-cyber": {"speculative": [("OSPN", "OneSpan"), ("RPD", "Rapid7"), ("APPN", "Appian"), ("AVPT", "AvePoint"), ("GDYN", "Grid Dynamics"), ("EXTR", "Extreme Networks"), ("PUBM", "PubMatic: ads")]},
         "small-cap-biotech": {"speculative": [("CDNA", "CareDx: +354% YTD"), ("KYMR", "Kymera"), ("XNCR", "Xencor")]},
         "medtech-care": {"speculative": [("ARDT", "Ardent Health: hospitals")]},
         "consumer-comebacks": {"speculative": [("CRCT", "Cricut"), ("HLF", "Herbalife"), ("OSW", "OneSpaWorld"), ("LIND", "Lindblad: +180% YTD")]}}
WL_SOL = [("TENB", "Cyber"), ("QLYS", "Cyber"), ("BOX", "Software"), ("XERS", "Biotech"), ("GKOS", "Medtech"), ("SGRY", "Surgery"),
          ("SG", "Restaurants"), ("FIGS", "Apparel"), ("TGLS", "Building products"), ("RXO", "Freight")]
WL_SPC = [("ATEN", "Networking"), ("BRZE", "Software"), ("AMPL", "Software"), ("KOD", "Biotech"), ("REPL", "Biotech"), ("VRDN", "Biotech"),
          ("VCEL", "Medtech"), ("AXGN", "Medtech"), ("PGNY", "Benefits"), ("BMBL", "Dating"), ("FOSL", "Watches"), ("BRBR", "Supplements"),
          ("VIA", "Transit tech"), ("UPBD", "Lease-to-own"), ("OPRT", "Lending")]
WL_FOOT_SOL = ("Every one is over the 50-day; TENB is 31% over, TGLS 32%.", "RXO (5%) and FIGS (11%) are the least stretched.")
WL_FOOT_SPC = ("BRBR is 60% over the 50-day, VRDN 43%, REPL 41%. Stretched.", "VIA (10%) and OPRT (9%) are closest to the 50-day.")
ETFS = [("IWM", "iShares", "The Russell 2000: 2,000 small caps.", "Core small caps", "NAVY"),
        ("IJR", "iShares", "S&P 600: small caps with profits.", "Quality small", "GREEN"),
        ("IWO", "iShares", "Russell 2000 growth.", "Small growth", "PURP"),
        ("IWN", "iShares", "Russell 2000 value.", "Small value", "GOLD"),
        ("VB", "Vanguard", "Broad US small caps.", "Broad small", "BLUE")]
SHELF = "TNA (3x Russell 2000: trade only, never hold)"
ETF_FOOT = ("IWM is 2% under its 50-day, -8% in 3 months.", "IJR (profitable small caps) is +13% YTD vs IWM +9%.")
CAL_SUB = "What moves small caps, Dec 2026 to Feb 2027"
CAL_SECTIONS = [("THIS MONTH", [("Wed Dec 9", "IWM", "Fed decision: small caps feel rates most", True), ("Late Dec", "", "Year-end tax-loss selling ends", False)]),
                ("JANUARY 2027", [("Early Jan", "IWM", "The January effect: small caps often lead early", False)]),
                ("FEBRUARY 2027", [("Early Feb", "TENB  QLYS  BOX  RXO", "Leaders report", False), ("Late Feb", "GKOS  SG  BMBL  TGLS", "Leaders report", False)])]
CAL_FOOT = ("Small caps move with rates: the Fed matters more here.", "Leaders this extended usually pause before the next leg.", "Earnings dates estimated from past timing.")
SITE_CAL = [("2026-12-09", "", "Fed rate decision", "Small caps feel rates most", "event", True, None),
            (None, "TENB", "Tenable", "Security software", "earnings", False, "Early Feb"),
            (None, "RXO", "RXO", "Freight brokerage", "earnings", False, "Early Feb"),
            (None, "GKOS", "Glaukos", "Eye devices", "earnings", False, "Late Feb")]
CAL_NOTE = "Earnings dates estimated from past timing. The list was picked on Dec 8; the numbers update nightly."
R = {"Short covering": "Short covering", "Xeris: selling drugs, +135% YTD": "Xeris: drugs on market, +135% YTD"}

NOTE_PRICES = "Prices: Tue Dec 8 close."
