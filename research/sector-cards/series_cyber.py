"""Cybersecurity, rebuilt as a series file from the site's own research.

The original card script was lost; the words come from
web/content/sectors/cybersecurity.json, which stays the site's source (this
file is cards-only), and the reads below were rewritten against the Dec 7 close.
"""
import json as _json, os as _os
from prices_cyber import P as PRICES
CARDS_ONLY = True
SLUG, TITLE, AFTER, PREFIX = "cybersecurity", "Cybersecurity", None, "Cyber"
MAP_TITLE, SERIES = "CYBERSECURITY", "CYBERSECURITY MAP"
NOTE_PRICES = "Prices: Mon Dec 7 close."
STYLES = {"Software": "BLUE", "Value": "GREEN", "Semis / theme": "PURP", "Defense": "NAVY", "Private": "RED"}
FLAG = ("Hot layer", "GOLD")
FOOT1 = "The strongest series on the site: cyber ETFs +50-87% YTD, HACK +21% in a month. PANW +146%."
FOOT2 = "Software = recurring revenue  |  Semis = trades like chips  |  Defense = low beta"
_PLACEHOLDER = {"Platforms", "IPO watch"}
SHORT = {"Endpoint": "Security software on every device.", "Network": "Firewalls and network security.",
         "Cloud / Zero-Trust": "Security delivered from the cloud.", "Identity": "Who gets in: people and AI agents.",
         "Data + Recovery": "Backup and data protection after a breach.", "Exposure Mgmt": "Finding the holes before attackers do.",
         "Security Ops": "The security team's console and automation.", "App / API": "Protecting websites, apps and APIs.",
         "Consumer": "Antivirus and identity protection for households.", "Hardware / Chip": "Security built into chips.",
         "Post-Quantum": "Encryption for the quantum era.", "Government": "Cyber work for federal agencies.",
         "OT / Industrial": "Security for factories and utilities.", "AI Security": "Securing AI models and agents."}
READ = {"Endpoint": "CRWD sits on its 50-day, +107% YTD. S is 33% over it after a big month.",
        "Network": "PANW is 22% over the 50-day, CHKP 20%, RDWR 27%. FTNT is 8% over.",
        "Cloud / Zero-Trust": "ZS is 22% over the 50-day, NTSK 51%. NET is 14% over.",
        "Identity": "OKTA sits near its 50-day, +140% YTD. MSFT is 11% under it.",
        "Data + Recovery": "VRNS is 1% from its high. RBRK is the one under the 50-day: 5% below.",
        "Exposure Mgmt": "TENB is 25% over the 50-day, +129% YTD. QLYS 16%, RPD 19%.",
        "Security Ops": "CRWD sits on the 50-day. CSCO is 6% over it.",
        "App / API": "ATEN is 30% over the 50-day and 5% from its high. FFIV sits near it.",
        "Consumer": "GEN is 17% over the 50-day and 4% from its high.",
        "Hardware / Chip": "LSCC is 23% over the 50-day. RMBS is 11% under, 55% off its high.",
        "Post-Quantum": "LAES is 107% over the 50-day after a 191% month. Trade it, don't marry it.",
        "Government": "CACI is 1% from its high. BAH 30% and TLS 57% over the 50-day.",
        "OT / Industrial": "No pure play listed yet. FTNT is the proxy, 8% over the 50-day.",
        "AI Security": "No pure play yet. PANW and ZS are both 22% over the 50-day."}
_d = _json.load(open(_os.path.join(_os.path.dirname(__file__), "../../web/content/sectors/cybersecurity.json")))
def _names(rows): return [(n["symbol"], n["role"], n["binary"]) for n in rows if n["symbol"] not in _PLACEHOLDER][:3]
L = [dict(n=l["name"].upper(), s=l["tagline"], st=l["style"], hot=l["highlight"], short=SHORT[l["name"]], what=l["what"],
          how=l["how"], solid=_names(l["solid"]), spec=_names(l["speculative"]), cat=l["catalysts"], risk=l["risks"],
          read=READ[l["name"]], next=l.get("next"), none_note=l.get("none_note") or "Watch for IPOs.") for l in _d["layers"]]
WL_SOL = [("CRWD", "Endpoint"), ("PANW", "Network"), ("FTNT", "Network"), ("ZS", "Zero-trust cloud"), ("NET", "Zero-trust cloud"), ("OKTA", "Identity"),
          ("MSFT", "Identity + platform"), ("CVLT", "Data + recovery"), ("QLYS", "Exposure mgmt"), ("TENB", "Exposure mgmt"), ("CSCO", "Security ops"),
          ("FFIV", "App + API"), ("GEN", "Consumer"), ("RMBS", "Security chips"), ("LSCC", "Security chips"), ("LDOS", "Government"), ("CACI", "Government")]
WL_SPC = [("S", "Endpoint"), ("CHKP", "Network"), ("RDWR", "Network"), ("NTSK", "Zero-trust cloud"), ("AKAM", "Edge security"), ("SAIL", "Identity"),
          ("YOU", "Identity"), ("RBRK", "Data + recovery"), ("VRNS", "Data security"), ("RPD", "Exposure mgmt"), ("ATEN", "App + API"), ("LAES", "Security chips"),
          ("ARQQ", "Post-quantum"), ("BAH", "Government"), ("SAIC", "Government"), ("TLS", "Government")]
WL_FOOT_SOL = ("15 of 17 hold the 50-day. PANW, ZS, TENB and LSCC are 22-25% over.", "MSFT and RMBS are 11% under. Extended names: wait for a pullback.")
WL_FOOT_SPC = ("Only RBRK is under the 50-day. LAES is 107% over, NTSK and TLS 51-57%.", "Most are stretched after a +20% month. Let them base first.")
ETFS = [("CIBR", "First Trust", "Large caps: AVGO, CSCO, CRWD, PANW.", "Core cyber", "NAVY"), ("HACK", "Amplify", "Cyber software and hardware, broad.", "Broad cyber", "BLUE"),
        ("BUG", "Global X", "Pure-play cyber software.", "Pure play", "GREEN"), ("IHAK", "iShares", "Global cyber and data security.", "Global", "GOLD"),
        ("WCBR", "WisdomTree", "Cloud-first cyber, smaller names.", "Higher beta", "PURP")]
SHELF = "UCYB (2x cyber: trade only, never hold)"
ETF_FOOT = ("HACK and IHAK are +21% in a month. CIBR is 7% over its 50-day.", "CIBR is the least extended way in. The rest need a pullback.")
CAL_SUB = "Cyber earnings, Dec 2026 to Mar 2027"
CAL_SECTIONS = [("THIS MONTH", [("Mid-Dec", "S", "SentinelOne earnings", False)]),
                ("FEBRUARY 2027", [("Early Feb", "FTNT  CHKP  NET", "Network and edge", False), ("Mid-Feb", "PANW  QLYS  TENB", "Platform and exposure", False),
                                   ("Late Feb", "OKTA  ZS", "Identity and zero-trust", False)]),
                ("MARCH 2027", [("Early Mar", "CRWD  S", "Endpoint", False)])]
CAL_FOOT = ("Cyber runs on breaches and platform deals.", "Everything is extended: the 50-day is the level to watch.", "All dates estimated from past timing.")
