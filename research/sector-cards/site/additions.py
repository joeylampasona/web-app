"""Audit additions (Dec 7). Appends names the first pass left out to the site's
layer lists. Run after any export_*.py, since exports rewrite the JSON."""
import json, re
OUT = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "../../../web/content/sectors")
S, X = "solid", "speculative"
A = {
 "cybersecurity": {
  "Identity": [(S, "MSFT", "Microsoft: Entra, the largest security vendor"), (X, "YOU", "Clear: identity verification")],
  "Network": [(X, "RDWR", "Radware: DDoS + app security")],
  "App / API": [(X, "ATEN", "A10 Networks: app delivery + DDoS")],
  "Government": [(X, "TLS", "Telos: government identity + security")]},
 "nuclear-energy": {
  "Uranium Producers": [(X, "EU", "enCore: US in-situ uranium")],
  "Uranium Developers": [(X, "UROY", "Uranium Royalty: royalties + physical")],
  "Reactor Components": [(X, "LTBR", "Lightbridge: advanced nuclear fuel")],
  "Nuclear Operators": [(S, "PEG", "PSEG: New Jersey nuclear fleet")],
  "Grid + Electrical": [(X, "MYRG", "MYR Group: transmission builder")],
  "Regulated Utilities": [(S, "ETR", "Entergy: Gulf Coast data centers"), (S, "AEP", "AEP: largest transmission grid")],
  "Natural Gas Producers": [(S, "RRC", "Range: Appalachian gas")],
  "Pipelines + LNG": [(S, "OKE", "ONEOK: NGLs + gas pipelines"), (S, "TRGP", "Targa: Permian gas processing")],
  "Solar + Storage": [(X, "RUN", "Sunrun: residential solar"), (X, "ARRY", "Array: solar trackers"), (X, "SEDG", "SolarEdge: inverters")],
  "On-Site + Next-Gen": [(X, "PLUG", "Plug: hydrogen")]},
 "biotech": {
  "Big Pharma": [(S, "JNJ", "J&J: pharma + medtech"), (S, "AZN", "AstraZeneca: oncology leader"), (S, "NVS", "Novartis: global pharma")],
  "Obesity / GLP-1": [(X, "GPCR", "Structure: oral GLP-1")],
  "Large-Cap Biotech": [(S, "INCY", "Incyte: Jakafi, dermatology"), (S, "UTHR", "United Therapeutics: lung disease")],
  "RNA Medicines": [(X, "WVE", "Wave: RNA editing")],
  "Immunology": [(X, "IMVT", "Immunovant: FcRn antibodies")],
  "Neuroscience": [(S, "NBIX", "Neurocrine: Ingrezza")],
  "Rare Disease": [(X, "RARE", "Ultragenyx: rare genetic disease")],
  "Tools + Lab": [(S, "A", "Agilent: lab instruments"), (S, "WAT", "Waters: lab instruments")],
  "CROs": [(S, "CRL", "Charles River: preclinical research")],
  "Genomics + Diagnostics": [(S, "QGEN", "Qiagen: molecular testing")]},
 "ai-silicon": {
  "GPUs + Accelerators": [(X, "QCOM", "Qualcomm: AI200 data center chips")],
  "Foundry": [(X, "UMC", "UMC: mature-node foundry")],
  "Test + Inspection": [(S, "NVMI", "Nova: metrology"), (X, "CAMT", "Camtek: packaging inspection"), (X, "COHU", "Cohu: chip test")],
  "Fab Materials": [(S, "APD", "Air Products: industrial gases"), (X, "MKSI", "MKS: subsystems + lasers")],
  "Power Chips": [(S, "TXN", "Texas Instruments: analog leader"), (S, "ON", "onsemi: silicon carbide power")],
  "Boards + Manufacturing": [(S, "FLEX", "Flex: AI racks + power"), (X, "PLXS", "Plexus: contract manufacturing")]},
 "ai-connectivity": {
  "Network Chips": [(X, "SITM", "SiTime: timing chips")]},
 "ai-data-centers": {
  "Miners Turned AI Hosts": [(X, "WULF", "TeraWulf: Fluidstack leases"), (X, "CORZ", "Core Scientific: CoreWeave host"), (X, "HUT", "Hut 8: AI sites + mining")],
  "Storage": [(S, "NTAP", "NetApp: enterprise storage")],
  "Cooling": [(S, "TT", "Trane: chillers"), (S, "JCI", "Johnson Controls: data center cooling")],
  "Builders + Engineering": [(S, "MTZ", "MasTec: power + data center builds"), (X, "DY", "Dycom: fiber + data center wiring")]},
 "ai-platforms": {
  "AI Ads + Consumer": [(X, "TTD", "Trade Desk: ad platform, -63% YTD"), (X, "PINS", "Pinterest: visual search ads")],
  "Autonomous Vehicles": [(X, "AUR", "Aurora: driverless trucks"), (X, "LYFT", "Lyft: robotaxi partners"), (X, "WRD", "WeRide: China robotaxis")],
  "Drones + Defense AI": [(X, "ONDS", "Ondas: drones + rail networks"), (X, "UMAC", "Unusual Machines: drone parts")]},
 "defense-space": {
  "Aerospace Engines + Parts": [(S, "HWM", "Howmet: engine parts + fasteners")],
  "Drones + Autonomy": [(X, "ONDS", "Ondas: drones"), (X, "UMAC", "Unusual Machines: drone parts")],
  "Satellite Comms": [(X, "GSAT", "Globalstar: Apple satellite partner")],
  "Earth Observation": [(X, "SATL", "Satellogic: Earth imaging")],
  "Space Infrastructure": [(X, "SPCE", "Virgin Galactic: space tourism")]},
 "crypto": {
  "Bitcoin Miners": [(X, "HUT", "Hut 8: mining + AI")],
  "Market Infrastructure": [(X, "BTGO", "BitGo: crypto custody, -86% YTD")]},
 "critical-minerals": {
  "Copper": [(X, "HBM", "Hudbay: copper + gold"), (X, "ERO", "Ero Copper: Brazil")],
  "Gold Miners": [(S, "KGC", "Kinross: gold producer"), (S, "AU", "AngloGold Ashanti"), (S, "GFI", "Gold Fields")],
  "Silver Miners": [(X, "EXK", "Endeavour Silver"), (X, "SSRM", "SSR Mining: gold + silver")],
  "Royalties + Streaming": [(S, "RGLD", "Royal Gold: royalties + streams")],
  "Rare Earths": [(X, "NB", "NioCorp: niobium + rare earths")],
  "Lithium": [(X, "ATLX", "Atlas Lithium: Brazil")]},
 "medtech": {
  "Sleep, Neuro + Eye": [(S, "COO", "Cooper: contact lenses"), (S, "ALGN", "Align: clear aligners")],
  "Hospital Supplies": [(S, "ICUI", "ICU Medical: IV therapy"), (X, "MMSI", "Merit Medical: catheters")]},
 "industrials": {
  "Factory Automation": [(X, "ZBRA", "Zebra: scanners + warehouse robots")],
  "Machinery": [(S, "PCAR", "PACCAR: heavy trucks")],
  "Industrial Distribution": [(S, "WCC", "Wesco: electrical + data center"), (S, "MSM", "MSC Industrial: MRO"), (S, "AIT", "Applied Industrial: bearings + automation")],
  "Railroads": [(S, "CP", "CPKC: US-Canada-Mexico rail"), (S, "CNI", "CN: Canadian rail")],
  "Trucking + Logistics": [(S, "SAIA", "Saia: LTL"), (S, "CHRW", "C.H. Robinson: freight brokerage"), (X, "KNX", "Knight-Swift: truckload")],
  "Steel": [(S, "CMC", "Commercial Metals: rebar")],
  "Engineering + Infrastructure": [(S, "FLR", "Fluor: engineering + construction"), (S, "KBR", "KBR: government + engineering")]},
 "housing": {
  "Homebuilders": [(S, "TOL", "Toll Brothers: luxury"), (S, "NVR", "NVR: asset-light builder")],
  "Building Products": [(S, "CSL", "Carlisle: roofing"), (S, "JHX", "James Hardie: siding + decking (AZEK)")],
  "Mortgage Lenders": [(S, "PFSI", "PennyMac: servicing + lending")],
  "Title + GSEs": [(X, "STC", "Stewart: title insurance")]},
 "fintech-banks": {
  "Investment Banks": [(S, "RJF", "Raymond James: wealth + banking"), (X, "EVR", "Evercore: advisory"), (X, "PJT", "PJT Partners: advisory")],
  "Private Credit + Alternatives": [(S, "ARES", "Ares: private credit"), (X, "OWL", "Blue Owl: private credit, -39% YTD")],
  "Regional Banks": [(S, "FITB", "Fifth Third: Midwest regional"), (S, "MTB", "M&T: Northeast regional"), (S, "HBAN", "Huntington: Midwest regional"), (X, "KEY", "KeyCorp")],
  "Cards + Installment Credit": [(S, "SYF", "Synchrony: store cards")],
  "Payment Processors": [(S, "CPAY", "Corpay: business payments")],
  "Exchanges + Data": [(S, "MCO", "Moody's: ratings"), (S, "TW", "Tradeweb: bond trading"), (X, "MKTX", "MarketAxess: bond trading")]},
}
bad = re.compile(r"\b(buy\w*|sell\w*|bought|sold)\b", re.I)
total = 0
for slug, layers in A.items():
    p = f"{OUT}/{slug}.json"; d = json.load(open(p))
    byname = {l["name"]: l for l in d["layers"]}
    for lname, adds in layers.items():
        l = byname[lname]  # KeyError means a name drifted: fail loudly
        have = {n["symbol"] for n in l["solid"] + l["speculative"]}
        for tier, sym, role in adds:
            assert not bad.search(role), role
            if sym in have: continue
            l[tier].append({"symbol": sym, "role": role, "binary": False}); total += 1
    json.dump(d, open(p, "w"), indent=1, ensure_ascii=False)
print("added", total)
# The dated notes quote counts of solid names over the 50-day; restate them for the longer lists.
NOTE = {"defense-space": ("15 of 20 solid names held their 50-day", "16 of 21 solid names held their 50-day"),
        "medtech": ("11 of 15 solid names sat at or over their 50-day", "13 of 18 solid names sat at or over their 50-day"),
        "industrials": ("15 of 20 solid names held their 50-day", "21 of 31 solid names held their 50-day"),
        "housing": ("12 of 16 solid names held their 50-day", "15 of 21 solid names held their 50-day")}
for slug, (a, b) in NOTE.items():
    p = f"{OUT}/{slug}.json"; d = json.load(open(p))
    if a in d["note"]:
        d["note"] = d["note"].replace(a, b); json.dump(d, open(p, "w"), indent=1, ensure_ascii=False); print("note", slug)
    else:
        print("note already updated or missing:", slug, b in d["note"])
