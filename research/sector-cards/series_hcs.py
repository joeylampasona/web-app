from prices_hcs import P as PRICES
def p(t, r, b=False): return (t, r, b)
SLUG, TITLE, AFTER, PREFIX = "healthcare-services", "Healthcare Services + Insurers", "agriculture-food", "HCServices"
MAP_TITLE, SERIES = "HEALTHCARE SERVICES", "HEALTHCARE SERVICES MAP"
DEK = "6 layers of how care gets paid for and delivered: insurers, government-plan specialists, hospitals, distributors, labs and care at home, and health tech."
NOTE = ("A split month. Insurers fell on Medicare policy headlines, including a CMS audit proposal: UNH, ELV and CI are 6-7% under "
        "their 50-day, CNC fell 15% and OSCR 24% in a month. The middlemen are the strong corner: MCK, COR and CAH sit within 6% of "
        "highs, and the labs DGX and LH are 1% from theirs. CYH fell 50% in a month.")
STYLES = {"Policy-driven": "RED", "Steady": "GREEN", "Volume": "GOLD", "Growth": "PURP"}
TONE = {"Policy-driven": "loss", "Steady": "gain", "Volume": "warn", "Growth": "violet"}
FLAG = ("Near highs", "GOLD")
FOOT1 = "Insurers fell on Medicare headlines; UNH, ELV, CI 6-7% under the 50-day. Distributors and labs sit near highs."
FOOT2 = "Policy-driven = Washington sets the margin  |  Steady = paid on volume"
L = [
dict(n="MANAGED CARE", s="The big health insurers", st="Policy-driven", short="National health insurers.",
 what="Insurers that run employer, Medicare and Medicaid plans. They profit when premiums outrun medical costs; Washington sets much of both.",
 how=["Collect premiums, pay claims", "Medicare Advantage rates set by CMS", "Own pharmacies, clinics and PBMs"],
 solid=[p("UNH", "UnitedHealth"), p("ELV", "Elevance"), p("CI", "Cigna: Evernorth PBM")], spec=[p("CVS", "CVS: Aetna + pharmacies")],
 cat=["2027 Medicare Advantage rates (early Apr)", "Mid-Jan earnings (UNH)"], risk=["Medicare audit and rate policy", "Medical costs rising"],
 read="UNH, ELV and CI are 10-11% under the 50-day. UNH is 26% off its high.", next="Mid-Jan: UNH earnings (est.)  |  Late Jan: ELV, CI, CVS (est.)"),
dict(n="GOVERNMENT PLANS", s="Medicare, Medicaid, ACA", st="Policy-driven", short="Insurers built on government plans.",
 what="Insurers that live on Medicare Advantage, Medicaid and the ACA exchanges. Subsidy and rate decisions swing their stocks hardest.",
 how=["Medicare Advantage plans (HUM)", "Medicaid contracts by state (CNC, MOH)", "ACA exchange plans (OSCR)"],
 solid=[p("HUM", "Humana: Medicare, +64% YTD"), p("MOH", "Molina: Medicaid")], spec=[p("CNC", "Centene"), p("OSCR", "Oscar: ACA, -24% in a month"), p("ALHC", "Alignment: -68% YTD")],
 cat=["ACA enrollment numbers (Jan)", "Medicare rates (Apr)"], risk=["ACA subsidies and Medicaid cuts", "OSCR 18% under the 50-day"],
 read="MOH and HUM sit on the 50-day. CNC is 10% under, OSCR 20%.", next="Early Feb: HUM, CNC, MOH, OSCR earnings (est.)"),
dict(n="HOSPITALS", s="Beds and surgeries", st="Volume", short="Hospital and surgery-center operators.",
 what="For-profit hospital chains and surgery centers. Patient volume and the payer mix (private vs Medicaid) drive profit.",
 how=["Paid per admission and procedure", "Private insurance pays the most", "Surgery centers carry high margins"],
 solid=[p("HCA", "HCA: largest chain"), p("THC", "Tenet: surgery centers")], spec=[p("UHS", "Universal Health"), p("CYH", "Community Health: -50% in a month")],
 cat=["Late-Jan earnings (HCA)", "Steady patient volumes"], risk=["Medicaid cuts hit payer mix", "CYH debt"],
 read="THC and HCA hold the 50-day. CYH is 43% under after a 42% drop in a month.", next="Late Jan: HCA, THC, UHS earnings (est.)"),
dict(n="DISTRIBUTORS", s="Drugs to every pharmacy", st="Steady", hot=True, short="Drug wholesalers.",
 what="Three companies move most US prescription drugs from makers to pharmacies. Paid a thin cut on huge volume, and GLP-1 volume helps.",
 how=["A small margin on every drug shipped", "Specialty drugs and oncology clinics", "Generic drug programs"],
 solid=[p("MCK", "McKesson"), p("COR", "Cencora"), p("CAH", "Cardinal Health")], spec=[],
 none_note="Three companies own it.",
 cat=["GLP-1 volumes", "Early-Feb earnings"], risk=["Opioid settlements", "Drug pricing rules"],
 read="All three are 2-6% over the 50-day and within 7% of highs.", next="Early Feb: MCK, COR, CAH earnings (est.)"),
dict(n="LABS + CARE AT HOME", s="Tests, rehab, dialysis", st="Steady", hot=True, short="Labs, rehab, dialysis and home care.",
 what="Diagnostic labs, rehab hospitals, nursing homes, dialysis and home infusion. Aging patients mean steady volume.",
 how=["Paid per test or treatment", "Medicare is the main payer", "Aging population adds volume"],
 solid=[p("DGX", "Quest: 1% from high"), p("LH", "Labcorp: 1% from high"), p("EHC", "Encompass: rehab")], spec=[p("ENSG", "Ensign: nursing homes"), p("ACHC", "Acadia: +149% YTD"), p("DVA", "DaVita: dialysis")],
 cat=["Late-Jan earnings (DGX)", "Aging population"], risk=["Medicare rate cuts", "DVA 10% under the 50-day"],
 read="DGX and LH are 3-4% from highs, 5-7% over the 50-day. DVA is 8% under.", next="Late Jan: DGX, LH (est.)  |  Mid-Feb: DVA, EHC (est.)"),
dict(n="HEALTH TECH", s="Software for care and billing", st="Growth", short="Software and benefits for doctors and payers.",
 what="Software for doctors, hospital billing and health savings accounts. Paid on subscriptions and transactions.",
 how=["Doctor network and telehealth (DOCS)", "Claims and billing software (WAY)", "HSA custody fees (HQY)"],
 solid=[p("HQY", "HealthEquity: HSAs")], spec=[p("DOCS", "Doximity"), p("WAY", "Waystar: billing")],
 cat=["AI tools for doctors", "Early-Feb earnings"], risk=["Hospital budgets", "DOCS -33% YTD"],
 read="HQY sits on the 50-day. DOCS is 2% under, -32% YTD.", next="Early Feb: DOCS, WAY (est.)  |  Mid-Mar: HQY (est.)"),
]
EXTRA = {"labs-care-at-home": {"speculative": [("OPCH", "Option Care: home infusion"), ("CHE", "Chemed: hospice"), ("BKD", "Brookdale: senior living")]},
         "health-tech": {"speculative": [("EVH", "Evolent")]}}
WL_SOL = [("UNH", "Insurer"), ("ELV", "Insurer"), ("CI", "Insurer + PBM"), ("HUM", "Medicare plans"), ("MOH", "Medicaid plans"), ("HCA", "Hospitals"),
          ("THC", "Hospitals"), ("MCK", "Distributor"), ("COR", "Distributor"), ("CAH", "Distributor"), ("DGX", "Labs"), ("LH", "Labs"),
          ("EHC", "Rehab"), ("HQY", "Health tech")]
WL_SPC = [("CVS", "Insurer + pharmacy"), ("CNC", "Medicaid plans"), ("OSCR", "ACA plans"), ("ALHC", "Medicare plans"), ("UHS", "Hospitals"),
          ("CYH", "Hospitals"), ("ENSG", "Nursing homes"), ("ACHC", "Behavioral"), ("DVA", "Dialysis"), ("OPCH", "Home infusion"),
          ("DOCS", "Doctor network"), ("WAY", "Billing")]
WL_FOOT_SOL = ("Labs and distributors lead: LH 7% over the 50-day, COR 6%, DGX 5%.", "Insurers are under it: UNH 11%, ELV 10%, CI 10%.")
WL_FOOT_SPC = ("ENSG is 8% over the 50-day. ACHC sits on it.", "CYH is 43% under, OSCR 20%, ALHC 13%. Policy-driven: size small.")
ETFS = [("XLV", "SPDR", "All of health care: LLY, UNH, JNJ.", "Broad health", "NAVY"),
        ("IHF", "iShares", "Providers and insurers: UNH, ELV, CVS.", "Services", "RED"),
        ("XHS", "SPDR", "Equal-weight providers and services.", "Breadth", "GREEN"),
        ("IHI", "iShares", "Medical devices (see Medtech).", "Devices", "GOLD"),
        ("XBI", "SPDR", "Equal-weight biotech.", "Biotech", "PURP")]
SHELF = "Leveraged health care ETFs: trade only, never hold"
ETF_FOOT = ("XHS (equal weight) is +31% YTD and sits on its 50-day.", "IHF, heavy on insurers, is 5% under it.")
CAL_SUB = "Policy dates and earnings, Dec 2026 to Apr 2027"
CAL_SECTIONS = [("JANUARY 2027", [("Mid-Jan", "UNH", "Opens health earnings", False), ("Mid-Jan", "", "ACA enrollment totals", False),
                                  ("Late Jan", "ELV  CI  CVS  HCA", "Insurers and hospitals", False)]),
                ("FEBRUARY 2027", [("Early Feb", "HUM  CNC  MOH  OSCR", "Government plans", False), ("Early Feb", "MCK  COR  CAH", "Distributors", False),
                                   ("Early Feb", "", "CMS advance notice: 2027 Medicare rates", False)]),
                ("APRIL 2027", [("Early Apr", "", "CMS final 2027 Medicare Advantage rates", False)])]
CAL_FOOT = ("The Medicare rate notice in Feb and final rates in Apr move every insurer.", "Distributors and labs report steady volume: the calm corner.", "All dates estimated from past timing.")
SITE_CAL = [(None, "UNH", "UnitedHealth", "Opens health earnings", "earnings", False, "Mid-Jan"),
            (None, "", "ACA enrollment totals", "Exchange sign-ups", "data", False, "Mid-Jan"),
            (None, "ELV", "Elevance", "Medical cost trend", "earnings", False, "Late Jan"),
            (None, "HCA", "HCA Healthcare", "Patient volumes", "earnings", False, "Late Jan"),
            (None, "HUM", "Humana", "Medicare Advantage", "earnings", False, "Early Feb"),
            (None, "MCK", "McKesson", "Drug volumes", "earnings", False, "Early Feb"),
            (None, "", "CMS advance notice", "Proposed 2027 Medicare Advantage rates", "event", False, "Early Feb"),
            (None, "", "CMS final rate notice", "Final 2027 Medicare Advantage rates", "event", False, "Early Apr")]
CAL_NOTE = "All dates estimated from past timing."
R = {}

NOTE_PRICES = "Prices: Tue Dec 8 close."
