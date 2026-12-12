from prices_brands import P as PRICES
def p(t, r, b=False): return (t, r, b)
SLUG, TITLE, AFTER, PREFIX = "brands-restaurants", "Brands, Apparel + Restaurants", "autos-evs", "Brands"
MAP_TITLE, SERIES = "BRANDS + RESTAURANTS", "BRANDS + RESTAURANTS MAP"
DEK = "6 layers of consumer brands: athletic and footwear, fashion and luxury, beauty, fast casual, quick service, and sit-down dining and coffee."
NOTE = ("Two different years. Athletic brands were crushed: LULU -54% YTD, NKE -46%, ONON -35%, DECK -27%. Restaurants did the opposite: "
        "every restaurant in the series except BROS is over its 50-day, and YUM, QSR, DRI and SBUX are within 3% of their highs. "
        "CROX (+83%) and ELF (+58%) were the standout brands.")
STYLES = {"Brand": "NAVY", "Traffic": "GREEN", "Trend-driven": "PURP", "Turnaround": "RED"}
TONE = {"Brand": "brand", "Traffic": "gain", "Trend-driven": "violet", "Turnaround": "loss"}
FLAG = ("Over the 50-day", "GOLD")
FOOT1 = "Athletic brands crushed (LULU -54%, NKE -46%). Restaurants nearly all over the 50-day."
FOOT2 = "Brand = pricing power  |  Traffic = lives on visits  |  Trend-driven = rides what is hot"
L = [
dict(n="ATHLETIC + FOOTWEAR", s="Sneakers and activewear", st="Turnaround", short="Sportswear and shoe brands.",
 what="Athletic apparel and footwear brands. Newer brands took share from the giants, then tariffs and slower demand hit everyone.",
 how=["Wholesale to stores plus own stores", "Direct online sales carry margin", "New products drive the cycle"],
 solid=[p("NKE", "Nike: turnaround"), p("LULU", "Lululemon: -54% YTD"), p("DECK", "Deckers: HOKA, UGG")], spec=[p("ONON", "On: running shoes"), p("CROX", "Crocs: +83% YTD"), p("BIRK", "Birkenstock")],
 cat=["NKE earnings mid-Dec (est.)", "Holiday sales"], risk=["Tariffs on shoes from Asia", "Discounting to clear stock"],
 read="CROX is 7% over the 50-day. NKE, LULU, DECK and ONON are 6-11% under.", next="Mid-Dec: NKE earnings (est.)  |  Late Jan: DECK (est.)"),
dict(n="FASHION + LUXURY", s="Handbags, denim, polo", st="Brand", short="Apparel and accessories brands.",
 what="Fashion and accessible luxury. Brand heat and pricing power decide who grows.",
 how=["Pricing power on iconic products", "Own stores and online", "Lower discounting lifts margins"],
 solid=[p("RL", "Ralph Lauren"), p("TPR", "Tapestry: Coach")], spec=[p("LEVI", "Levi's: denim"), p("VFC", "VF: North Face, turnaround"), p("CPRI", "Capri: Michael Kors")],
 cat=["Holiday sales", "Early-Feb earnings"], risk=["Tariffs", "China luxury demand"],
 read="RL and TPR sit near the 50-day. CPRI is 5% under and -33% YTD.", next="Early Feb: RL, TPR earnings (est.)"),
dict(n="BEAUTY", s="Makeup and skincare", st="Trend-driven", hot=True, short="Cosmetics brands and stores.",
 what="Cosmetics brands and beauty stores. Beauty holds up when other spending slows: a small treat people keep buying.",
 how=["Brands win on social media", "ULTA earns on every brand's sales", "Prestige vs mass pricing"],
 solid=[p("ULTA", "Ulta: beauty stores"), p("EL", "Estee Lauder: turnaround")], spec=[p("ELF", "e.l.f.: +58% YTD")],
 cat=["Holiday sales", "Mid-Mar earnings (ULTA)"], risk=["Trends fade fast", "China travel retail (EL)"],
 read="All three are 1-2% over the 50-day. ELF is 10% from its high.", next="Early Feb: EL, ELF (est.)  |  Mid-Mar: ULTA (est.)"),
dict(n="FAST CASUAL", s="Bowls and burritos", st="Traffic", hot=True, short="Fast casual chains.",
 what="Fast casual chains: order at the counter, better food than fast food. Growth comes from opening stores and same-store traffic.",
 how=["Open new stores fast", "Same-store sales from traffic", "Digital orders and loyalty"],
 solid=[p("CMG", "Chipotle")], spec=[p("CAVA", "CAVA"), p("SG", "Sweetgreen: +100% YTD"), p("SHAK", "Shake Shack")],
 cat=["Early-Feb earnings", "New store openings"], risk=["Traffic slows with jobs", "Beef and labor costs"],
 read="CMG is 18% over the 50-day, SG 14%. CAVA is still 38% off its high.", next="Early Feb: CMG (est.)  |  Late Feb: CAVA, SG (est.)"),
dict(n="QUICK SERVICE", s="Burgers, pizza, chicken", st="Traffic", hot=True, short="Fast food franchisors.",
 what="Fast food brands that mostly franchise. Franchise fees make earnings steady; value menus fight for traffic.",
 how=["Royalties from franchisees", "Value menus drive visits", "Delivery adds orders"],
 solid=[p("MCD", "McDonald's"), p("YUM", "Yum: Taco Bell, KFC"), p("QSR", "Restaurant Brands: Burger King")], spec=[p("DPZ", "Domino's"), p("WING", "Wingstop")],
 cat=["Value menu traffic", "Early-Feb earnings"], risk=["Low-income diners cut back", "Price wars"],
 read="All five are 6-11% over the 50-day. YUM and QSR are within 3% of highs.", next="Early Feb: MCD, YUM, QSR (est.)  |  Late Feb: DPZ, WING (est.)"),
dict(n="SIT-DOWN + COFFEE", s="Steakhouses and lattes", st="Traffic", short="Casual dining and coffee chains.",
 what="Sit-down restaurants and coffee chains. Higher checks, more labor, and loyal regulars.",
 how=["Same-store sales and new units", "Loyalty apps (SBUX)", "Value pricing keeps traffic"],
 solid=[p("DRI", "Darden: Olive Garden"), p("TXRH", "Texas Roadhouse"), p("SBUX", "Starbucks: turnaround")], spec=[p("BROS", "Dutch Bros: -41% YTD")],
 cat=["DRI earnings mid-Dec (est.)", "SBUX turnaround progress"], risk=["Beef prices (TXRH)", "Coffee costs"],
 read="DRI and SBUX are 6-8% from highs. BROS is 11% under the 50-day.", next="Mid-Dec: DRI earnings (est.)  |  Late Jan: SBUX (est.)"),
]
EXTRA = {"athletic-footwear": {"speculative": [("UAA", "Under Armour")]}}
WL_SOL = [("NKE", "Athletic"), ("LULU", "Athletic"), ("DECK", "Footwear"), ("RL", "Fashion"), ("TPR", "Handbags"), ("ULTA", "Beauty"),
          ("EL", "Beauty"), ("CMG", "Fast casual"), ("MCD", "Quick service"), ("YUM", "Quick service"), ("QSR", "Quick service"),
          ("DRI", "Sit-down"), ("TXRH", "Sit-down"), ("SBUX", "Coffee")]
WL_SPC = [("ONON", "Running"), ("CROX", "Footwear"), ("BIRK", "Footwear"), ("UAA", "Athletic"), ("LEVI", "Denim"), ("VFC", "Outdoor"),
          ("CPRI", "Handbags"), ("ELF", "Beauty"), ("CAVA", "Fast casual"), ("SG", "Fast casual"), ("SHAK", "Burgers"), ("DPZ", "Pizza"),
          ("WING", "Chicken"), ("BROS", "Coffee")]
WL_FOOT_SOL = ("Restaurants and beauty hold the 50-day: CMG is 18% over, MCD 8%.", "NKE, LULU and DECK are 6-9% under. Let them base before touching.")
WL_FOOT_SPC = ("SG is 14% over the 50-day, DPZ 11%, WING 10%.", "ONON and BROS are 11% under, BIRK 26%.")
ETFS = [("XRT", "SPDR", "Equal-weight retail.", "Broad retail", "NAVY"),
        ("XLY", "SPDR", "Consumer discretionary: AMZN, TSLA, MCD.", "Big consumer", "GOLD"),
        ("PEJ", "Invesco", "Leisure: restaurants, hotels, events.", "Restaurants", "GREEN"),
        ("FDN", "First Trust", "Internet, for online retail.", "Online", "BLUE"),
        ("XLP", "SPDR", "Staples: food, beverage, household.", "Defensive", "PURP")]
SHELF = "Leveraged retail ETFs: trade only, never hold"
ETF_FOOT = ("PEJ is 1% from its high. XRT is 2% under its 50-day.", "Restaurants beat retailers this year.")
CAL_SUB = "Holiday sales and earnings, Dec 2026 to Feb 2027"
CAL_SECTIONS = [("THIS MONTH", [("Mid-Dec", "NKE", "Turnaround read", False), ("Mid-Dec", "DRI", "Casual dining traffic", False),
                                ("Mid-Jan", "", "Holiday retail sales report", False)]),
                ("JANUARY 2027", [("Mid-Jan", "LULU  CROX", "Holiday updates at investor conference", False), ("Late Jan", "SBUX  DECK", "Coffee and footwear", False)]),
                ("FEBRUARY 2027", [("Early Feb", "MCD  YUM  QSR  CMG", "Restaurant traffic", False), ("Early Feb", "RL  TPR  EL  ELF", "Brands and beauty", False),
                                   ("Late Feb", "CAVA  WING  DPZ", "Growth chains", False)])]
CAL_FOOT = ("NKE in mid-December is the read on athletic brands.", "Restaurants report early Feb: watch traffic, not price.", "All dates estimated from past timing.")
SITE_CAL = [(None, "NKE", "Nike", "Turnaround read", "earnings", False, "Mid-Dec"), (None, "DRI", "Darden", "Casual dining traffic", "earnings", False, "Mid-Dec"),
            (None, "", "Holiday retail sales", "December spending", "data", False, "Mid-Jan"), (None, "SBUX", "Starbucks", "Turnaround", "earnings", False, "Late Jan"),
            (None, "MCD", "McDonald's", "Traffic", "earnings", False, "Early Feb"), (None, "CMG", "Chipotle", "Same-store sales", "earnings", False, "Early Feb"),
            (None, "RL", "Ralph Lauren", "Holiday quarter", "earnings", False, "Early Feb"), (None, "CAVA", "CAVA", "Store growth", "earnings", False, "Late Feb")]
CAL_NOTE = "All dates estimated from past timing."
R = {"a small treat people keep buying": "a small treat people keep paying for", "Wholesale to stores plus own stores": "Wholesale to stores plus own stores",
     "Direct online sales carry margin": "Direct online orders carry margin", "ULTA earns on every brand's sales": "ULTA earns on every brand it carries"}

NOTE_PRICES = "Prices: Tue Dec 8 close."
