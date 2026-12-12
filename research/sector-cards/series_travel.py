from prices_travel import P as PRICES
def p(t, r, b=False): return (t, r, b)
SLUG, TITLE, AFTER, PREFIX = "travel-leisure", "Travel + Leisure", "consumer-internet", "Travel"
MAP_TITLE, SERIES = "TRAVEL + LEISURE", "TRAVEL + LEISURE MAP"
DEK = "7 layers of spending on experiences: airlines, cruises, hotels, online travel, casinos, online betting and live events."
NOTE = ("Hotels, cruises and live events led 2026: MAR and LYV sit at their highs, HLT is 2% off, VIK is +41% YTD. Airlines lagged on "
        "fuel costs, and online betting collapsed (FLUT -67%, DKNG -49% YTD) as prediction markets took sports wagers. "
        "PEJ, the leisure ETF, is 1% from its high.")
STYLES = {"Asset-light": "GREEN", "Capacity": "GOLD", "Fuel-sensitive": "RED", "Regulated": "PURP"}
TONE = {"Asset-light": "gain", "Capacity": "warn", "Fuel-sensitive": "loss", "Regulated": "violet"}
FLAG = ("At or near highs", "GOLD")
FOOT1 = "Hotels, cruises and live events lead: MAR and LYV at highs. Betting crashed: FLUT -67%, DKNG -49%."
FOOT2 = "Spending on experiences beats spending on things."
L = [
dict(n="AIRLINES", s="Seats in the sky", st="Fuel-sensitive", short="US carriers. Fuel and fares decide the year.",
 what="US airlines. Profit swings on jet fuel and fares. The premium cabin and credit card deals carry the big three.",
 how=["Fill seats at the highest fare", "Premium cabins and card partners", "Fuel is the biggest swing cost"],
 solid=[p("DAL", "Delta: premium leader"), p("UAL", "United: long-haul")], spec=[p("LUV", "Southwest: overhaul"), p("AAL", "American: debt-heavy"), p("ALK", "Alaska: owns Hawaiian")],
 cat=["Oil down 11% in a month", "Mid-Jan earnings (DAL opens)"], risk=["Fuel spikes on Hormuz headlines", "Weak economy hits fares"],
 read="DAL is 4% over the 50-day, UAL 6%. AAL and ALK are 2-5% over.", next="Mid-Jan: DAL earnings (est.)  |  Late Jan: UAL, AAL, LUV (est.)"),
dict(n="CRUISES", s="Floating resorts", st="Capacity", hot=True, short="Cruise lines booked months ahead.",
 what="Cruise lines sell trips months ahead, so bookings show demand early. Paying down pandemic debt is the other story.",
 how=["Book trips months in advance", "Onboard spending lifts margins", "Cash flow pays down debt"],
 solid=[p("RCL", "Royal Caribbean: leader"), p("CCL", "Carnival: largest fleet")], spec=[p("VIK", "Viking: river + ocean, +41% YTD"), p("NCLH", "Norwegian")],
 cat=["Wave season (Jan-Mar booking peak)", "Late-Jan earnings (RCL)"], risk=["Fuel costs", "Debt (CCL, NCLH)"],
 read="All four are over the 50-day. VIK is 12% over, RCL 8%.", next="Late Dec: CCL earnings (est.)  |  Late Jan: RCL (est.)"),
dict(n="HOTELS", s="Fees on every room", st="Asset-light", hot=True, short="Hotel brands that franchise, not own.",
 what="Hotel brands that mostly franchise and manage rather than own. They earn fees on every room night, so capital needs are light.",
 how=["Franchise fees on room revenue", "Loyalty programs and co-brand cards", "Little capital tied up in buildings"],
 solid=[p("MAR", "Marriott: at its high"), p("HLT", "Hilton: 2% from high")], spec=[p("H", "Hyatt: luxury"), p("WH", "Wyndham: economy")],
 cat=["Pipeline of new rooms", "Mid-Feb earnings"], risk=["Business travel slowdown", "Room rates flatten"],
 read="MAR and HLT are 4% off highs. Both are +27-35% YTD.", next="Early Feb: HLT (est.)  |  Mid-Feb: MAR, H (est.)"),
dict(n="ONLINE TRAVEL", s="Booking the trip", st="Asset-light", short="Booking sites and home rentals.",
 what="Online travel agents and home rentals. Paid a commission on every booking, with no hotels or planes to own.",
 how=["Commission on every booking", "Ads from hotels and airlines", "AI trip planning is the new front door"],
 solid=[p("BKNG", "Booking: global leader"), p("ABNB", "Airbnb: home rentals")], spec=[p("EXPE", "Expedia"), p("TCOM", "Trip.com: China")],
 cat=["AI trip planners as partners", "Mid-Feb earnings"], risk=["AI agents book direct", "BKNG -30% YTD"],
 read="ABNB is 8% over the 50-day. BKNG sits on it and is -27% YTD.", next="Late Feb: BKNG, ABNB, EXPE earnings (est.)"),
dict(n="CASINOS", s="Las Vegas and Macau", st="Regulated", short="Casino resorts in Las Vegas and Macau.",
 what="Casino resorts. Las Vegas runs on conventions and tourism; Macau runs on Chinese visitors.",
 how=["Gaming wins plus rooms and shows", "Macau visits drive LVS and WYNN", "Licenses limit new competition"],
 solid=[p("LVS", "Las Vegas Sands: Macau + Singapore"), p("CZR", "Caesars: Las Vegas + regional")], spec=[p("WYNN", "Wynn: Macau + UAE resort"), p("MGM", "MGM Resorts")],
 cat=["Monthly Macau revenue (1st of month)", "Wynn's UAE resort opening"], risk=["China's economy", "Las Vegas visits slowing"],
 read="CZR is 5% from its high. LVS is -42% YTD and sits on the 50-day.", next="Jan 1: December Macau revenue  |  Late Jan: LVS earnings (est.)"),
dict(n="ONLINE BETTING", s="Sports betting apps", st="Regulated", short="Sportsbooks and online casinos.",
 what="Sports betting and online casino apps. Prediction markets now offer sports contracts across all 50 states, which hit the sportsbooks hard.",
 how=["Keep a cut of every wager", "Online casino has higher margins", "State taxes take a big share"],
 solid=[p("FLUT", "Flutter: FanDuel")], spec=[p("DKNG", "DraftKings"), p("PENN", "Penn: regional casinos"), p("RSI", "Rush Street")],
 cat=["New states legalizing", "Mid-Feb earnings"], risk=["Prediction markets take share", "Higher state taxes"],
 read="Worst layer: FLUT is -69% YTD, DKNG -52%. Both are 11-13% under the 50-day.", next="Mid-Feb: DKNG, FLUT earnings (est.)"),
dict(n="LIVE EVENTS", s="Tickets and fights", st="Asset-light", hot=True, short="Concerts, sports and entertainment.",
 what="Concert promoters and sports entertainment. People keep paying for live experiences, and media rights add steady income.",
 how=["Ticket fees on every show", "Sponsors and media rights", "Owning the venue and the event"],
 solid=[p("LYV", "Live Nation: concerts + Ticketmaster")], spec=[p("TKO", "TKO: UFC + WWE")],
 cat=["2027 tour announcements", "Late-Feb earnings"], risk=["DOJ case vs Ticketmaster", "Consumer slowdown"],
 read="LYV is 1% from its high, +38% YTD. TKO is 14% over the 50-day.", next="Late Feb: LYV, TKO earnings (est.)"),
]
EXTRA = {"airlines": {"speculative": [("JBLU", "JetBlue: -28% YTD")]}}
WL_SOL = [("DAL", "Airline"), ("UAL", "Airline"), ("RCL", "Cruise"), ("CCL", "Cruise"), ("MAR", "Hotels"), ("HLT", "Hotels"),
          ("BKNG", "Online travel"), ("ABNB", "Home rentals"), ("LVS", "Casino"), ("CZR", "Casino"), ("FLUT", "Betting"), ("LYV", "Live events")]
WL_SPC = [("LUV", "Airline"), ("AAL", "Airline"), ("ALK", "Airline"), ("JBLU", "Airline"), ("VIK", "Cruise"), ("NCLH", "Cruise"),
          ("H", "Hotels"), ("WH", "Hotels"), ("EXPE", "Online travel"), ("TCOM", "Online travel"), ("WYNN", "Casino"), ("MGM", "Casino"),
          ("DKNG", "Betting"), ("PENN", "Regional casinos"), ("RSI", "Betting"), ("TKO", "Live events")]
WL_FOOT_SOL = ("MAR, HLT and LYV are at or near highs. RCL is 8% over the 50-day.", "Airlines recovered: DAL is 4% over, UAL 6%. FLUT is 11% under.")
WL_FOOT_SPC = ("TKO is 14% over the 50-day, VIK and PENN 12%. Extended.", "RSI is 11% under. DKNG is -52% YTD.")
ETFS = [("PEJ", "Invesco", "Leisure: hotels, cruises, events.", "Core leisure", "NAVY"),
        ("JETS", "US Global", "Airlines plus airports and makers.", "Airlines", "GOLD"),
        ("BETZ", "Roundhill", "Sports betting and online casinos.", "Betting", "RED"),
        ("XLY", "SPDR", "Consumer discretionary, AMZN and TSLA heavy.", "Broad consumer", "BLUE"),
        ("FDN", "First Trust", "Internet, incl. BKNG and ABNB.", "Online travel", "GREEN")]
SHELF = "Leveraged travel ETFs: trade only, never hold"
ETF_FOOT = ("PEJ is 1% from its high and 5% over its 50-day.", "JETS is +4% YTD. BETZ is -26% YTD.")
CAL_SUB = "Bookings, Macau and earnings, Dec 2026 to Feb 2027"
CAL_SECTIONS = [("THIS MONTH", [("Late Dec", "CCL", "Earnings: 2027 bookings", False)]),
                ("JANUARY 2027", [("Jan 1", "LVS  WYNN  MGM", "December Macau gaming revenue", False), ("Jan-Mar", "RCL  CCL  NCLH", "Wave season: booking peak", False),
                                  ("Mid-Jan", "DAL", "Opens airline earnings", False), ("Late Jan", "UAL  AAL  LUV", "Airline earnings", False),
                                  ("Late Jan", "RCL  LVS", "Cruise and casino earnings", False)]),
                ("FEBRUARY 2027", [("Early Feb", "HLT", "Hotel earnings", False), ("Mid-Feb", "MAR  H  DKNG  FLUT", "Hotels and betting", False),
                                   ("Late Feb", "BKNG  ABNB  EXPE", "Online travel", False), ("Late Feb", "LYV  TKO", "Live events", False)])]
CAL_FOOT = ("Bookings lead: cruise wave season tells you about all of 2027.", "Oil moves airlines more than anything else.", "All dates estimated from past timing.")
SITE_CAL = [(None, "CCL", "Carnival", "2027 bookings", "earnings", False, "Late Dec"),
            (None, "LVS", "December Macau gaming revenue", "Monthly casino read", "data", False, "Jan 1"),
            (None, "DAL", "Delta", "Opens airline earnings", "earnings", False, "Mid-Jan"),
            (None, "UAL", "United", "Fares and fuel", "earnings", False, "Late Jan"),
            (None, "RCL", "Royal Caribbean", "Wave season bookings", "earnings", False, "Late Jan"),
            (None, "HLT", "Hilton", "Room revenue", "earnings", False, "Early Feb"),
            (None, "MAR", "Marriott", "Room revenue", "earnings", False, "Mid-Feb"),
            (None, "DKNG", "DraftKings", "Handle vs prediction markets", "earnings", False, "Mid-Feb"),
            (None, "BKNG", "Booking", "Room nights", "earnings", False, "Late Feb"),
            (None, "ABNB", "Airbnb", "Nights booked", "earnings", False, "Late Feb"),
            (None, "LYV", "Live Nation", "2027 tour pipeline", "earnings", False, "Late Feb")]
CAL_NOTE = "All dates estimated from past timing."
R = {"Cruise lines sell trips": "Cruise lines book trips"}

NOTE_PRICES = "Prices: Tue Dec 8 close."
