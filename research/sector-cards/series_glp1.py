from prices_glp1 import P as PRICES
def p(t, r, b=False): return (t, r, b)
SLUG, TITLE, AFTER, PREFIX = "obesity-glp1", "Obesity + GLP-1", "brands-restaurants", "GLP1"
MAP_TITLE, SERIES = "OBESITY + GLP-1", "OBESITY + GLP-1 MAP"
DEK = "5 layers of the weight-loss drug trade: the two leaders, the next-gen pipeline, telehealth, the supply chain, and the names said to lose."
NOTE = ("Lilly won 2026: its pill Foundayo was approved Apr 1, and LLY is +33% YTD, 3% from its high, while NVO is -20%. "
        "Telehealth broke: HIMS fell 45% in a month after a Q3 loss and an FDA vow to restrict copycat GLP-1 pills. The feared losers held up: "
        "MDLZ is 3% from its high and RMD sits over its 50-day. LLY and NVO also appear in Biotech.")
STYLES = {"Leader": "NAVY", "Pipeline": "PURP", "Picks + shovels": "GREEN", "Said to lose": "RED"}
TONE = {"Leader": "brand", "Pipeline": "violet", "Picks + shovels": "gain", "Said to lose": "loss"}
FLAG = ("Within 5% of highs", "GOLD")
FOOT1 = "LLY +32% YTD, NVO -21%. HIMS -45% in a month. Snack makers and RMD shrugged off the threat."
FOOT2 = "Picks + shovels = paid on volume, whoever's drug wins."
L = [
dict(n="THE LEADERS", s="Lilly vs Novo", st="Leader", hot=True, short="The two companies that own the market.",
 what="Lilly (Zepbound, Mounjaro, the Foundayo pill) and Novo (Wegovy, Ozempic) sell nearly all GLP-1 drugs. Lilly has taken the lead.",
 how=["Weekly shots and now daily pills", "Cash-pay direct-to-patient pharmacies", "Medicare and employer coverage widen the market"],
 solid=[p("LLY", "Lilly: Zepbound + Foundayo pill"), p("NVO", "Novo: Wegovy, -20% YTD")], spec=[],
 none_note="The pure-play challengers sit in Next-Gen Pipeline.",
 cat=["Foundayo pill launch ramp", "Early-Feb earnings"], risk=["Price cuts for coverage", "NVO losing share"],
 read="LLY is 3% from its high, 8% over the 50-day. NVO is 36% off its high.", next="Early Feb: LLY, NVO earnings (est.)"),
dict(n="NEXT-GEN PIPELINE", s="Who is third", st="Pipeline", short="Drugs aiming to be better, longer or cheaper.",
 what="The next wave: monthly shots, new pills and muscle-sparing drugs. Data readouts move these stocks 30-50% in a day.",
 how=["Trial data drives the stock", "Partnership or buyout by big pharma", "Approval years away for most"],
 solid=[p("AMGN", "Amgen: MariTide monthly shot")], spec=[p("VKTX", "Viking: shot + pill", True), p("RYTM", "Rhythm: rare obesity"), p("GPCR", "Structure: pill, -74% YTD", True)],
 cat=["Trial readouts", "Buyouts by big pharma"], risk=["Failed or messy data", "GPCR and ALT down 61-74% YTD"],
 read="AMGN is 1% from its high. RYTM is 19% over the 50-day. GPCR is 15% under.", next="Data readouts through 2027 (dates vary)"),
dict(n="TELEHEALTH", s="Cash-pay weight loss", st="Said to lose", short="Online clinics prescribing GLP-1s.",
 what="Online clinics that prescribe weight-loss drugs for cash. Copycat compounded drugs built the business; the FDA is now closing that door.",
 how=["Monthly subscriptions", "Compounded or branded drugs", "Cross-sell other treatments"],
 solid=[], spec=[p("HIMS", "Hims & Hers: -45% in a month", True)],
 none_note="No solid pick here after the FDA crackdown.",
 cat=["Branded drug partnerships", "Late-Feb earnings"], risk=["FDA limits on copycat GLP-1s", "Profit outlook cut in Q3"],
 read="HIMS is 39% under the 50-day and -57% YTD.", next="Late Feb: HIMS earnings (est.)"),
dict(n="SUPPLY CHAIN", s="Pens, vials, plants", st="Picks + shovels", hot=True, short="Makers of pens, vials and manufacturing tools.",
 what="Companies that supply the injection pens, vial parts and manufacturing tools behind GLP-1 drugs. Paid on volume whoever wins.",
 how=["Pen and vial components per dose", "Lab and production equipment", "Long contracts with drugmakers"],
 solid=[p("TMO", "Thermo Fisher: tools + manufacturing"), p("WST", "West: injection components"), p("BDX", "Becton Dickinson: syringes")], spec=[],
 none_note="Big, diversified names only.",
 cat=["GLP-1 volume growth", "Late-Jan earnings"], risk=["Drugmakers bring work in-house", "WST 6% under the 50-day"],
 read="TMO and BDX are within 3% of highs. WST is 6% under the 50-day.", next="Late Jan: TMO (est.)  |  Early Feb: BDX, WST (est.)"),
dict(n="SAID TO LOSE", s="Snacks, sleep, gyms", st="Said to lose", short="The names the market feared GLP-1s would hurt.",
 what="Snack makers, sleep-apnea devices and gyms were sold off when GLP-1s took off. So far, most have held up.",
 how=["Fewer calories eaten (snacks)", "Weight loss can ease sleep apnea (RMD)", "Gyms could gain new members"],
 solid=[p("MDLZ", "Mondelez: Oreo, 3% from high"), p("HSY", "Hershey"), p("RMD", "ResMed: CPAP")], spec=[p("KHC", "Kraft Heinz"), p("CAG", "Conagra"), p("PLNT", "Planet Fitness")],
 cat=["Volumes holding up", "Early-Feb earnings"], risk=["Volumes fall as pill use grows", "CAG -17% YTD"],
 read="MDLZ is 3% from its high. HSY is 7% over the 50-day, RMD 1%.", next="Late Jan: RMD (est.)  |  Early Feb: MDLZ, HSY (est.)"),
]
EXTRA = {"next-gen-pipeline": {"speculative": [("ALT", "Altimmune: -61% YTD")]}}
WL_SOL = [("LLY", "Leader"), ("NVO", "Leader"), ("AMGN", "Pipeline"), ("TMO", "Supply chain"), ("WST", "Supply chain"), ("BDX", "Supply chain"),
          ("MDLZ", "Snacks"), ("HSY", "Snacks"), ("RMD", "Sleep apnea")]
WL_SPC = [("VKTX", "Pipeline"), ("RYTM", "Pipeline"), ("GPCR", "Pipeline"), ("ALT", "Pipeline"), ("HIMS", "Telehealth"), ("KHC", "Food"),
          ("CAG", "Food"), ("PLNT", "Gyms")]
WL_FOOT_SOL = ("LLY, AMGN, TMO and BDX are 4-8% over the 50-day and near highs.", "WST is the only one under: 7% below.")
WL_FOOT_SPC = ("RYTM is 19% over the 50-day. VKTX is 9% over after a 20% month.", "HIMS is 39% under, ALT 30%. Binary names: size small.")
ETFS = [("XLV", "SPDR", "Health care: LLY, JNJ, ABBV, UNH.", "Core health care", "NAVY"),
        ("IBB", "iShares", "Large biotech: AMGN, VRTX, GILD.", "Large biotech", "GREEN"),
        ("XBI", "SPDR", "Equal-weight biotech, more small caps.", "Pipeline bets", "PURP"),
        ("XLP", "SPDR", "Staples, incl. snack makers.", "The other side", "GOLD"),
        ("PBJ", "Invesco", "Food and beverage companies.", "Food", "RED")]
SHELF = "LLYX (2x Lilly: trade only, never hold)"
ETF_FOOT = ("IBB is 2% from its high, +32% YTD. XLV is +20%.", "XLP is 2% from its high: the snack trade never broke.")
CAL_SUB = "Launches, data and earnings, Dec 2026 to Feb 2027"
CAL_SECTIONS = [("JANUARY 2027", [("Mid-Jan", "LLY  NVO", "2027 outlooks at the JPM conference", False), ("Late Jan", "TMO  RMD", "Supply chain and sleep", False)]),
                ("FEBRUARY 2027", [("Early Feb", "LLY  NVO", "Earnings: pill launch numbers", False), ("Early Feb", "AMGN", "MariTide update", False),
                                   ("Early Feb", "MDLZ  HSY", "Snack volumes", False), ("Late Feb", "HIMS", "Telehealth after the FDA move", False)]),
                ("2027", [("Ongoing", "VKTX  GPCR  RYTM", "Trial readouts", False)])]
CAL_FOOT = ("Prescription data every week shows the Lilly vs Novo race.", "Pipeline readouts can move a stock 30-50% in a day.", "All dates estimated from past timing.")
SITE_CAL = [(None, "LLY", "JPM Healthcare Conference", "2027 outlooks", "event", False, "Mid-Jan"),
            (None, "LLY", "Eli Lilly", "Foundayo launch numbers", "earnings", False, "Early Feb"),
            (None, "NVO", "Novo Nordisk", "Wegovy share", "earnings", False, "Early Feb"),
            (None, "AMGN", "Amgen", "MariTide update", "earnings", False, "Early Feb"),
            (None, "HIMS", "Hims & Hers", "After the FDA move", "earnings", False, "Late Feb")]
CAL_NOTE = "All dates estimated from past timing. Trial readout dates vary."
R = {"Buyouts by big pharma": "Takeovers by big pharma", "Cross-sell other treatments": "Add other treatments", "Partnership or buyout by big pharma": "Partnership or takeover by big pharma", "sell nearly all GLP-1 drugs": "make nearly all GLP-1 drugs", "were sold off when": "fell when"}

NOTE_PRICES = "Prices: Tue Dec 8 close."
