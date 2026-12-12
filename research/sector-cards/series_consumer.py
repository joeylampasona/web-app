from prices_consumer import P as PRICES
def p(t, r, b=False): return (t, r, b)
SLUG, TITLE, AFTER, PREFIX = "consumer-internet", "Consumer Internet + E-commerce", "software", "ConsumerNet"
MAP_TITLE, SERIES = "CONSUMER INTERNET", "CONSUMER INTERNET MAP"
DEK = "7 layers of the online consumer: marketplaces, commerce software, delivery, social ads, ad tech, subscriptions, and online autos and homes."
NOTE = ("A flat year for the group: FDN is about unchanged YTD. The spread inside it is wide. CART, MTCH and ETSY are up 25-44% YTD, while "
        "RDDT (-59%), TTD (-60%) and Z (-56%) collapsed. APP and TTD bounced 20% in the past month. Online travel sits in Travel + Leisure, "
        "China's platforms in China + EM ADRs.")
STYLES = {"Platform": "NAVY", "Ad-driven": "GOLD", "Transaction": "GREEN", "Turnaround": "RED"}
TONE = {"Platform": "brand", "Ad-driven": "warn", "Transaction": "gain", "Turnaround": "loss"}
FLAG = ("Over the 50-day", "GOLD")
FOOT1 = "FDN is flat YTD, but the spread is wide: CART, MTCH, ETSY up 25-44%; RDDT, TTD, Z down 56-60%."
FOOT2 = "Ad-driven names swing hardest. Transaction names track spending."
L = [
dict(n="MARKETPLACES", s="Where people shop online", st="Platform", short="Online stores and marketplaces.",
 what="The big online marketplaces. They earn from product margins, seller fees, ads and fast shipping memberships.",
 how=["Take a cut of every sale", "Sell ads to sellers", "Lock in shoppers with memberships"],
 solid=[p("AMZN", "Amazon: US e-commerce leader"), p("MELI", "MercadoLibre: Latin America"), p("EBAY", "eBay: resale + collectibles")],
 spec=[p("ETSY", "Etsy: handmade, +45% YTD"), p("CPNG", "Coupang: Korea"), p("W", "Wayfair: furniture")],
 cat=["Holiday sales data", "Late-Jan earnings (AMZN)"], risk=["Tariffs on imported goods", "Shoppers trading down"],
 read="AMZN sits 2% under the 50-day. MELI is 10% under, W 14% under.", next="Late Jan: AMZN earnings (est.)  |  Late Feb: MELI, EBAY (est.)"),
dict(n="COMMERCE SOFTWARE", s="Tools for online stores", st="Transaction", short="Software that runs other people's stores.",
 what="Software and payments that power online stores for brands and small sellers. Paid on subscriptions plus a cut of sales.",
 how=["Store software subscriptions", "A cut of payments processed", "Cross-border checkout fees"],
 solid=[p("SHOP", "Shopify: store platform")], spec=[p("GLBE", "Global-e: cross-border")],
 cat=["Holiday volume (Black Friday data)", "Mid-Feb earnings (SHOP)"], risk=["Tariffs hit small sellers", "Payments margin pressure"],
 read="SHOP is 5% over the 50-day, +23% in 3 months. GLBE is 8% under.", next="Mid-Feb: SHOP, GLBE earnings (est.)"),
dict(n="DELIVERY + RIDES", s="Gig apps", st="Transaction", short="Food, grocery and ride apps.",
 what="Apps that match drivers with orders and rides. Paid a fee on every trip or delivery, plus ads and memberships.",
 how=["Take a fee on every order or ride", "Memberships for free delivery", "Ads inside the app"],
 solid=[p("DASH", "DoorDash: delivery leader"), p("UBER", "Uber: rides + delivery")], spec=[p("CART", "Instacart: groceries, +26% YTD"), p("LYFT", "Lyft: US rides")],
 cat=["Robotaxi partnerships", "Early-Feb earnings"], risk=["Robotaxis could cut out the app", "Driver pay rules"],
 read="UBER is 10% under the 50-day and -26% YTD. CART is 3% over it.", next="Early Feb: UBER, DASH, LYFT earnings (est.)"),
dict(n="SOCIAL + SEARCH ADS", s="Attention, sold by the click", st="Ad-driven", short="Social and search platforms paid by ads.",
 what="Social apps and search engines that sell ads against attention. AI is changing both how ads are made and how people search.",
 how=["Sell ads against time spent", "AI targeting lifts ad prices", "Search ads on every query"],
 solid=[p("META", "Meta: Facebook, Instagram"), p("GOOGL", "Alphabet: Google Search, YouTube")], spec=[p("PINS", "Pinterest"), p("SNAP", "Snap"), p("RDDT", "Reddit: -59% YTD")],
 cat=["Late-Jan earnings", "AI ad tools lift prices"], risk=["AI chat replaces search", "RDDT 20% under the 50-day"],
 read="META is 5% over the 50-day. GOOGL is 12% under. RDDT is 19% under.", next="Late Jan: META, GOOGL earnings (est.)  |  Early Feb: PINS, SNAP (est.)"),
dict(n="AD TECH", s="The pipes ads run through", st="Ad-driven", hot=True, short="Software that buys and places ads.",
 what="Software that buys ads for brands and places them across apps, sites and TV. Paid as a cut of the ad spend.",
 how=["Take a cut of every ad dollar", "AI picks which ad wins", "Grow with connected TV"],
 solid=[p("APP", "AppLovin: app ads"), p("TTD", "Trade Desk: open-web ads")], spec=[],
 none_note="Small ad tech names are too thin to list.",
 cat=["Both up 20% in a month", "Mid-Feb earnings"], risk=["Amazon's ad business competes", "TTD -60% YTD"],
 read="APP is 34% over the 50-day, TTD 9% over. Both are still -34% to -61% YTD.", next="Mid-Feb: APP, TTD earnings (est.)"),
dict(n="APPS + SUBSCRIPTIONS", s="Paid apps people keep", st="Platform", hot=True, short="Dating and learning apps paid monthly.",
 what="Consumer apps that charge a monthly subscription: dating and language learning.",
 how=["Monthly subscriptions", "Pay more for premium features", "AI features raise prices"],
 solid=[p("MTCH", "Match: Tinder, Hinge"), p("DUOL", "Duolingo: languages")], spec=[p("BMBL", "Bumble: +66% YTD")],
 cat=["Paying-user growth", "Late-Feb earnings"], risk=["Users leaving dating apps", "AI tutors compete with DUOL"],
 read="All three are over the 50-day. BMBL is at its high, MTCH 7% off.", next="Early Feb: MTCH (est.)  |  Late Feb: DUOL (est.)"),
dict(n="ONLINE AUTOS + HOMES", s="Big-ticket buys, online", st="Turnaround", short="Online car dealers and home search.",
 what="Online used-car dealers and home search sites. Tied to interest rates and big-ticket spending.",
 how=["Margin on every car sold (CVNA)", "Ads from agents and landlords (Z, CSGP)", "Rate cuts help both"],
 solid=[p("CVNA", "Carvana: online used cars"), p("Z", "Zillow: home search")], spec=[p("CSGP", "CoStar: Homes.com + data")],
 cat=["Rate cuts", "Spring selling season"], risk=["High mortgage rates", "Z -56% YTD"],
 read="CVNA is 15% over the 50-day. Z and CSGP are 54-59% under their highs.", next="Mid-Feb: CVNA, Z earnings (est.)"),
]
EXTRA = {"marketplaces": {"speculative": [("CHWY", "Chewy: pet supplies"), ("RVLV", "Revolve: fashion")]}}
WL_SOL = [("AMZN", "Marketplace"), ("MELI", "Marketplace"), ("EBAY", "Marketplace"), ("SHOP", "Commerce software"), ("DASH", "Delivery"),
          ("UBER", "Rides + delivery"), ("META", "Social ads"), ("GOOGL", "Search ads"), ("APP", "Ad tech"), ("TTD", "Ad tech"),
          ("MTCH", "Subscriptions"), ("DUOL", "Subscriptions"), ("CVNA", "Online autos"), ("Z", "Home search")]
WL_SPC = [("ETSY", "Marketplace"), ("CPNG", "Marketplace"), ("W", "Marketplace"), ("CHWY", "Pets"), ("GLBE", "Cross-border"),
          ("CART", "Groceries"), ("LYFT", "Rides"), ("PINS", "Social ads"), ("SNAP", "Social ads"), ("RDDT", "Social ads"),
          ("BMBL", "Dating"), ("CSGP", "Real estate data")]
WL_FOOT_SOL = ("APP is 34% over the 50-day after a 14% month. Too stretched to chase.", "AMZN sits near the 50-day, META 5% over. UBER and MELI are 10% under.")
WL_FOOT_SPC = ("CHWY is 26% over the 50-day, CPNG 13%.", "RDDT is 19% under and -59% YTD. W is 14% under.")
ETFS = [("FDN", "First Trust", "US internet leaders: AMZN, META, GOOGL.", "Core internet", "NAVY"),
        ("ONLN", "ProShares", "Online retail: AMZN, BABA, CPNG, EBAY.", "E-commerce", "GOLD"),
        ("IBUY", "Amplify", "Equal-weight online retail.", "Breadth", "GREEN"),
        ("EMQQ", "EMQQ", "Emerging-market internet.", "Global", "BLUE"),
        ("XLC", "SPDR", "Communication services: META, GOOGL.", "Big ads", "PURP")]
SHELF = "Leveraged internet ETFs: trade only, never hold"
ETF_FOOT = ("FDN is -3% YTD and 4% under its 50-day.", "IBUY (equal weight) is -10% YTD: the small names did worse.")
CAL_SUB = "Holiday data and earnings, Dec 2026 to Feb 2027"
CAL_SECTIONS = [("HOLIDAY SEASON", [("Dec", "AMZN  SHOP", "Holiday sales reads", False), ("Mid-Jan", "", "December retail sales report", False)]),
                ("JANUARY 2027", [("Late Jan", "META  GOOGL", "Ad spending sets the tone", False), ("Late Jan", "AMZN", "Holiday quarter", False)]),
                ("FEBRUARY 2027", [("Early Feb", "UBER  DASH  LYFT", "Rides and delivery", False), ("Early Feb", "PINS  SNAP  MTCH", "Ads and dating", False),
                                   ("Mid-Feb", "SHOP  APP  TTD", "Commerce and ad tech", False), ("Mid-Feb", "CVNA  Z", "Autos and homes", False),
                                   ("Late Feb", "MELI  EBAY  DUOL", "LatAm, resale, learning", False)])]
CAL_FOOT = ("Ad budgets and holiday spending drive the group.", "META and GOOGL set the tone for every ad name.", "All dates estimated from past timing.")
SITE_CAL = [(None, "", "December retail sales", "Holiday spending read", "data", False, "Mid-Jan"),
            (None, "META", "Meta", "Ad spending", "earnings", False, "Late Jan"), (None, "GOOGL", "Alphabet", "Search and YouTube ads", "earnings", False, "Late Jan"),
            (None, "AMZN", "Amazon", "Holiday quarter", "earnings", False, "Late Jan"), (None, "UBER", "Uber", "Rides and robotaxi", "earnings", False, "Early Feb"),
            (None, "DASH", "DoorDash", "Delivery volume", "earnings", False, "Early Feb"), (None, "SHOP", "Shopify", "Holiday volume", "earnings", False, "Mid-Feb"),
            (None, "APP", "AppLovin", "App ads", "earnings", False, "Mid-Feb"), (None, "TTD", "Trade Desk", "Open-web ads", "earnings", False, "Mid-Feb"),
            (None, "CVNA", "Carvana", "Used car units", "earnings", False, "Mid-Feb"), (None, "MELI", "MercadoLibre", "Latin America", "earnings", False, "Late Feb")]
CAL_NOTE = "All dates estimated from past timing."
R = {"Take a cut of every sale": "Take a cut of every order", "Sell ads to sellers": "Ads from merchants", "Sell ads against time spent": "Ads against time spent",
     "Margin on every car sold (CVNA)": "Margin on every car (CVNA)", "Software that buys and places ads": "Software that places ads",
     "Software that buys ads for brands and places them": "Software that places ads for brands", "sell ads against attention": "earn ads against attention",
     "Online used-car dealers": "Online used-car retailers", "Spring selling season": "Spring housing season", "small sellers": "small merchants",
     "Online stores and marketplaces.": "Online stores and marketplaces.", "Attention, sold by the click": "Attention, priced by the click",
     "The pipes ads run through": "The pipes ads run through", "Paid as a cut of the ad spend": "Paid as a cut of the ad spend",
     "Tariffs hit small sellers": "Tariffs hit small merchants", "seller fees": "merchant fees", "Big-ticket buys, online": "Big-ticket purchases, online",
     "Shoppers trading down": "Shoppers trading down", "Take a cut of every ad dollar": "Take a cut of every ad dollar", "AI picks which ad wins": "AI picks which ad wins"}

NOTE_PRICES = "Prices: Tue Dec 8 close."
