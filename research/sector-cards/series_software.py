from prices_software import P as PRICES
def p(t, r, b=False): return (t, r, b)
SLUG, TITLE, AFTER, PREFIX = "software", "Software + SaaS", "dividend-stocks", "Software"
MAP_TITLE, SERIES = "SOFTWARE", "SOFTWARE MAP"
DEK = "10 layers of software: CRM, IT workflow, finance and HR suites, payroll, design, databases, DevOps, vertical software, documents and chip design."
NOTE = ("2026 has been the year AI agents put per-seat software on trial. The big seat-based names fell hard: INTU -57% YTD, ORCL -51%, "
        "NOW -44%, HUBS -52%, MNDY -54%, CRM -31%. The winners were narrower: vertical software (MANH at its high, PCOR), developer tools "
        "(GTLB, FROG near highs), payroll (PCTY, PAYC) and documents (BOX, DOCU). Cybersecurity has its own series.")
STYLES = {"Seat-based": "RED", "Usage-based": "GREEN", "Vertical": "BLUE", "Platform": "GOLD"}
TONE = {"Seat-based": "loss", "Usage-based": "gain", "Vertical": "brand", "Platform": "warn"}
FLAG = ("Holding near highs", "GOLD")
FOOT1 = "AI agents hit per-seat software: NOW, INTU, ORCL, HUBS -44 to -57% YTD. Niche tools held up."
FOOT2 = "Seat-based = paid per user  |  Usage-based = paid per use  |  Vertical = one industry  |  Platform = suites"
L = [
dict(n="CRM + FRONT OFFICE", s="Sales and marketing tools", st="Seat-based", short="Sales, service and marketing software.",
 what="Software sales and support teams live in all day. Priced per user, which is why AI agents that replace reps are a threat.",
 how=["Charge per user per month", "Sell more modules to the same customers", "Add AI agents as a paid upgrade"],
 solid=[p("CRM", "Salesforce: the CRM leader"), p("HUBS", "HubSpot: small-business CRM")], spec=[p("FRSH", "Freshworks: low-cost CRM")],
 cat=["Agentforce adoption numbers", "Early-Mar earnings (CRM)"], risk=["AI agents mean fewer paid seats", "HUBS -52% YTD"],
 read="CRM and HUBS are 23% under the 50-day. HUBS is -58% YTD.", next="Late Feb: CRM earnings (est.)  |  Mid-Feb: HUBS (est.)"),
dict(n="IT WORKFLOW", s="Tickets, projects, automation", st="Seat-based", short="Workflow tools for IT and project teams.",
 what="Software that routes work: IT tickets, project boards, approvals and bots. Hit hardest by the idea that AI agents do the work.",
 how=["Per-seat licenses for IT and project teams", "Expand across departments", "Charge for AI agents on top"],
 solid=[p("NOW", "ServiceNow: IT workflow leader"), p("TEAM", "Atlassian: Jira + Confluence")], spec=[p("MNDY", "monday.com: work boards"), p("ASAN", "Asana: project tracking"), p("PATH", "UiPath: automation bots")],
 cat=["Late-Jan earnings (NOW)", "AI agent pricing"], risk=["AI agents replace seats", "NOW -44% YTD"],
 read="Hardest hit: NOW is 34% under the 50-day, TEAM 30%, MNDY 24%.", next="Late Jan: NOW earnings (est.)  |  Early Feb: TEAM (est.)"),
dict(n="FINANCE + HR SUITES", s="Taxes, books, payroll suites", st="Platform", short="Back-office suites for finance and HR.",
 what="The suites companies and households run their money and people through: taxes, accounting, HR and ERP.",
 how=["Subscriptions for tax, accounting, HR", "Hard to switch once installed", "Upsell payments and AI assistants"],
 solid=[p("INTU", "Intuit: TurboTax, QuickBooks"), p("WDAY", "Workday: HR + finance"), p("SAP", "SAP: global ERP")], spec=[],
 none_note="The small caps here sit in Payroll + Spend.",
 cat=["Tax season starts in Jan (INTU)", "Late-Feb earnings (WDAY)"], risk=["AI tax and bookkeeping tools", "INTU -57% YTD"],
 read="INTU is -58% YTD and 11% under the 50-day. SAP and WDAY are 11-13% under.", next="Late Feb: INTU, WDAY earnings (est.)  |  Late Jan: SAP (est.)"),
dict(n="PAYROLL + SPEND", s="Pay people, pay bills", st="Vertical", hot=True, short="Payroll and bill-pay software for mid-size firms.",
 what="Payroll, HR and bill-pay for small and mid-size companies. Paid per employee and per payment, so AI does not cut the count.",
 how=["Charge per employee on payroll", "Earn interest on client funds", "Take a fee on every bill paid"],
 solid=[p("PAYC", "Paycom: payroll, +64% YTD"), p("PCTY", "Paylocity: payroll + HR")], spec=[p("BILL", "BILL: small-business bill pay")],
 cat=["Hiring holding up", "Early-Feb earnings"], risk=["Rate cuts lower interest on client cash", "Layoffs shrink headcount"],
 read="PCTY and BILL hold the 50-day. PAYC sits 2% under.", next="Early Feb: PAYC, PCTY earnings (est.)  |  Early Feb: BILL (est.)"),
dict(n="CREATIVE + DESIGN", s="Design, video, 3D", st="Seat-based", short="Tools for designers, engineers and game makers.",
 what="Software for design, video, architecture and game engines. AI image and video tools are now competing for the same work.",
 how=["Per-seat creative and engineering licenses", "Game engine fees per install", "Add AI generation credits"],
 solid=[p("ADBE", "Adobe: Photoshop, Premiere"), p("ADSK", "Autodesk: AutoCAD, Revit")], spec=[p("FIG", "Figma: product design"), p("U", "Unity: game engine")],
 cat=["ADBE earnings mid-Dec (est.)", "AI credits as a new revenue line"], risk=["AI image and video tools", "FIG -53% YTD"],
 read="ADBE is -41% YTD. ADSK is 7% under the 50-day. U is 6% from its high.", next="Mid-Dec: ADBE earnings (est.)  |  Late Feb: ADSK (est.)"),
dict(n="DATABASES + DATA CLOUD", s="Where the data lives", st="Usage-based", short="Databases and data warehouses, paid by usage.",
 what="Databases and data clouds that store and query company data. Paid by how much they compute, so AI workloads can add usage.",
 how=["Charge by compute and storage used", "AI apps need more data queries", "ORCL also rents AI data centers"],
 solid=[p("ORCL", "Oracle: database + AI cloud"), p("SNOW", "Snowflake: data cloud"), p("MDB", "MongoDB: app database")], spec=[p("ESTC", "Elastic: search")],
 cat=["ORCL earnings mid-Dec (est.)", "AI workloads lift usage"], risk=["ORCL debt for AI data centers", "Usage slows if budgets tighten"],
 read="ORCL is -51% YTD and 20% under the 50-day. SNOW is 13% under it.", next="Mid-Dec: ORCL earnings (est.)  |  Late Feb: SNOW (est.)"),
dict(n="OBSERVABILITY + DEVOPS", s="Tools for software builders", st="Usage-based", hot=True, short="Monitoring and developer tools.",
 what="Tools developers use to ship and monitor code. More AI-written code means more code to test, store and watch.",
 how=["Charge per server, log or pipeline", "Grow with cloud usage", "AI coding adds more code to manage"],
 solid=[p("DDOG", "Datadog: monitoring leader"), p("GTLB", "GitLab: DevOps platform")], spec=[p("DT", "Dynatrace: monitoring"), p("FROG", "JFrog: software supply chain")],
 cat=["AI coding means more code", "Early-Feb earnings"], risk=["Cloud cost cutting", "DDOG 15% under the 50-day"],
 read="FROG holds the 50-day, GTLB is 5% under. DDOG is 24% under.", next="Early Feb: DDOG, DT (est.)  |  Mid-Feb: FROG (est.)"),
dict(n="VERTICAL SOFTWARE", s="One industry, done deep", st="Vertical", hot=True, short="Software built for one industry.",
 what="Software built for a single industry: pharma, government, warehouses, construction, insurance. Deep workflows AI cannot easily replace.",
 how=["Own one industry's core workflow", "Very high switching costs", "Price per site, contract or volume"],
 solid=[p("VEEV", "Veeva: pharma"), p("TYL", "Tyler: local government"), p("MANH", "Manhattan: warehouses")], spec=[p("PCOR", "Procore: construction"), p("GWRE", "Guidewire: insurance"), p("IOT", "Samsara: fleets")],
 cat=["Sticky, mission-critical contracts", "Late-Jan earnings (MANH)"], risk=["Slower IT budgets", "Valuations still rich"],
 read="MANH and PCOR are 8-9% from highs. VEEV and GWRE are under the 50-day.", next="Late Jan: MANH (est.)  |  Early Mar: VEEV (est.)"),
dict(n="DOCS + COMMUNICATION", s="Sign, store, call, text", st="Seat-based", hot=True, short="E-signature, file storage, video and messaging.",
 what="Software for signing, storing and talking: e-signatures, cloud files, video calls and texting APIs.",
 how=["Per-seat plans for docs and meetings", "TWLO charges per message", "Upsell AI search and summaries"],
 solid=[p("DOCU", "DocuSign: e-signature"), p("ZM", "Zoom: video + phone"), p("TWLO", "Twilio: messaging APIs")], spec=[p("BOX", "Box: content cloud"), p("RNG", "RingCentral: cloud phones")],
 cat=["AI agreement tools (DOCU)", "Early-Mar earnings (DOCU, BOX)"], risk=["Microsoft bundles rivals", "TWLO 20% under the 50-day"],
 read="BOX is 10% from its high, DOCU 12%. TWLO is 26% under the 50-day.", next="Early Mar: DOCU, BOX (est.)  |  Late Feb: ZM (est.)"),
dict(n="CHIP DESIGN SOFTWARE", s="The EDA duopoly", st="Platform", short="Software every chip is designed with.",
 what="Two companies make the software used to design nearly every chip. AI chip demand drives their bookings.",
 how=["Multi-year licenses to chipmakers", "Sell IP blocks for chip designs", "Grow with every new AI chip"],
 solid=[p("CDNS", "Cadence"), p("SNPS", "Synopsys: owns Ansys")], spec=[],
 none_note="A two-company duopoly; no small names worth listing.",
 cat=["AI chip design starts", "Mid-Feb earnings"], risk=["China export limits", "SNPS 9% under the 50-day"],
 read="CDNS is 7% and SNPS 4% under the 50-day.", next="Mid-Feb: CDNS, SNPS earnings (est.)"),
]
EXTRA = {"it-workflow": {"speculative": [("PEGA", "Pegasystems: workflow"), ("NTNX", "Nutanix: hybrid cloud")]},
         "vertical-software": {"solid": [("ROP", "Roper: software roll-up")], "speculative": [("APPF", "AppFolio: property")]}}
WL_SOL = [("CRM", "Front office"), ("HUBS", "Front office"), ("NOW", "IT workflow"), ("TEAM", "IT workflow"), ("INTU", "Finance suite"),
          ("WDAY", "HR + finance"), ("SAP", "ERP"), ("PAYC", "Payroll"), ("PCTY", "Payroll"), ("ADBE", "Creative"), ("ADSK", "Design"),
          ("ORCL", "Database"), ("SNOW", "Data cloud"), ("MDB", "Database"), ("DDOG", "Observability"), ("GTLB", "DevOps"),
          ("VEEV", "Vertical"), ("TYL", "Vertical"), ("MANH", "Vertical"), ("DOCU", "Docs")]
WL_SPC = [("FRSH", "Front office"), ("MNDY", "IT workflow"), ("ASAN", "IT workflow"), ("PATH", "Automation"), ("BILL", "Spend"),
          ("FIG", "Design"), ("U", "Game engine"), ("ESTC", "Search"), ("DT", "Observability"), ("FROG", "DevOps"), ("PCOR", "Vertical"),
          ("GWRE", "Vertical"), ("IOT", "Vertical"), ("BOX", "Docs"), ("RNG", "Comms"), ("TWLO", "Comms"), ("ZM", "Comms"), ("CDNS", "Chip design")]
WL_FOOT_SOL = ("Two markets: TYL, ROP, PCTY and DOCU are 4-5% over the 50-day.", "NOW is 34% under, TEAM 30%, TWLO 26%. Wait for a base before touching them.")
WL_FOOT_SPC = ("BILL is 15% over the 50-day, U 13%, PCOR 10%. Extended.", "MNDY and PATH are 24-28% under. Falling knives until they base.")
ETFS = [("IGV", "iShares", "Large software: MSFT, ORCL, CRM, NOW, PLTR.", "Core software", "NAVY"),
        ("XSW", "SPDR", "Equal-weight software, more mid caps.", "Breadth", "GOLD"),
        ("WCLD", "WisdomTree", "Equal-weight cloud SaaS.", "Pure SaaS", "GREEN"),
        ("SKYY", "First Trust", "Cloud infrastructure and software.", "Cloud", "BLUE"),
        ("CLOU", "Global X", "Cloud software and services.", "Cloud SaaS", "PURP")]
SHELF = "Leveraged software ETFs: trade only, never hold"
ETF_FOOT = ("XSW (equal weight) is 3% under its 50-day. IGV is 6% under.", "Equal weight beat the big names this year: the giants dragged.")
CAL_SUB = "Software earnings that set the tone, Dec 2026 to Mar 2027"
CAL_SECTIONS = [("THIS MONTH", [("Mid-Dec", "ORCL", "AI cloud backlog and debt", False), ("Mid-Dec", "ADBE", "AI credits vs AI rivals", False)]),
                ("JANUARY 2027", [("Late Jan", "NOW", "AI agent pricing; sets the tone", False), ("Late Jan", "SAP  MANH", "ERP and supply chain", False),
                                  ("Late Jan", "INTU", "Tax season starts", False)]),
                ("FEBRUARY 2027", [("Early Feb", "TEAM  DDOG  GTLB", "Seats vs usage", False), ("Early Feb", "PAYC  PCTY", "Payroll", False),
                                   ("Mid-Feb", "CDNS  SNPS  HUBS", "Chip design, CRM", False), ("Late Feb", "CRM  WDAY  SNOW", "The big three", False)]),
                ("MARCH 2027", [("Early Mar", "DOCU  BOX  VEEV", "Docs and vertical", False)])]
CAL_FOOT = ("Watch seat counts: are AI agents shrinking paid users?", "Usage-based and vertical names have held up.", "All dates estimated from past timing.")
SITE_CAL = [(None, "ORCL", "Oracle", "AI cloud backlog and debt", "earnings", False, "Mid-Dec"),
            (None, "ADBE", "Adobe", "AI credits vs AI rivals", "earnings", False, "Mid-Dec"),
            (None, "NOW", "ServiceNow", "AI agent pricing", "earnings", False, "Late Jan"),
            (None, "SAP", "SAP", "ERP cloud", "earnings", False, "Late Jan"),
            (None, "MANH", "Manhattan Associates", "Supply chain software", "earnings", False, "Late Jan"),
            (None, "TEAM", "Atlassian", "Seats vs AI", "earnings", False, "Early Feb"),
            (None, "DDOG", "Datadog", "Usage growth", "earnings", False, "Early Feb"),
            (None, "PAYC", "Paycom", "Payroll", "earnings", False, "Early Feb"),
            (None, "CDNS", "Cadence", "Chip design bookings", "earnings", False, "Mid-Feb"),
            (None, "CRM", "Salesforce", "Agentforce", "earnings", False, "Late Feb"),
            (None, "WDAY", "Workday", "HR and finance", "earnings", False, "Late Feb"),
            (None, "INTU", "Intuit", "Tax season read", "earnings", False, "Late Feb"),
            (None, "SNOW", "Snowflake", "Usage growth", "earnings", False, "Late Feb"),
            (None, "DOCU", "DocuSign", "AI agreements", "earnings", False, "Early Mar")]
CAL_NOTE = "All software earnings dates here are estimated from past timing."
R = {"Sell more modules": "Add more modules", "Sell IP blocks": "License IP blocks"}

NOTE_PRICES = "Prices: Tue Dec 8 close."
