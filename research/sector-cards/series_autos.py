from prices_autos import P as PRICES
def p(t, r, b=False): return (t, r, b)
SLUG, TITLE, AFTER, PREFIX = "autos-evs", "Autos, EVs + Robotaxi", "media-gaming", "Autos"
MAP_TITLE, SERIES = "AUTOS + EVs", "AUTOS + EVs MAP"
DEK = "7 layers of the car business: automakers, EV makers, luxury and powersports, parts suppliers, aftermarket parts, dealers, and robotaxi."
NOTE = ("A rough year for anything EV or autonomous: LCID -78% YTD, PONY -80%, QS -73%, WRD -65%, MBLY -60%, RIVN -40%, TSLA -21%. "
        "The steady corner was the old guard and the dealers: GM, HMC, PAG and ALSN are up, and AZO and ORLY sit near flat. "
        "China's EV makers (NIO, XPEV, LI) are in China + EM ADRs.")
STYLES = {"Cyclical": "GOLD", "Growth bet": "PURP", "Steady": "GREEN", "Broken": "RED"}
TONE = {"Cyclical": "warn", "Growth bet": "violet", "Steady": "gain", "Broken": "loss"}
FLAG = ("Holding the 50-day", "GOLD")
FOOT1 = "EV and robotaxi names collapsed: LCID -78%, PONY -80%, MBLY -60% YTD. GM, HMC and PAG held up."
FOOT2 = "Repairs and service hold up when car demand slows."
L = [
dict(n="AUTOMAKERS", s="Gas, hybrid and EV", st="Cyclical", hot=True, short="The big carmakers.",
 what="Global carmakers. Trucks and hybrids pay the bills; EV plans were scaled back after the US tax credit ended.",
 how=["Profit on trucks and SUVs", "Hybrids bridge to EVs", "Finance arms lend to drivers"],
 solid=[p("GM", "GM: trucks + Cruise exit"), p("TM", "Toyota: hybrid leader"), p("HMC", "Honda: +16% YTD")], spec=[p("F", "Ford: trucks + EV losses"), p("STLA", "Stellantis: -71% YTD")],
 cat=["Late-Jan earnings and 2027 guides", "Tariff relief"], risk=["Tariffs on parts and imports", "STLA in a turnaround"],
 read="GM, TM and HMC hold the 50-day. STLA is 21% under it and -71% YTD.", next="Late Jan: GM, F earnings (est.)  |  Early Feb: TM, HMC (est.)"),
dict(n="EV MAKERS", s="Battery-only", st="Growth bet", short="Pure EV makers.",
 what="Companies that build only EVs. They need volume to reach profit, and US demand slowed after the tax credit ended.",
 how=["EV sales and software", "Regulatory credits sold to others", "Cash raises until profitable"],
 solid=[p("TSLA", "Tesla: EVs + robotaxi + robots")], spec=[p("RIVN", "Rivian: R2 launch"), p("LCID", "Lucid: -78% YTD")],
 cat=["Tesla Q4 deliveries (Jan 2)", "Rivian R2 launch"], risk=["No US tax credit", "LCID cash burn"],
 read="TSLA is 5% under the 50-day and -21% YTD. LCID is 27% under.", next="Jan 2: TSLA Q4 deliveries (est.)  |  Late Jan: TSLA earnings (est.)"),
dict(n="LUXURY + POWERSPORTS", s="Toys for adults", st="Steady", short="Supercars, motorcycles and RVs.",
 what="Luxury cars and leisure vehicles. Ferrari's wait lists make it steady; RVs and bikes swing with rates and confidence.",
 how=["Pricing power on scarce cars (RACE)", "Financing drives RV and bike sales", "Parts and gear add margin"],
 solid=[p("RACE", "Ferrari: wait lists"), p("HOG", "Harley: +56% YTD")], spec=[p("THO", "Thor: RVs"), p("WGO", "Winnebago: RVs")],
 cat=["Rate cuts help RV financing", "Early-Feb earnings (RACE)"], risk=["RV demand slump", "THO -34% YTD"],
 read="RACE and HOG are over the 50-day. THO is 7% under, -34% YTD.", next="Early Feb: RACE, HOG (est.)  |  Early Mar: THO (est.)"),
dict(n="PARTS SUPPLIERS", s="What goes into the car", st="Cyclical", short="Suppliers of parts to carmakers.",
 what="Companies that make seats, electronics, safety systems and drivetrains for carmakers. They live on production volumes.",
 how=["Contracts tied to car models", "More electronics per car", "Price pass-through lags costs"],
 solid=[p("MGA", "Magna: contract maker"), p("ALV", "Autoliv: airbags"), p("APTV", "Aptiv: electronics")], spec=[p("BWA", "BorgWarner: drivetrains"), p("LEA", "Lear: seats"), p("VC", "Visteon: cockpit tech")],
 cat=["2027 production schedules", "Late-Jan earnings"], risk=["Carmakers cut output", "Tariffs on parts"],
 read="ALV holds the 50-day, MGA sits near it. APTV and LEA are 11% under.", next="Late Jan: ALV (est.)  |  Early Feb: APTV, LEA, BWA (est.)"),
dict(n="AFTERMARKET PARTS", s="Fixing older cars", st="Steady", short="Parts stores for repairs.",
 what="Auto parts retailers. The average car keeps getting older, so repairs grow no matter how new-car sales go.",
 how=["Parts to repair shops and DIYers", "Older cars need more repairs", "Steady share repurchases"],
 solid=[p("AZO", "AutoZone"), p("ORLY", "O'Reilly")], spec=[p("AAP", "Advance Auto: turnaround"), p("LKQ", "LKQ: salvage parts")],
 cat=["Aging car fleet", "Tariffs raise new-car prices"], risk=["Shrinking margins on imports", "AAP turnaround slips"],
 read="ORLY sits on the 50-day, AZO 2% under. AAP is 7% under.", next="Early Feb: ORLY (est.)  |  Early Mar: AZO (est.)"),
dict(n="DEALERS + USED CARS", s="Where cars get sold", st="Cyclical", hot=True, short="New and used car dealers.",
 what="Dealer groups and used-car retailers. Service bays and financing carry the profit when car sales slow.",
 how=["Margin on new and used cars", "Service and parts are steady", "Finance and insurance fees"],
 solid=[p("PAG", "Penske: +34% YTD"), p("AN", "AutoNation"), p("KMX", "CarMax: used cars")], spec=[p("CVNA", "Carvana: online used cars"), p("LAD", "Lithia")],
 cat=["Rate cuts help car loans", "Early-Feb earnings"], risk=["Used car prices falling", "Credit losses on car loans"],
 read="CVNA is 16% over the 50-day. PAG and AN hold it. LAD is 4% under.", next="Mid-Feb: CVNA, PAG (est.)  |  Early Feb: AN (est.)"),
dict(n="ROBOTAXI + SENSORS", s="Self-driving bets", st="Broken", short="Self-driving tech and robotaxi operators.",
 what="Self-driving software, chips, lidar sensors and robotaxi operators. Big promise, small revenue, and the stocks fell hard this year.",
 how=["Chips and software for driver assist", "Lidar sensors per vehicle", "Robotaxi fares in test cities"],
 solid=[p("MBLY", "Mobileye: driver-assist chips")], spec=[p("PONY", "Pony.ai: China robotaxis"), p("WRD", "WeRide"), p("AUR", "Aurora: self-driving trucks")],
 cat=["New city launches", "Waymo and Tesla progress"], risk=["Cash burn", "PONY -80% YTD"],
 read="Worst layer: MBLY is 30% under the 50-day, PONY 37%. All four are -4% to -80% YTD.", next="Mid-Feb: MBLY earnings (est.)"),
]
EXTRA = {"parts-suppliers": {"solid": [("ALSN", "Allison: transmissions")], "speculative": [("DAN", "Dana: drivetrains"), ("GNTX", "Gentex: mirrors + sensors")]},
         "ev-makers": {"speculative": [("QS", "QuantumScape: solid-state batteries")]},
         "robotaxi-sensors": {"speculative": [("HSAI", "Hesai: lidar"), ("OUST", "Ouster: lidar")]}}
WL_SOL = [("TSLA", "EV"), ("GM", "Automaker"), ("TM", "Automaker"), ("HMC", "Automaker"), ("RACE", "Luxury"), ("HOG", "Powersports"),
          ("MGA", "Supplier"), ("ALV", "Supplier"), ("APTV", "Supplier"), ("AZO", "Aftermarket"), ("ORLY", "Aftermarket"),
          ("PAG", "Dealer"), ("AN", "Dealer"), ("KMX", "Used cars"), ("MBLY", "Self-driving")]
WL_SPC = [("F", "Automaker"), ("STLA", "Automaker"), ("RIVN", "EV"), ("LCID", "EV"), ("QS", "Batteries"), ("THO", "RVs"),
          ("BWA", "Supplier"), ("LEA", "Supplier"), ("VC", "Supplier"), ("AAP", "Aftermarket"), ("LKQ", "Salvage parts"),
          ("CVNA", "Used cars"), ("LAD", "Dealer"), ("PONY", "Robotaxi"), ("WRD", "Robotaxi"), ("AUR", "Trucks")]
WL_FOOT_SOL = ("Old guard holds: GM, TM, HMC, PAG and ORLY sit at or over the 50-day.", "MBLY is 30% under, APTV 12%. TSLA is 5% under.")
WL_FOOT_SPC = ("CVNA is the strong one: 16% over the 50-day.", "PONY, QS, LCID and WRD are 22-36% under. Do not catch these.")
ETFS = [("CARZ", "First Trust", "Global automakers: TSLA, TM, GM.", "Automakers", "NAVY"),
        ("DRIV", "Global X", "EVs, batteries and self-driving.", "EV + autonomy", "PURP"),
        ("KARS", "KraneShares", "EV makers and battery supply chain.", "EV pure play", "RED"),
        ("XLY", "SPDR", "Consumer discretionary: AMZN, TSLA, HD.", "Broad consumer", "GOLD"),
        ("PEJ", "Invesco", "Leisure, incl. powersports.", "Leisure", "GREEN")]
SHELF = "TSLL (2x Tesla: trade only, never hold)"
ETF_FOOT = ("CARZ is 12% under its 50-day, DRIV 11%, KARS 10%.", "No auto ETF is in an uptrend. XLY holds its 50-day.")
CAL_SUB = "Deliveries, sales and earnings, Dec 2026 to Feb 2027"
CAL_SECTIONS = [("JANUARY 2027", [("Jan 2", "TSLA", "Q4 deliveries", False), ("Early Jan", "GM  F  TM", "Q4 US sales", False),
                                  ("Late Jan", "TSLA  GM  F", "Earnings and 2027 guides", False), ("Late Jan", "ALV  MGA", "Suppliers", False)]),
                ("FEBRUARY 2027", [("Early Feb", "TM  HMC  RACE", "Japan and luxury", False), ("Early Feb", "ORLY  AN", "Aftermarket and dealers", False),
                                   ("Mid-Feb", "CVNA  RIVN  LCID", "Used cars and EVs", False), ("Mid-Feb", "MBLY", "Self-driving chips", False)])]
CAL_FOOT = ("TSLA deliveries on Jan 2 set the tone for every EV name.", "Dealers and parts stores hold up when car sales slow.", "All dates estimated from past timing.")
SITE_CAL = [(None, "TSLA", "Tesla Q4 deliveries", "Sets the tone for EVs", "data", False, "Jan 2"),
            (None, "GM", "Q4 US auto sales", "Automaker sales reports", "data", False, "Early Jan"),
            (None, "TSLA", "Tesla", "Earnings and robotaxi", "earnings", False, "Late Jan"),
            (None, "GM", "General Motors", "2027 guidance", "earnings", False, "Late Jan"),
            (None, "F", "Ford", "2027 guidance", "earnings", False, "Early Feb"),
            (None, "RACE", "Ferrari", "Orders", "earnings", False, "Early Feb"),
            (None, "CVNA", "Carvana", "Units sold", "earnings", False, "Mid-Feb"),
            (None, "RIVN", "Rivian", "R2 timing", "earnings", False, "Mid-Feb")]
CAL_NOTE = "All dates estimated from past timing."
R = {"Regulatory credits sold to others": "Regulatory credits", "EV sales and software": "EV revenue and software",
     "Financing drives RV and bike sales": "Financing drives RV and bike demand", "Where cars get sold": "Where cars change hands",
     "Margin on new and used cars": "Margin on new and used cars", "Used car prices": "Used car prices", "Q4 US sales": "Q4 US deliveries",
     "Automaker sales reports": "Automaker delivery reports", "Q4 US auto sales": "Q4 US auto deliveries", "No US tax credit": "No US tax credit",
     "Units sold": "Units delivered", "Lucid: -78% YTD": "Lucid: -78% YTD", "Parts stores for repairs.": "Parts stores for repairs.",
     "car sales slow": "car demand slows", "new-car sales go": "new-car demand goes", "after the tax credit ended": "after the tax credit ended",
     "Dealer groups and used-car retailers.": "Dealer groups and used-car retailers.", "retailers": "retailers"}

NOTE_PRICES = "Prices: Tue Dec 8 close."
