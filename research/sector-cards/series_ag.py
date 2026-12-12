from prices_ag import P as PRICES
def p(t, r, b=False): return (t, r, b)
SLUG, TITLE, AFTER, PREFIX = "agriculture-food", "Agriculture + Food Supply", "china-em-adrs", "Ag"
MAP_TITLE, SERIES = "AGRICULTURE", "AGRICULTURE MAP"
DEK = "4 layers of the farm economy: farm equipment, crop inputs, grain traders, and protein producers."
NOTE = ("A split year for the farm economy. DE is +40% YTD and CF +51%, but the past three months turned down: ADM, BG, AGCO and ANDE "
        "fell 23-41% and sit 9-26% under their 50-day. FMC is -73% YTD. TSN is the one name in an uptrend. Corteva split into two "
        "companies this year, so its price history is not comparable and it is not on the cards.")
STYLES = {"Equipment": "GOLD", "Inputs": "GREEN", "Commodity": "RED", "Food": "NAVY"}
TONE = {"Equipment": "warn", "Inputs": "gain", "Commodity": "loss", "Food": "brand"}
FLAG = ("Over the 50-day", "GOLD")
FOOT1 = "DE +40% and CF +50% YTD, but the last 3 months turned: ADM, BG, AGCO down 23-29%. TSN is the uptrend."
FOOT2 = "Crop prices drive farm income, and farm income drives every layer."
L = [
dict(n="FARM EQUIPMENT", s="Tractors and combines", st="Equipment", short="Tractors, combines and irrigation.",
 what="Makers of tractors, combines and irrigation. Farmers replace equipment when crop prices and incomes are high.",
 how=["Big-ticket equipment on long cycles", "Precision ag software and parts", "Finance arms lend to farmers"],
 solid=[p("DE", "Deere: +40% YTD"), p("CNH", "CNH: Case, New Holland")], spec=[p("AGCO", "AGCO: Fendt, Massey"), p("LNN", "Lindsay: irrigation")],
 cat=["Farm aid and trade deals", "Mid-Feb earnings (DE)"], risk=["Low crop prices cut orders", "Tariffs on steel"],
 read="DE is 4% under the 50-day, 13% off its high. AGCO is 9% under, LNN 10%.", next="Mid-Feb: DE earnings (est.)  |  Early Feb: AGCO, CNH (est.)"),
dict(n="CROP INPUTS", s="Fertilizer and crop chemicals", st="Inputs", short="Fertilizer and crop protection.",
 what="Nitrogen, potash and phosphate fertilizer, plus crop chemicals. Prices follow natural gas, crop prices and planted acres.",
 how=["Nitrogen made from natural gas (CF)", "Potash and phosphate mines (NTR, MOS)", "Crop chemicals by the acre (FMC)"],
 solid=[p("CF", "CF Industries: nitrogen, +51% YTD"), p("NTR", "Nutrien: potash + retail"), p("MOS", "Mosaic: phosphate")], spec=[p("FMC", "FMC: -73% YTD"), p("IPI", "Intrepid Potash")],
 cat=["Spring planting orders", "Corn acres outlook"], risk=["Cheap gas abroad", "FMC debt and dividend cut"],
 read="MOS holds the 50-day, CF is 9% under. FMC 32% under.", next="Mid-Feb: CF, NTR, MOS earnings (est.)"),
dict(n="GRAIN TRADERS", s="Buy, store, ship, crush", st="Commodity", short="Companies that move and process grain.",
 what="Global grain merchants that store, ship and crush crops into oil and feed. Margins depend on crop flows and biofuel rules.",
 how=["Margin on moving and processing grain", "Soybean crushing for oil and meal", "Biofuel rules drive demand"],
 solid=[p("ADM", "ADM"), p("BG", "Bunge")], spec=[p("ANDE", "Andersons: grain + ethanol")],
 cat=["Biofuel blending rules", "Late-Jan earnings"], risk=["Trade disputes", "Weak crush margins"],
 read="ADM is 16% under the 50-day, BG 10%, ANDE 28%.", next="Late Jan: ADM (est.)  |  Early Feb: BG, ANDE (est.)"),
dict(n="PROTEIN + EGGS", s="Chicken, beef, eggs", st="Food", hot=True, short="Meat and egg producers.",
 what="Chicken, beef, pork and egg producers. Feed costs and animal prices set the margins.",
 how=["Margin between feed and meat prices", "Branded foods steady the swings", "Egg prices swing on bird flu"],
 solid=[p("TSN", "Tyson Foods")], spec=[p("CALM", "Cal-Maine: eggs")],
 cat=["Cheap feed", "Early-Feb earnings"], risk=["Beef cattle shortage", "Bird flu"],
 read="TSN is 7% over the 50-day. CALM is 1% under.", next="Early Feb: TSN earnings (est.)  |  Early Jan: CALM (est.)"),
]
EXTRA = {"crop-inputs": {"solid": [("CTVA", "Corteva: seeds + chemicals (split this year)")], "speculative": [("SMG", "Scotts: lawn + garden")]}}
WL_SOL = [("DE", "Equipment"), ("CNH", "Equipment"), ("CF", "Fertilizer"), ("NTR", "Fertilizer"), ("MOS", "Fertilizer"), ("ADM", "Grain"),
          ("BG", "Grain"), ("TSN", "Protein")]
WL_SPC = [("AGCO", "Equipment"), ("LNN", "Irrigation"), ("FMC", "Crop chemicals"), ("IPI", "Potash"), ("ANDE", "Grain"), ("CALM", "Eggs"), ("SMG", "Lawn + garden")]
WL_FOOT_SOL = ("Only TSN (7%) and MOS (3%) are over the 50-day. DE is 4% under.", "ADM is 16% under, BG 10%. Wait for grain names to base.")
WL_FOOT_SPC = ("FMC is 32% under the 50-day and ANDE 28%.", "CALM sits 1% under it, SMG 5% under.")
ETFS = [("MOO", "VanEck", "Agribusiness: DE, ZTS, NTR, ADM.", "Core ag", "NAVY"),
        ("DBA", "Invesco", "Ag futures: corn, soybeans, sugar, cattle.", "Crop prices", "GOLD"),
        ("VEGI", "iShares", "Ag producers and equipment.", "Ag stocks", "GREEN"),
        ("SOYB", "Teucrium", "Soybean futures.", "Soybeans", "PURP"),
        ("CORN", "Teucrium", "Corn futures.", "Corn", "RED")]
SHELF = "WEAT (wheat futures)"
ETF_FOOT = ("MOO is 4% under its 50-day, +7% YTD.", "SOYB is +20% YTD. CORN is -5%.")
CAL_SUB = "Crop reports and earnings, Dec 2026 to Feb 2027"
CAL_SECTIONS = [("THIS MONTH", [("~Dec 10", "", "USDA WASDE crop report", False)]),
                ("JANUARY 2027", [("Mid-Jan", "", "USDA final 2026 crop + WASDE", False), ("Late Jan", "ADM", "Grain margins", False)]),
                ("FEBRUARY 2027", [("Early Feb", "TSN  BG  CNH  AGCO", "Protein, grain, equipment", False), ("Mid-Feb", "DE", "2027 equipment outlook", False),
                                   ("Mid-Feb", "CF  NTR  MOS", "Fertilizer", False), ("Late Feb", "", "USDA Ag Outlook Forum: 2027 acres", False)])]
CAL_FOOT = ("USDA's monthly WASDE report moves crop prices.", "Planted acres set fertilizer and seed demand for the year.", "All dates estimated from past timing.")
SITE_CAL = [(None, "", "USDA WASDE crop report", "Monthly supply and demand", "data", False, "~Dec 10"),
            (None, "", "USDA final 2026 crop report", "Corn and soybean totals", "data", False, "Mid-Jan"),
            (None, "ADM", "ADM", "Grain margins", "earnings", False, "Late Jan"),
            (None, "TSN", "Tyson", "Protein margins", "earnings", False, "Early Feb"),
            (None, "DE", "Deere", "2027 equipment outlook", "earnings", False, "Mid-Feb"),
            (None, "CF", "CF Industries", "Nitrogen", "earnings", False, "Mid-Feb"),
            (None, "", "USDA Ag Outlook Forum", "2027 planted acres", "event", False, "Late Feb")]
CAL_NOTE = "Dates estimated from past timing."
R = {"Buy, store, ship, crush": "Store, ship, crush", "Farmers replace equipment": "Farmers replace equipment", "Margin on moving and processing grain": "Margin on moving and processing grain"}

NOTE_PRICES = "Prices: Tue Dec 8 close."
