from prices_china import P as PRICES
def p(t, r, b=False): return (t, r, b)
SLUG, TITLE, AFTER, PREFIX = "china-em-adrs", "China + EM ADRs", "obesity-glp1", "ChinaEM"
MAP_TITLE, SERIES = "CHINA + EM ADRs", "CHINA + EM MAP"
DEK = "7 layers of US-listed emerging-market stocks: China e-commerce, China internet, China consumer, China EVs, India, Latin America, and Southeast Asia and Korea."
NOTE = ("China's internet names had a bad year: KWEB -38% YTD, BIDU -57%, BABA -43%, BILI -53%, and the EV makers fell 38-61%. "
        "India was the strong corner: IBN sits at its high and INDA is 3% from its high. Latin American fintech (NU, STNE, PAGS) is "
        "under its 50-day. US-listed ADRs carry delisting and capital-control risks that US stocks do not.")
STYLES = {"Policy-driven": "RED", "Growth": "GREEN", "Value": "GOLD", "Speculative": "PURP"}
TONE = {"Policy-driven": "loss", "Growth": "gain", "Value": "warn", "Speculative": "violet"}
FLAG = ("Over the 50-day", "GOLD")
FOOT1 = "China internet -38% YTD (KWEB), EV makers -38 to -61%. India leads: IBN at its high."
FOOT2 = "Policy-driven = moves on Beijing headlines."
L = [
dict(n="CHINA E-COMMERCE", s="Taobao, Temu, JD", st="Policy-driven", short="China's online shopping giants.",
 what="China's largest online retailers, plus PDD's Temu abroad. Price wars at home and tariffs on cheap parcels abroad hit margins.",
 how=["Marketplace fees and ads", "Cloud and AI (BABA)", "Temu ships direct to US shoppers (PDD)"],
 solid=[p("BABA", "Alibaba: e-commerce + cloud"), p("PDD", "PDD: Pinduoduo + Temu"), p("JD", "JD.com")], spec=[],
 none_note="The big three cover it.",
 cat=["China stimulus", "Singles Day and Q4 results"], risk=["Price war at home", "US tariffs on small parcels"],
 read="PDD is 10% over the 50-day. BABA is 12% under and -43% YTD.", next="Mid-Feb: BABA earnings (est.)  |  Mid-Mar: PDD, JD (est.)"),
dict(n="CHINA INTERNET + GAMES", s="Search, games, music, video", st="Policy-driven", short="Search, gaming, music and video platforms.",
 what="Search, gaming, music and video platforms. Game approvals and ad spending decide the year.",
 how=["Ads and search (BIDU)", "Game licenses (NTES)", "Music subscriptions (TME)"],
 solid=[p("NTES", "NetEase: games"), p("BIDU", "Baidu: search + AI, -57% YTD")], spec=[p("TME", "Tencent Music"), p("BILI", "Bilibili: video")],
 cat=["Game approvals", "AI model launches"], risk=["Regulation", "Weak ad market"],
 read="TME is 14% over the 50-day. BIDU is 18% under, NTES 10% under.", next="Late Feb: BIDU, NTES earnings (est.)"),
dict(n="CHINA CONSUMER + SERVICES", s="Homes, fast food, travel, parcels", st="Value", hot=True, short="Consumer services inside China.",
 what="Businesses that live on Chinese household spending: home sales, fast food, travel and parcel delivery.",
 how=["Home deal fees (BEKE)", "KFC and Pizza Hut in China (YUMC)", "Parcel volumes (ZTO)"],
 solid=[p("YUMC", "Yum China"), p("ZTO", "ZTO Express: parcels")], spec=[p("BEKE", "KE Holdings: homes"), p("TCOM", "Trip.com: travel"), p("FUTU", "Futu: online brokerage")],
 cat=["Property stimulus", "Travel demand"], risk=["Property slump", "Consumer confidence"],
 read="BEKE is 5% from its high. YUMC is 10% over the 50-day.", next="Early Feb: YUMC (est.)  |  Mid-Mar: BEKE, ZTO (est.)"),
dict(n="CHINA EVs", s="Price-war carmakers", st="Speculative", short="Chinese EV makers listed in the US.",
 what="Chinese EV startups competing with BYD in a brutal price war. Deliveries come out monthly.",
 how=["EV sales in China, then Europe", "Monthly delivery numbers move the stock", "Raise cash to fund losses"],
 solid=[p("LI", "Li Auto: hybrids")], spec=[p("NIO", "NIO: -56% YTD"), p("XPEV", "XPeng: -61% YTD")],
 cat=["Monthly deliveries (1st of month)", "Price-war truce"], risk=["Price war with BYD", "Cash burn (NIO)"],
 read="NIO is 25% under the 50-day, XPEV 15%. LI is 6% under.", next="Jan 1: December deliveries"),
dict(n="INDIA", s="Banks and IT services", st="Growth", hot=True, short="India's banks and IT services.",
 what="India's largest private banks and IT service firms. Credit growth drives the banks; global tech budgets drive IT services.",
 how=["Loan growth in a fast-growing economy", "IT services billed by the hour", "Rupee moves affect US returns"],
 solid=[p("IBN", "ICICI Bank: at its high"), p("HDB", "HDFC Bank")], spec=[p("INFY", "Infosys: IT services")],
 cat=["Rate cuts in India", "Mid-Jan earnings"], risk=["Rupee weakness", "AI cuts IT services demand"],
 read="IBN is at its high, 19% over the 50-day. HDB is 17% over, INFY 12%.", next="Mid-Jan: INFY, HDB, IBN earnings (est.)"),
dict(n="LATIN AMERICA", s="Fintech and e-commerce", st="Growth", short="Latin America's digital winners.",
 what="Latin America's e-commerce and digital banking leaders. Fast growth, but tied to Brazil's rates and currency.",
 how=["Marketplace plus payments (MELI)", "Digital bank accounts and cards (NU)", "Merchant payments (STNE, PAGS)"],
 solid=[p("MELI", "MercadoLibre"), p("NU", "Nu: digital bank")], spec=[p("STNE", "StoneCo"), p("PAGS", "PagSeguro"), p("GLOB", "Globant: IT services")],
 cat=["Brazil rate cuts", "Late-Feb earnings"], risk=["Brazil's currency and rates", "Credit losses"],
 read="Under the 50-day: MELI 11%, NU 8%, STNE 20%. GLOB is 10% over.", next="Late Feb: MELI, NU earnings (est.)"),
dict(n="SOUTHEAST ASIA + KOREA", s="Shopee and Coupang", st="Growth", short="E-commerce and gaming in SE Asia and Korea.",
 what="Sea runs Shopee, Garena games and a digital bank across Southeast Asia; Coupang is Korea's Amazon.",
 how=["Marketplace fees and ads", "Gaming (Sea's Free Fire)", "Fast delivery memberships (CPNG)"],
 solid=[p("SE", "Sea: Shopee + Garena"), p("CPNG", "Coupang: Korea")], spec=[],
 none_note="The two leaders cover it.",
 cat=["Shopee margin gains", "Late-Feb earnings"], risk=["Competition from TikTok Shop", "SE -44% YTD"],
 read="CPNG is 14% over the 50-day. SE is 8% under and -44% YTD.", next="Late Feb: CPNG (est.)  |  Early Mar: SE (est.)"),
]
EXTRA = {}
WL_SOL = [("BABA", "China e-commerce"), ("PDD", "China e-commerce"), ("JD", "China e-commerce"), ("NTES", "China games"), ("BIDU", "China search"),
          ("YUMC", "China consumer"), ("ZTO", "China parcels"), ("LI", "China EV"), ("IBN", "India bank"), ("HDB", "India bank"),
          ("MELI", "LatAm e-commerce"), ("NU", "LatAm bank"), ("SE", "SE Asia"), ("CPNG", "Korea")]
WL_SPC = [("TME", "China music"), ("BILI", "China video"), ("BEKE", "China homes"), ("TCOM", "China travel"), ("FUTU", "China brokerage"),
          ("NIO", "China EV"), ("XPEV", "China EV"), ("INFY", "India IT"), ("STNE", "LatAm payments"), ("PAGS", "LatAm payments"), ("GLOB", "LatAm IT")]
WL_FOOT_SOL = ("India leads: IBN is 19% over the 50-day, HDB 17%. Extended.", "BIDU is 18% under, BABA 12%, MELI 11%.")
WL_FOOT_SPC = ("TME is 14% over the 50-day, INFY 12%, GLOB 10%.", "NIO is 25% under, STNE 20%, XPEV 15%.")
ETFS = [("KWEB", "KraneShares", "China internet: BABA, PDD, Tencent.", "China internet", "RED"),
        ("FXI", "iShares", "China large caps, banks heavy.", "China large caps", "GOLD"),
        ("MCHI", "iShares", "Broad China.", "Broad China", "PURP"),
        ("INDA", "iShares", "Broad India.", "India", "GREEN"),
        ("EEM", "iShares", "Emerging markets: TSMC, Tencent, Samsung.", "Broad EM", "NAVY")]
SHELF = "EWZ (Brazil)  |  EMQQ (EM internet)  |  YINN (3x China: trade only)"
ETF_FOOT = ("INDA is 3% from its high and 8% over its 50-day.", "KWEB is -38% YTD. EWZ is 14% under its 50-day.")
CAL_SUB = "Deliveries, policy and earnings, Dec 2026 to Mar 2027"
CAL_SECTIONS = [("THIS MONTH", [("Mid-Dec", "", "China Central Economic Work Conference", False)]),
                ("JANUARY 2027", [("Jan 1", "NIO  XPEV  LI", "December EV deliveries", False), ("Mid-Jan", "INFY  HDB  IBN", "India earnings", False)]),
                ("FEBRUARY 2027", [("Feb", "", "Lunar New Year spending", False), ("Mid-Feb", "BABA", "China e-commerce", False),
                                   ("Late Feb", "BIDU  NTES  MELI  NU", "Search, games, LatAm", False)]),
                ("MARCH 2027", [("Early Mar", "", "China's National People's Congress: growth target", False), ("Mid-Mar", "PDD  JD", "E-commerce", False)])]
CAL_FOOT = ("Beijing's policy meetings move China ADRs more than earnings.", "India and China are trading in opposite directions.", "All dates estimated from past timing.")
SITE_CAL = [(None, "", "China Central Economic Work Conference", "2027 policy priorities", "event", False, "Mid-Dec"),
            (None, "NIO", "December EV deliveries", "NIO, XPEV, LI monthly numbers", "data", False, "Jan 1"),
            (None, "IBN", "India bank earnings", "ICICI, HDFC", "earnings", False, "Mid-Jan"),
            (None, "BABA", "Alibaba", "E-commerce and cloud", "earnings", False, "Mid-Feb"),
            (None, "MELI", "MercadoLibre", "Latin America", "earnings", False, "Late Feb"),
            (None, "", "China National People's Congress", "Growth target", "event", False, "Early Mar"),
            (None, "PDD", "PDD Holdings", "Temu and Pinduoduo", "earnings", False, "Mid-Mar")]
CAL_NOTE = "All dates estimated from past timing."
R = {"Home deal fees": "Home deal fees", "Temu ships direct to US shoppers": "Temu ships direct to US shoppers", "EV sales in China": "EV deliveries in China"}
