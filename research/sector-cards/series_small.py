from prices_small import P as PRICES
def p(t, r, b=False): return (t, r, b)
SLUG, TITLE, AFTER, PREFIX = "small-cap-leaders", "Small-Cap Leaders", "transportation", "SmallCaps"
MAP_TITLE, SERIES = "SMALL-CAP LEADERS", "SMALL-CAP LEADERS MAP"
DEK = "5 layers of the strongest Russell 2000 names over three months: software and cyber, biotech, medtech and care, consumer comebacks, and industrials and fintech."
NOTE = ("Picked on Jan 1, 2027 from the Russell 2000's best three-month moves among companies worth \\$1B+ that trade 500K+ shares a day. "
        "The index is weak: IWM is -8% in three months and 4% under its 50-day. The leaders are not: most of these are "
        "5-30% over their 50-day and within 10% of highs. That is narrow leadership, and extended names pull back. Small caps already in "
        "another series (TENB, QLYS, ATEN, RPD in Cybersecurity) are repeated here on purpose.")
STYLES = {"Momentum": "GREEN", "Binary": "PURP", "Comeback": "GOLD", "Cyclical": "NAVY"}
TONE = {"Momentum": "gain", "Binary": "violet", "Comeback": "warn", "Cyclical": "brand"}
FLAG = ("Within 3% of highs", "GOLD")
FOOT1 = "Picked Jan 1. IWM -8% in 3 months, 4% under its 50-day. Its leaders are over theirs."
FOOT2 = "Extended names pull back: wait for a base."
L = [
dict(n="SOFTWARE + CYBER", s="Small-cap tech leaders", st="Momentum", hot=True, short="Security and app software on the move.",
 what="Small software companies, mostly security and data tools, that broke out while big software lagged.",
 how=["Subscriptions with high gross margins", "Security budgets hold up", "Small enough to be taken over"],
 solid=[p("TENB", "Tenable: +161% in 2026"), p("QLYS", "Qualys"), p("BOX", "Box: content cloud")], spec=[p("ATEN", "A10 Networks: +44% in a month"), p("BRZE", "Braze: marketing"), p("AMPL", "Amplitude: analytics")],
 cat=["Takeover interest", "Early-Feb earnings"], risk=["ATEN 43% over the 50-day", "Software drawdowns"],
 read="BRZE is at its high. ATEN is 43% over the 50-day, TENB 25%.", next="Early Feb: TENB, QLYS, BOX (est.)"),
dict(n="SMALL-CAP BIOTECH", s="Data-driven runs", st="Binary", short="Drug makers with sales, plus clinical-stage bets.",
 what="Small drug companies. Some already have drugs on the market; the clinical-stage ones can double or halve on one readout.",
 how=["Drug sales (XERS, ALKS, RYTM)", "Trial data moves the rest", "Raise cash after a run"],
 solid=[p("XERS", "Xeris: +166% in 2026"), p("ALKS", "Alkermes: brain drugs"), p("RYTM", "Rhythm: obesity drugs")], spec=[p("KOD", "Kodiak: eye drugs, +293% in 2026", True), p("REPL", "Replimune: cancer", True), p("VRDN", "Viridian: thyroid eye", True)],
 cat=["Trial readouts", "Takeovers"], risk=["Stock offerings after runs", "Failed data"],
 read="RYTM is 1% from its high. KOD is only 1% over the 50-day, 25% off its high.", next="Readout dates vary"),
dict(n="MEDTECH + CARE", s="Devices and services", st="Momentum", hot=True, short="Small device makers and care providers.",
 what="Small medical device makers and care providers with fast growth: eye, nerve repair, fertility, surgery centers and virtual physical therapy.",
 how=["Device revenue per procedure", "Surgery centers paid per case", "Employer benefits (PGNY, HNGE)"],
 solid=[p("GKOS", "Glaukos: eye, +139% in 2026"), p("SGRY", "Surgery Partners"), p("HNGE", "Hinge Health: virtual PT")], spec=[p("VCEL", "Vericel: cell therapy"), p("AXGN", "Axogen: nerve repair"), p("PGNY", "Progyny: fertility")],
 cat=["Late-Feb earnings", "New product launches"], risk=["Reimbursement changes", "Extended charts"],
 read="SGRY and PGNY are within 2% of highs. AXGN is 18% over the 50-day.", next="Late Feb: GKOS, VCEL, AXGN (est.)"),
dict(n="CONSUMER COMEBACKS", s="Turnarounds that turned", st="Comeback", short="Consumer brands bouncing off lows.",
 what="Consumer names that fell hard and came back: salads, burgers, teen apparel, dating, supplements, crafting and car listings.",
 how=["Cost cuts lift margins", "Short covering", "New products or new owners"],
 solid=[p("SG", "Sweetgreen: +91% in 2026"), p("WEN", "Wendy's: near its high"), p("ANF", "Abercrombie")], spec=[p("BMBL", "Bumble: at its high"), p("BRBR", "BellRing: +137% in 3 months"), p("CRCT", "Cricut: crafting")],
 cat=["Holiday sales updates", "Short covering"], risk=["Comebacks stall", "BRBR still -34% in 2026"],
 read="BMBL is at its high, WEN 1% off. BRBR is 27% over the 50-day.", next="Late Feb: SG, BMBL, WEN earnings (est.)"),
dict(n="INDUSTRIALS + FINTECH", s="Glass, freight, transit, leases", st="Cyclical", short="Small industrial, transport and lending names.",
 what="Small industrial, freight brokerage, transit-software, home-services and lease-to-own names holding breakouts.",
 how=["Building products (TGLS)", "Freight brokerage (RXO)", "Lease-to-own (PRG, UPBD)"],
 solid=[p("TGLS", "Tecnoglass: windows"), p("RXO", "RXO: freight broker"), p("PRG", "PROG: lease-to-own")], spec=[p("VIA", "Via: transit tech"), p("UPBD", "Upbound: lease-to-own"), p("PRCH", "Porch: home insurance")],
 cat=["Rate cuts help housing and lenders", "Freight recovery"], risk=["Credit losses (PRG, UPBD)", "Housing slowdown"],
 read="RXO is 1% from its high. PRG and UPBD are 14% over the 50-day. TGLS -7% in a month.", next="Early Feb: RXO (est.)  |  Late Feb: TGLS (est.)"),
]
EXTRA = {"software-cyber": {"speculative": [("OSPN", "OneSpan"), ("RPD", "Rapid7"), ("APPN", "Appian"), ("AVPT", "AvePoint"), ("GDYN", "Grid Dynamics"), ("EXTR", "Extreme Networks"), ("PUBM", "PubMatic: ads")]},
         "small-cap-biotech": {"speculative": [("CDNA", "CareDx: +327% in 2026"), ("KYMR", "Kymera"), ("ORKA", "Oruka: skin"), ("RLAY", "Relay: cancer"), ("LQDA", "Liquidia: lung")]},
         "medtech-care": {"speculative": [("ARDT", "Ardent Health: hospitals"), ("PRCT", "PROCEPT: surgical robots"), ("HAE", "Haemonetics"), ("CON", "Concentra: work injury care"), ("BBNX", "Beta Bionics: insulin pumps")]},
         "consumer-comebacks": {"speculative": [("HLF", "Herbalife"), ("LIND", "Lindblad: +180% in 2026"), ("CARS", "Cars.com"), ("SMPL", "Simply Good Foods"), ("REAL", "The RealReal")]},
         "industrials-fintech": {"speculative": [("MIR", "Mirion: radiation detection"), ("WD", "Walker & Dunlop"), ("NAVN", "Navan: travel software"), ("YOU", "Clear Secure")]}}
WL_SOL = [("TENB", "Cyber"), ("QLYS", "Cyber"), ("BOX", "Software"), ("XERS", "Biotech"), ("ALKS", "Biotech"), ("RYTM", "Biotech"),
          ("GKOS", "Medtech"), ("SGRY", "Surgery"), ("HNGE", "Digital health"), ("SG", "Restaurants"), ("WEN", "Restaurants"), ("ANF", "Apparel"),
          ("TGLS", "Building products"), ("RXO", "Freight"), ("PRG", "Lease-to-own")]
WL_SPC = [("ATEN", "Networking"), ("BRZE", "Software"), ("AMPL", "Software"), ("KOD", "Biotech"), ("REPL", "Biotech"), ("VRDN", "Biotech"),
          ("VCEL", "Medtech"), ("AXGN", "Medtech"), ("PGNY", "Benefits"), ("BMBL", "Dating"), ("BRBR", "Supplements"), ("CRCT", "Crafting"),
          ("VIA", "Transit tech"), ("UPBD", "Lease-to-own"), ("PRCH", "Home insurance")]
WL_FOOT_SOL = ("Every one is over the 50-day; XERS is 26% over, TENB 25%, ALKS 25%.", "BOX (4%), RXO (4%) and SG (5%) are the least stretched.")
WL_FOOT_SPC = ("ATEN is 43% over the 50-day, BRBR 27%. Stretched.", "BMBL, BRZE and KOD are within 2% above it.")
ETFS = [("IWM", "iShares", "The Russell 2000: 2,000 small caps.", "Core small caps", "NAVY"),
        ("IJR", "iShares", "S&P 600: small caps with profits.", "Quality small", "GREEN"),
        ("IWO", "iShares", "Russell 2000 growth.", "Small growth", "PURP"),
        ("IWN", "iShares", "Russell 2000 value.", "Small value", "GOLD"),
        ("VB", "Vanguard", "Broad US small caps.", "Broad small", "BLUE")]
SHELF = "TNA (3x Russell 2000: trade only, never hold)"
ETF_FOOT = ("IWM is 4% under its 50-day, -8% in 3 months.", "2026: IJR +8% and VB +8% vs IWM +5%.")
CAL_SUB = "What moves small caps, Jan to Mar 2027"
CAL_SECTIONS = [("JANUARY 2027", [("Early Jan", "IWM", "The January effect: small caps often lead early", False), ("Late Jan", "IWM", "Fed decision: small caps feel rates most", False)]),
                ("FEBRUARY 2027", [("Early Feb", "TENB  QLYS  BOX  RXO", "Leaders report", False), ("Late Feb", "GKOS  SG  BMBL  TGLS", "Leaders report", False)]),
                ("MARCH 2027", [("Mid Mar", "IWM", "Fed decision", False)])]
CAL_FOOT = ("Small caps move with rates: the Fed matters more here.", "Leaders this extended usually pause before the next leg.", "Dates estimated from past timing.")
SITE_CAL = [(None, "", "Fed rate decision", "Small caps feel rates most", "event", False, "Late Jan"),
            (None, "TENB", "Tenable", "Security software", "earnings", False, "Early Feb"),
            (None, "RXO", "RXO", "Freight brokerage", "earnings", False, "Early Feb"),
            (None, "GKOS", "Glaukos", "Eye devices", "earnings", False, "Late Feb")]
CAL_NOTE = "Dates estimated from past timing. The list was picked on Jan 1, 2027; the numbers update nightly."
R = {"Short covering": "Short covering"}

NOTE_PRICES = "Prices: Thu Dec 31 close."
WRITTEN, AS_OF = "2027-01-01", "Jan 1"
