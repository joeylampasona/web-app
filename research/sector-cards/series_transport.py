from prices_transport import P as PRICES
def p(t, r, b=False): return (t, r, b)
SLUG, TITLE, AFTER, PREFIX = "transportation", "Transportation + Shipping", "healthcare-services", "Transport"
MAP_TITLE, SERIES = "TRANSPORTATION", "TRANSPORTATION MAP"
DEK = "6 layers of moving goods: railroads, trucking, parcel and logistics, container shipping, oil tankers, and dry bulk and gas carriers."
NOTE = ("Tankers had the year: FRO +143% YTD, INSW +127%, DHT and TRMD +88%, as the war and Hormuz disruption stretched oil routes. "
        "Railroads are the steady layer, all five sitting 1-2% over their 50-day. Trucking is still waiting on a freight recovery: "
        "WERN and HUBG fell 35-43% in three months. Logistics names RXO and EXPD sit within 2% of highs.")
STYLES = {"Steady": "GREEN", "Freight cycle": "GOLD", "Rate-driven": "PURP", "Asset-light": "NAVY"}
TONE = {"Steady": "gain", "Freight cycle": "warn", "Rate-driven": "violet", "Asset-light": "brand"}
FLAG = ("Near highs", "GOLD")
FOOT1 = "Tankers led 2026 (FRO +143%). Rails steady. Trucking waits: WERN, HUBG -35 to -43% in 3 months."
FOOT2 = "Rate-driven = moves with daily shipping rates  |  Freight cycle = moves with volumes"
L = [
dict(n="RAILROADS", s="The steel highways", st="Steady", short="North America's freight railroads.",
 what="The big freight railroads. A duopoly in each region with pricing power; volumes follow industrial output and imports.",
 how=["Paid per carload and container", "Price increases above inflation", "Merger reshapes the US map (UNP + NSC)"],
 solid=[p("UNP", "Union Pacific: merging with NSC"), p("CSX", "CSX: +40% YTD"), p("CP", "CPKC: US-Canada-Mexico")], spec=[p("NSC", "Norfolk Southern"), p("CNI", "Canadian National")],
 cat=["UNP-NSC merger review", "Mid-Jan earnings"], risk=["Weak industrial volumes", "Merger blocked or delayed"],
 read="All five sit 3-4% under the 50-day and within 11% of highs.", next="Mid-Jan: CSX (est.)  |  Late Jan: UNP, NSC, CP, CNI (est.)"),
dict(n="TRUCKING", s="LTL and truckload", st="Freight cycle", short="Less-than-truckload and truckload carriers.",
 what="LTL carriers move many small shipments through terminal networks; truckload carriers move full trailers. Both wait on a freight upturn.",
 how=["LTL prices per shipment and weight", "Truckload paid per mile", "Pricing lifts when capacity leaves"],
 solid=[p("ODFL", "Old Dominion: LTL leader"), p("XPO", "XPO: LTL, +47% YTD"), p("JBHT", "J.B. Hunt: intermodal")], spec=[p("SAIA", "Saia: LTL"), p("KNX", "Knight-Swift: truckload"), p("WERN", "Werner: -35% in 3 months")],
 cat=["Freight recovery", "Mid-Jan earnings (JBHT)"], risk=["Freight recession drags on", "Fuel spikes"],
 read="XPO sits on the 50-day. ODFL and SAIA are 4-6% under, both 33-37% off highs.", next="Mid-Jan: JBHT (est.)  |  Early Feb: ODFL, XPO, SAIA (est.)"),
dict(n="PARCEL + LOGISTICS", s="Boxes and brokers", st="Asset-light", hot=True, short="Parcel carriers, freight brokers and forwarders.",
 what="Parcel networks plus the brokers and forwarders that arrange freight without owning trucks or ships.",
 how=["Parcel rates and surcharges (UPS, FDX)", "Brokers earn the spread on loads", "Forwarders book air and ocean space"],
 solid=[p("UPS", "UPS"), p("FDX", "FedEx: parcel + freight"), p("EXPD", "Expeditors: 2% from high")], spec=[p("CHRW", "C.H. Robinson"), p("RXO", "RXO: +132% YTD"), p("GXO", "GXO: warehouses")],
 cat=["FDX earnings mid-Dec (est.)", "Peak season volumes"], risk=["Tariffs cut trade volumes", "UPS cutting Amazon volume"],
 read="EXPD and RXO are within 5% of highs. UPS is 2% over the 50-day, GXO 5%.", next="Mid-Dec: FDX (est.)  |  Late Jan: UPS, CHRW (est.)"),
dict(n="CONTAINER SHIPPING", s="Boxes on boats", st="Rate-driven", hot=True, short="Container lines and marine services.",
 what="Container shipping lines and marine logistics. Profits swing with spot container rates, which jump when routes are disrupted.",
 how=["Spot and contract container rates", "Longer routes soak up ships", "Big payouts in good years (ZIM)"],
 solid=[p("MATX", "Matson: Pacific + Hawaii")], spec=[p("ZIM", "ZIM: at its high"), p("KEX", "Kirby: barges")],
 cat=["Red Sea and Hormuz route changes", "Container rate indexes (weekly)"], risk=["New ships flood capacity", "Rates fall when routes reopen"],
 read="ZIM is at its high, 9% over the 50-day. MATX is 9% under.", next="Weekly: container rate indexes  |  Mid-Mar: ZIM (est.)"),
dict(n="OIL TANKERS", s="Crude and products by sea", st="Rate-driven", hot=True, short="Crude and product tankers.",
 what="Ships that carry crude oil and refined fuel. Disrupted routes make voyages longer, which ties up ships and lifts day rates.",
 how=["Day rates for each voyage", "Longer routes lift demand for ships", "Most pay out much of their cash"],
 solid=[p("FRO", "Frontline: +143% YTD"), p("INSW", "International Seaways"), p("DHT", "DHT: VLCCs")], spec=[p("STNG", "Scorpio: product tankers"), p("TNK", "Teekay Tankers"), p("TRMD", "TORM")],
 cat=["Hormuz and sanctions headlines", "Early-Feb earnings"], risk=["Peace or a reopened route cuts rates", "Oil demand slows"],
 read="Up 57-125% YTD. Five of six sit 1-3% under the 50-day, 15-20% off highs.", next="Early Feb: STNG, INSW (est.)  |  Late Feb: FRO, DHT (est.)"),
dict(n="DRY BULK + GAS SHIPS", s="Iron ore, grain, LNG", st="Rate-driven", short="Dry bulk and LNG carriers.",
 what="Ships carrying iron ore, coal and grain, plus LNG carriers. Rates follow China's steel output and gas trade.",
 how=["Day rates per voyage", "China's iron ore imports drive bulk", "LNG ships on long charters"],
 solid=[p("SBLK", "Star Bulk")], spec=[p("GNK", "Genco"), p("FLNG", "Flex LNG")],
 cat=["China steel output", "New LNG export plants"], risk=["Weak China demand", "FLNG 14% under the 50-day"],
 read="SBLK sits on the 50-day, +44% YTD. FLNG is 17% under.", next="Mid-Feb: SBLK, GNK earnings (est.)"),
]
EXTRA = {"trucking": {"speculative": [("ARCB", "ArcBest: LTL"), ("HUBG", "Hub Group: intermodal")]},
         "parcel-logistics": {"speculative": [("LSTR", "Landstar: trucking network"), ("R", "Ryder: fleet leasing")]}}
WL_SOL = [("UNP", "Railroad"), ("CSX", "Railroad"), ("CP", "Railroad"), ("ODFL", "LTL"), ("XPO", "LTL"), ("JBHT", "Intermodal"), ("UPS", "Parcel"),
          ("FDX", "Parcel"), ("EXPD", "Forwarder"), ("MATX", "Container"), ("FRO", "Tanker"), ("INSW", "Tanker"), ("DHT", "Tanker"), ("SBLK", "Dry bulk")]
WL_SPC = [("NSC", "Railroad"), ("CNI", "Railroad"), ("SAIA", "LTL"), ("KNX", "Truckload"), ("WERN", "Truckload"), ("HUBG", "Intermodal"),
          ("CHRW", "Broker"), ("RXO", "Broker"), ("GXO", "Warehouses"), ("ZIM", "Container"), ("KEX", "Barges"), ("STNG", "Tanker"),
          ("TNK", "Tanker"), ("TRMD", "Tanker"), ("GNK", "Dry bulk"), ("FLNG", "LNG ships")]
WL_FOOT_SOL = ("UPS is 2% over the 50-day, EXPD 1%. Rails sit 3-4% under it.", "ODFL is 4% under, MATX 9%. Tankers sit 1-3% under after a big year.")
WL_FOOT_SPC = ("ZIM is 9% over the 50-day and at its high. GXO is 5% over.", "FLNG is 17% under, HUBG 16%, WERN 6%.")
ETFS = [("IYT", "iShares", "US transports: UNP, UBER, UPS, FDX.", "Core transports", "NAVY"),
        ("XTN", "SPDR", "Equal-weight transportation.", "Breadth", "GOLD"),
        ("BOAT", "SonicShares", "Global shipping companies.", "Shipping", "PURP"),
        ("JETS", "US Global", "Airlines (see Travel + Leisure).", "Airlines", "RED"),
        ("XLI", "SPDR", "Industrials, incl. rails and parcel.", "Broad industrials", "GREEN")]
SHELF = "Leveraged transport ETFs: trade only, never hold"
ETF_FOOT = ("BOAT is +53% YTD. IYT is +5% and 4% under its 50-day.", "Shipping did the work this year, not trucks.")
CAL_SUB = "Freight data and earnings, Dec 2026 to Feb 2027"
CAL_SECTIONS = [("THIS MONTH", [("Mid-Dec", "FDX", "Peak season read", False), ("Weekly", "ZIM  MATX", "Container rate indexes", False)]),
                ("JANUARY 2027", [("Mid-Jan", "JBHT  CSX", "Opens transport earnings", False), ("Late Jan", "UNP  NSC  CP  CNI", "Railroads", False),
                                  ("Late Jan", "UPS  CHRW  KNX", "Parcel, brokers, truckload", False)]),
                ("FEBRUARY 2027", [("Early Feb", "ODFL  XPO  SAIA", "LTL", False), ("Early Feb", "STNG  INSW", "Tankers", False),
                                   ("Late Feb", "FRO  DHT  SBLK", "Tankers and bulk", False)])]
CAL_FOOT = ("JBHT in mid-January is the first read on freight.", "Tankers trade on headlines from the Gulf, not earnings.", "All dates estimated from past timing.")
SITE_CAL = [(None, "FDX", "FedEx", "Peak season read", "earnings", False, "Mid-Dec"),
            (None, "JBHT", "J.B. Hunt", "Opens transport earnings", "earnings", False, "Mid-Jan"),
            (None, "UNP", "Union Pacific", "Volumes and the NSC deal", "earnings", False, "Late Jan"),
            (None, "UPS", "UPS", "Parcel volumes", "earnings", False, "Late Jan"),
            (None, "ODFL", "Old Dominion", "LTL tonnage", "earnings", False, "Early Feb"),
            (None, "FRO", "Frontline", "Tanker rates", "earnings", False, "Late Feb")]
CAL_NOTE = "All dates estimated from past timing."
R = {}

NOTE_PRICES = "Prices: Tue Dec 8 close."
