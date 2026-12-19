from prices_gold import P as PRICES
def p(t, r, b=False): return (t, r, b)
SLUG, TITLE, AFTER, PREFIX = "gold-silver-miners", "Gold + Silver Miners", "semicap-equipment", "Gold"
MAP_TITLE, SERIES = "GOLD + SILVER", "GOLD + SILVER MAP"
DEK = "6 layers of precious metals stocks: senior gold miners, mid-tier gold, South African miners, royalties and streaming, silver miners, and developers."
NOTE = ("Gold ran to about $5,600 in late January, then crashed in early February. On Dec 8 it was near $3,760: -13% YTD, -8% in a month "
        "and 33% off the high. Silver fell harder: -38% YTD and 63% off its high. The royalty companies held up best: FNV, WPM, RGLD and "
        "OR all sit over their 50-day, FNV 7% from its high. Silver miners were the weakest corner. Gold also appears in Critical Minerals.")
STYLES = {"Producer": "GOLD", "Royalty": "GREEN", "High beta": "RED", "Developer": "PURP"}
TONE = {"Producer": "warn", "Royalty": "gain", "High beta": "loss", "Developer": "violet"}
FLAG = ("Over the 50-day", "GOLD")
FOOT1 = "Gold \\$3,780: 32% off its January peak. Silver 63% off. Royalties hold the 50-day; silver miners are the weakest."
FOOT2 = "Miners move 2-3x the metal, both ways."
L = [
dict(n="SENIOR GOLD", s="The biggest producers", st="Producer", short="The largest gold miners.",
 what="The largest gold producers. Costs are mostly fixed, so profit swings much more than the gold price.",
 how=["Mine and sell gold at the spot price", "Costs per ounce mostly fixed", "Dividends and share repurchases"],
 solid=[p("NEM", "Newmont: largest"), p("AEM", "Agnico Eagle: lowest risk"), p("B", "Barrick")], spec=[p("AU", "AngloGold"), p("KGC", "Kinross: -31% YTD")],
 cat=["Gold price", "Mid-Feb earnings and 2027 guidance"], risk=["Gold keeps falling", "Cost inflation"],
 read="AEM and NEM sit 4-5% under the 50-day. B is 7% under, KGC 11%.", next="Mid-Feb: NEM, AEM, B earnings (est.)"),
dict(n="MID-TIER GOLD", s="Growth producers", st="High beta", short="Mid-size gold miners.",
 what="Mid-size producers with new mines ramping up. More upside on growth, more risk on any mine problem.",
 how=["New mines add ounces", "Higher costs than seniors", "Takeover targets for seniors"],
 solid=[p("AGI", "Alamos"), p("IAG", "IAMGOLD")], spec=[p("EQX", "Equinox: -31% YTD"), p("OGC", "OceanaGold"), p("CGAU", "Centerra: +39% YTD")],
 cat=["Mine ramp-ups", "Takeovers"], risk=["Mine delays", "Gold price"],
 read="IAG sits 1% under the 50-day. EQX is 9% under and 51% off its high.", next="Mid-Feb: AGI, IAG earnings (est.)"),
dict(n="SOUTH AFRICA", s="Deep mines, big swings", st="High beta", short="South African gold and PGM miners.",
 what="South African gold and platinum-group miners. Deep, costly mines and a rand exposure make them swing hardest.",
 how=["Deep underground mines", "Costs in rand, sales in dollars", "Platinum and palladium (SBSW)"],
 solid=[p("GFI", "Gold Fields"), p("HMY", "Harmony")], spec=[p("DRD", "DRDGOLD: tailings"), p("SBSW", "Sibanye: -42% YTD")],
 cat=["Gold price", "Rand weakness"], risk=["Power and labor issues", "Rand strength"],
 read="GFI sits on the 50-day, the strongest miner here. HMY is 7% under.", next="Late Feb: GFI, HMY results (est.)"),
dict(n="ROYALTIES + STREAMING", s="Own the ounces", st="Royalty", hot=True, short="Royalty and streaming companies.",
 what="Companies that pay miners up front for a cut of future gold and silver. No mining costs, so they hold up best when metal falls.",
 how=["Pay upfront for a share of output", "No operating costs", "Diversified across many mines"],
 solid=[p("FNV", "Franco-Nevada: 7% from high"), p("WPM", "Wheaton: silver + gold"), p("RGLD", "Royal Gold")], spec=[p("OR", "OR Royalties"), p("TFPM", "Triple Flag")],
 cat=["New stream deals", "Mid-Feb earnings"], risk=["Gold price", "Mine operator problems"],
 read="RGLD, WPM and FNV are 2-4% over the 50-day. FNV is +20% YTD, gold -17%.", next="Mid-Feb: RGLD (est.)  |  Early Mar: FNV, WPM (est.)"),
dict(n="SILVER MINERS", s="The high-beta metal", st="High beta", short="Silver producers.",
 what="Silver producers. Silver swings harder than gold, and the miners swing harder than silver.",
 how=["Silver at the spot price", "Gold and base metals as by-products", "Fixed costs magnify moves"],
 solid=[p("PAAS", "Pan American")], spec=[p("AG", "First Majestic"), p("HL", "Hecla"), p("CDE", "Coeur")],
 cat=["Silver price", "Industrial (solar) demand"], risk=["Silver 63% off its high", "High costs"],
 read="Weakest layer: AG is 17% under the 50-day, PAAS 11%. HL and AG are 64-66% off highs.", next="Mid-Feb: PAAS, HL, CDE earnings (est.)"),
dict(n="DEVELOPERS", s="Mines not built yet", st="Developer", short="Companies building their first mine.",
 what="Companies with large deposits but no mine yet. Valued on the gold in the ground and the cost to dig it out.",
 how=["Permits, then financing, then build", "Value tied to the metal price", "Often bought by producers"],
 solid=[], spec=[p("SA", "Seabridge: KSM project"), p("PPTA", "Perpetua: gold + antimony")],
 none_note="Developers are all speculative until a mine runs.",
 cat=["Permits and financing", "Takeovers"], risk=["Funding in a falling market", "Build-cost overruns"],
 read="PPTA is 8% under the 50-day. SA is 9% under.", next="Project milestones (dates vary)"),
]
EXTRA = {"silver-miners": {"speculative": [("EXK", "Endeavour Silver"), ("FSM", "Fortuna"), ("SSRM", "SSR Mining"), ("SVM", "Silvercorp")]}}
WL_SOL = [("NEM", "Senior gold"), ("AEM", "Senior gold"), ("B", "Senior gold"), ("AGI", "Mid-tier"), ("IAG", "Mid-tier"), ("GFI", "South Africa"),
          ("HMY", "South Africa"), ("FNV", "Royalty"), ("WPM", "Streaming"), ("RGLD", "Royalty"), ("PAAS", "Silver")]
WL_SPC = [("AU", "Senior gold"), ("KGC", "Senior gold"), ("EQX", "Mid-tier"), ("OGC", "Mid-tier"), ("CGAU", "Mid-tier"), ("DRD", "South Africa"),
          ("SBSW", "PGMs"), ("OR", "Royalty"), ("TFPM", "Royalty"), ("AG", "Silver"), ("HL", "Silver"), ("CDE", "Silver"), ("SA", "Developer"), ("PPTA", "Developer")]
WL_FOOT_SOL = ("Royalties lead: RGLD 4% over the 50-day, WPM 3%, FNV 2%. GFI on it.", "PAAS is 11% under, B 7%. Miners need gold to turn first.")
WL_FOOT_SPC = ("OR and TFPM sit right on the 50-day.", "AG is 17% under, HL 13%, SBSW 13%. Silver is still falling.")
ETFS = [("GLD", "SPDR", "Physical gold.", "The metal", "GOLD"),
        ("SLV", "iShares", "Physical silver.", "The metal", "BLUE"),
        ("GDX", "VanEck", "Large gold miners: NEM, AEM, WPM.", "Gold miners", "NAVY"),
        ("GDXJ", "VanEck", "Junior and mid-tier gold miners.", "Higher beta", "RED"),
        ("SIL", "Global X", "Silver miners.", "Silver miners", "PURP")]
SHELF = "NUGT, AGQ (leveraged: trade only, never hold)"
ETF_FOOT = ("GDX sits 5% under its 50-day. GLD is 6% under, SLV 13%.", "Miners held up better than silver this month.")
CAL_SUB = "Rates, the dollar and earnings, Dec 2026 to Mar 2027"
CAL_SECTIONS = [("THIS MONTH", [("Wed Dec 9", "GLD", "Fed decision: gold moves with real rates", True), ("Mid-Dec", "", "US CPI", False)]),
                ("JANUARY 2027", [("Late Jan", "GLD", "World Gold Council Q4 demand report", False), ("Late Jan", "", "Fed meeting", False)]),
                ("FEBRUARY 2027", [("Mid-Feb", "NEM  AEM  B  AGI", "Seniors: 2027 guidance", False), ("Mid-Feb", "PAAS  HL  CDE", "Silver miners", False),
                                   ("Late Feb", "GFI  HMY", "South Africa", False)]),
                ("MARCH 2027", [("Early Mar", "FNV  WPM", "Royalties", False)])]
CAL_FOOT = ("Gold trades on real rates and the dollar: the Fed matters most.", "Miners' 2027 cost guidance in February sets the margins.", "Dates estimated from past timing except the Fed.")
SITE_CAL = [("2026-12-09", "", "Fed rate decision", "Gold moves with real rates", "event", True, None),
            (None, "", "US CPI", "Inflation read", "data", False, "Mid-Dec"),
            (None, "NEM", "Newmont", "2027 guidance", "earnings", False, "Mid-Feb"),
            (None, "AEM", "Agnico Eagle", "2027 guidance", "earnings", False, "Mid-Feb"),
            (None, "PAAS", "Pan American Silver", "Silver costs", "earnings", False, "Mid-Feb"),
            (None, "FNV", "Franco-Nevada", "Royalty income", "earnings", False, "Early Mar")]
CAL_NOTE = "Dates estimated from past timing, except the Fed."
R = {"Mine and sell gold at the spot price": "Mine gold and get the spot price", "Often bought by producers": "Often taken over by producers"}

NOTE_PRICES = "Prices: Tue Dec 8 close."
