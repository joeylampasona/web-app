from prices_reits import P as PRICES
def p(t, r, b=False): return (t, r, b)
SLUG, TITLE, AFTER, PREFIX = "reits", "REITs + Real Estate", "small-cap-leaders", "REITs"
MAP_TITLE, SERIES = "REITs", "REIT MAP"
DEK = "9 layers of real estate investment trusts: data centers, towers, industrial, apartments and homes, retail, healthcare, self-storage, office and life science, and gaming and hotels."
NOTE = ("REITs as a group sat about 3% over their 50-day (VNQ +9% YTD). The leaders were the plainest properties: self-storage "
        "(PSA, EXR within 3% of highs), senior housing (WELL +37% YTD, 2% from its high) and hotels (HST +47%). Data centers lagged "
        "with the November AI chip rout (DLR, IRM 5% under the 50-day), and life-science offices kept falling (ARE -35% from its high). "
        "The Dividend Stocks series has the income view of the same names.")
STYLES = {"Growth": "GREEN", "Steady": "NAVY", "Rate-sensitive": "GOLD", "Broken": "RED"}
TONE = {"Growth": "gain", "Steady": "brand", "Rate-sensitive": "warn", "Broken": "loss"}
FLAG = ("Within 3% of highs", "GOLD")
FOOT1 = "Storage, senior housing and hotels lead (PSA, WELL, HST near highs). Data centers and life-science offices lag."
FOOT2 = "REITs pay out 90% of income and move with bond yields."
L = [
dict(n="DATA CENTERS", s="Space and power for servers", st="Growth", short="Owners of the buildings AI runs in.",
 what="Owners of data center buildings, leased to cloud and AI tenants. Power is the scarce part; leases run 10+ years.",
 how=["Long leases to cloud and AI tenants", "Charge for space, power and connections", "Build new campuses with partners"],
 solid=[p("EQIX", "Equinix: interconnection"), p("DLR", "Digital Realty: hyperscale")], spec=[p("IRM", "Iron Mountain: storage + data centers")],
 none_note=None, cat=["AI leasing announcements", "Mid-Feb earnings"], risk=["AI spending pullback", "Power and build costs"],
 read="DLR and IRM are 5% under the 50-day after the AI chip rout. EQIX is 2% under.", next="Mid-Feb: EQIX, DLR earnings (est.)"),
dict(n="TOWERS", s="Rent from every carrier", st="Steady", short="Cell tower owners.",
 what="Owners of cell towers. Wireless carriers rent space on each tower under long contracts with built-in raises.",
 how=["Multi-tenant towers, long leases", "Rent escalators every year", "5G upgrades add equipment"],
 solid=[p("AMT", "American Tower"), p("CCI", "Crown Castle")], spec=[p("SBAC", "SBA Communications")],
 cat=["Carrier network spending", "Late-Feb earnings"], risk=["Carrier mergers cut tenants", "Higher rates"],
 read="AMT and CCI are 3-4% over the 50-day. SBAC sits on it, 20% off its high.", next="Late Feb: AMT, CCI, SBAC earnings (est.)"),
dict(n="INDUSTRIAL", s="Warehouses", st="Rate-sensitive", short="Warehouse and logistics landlords.",
 what="Warehouses near ports and cities. Rents rose for years; new supply and slower trade cooled them.",
 how=["Leases to retailers and shippers", "Rents reset higher on renewal", "Develop new buildings"],
 solid=[p("PLD", "Prologis: largest"), p("EGP", "EastGroup: Sunbelt")], spec=[p("REXR", "Rexford: LA"), p("STAG", "STAG"), p("FR", "First Industrial")],
 cat=["Rents stabilizing", "Mid-Jan earnings (PLD)"], risk=["Tariffs slow trade", "New supply"],
 read="PLD, EGP and STAG sit on the 50-day. FR is 21% off its high.", next="Mid-Jan: PLD earnings (est.)  |  Early Feb: EGP, REXR (est.)"),
dict(n="APARTMENTS + HOMES", s="Rent checks from renters", st="Steady", short="Apartment and single-family rental owners.",
 what="Owners of apartments and single-family rental homes. Sunbelt supply pushed rents down; coastal markets held up.",
 how=["Monthly rents, leases renew yearly", "Sunbelt vs coastal markets", "Single-family rentals (INVH, AMH)"],
 solid=[p("ESS", "Essex: West Coast"), p("UDR", "UDR"), p("MAA", "Mid-America: Sunbelt")], spec=[p("INVH", "Invitation Homes"), p("AMH", "American Homes 4 Rent"), p("CPT", "Camden: Sunbelt")],
 cat=["Sunbelt supply fading", "Early-Feb earnings"], risk=["Rent growth stays flat", "MAA -16% YTD"],
 read="AMH is 5% over the 50-day, UDR 4%. MAA and CPT sit just under it.", next="Early Feb: ESS, UDR, MAA, INVH (est.)"),
dict(n="RETAIL", s="Malls and shopping centers", st="Steady", short="Malls, shopping centers and net-lease stores.",
 what="Malls, grocery-anchored centers and single-tenant stores on long net leases. Store closings slowed and the best malls are full.",
 how=["Rents plus a share of tenant sales (SPG)", "Net leases: tenant pays costs (O, ADC)", "Grocery anchors bring traffic"],
 solid=[p("SPG", "Simon: top malls"), p("O", "Realty Income: monthly"), p("KIM", "Kimco: +25% YTD")], spec=[p("REG", "Regency"), p("FRT", "Federal Realty"), p("ADC", "Agree: monthly")],
 cat=["Holiday traffic", "Mid-Feb earnings"], risk=["Retailer bankruptcies", "Higher rates (net lease)"],
 read="SPG is 3% from its high, 6% over the 50-day. ADC is 6% over, KIM 4%.", next="Early Feb: SPG (est.)  |  Mid-Feb: O, KIM (est.)"),
dict(n="HEALTHCARE", s="Senior housing and clinics", st="Growth", hot=True, short="Senior housing, medical offices, nursing homes.",
 what="Senior housing, medical offices and nursing homes. An aging population is filling senior housing faster than it is built.",
 how=["Senior housing run for a share of income", "Medical office leases", "Nursing-home leases (OHI)"],
 solid=[p("WELL", "Welltower: 2% from high"), p("VTR", "Ventas")], spec=[p("OHI", "Omega: nursing homes"), p("DOC", "Healthpeak"), p("CTRE", "CareTrust")],
 cat=["Senior housing occupancy", "Mid-Feb earnings"], risk=["Medicaid cuts (OHI)", "Labor costs"],
 read="WELL is 2% from its high, +37% YTD. All five sit over the 50-day.", next="Mid-Feb: WELL, VTR earnings (est.)"),
dict(n="SELF-STORAGE", s="Boxes for your stuff", st="Steady", hot=True, short="Self-storage owners.",
 what="Self-storage facilities. Month-to-month rents, low costs and little new supply.",
 how=["Monthly rents, raised often", "Low upkeep costs", "Roll up small operators"],
 solid=[p("PSA", "Public Storage"), p("EXR", "Extra Space")], spec=[p("CUBE", "CubeSmart")],
 cat=["Housing turnover lifts demand", "Late-Feb earnings"], risk=["New supply", "Weak home sales"],
 read="PSA and EXR are within 3% of highs, 7-8% over the 50-day. CUBE is 6% over.", next="Late Feb: PSA, EXR, CUBE (est.)"),
dict(n="OFFICE + LIFE SCIENCE", s="Towers and labs", st="Broken", short="Office towers and lab buildings.",
 what="Office towers and life-science labs. Trophy towers in New York are filling up; labs face a glut after a building boom.",
 how=["Long office leases", "Trophy buildings win tenants", "Labs leased to biotechs"],
 solid=[p("BXP", "BXP: trophy offices"), p("VNO", "Vornado: Manhattan")], spec=[p("SLG", "SL Green: Manhattan"), p("ARE", "Alexandria: labs"), p("KRC", "Kilroy: West Coast")],
 cat=["Return-to-office leasing", "Late-Jan earnings"], risk=["Lab glut (ARE)", "Debt maturities"],
 read="VNO is 2% over the 50-day. ARE is 9% under and 35% off its high.", next="Late Jan: BXP, ARE (est.)  |  Mid-Feb: VNO, SLG (est.)"),
dict(n="GAMING + HOTELS", s="Casinos and resorts", st="Rate-sensitive", short="Casino landlords and hotel owners.",
 what="Landlords of casinos on long triple-net leases, plus hotel owners whose income moves with room rates.",
 how=["Casino leases with yearly escalators", "Hotels earn nightly room rates", "Tenants pay the building costs"],
 solid=[p("VICI", "VICI: Caesars Palace landlord"), p("GLPI", "Gaming and Leisure")], spec=[p("HST", "Host Hotels: +47% YTD")],
 cat=["New casino deals", "Late-Feb earnings"], risk=["Tenant credit (casinos)", "GLPI 5% under the 50-day"],
 read="HST is 1% from its high. GLPI is 5% under the 50-day, VICI 20% off its high.", next="Late Feb: VICI, GLPI, HST earnings (est.)"),
]
EXTRA = {"industrial": {"speculative": [("COLD", "Americold: cold storage")]}, "retail": {"speculative": [("NNN", "NNN REIT: net lease"), ("WPC", "W. P. Carey: net lease")]}}
WL_SOL = [("EQIX", "Data centers"), ("DLR", "Data centers"), ("AMT", "Towers"), ("CCI", "Towers"), ("PLD", "Industrial"), ("EGP", "Industrial"),
          ("ESS", "Apartments"), ("UDR", "Apartments"), ("MAA", "Apartments"), ("SPG", "Malls"), ("O", "Net lease"), ("KIM", "Shopping centers"),
          ("WELL", "Senior housing"), ("VTR", "Healthcare"), ("PSA", "Storage"), ("EXR", "Storage"), ("BXP", "Office"), ("VICI", "Casinos")]
WL_SPC = [("IRM", "Data centers"), ("SBAC", "Towers"), ("REXR", "Industrial"), ("FR", "Industrial"), ("INVH", "Single-family"), ("AMH", "Single-family"),
          ("CPT", "Apartments"), ("ADC", "Net lease"), ("OHI", "Nursing homes"), ("DOC", "Healthcare"), ("CUBE", "Storage"), ("SLG", "Office"),
          ("ARE", "Labs"), ("KRC", "Office"), ("GLPI", "Casinos"), ("HST", "Hotels")]
WL_FOOT_SOL = ("Storage and healthcare lead: EXR 8% over the 50-day, PSA 7%, WELL 7%.", "DLR is 5% under. Data centers lost their bid with the AI chip rout.")
WL_FOOT_SPC = ("HST is 6% over the 50-day and 1% from its high. ADC 6%.", "ARE is 9% under, IRM and GLPI 5%.")
ETFS = [("VNQ", "Vanguard", "Broad US REITs.", "Core REITs", "NAVY"),
        ("XLRE", "SPDR", "S&P 500 real estate: PLD, AMT, WELL, EQIX.", "Large REITs", "GOLD"),
        ("SCHH", "Schwab", "Broad REITs, low cost.", "Low cost", "GREEN"),
        ("REZ", "iShares", "Residential, healthcare and storage REITs.", "Homes + health", "PURP"),
        ("SRVR", "Pacer", "Data center and tower REITs.", "Digital", "BLUE")]
SHELF = "Leveraged REIT ETFs: trade only, never hold"
ETF_FOOT = ("REZ is 4% from its high, +16% YTD. VNQ is +9%.", "SRVR (data centers + towers) is -7% YTD and under its 50-day.")
CAL_SUB = "Rates and earnings, Dec 2026 to Feb 2027"
CAL_SECTIONS = [("THIS MONTH", [("Wed Dec 9", "VNQ", "Fed decision: REITs move with rates", True)]),
                ("JANUARY 2027", [("Mid-Jan", "PLD", "Opens REIT earnings", False), ("Late Jan", "BXP  ARE", "Office and labs", False)]),
                ("FEBRUARY 2027", [("Early Feb", "SPG  ESS  UDR  MAA", "Malls and apartments", False), ("Mid-Feb", "EQIX  DLR  WELL  O", "Data centers, health, net lease", False),
                                   ("Late Feb", "AMT  CCI  PSA  VICI", "Towers, storage, casinos", False)])]
CAL_FOOT = ("The 10-year yield moves REITs more than any one report.", "PLD in mid-January is the first read on rents.", "Earnings dates estimated from past timing.")
SITE_CAL = [("2026-12-09", "", "Fed rate decision", "REITs move with rates", "event", True, None),
            (None, "PLD", "Prologis", "Opens REIT earnings", "earnings", False, "Mid-Jan"),
            (None, "SPG", "Simon Property", "Mall traffic", "earnings", False, "Early Feb"),
            (None, "EQIX", "Equinix", "Data center leasing", "earnings", False, "Mid-Feb"),
            (None, "WELL", "Welltower", "Senior housing", "earnings", False, "Mid-Feb"),
            (None, "AMT", "American Tower", "Carrier leasing", "earnings", False, "Late Feb")]
CAL_NOTE = "Earnings dates estimated from past timing."
R = {}

NOTE_PRICES = "Prices: Tue Dec 8 close."
