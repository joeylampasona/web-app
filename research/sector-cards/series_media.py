from prices_media import P as PRICES
def p(t, r, b=False): return (t, r, b)
SLUG, TITLE, AFTER, PREFIX = "media-gaming", "Media, Streaming + Gaming", "travel-leisure", "Media"
MAP_TITLE, SERIES = "MEDIA + GAMING", "MEDIA + GAMING MAP"
DEK = "5 layers of media: streaming, music and audio, TV and news, video games, and movie theaters."
NOTE = ("A sharp turn in the past month: DIS is +16% and at its high, SPOT 1% from its high, RBLX +44%, CHTR +53%, CMCSA +12%. NFLX is "
        "the outlier at -37% YTD and 7% under its 50-day. EA was taken private and Roku is no longer listed, so neither is here. "
        "Live events (LYV, TKO) sit in Travel + Leisure.")
STYLES = {"Subscription": "GREEN", "Hit-driven": "PURP", "Legacy": "RED"}
TONE = {"Subscription": "gain", "Ad-driven": "warn", "Hit-driven": "violet", "Legacy": "loss"}
FLAG = ("Over the 50-day", "GOLD")
FOOT1 = "A strong month: DIS at its high, SPOT 1% off, RBLX +44%. NFLX is the laggard at -37% YTD."
FOOT2 = "Subscription = paid monthly  |  Hit-driven = lives on big releases"
L = [
dict(n="STREAMING", s="Who wins the TV screen", st="Subscription", short="Streaming video services.",
 what="Streaming services paid monthly, now adding ads and live sports. Scale and a library of hits decide the winners.",
 how=["Monthly subscriptions", "Cheaper ad-supported tiers", "Live sports to cut churn"],
 solid=[p("NFLX", "Netflix: global leader"), p("DIS", "Disney: parks + streaming")], spec=[p("SKYD", "Skydance: Paramount + CBS"), p("FUBO", "Fubo: live TV")],
 cat=["Ad tier growth", "Live sports rights"], risk=["Sports rights costs keep rising", "NFLX -37% YTD"],
 read="DIS is 4% from its high, 8% over the 50-day. NFLX is 2% under and -35% YTD.", next="Mid-Jan: NFLX earnings (est.)  |  Early Feb: DIS (est.)"),
dict(n="MUSIC + AUDIO", s="Every stream pays", st="Subscription", hot=True, short="Streaming music, labels and radio.",
 what="Music streaming, record labels and satellite radio. Labels earn on every stream; Spotify now earns more by raising prices.",
 how=["Subscriptions and price increases", "Royalties on every stream (WMG)", "Ads on free tiers and podcasts"],
 solid=[p("SPOT", "Spotify: 1% from its high")], spec=[p("WMG", "Warner Music"), p("SIRI", "SiriusXM: +62% YTD")],
 cat=["Price increases", "Early-Feb earnings (SPOT)"], risk=["AI-made music floods streams", "Label royalty fights"],
 read="SPOT is 9% from its high. WMG and SIRI are 2-3% over the 50-day.", next="Early Feb: SPOT, WMG (est.)  |  Late Jan: SIRI (est.)"),
dict(n="TV, CABLE + NEWS", s="The old guard", st="Legacy", hot=True, short="Cable, broadcast TV and news.",
 what="Cable networks, broadband and newspapers. Cord cutting shrinks TV; broadband, sports and digital news subscriptions are what grow.",
 how=["Broadband and TV bills (CMCSA, CHTR)", "Ads and fees for TV channels", "Digital news subscriptions (NYT)"],
 solid=[p("CMCSA", "Comcast: broadband + NBC"), p("FOXA", "Fox: news + sports"), p("NYT", "New York Times")], spec=[p("CHTR", "Charter: +53% in a month"), p("NWSA", "News Corp")],
 cat=["Broadband pricing", "Late-Jan earnings"], risk=["Cord cutting", "Wireless broadband competition"],
 read="CHTR is 37% over the 50-day after a 34% month. CMCSA is 10% over.", next="Late Jan: CMCSA, CHTR earnings (est.)  |  Early Feb: FOXA, NYT (est.)"),
dict(n="VIDEO GAMES", s="Hits and platforms", st="Hit-driven", hot=True, short="Game publishers and platforms.",
 what="Game publishers live on big releases; platforms like Roblox take a cut of what players spend inside games.",
 how=["Big releases drive the year", "In-game spending never stops", "Platforms take a cut of creators' sales"],
 solid=[p("TTWO", "Take-Two: GTA VI"), p("SONY", "Sony: PlayStation")], spec=[p("RBLX", "Roblox: +46% in a month")],
 none_note=None,
 cat=["GTA VI launch-window sales (Nov 19 date)", "Early-Feb earnings"], risk=["Slow year after a mega-hit", "Child safety rules (RBLX)"],
 read="RBLX is 31% over the 50-day after a 65% month. TTWO is 2% under.", next="Early Feb: TTWO, RBLX earnings (est.)"),
dict(n="MOVIE THEATERS", s="The big screen", st="Hit-driven", short="Theaters and premium screens.",
 what="Movie theaters and premium-format screens. Attendance lives and dies on the release slate.",
 how=["Ticket sales split with studios", "Food and drinks carry margins", "Premium screens charge more (IMAX)"],
 solid=[p("IMAX", "IMAX: premium screens"), p("CNK", "Cinemark: +67% YTD")], spec=[p("AMC", "AMC: debt-heavy, +108% YTD")],
 cat=["Holiday box office", "2027 release slate"], risk=["Streaming windows shrink", "AMC's debt"],
 read="CNK and IMAX are 3-5% under the 50-day. AMC is +134% YTD.", next="Holiday box office  |  Late Feb: IMAX, CNK earnings (est.)"),
]
EXTRA = {"video-games": {"speculative": [("GENI", "Genius Sports: sports data")]}}
WL_SOL = [("NFLX", "Streaming"), ("DIS", "Streaming + parks"), ("SPOT", "Music"), ("CMCSA", "Cable"), ("FOXA", "TV"), ("NYT", "News"),
          ("TTWO", "Games"), ("SONY", "Games"), ("IMAX", "Theaters"), ("CNK", "Theaters")]
WL_SPC = [("SKYD", "Streaming"), ("FUBO", "Streaming"), ("WMG", "Music"), ("SIRI", "Audio"), ("CHTR", "Cable"), ("NWSA", "News"),
          ("RBLX", "Games"), ("AMC", "Theaters"), ("GENI", "Sports data")]
WL_FOOT_SOL = ("CMCSA and DIS are 8-10% over the 50-day. NYT is 5% over.", "NFLX is the laggard: 2% under and -35% YTD.")
WL_FOOT_SPC = ("CHTR and RBLX are 31-37% over the 50-day after huge months.", "SKYD is 13% over. FUBO is 22% under.")
ETFS = [("XLC", "SPDR", "Communication services: META, GOOGL, NFLX, DIS.", "Core media", "NAVY"),
        ("ESPO", "VanEck", "Video game and esports companies.", "Games", "PURP"),
        ("HERO", "Global X", "Video games and esports.", "Games", "GOLD"),
        ("PEJ", "Invesco", "Leisure and entertainment.", "Entertainment", "GREEN"),
        ("FDN", "First Trust", "Internet, incl. NFLX.", "Streaming", "BLUE")]
SHELF = "Leveraged media ETFs: trade only, never hold"
ETF_FOOT = ("XLC is 6% over its 50-day after an 8% month.", "ESPO is 3% from its high.")
CAL_SUB = "Releases and earnings, Dec 2026 to Feb 2027"
CAL_SECTIONS = [("HOLIDAYS", [("Late Dec", "IMAX  CNK  AMC", "Holiday box office", False)]),
                ("JANUARY 2027", [("Mid-Jan", "NFLX", "Opens media earnings", False), ("Late Jan", "CMCSA  CHTR", "Broadband adds", False)]),
                ("FEBRUARY 2027", [("Early Feb", "DIS  SPOT", "Streaming and music", False), ("Early Feb", "TTWO  RBLX", "Games", False),
                                   ("Early Feb", "FOXA  NYT  WMG", "TV, news, labels", False), ("Late Feb", "IMAX  CNK", "Theaters", False)])]
CAL_FOOT = ("NFLX opens the season and sets the tone for streaming.", "GTA VI sales numbers drive TTWO this quarter.", "All dates estimated from past timing.")
SITE_CAL = [(None, "", "Holiday box office", "Theater attendance read", "event", False, "Late Dec"),
            (None, "NFLX", "Netflix", "Opens media earnings", "earnings", False, "Mid-Jan"),
            (None, "CMCSA", "Comcast", "Broadband adds", "earnings", False, "Late Jan"),
            (None, "DIS", "Disney", "Parks and streaming", "earnings", False, "Early Feb"),
            (None, "SPOT", "Spotify", "Subscribers and pricing", "earnings", False, "Early Feb"),
            (None, "TTWO", "Take-Two", "GTA VI timing", "earnings", False, "Early Feb"),
            (None, "RBLX", "Roblox", "Bookings", "earnings", False, "Early Feb")]
CAL_NOTE = "All dates estimated from past timing."
R = {"Ticket sales split with studios": "Ticket revenue split with studios", "a cut of creators' sales": "a cut of creators' earnings"}

NOTE_PRICES = "Prices: Tue Dec 8 close."
