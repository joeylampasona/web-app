from engine import *
S={"Rate-sensitive":GOLD,"Steady":GREEN,"Quality":BLUE,"Levered":PURP}
def p(t,r,b=False): return (t,r,b)
L=[
dict(n="HOMEBUILDERS",s="Building new homes",st="Rate-sensitive",hot=True,short="Builders of new homes. They buy down mortgage rates to sell.",
 what="Builders of new single-family homes. With few existing homes for sale, builders win share by paying to buy down buyers' mortgage rates.",
 how=["Buy land, build, deliver the home","Pay mortgage-rate buydowns to close sales","Margins shrink as incentives rise"],
 solid=[p("DHI","D.R. Horton: largest builder"),p("PHM","PulteGroup: move-up and active adult"),p("LEN","Lennar: reports Dec 16")],spec=[p("KBH","KB Home: first-time buyers"),p("LGIH","LGI Homes: entry-level")],
 cat=["LEN Dec 16, KBH mid-Dec","Any drop in mortgage rates"],risk=["Rate hike Wednesday","Margins squeezed by incentives"],
 read="PHM is 8% under the 50-day, DHI 10%. LEN is 21% under, -22% in a month.",next="Dec 7: TOL (after close)  |  Dec 16: LEN (confirmed)  |  Mid-Dec: KBH (est.)"),
dict(n="BUILDING PRODUCTS",s="What goes into the house",st="Quality",short="Windows, roofing, insulation, faucets, decking.",
 what="The products that go into new and remodeled homes: insulation, roofing, faucets, cabinets, decking and lumber.",
 how=["Sell to builders and contractors","Repair and remodel is half the market","Price increases pass through costs"],
 solid=[p("MAS","Masco: faucets + paint, +35% YTD"),p("OC","Owens Corning: roofing + insulation"),p("BLDR","Builders FirstSource: lumber, -45% YTD")],spec=[p("TREX","Trex: composite decking, +50% YTD")],
 cat=["Remodeling demand","Lower lumber costs"],risk=["New construction slowdown (BLDR)","Tariffs on materials"],
 read="OC leads, 8% over the 50-day. BLDR is -54% YTD, tied to new-home starts.",next="Early Feb: MAS, OC (est.)  |  Late Feb: BLDR, TREX (est.)"),
dict(n="HOME IMPROVEMENT",s="Fixing the house you have",st="Quality",hot=True,short="Home improvement retailers and paint. Remodel, don't move.",
 what="Retailers and paint makers that sell to homeowners and contractors fixing up homes. With rates high, people remodel instead of moving.",
 how=["Homeowners stay put and renovate","Pros (contractors) are the growth engine","Paint and materials price hikes stick"],
 solid=[p("HD","Home Depot: pro contractors"),p("LOW","Lowe's: DIY + pro, +14% in 3 months"),p("SHW","Sherwin-Williams: paint")],spec=[p("FND","Floor & Decor: flooring")],
 cat=["Locked-in owners remodel","Late Feb earnings"],risk=["Big-ticket projects delayed","Consumer slowdown"],
 read="HD, LOW and SHW sit within 1% of the 50-day. FND is 8% under.",next="Late Jan: SHW (est.)  |  Late Feb: HD, LOW, FND (est.)"),
dict(n="MORTGAGE LENDERS",s="Funding the loans",st="Levered",hot=True,short="Mortgage originators and servicers. Volume follows rates.",
 what="Companies that originate and service mortgages. Refinancing booms when rates fall and dies when they rise; servicing cushions the drop.",
 how=["Originate loans, sell them to Fannie and Freddie","Service loans for a monthly fee","Refi volume swings with rates"],
 solid=[p("RKT","Rocket: owns Mr. Cooper servicing")],spec=[p("UWMC","UWM: wholesale lender, -76% YTD")],
 cat=["Any rate cut path","Servicing income"],risk=["Rate hike this week","Mortgage rates above 7%"],
 read="RKT is 15% over its 50-day on servicing. UWMC is -76% YTD.",next="Dec 9: Fed decision  |  Late Feb: RKT, UWMC (est.)"),
dict(n="TITLE + GSEs",s="Insurance and guarantees",st="Levered",short="Title insurers, and Fannie and Freddie on the OTC.",
 what="Title insurers that every home sale pays, and Fannie Mae and Freddie Mac, which guarantee most US mortgages and still trade over the counter.",
 how=["Title insurance paid at every closing","Fannie and Freddie guarantee loans for a fee","GSE shares depend on a government exit"],
 solid=[p("FNF","Fidelity National: largest title insurer"),p("FAF","First American: title")],spec=[p("FNMA","Fannie Mae (OTC): IPO delayed to 2027"),p("FMCC","Freddie Mac (OTC): IPO delayed")],
 cat=["Home sales recovery","GSE IPO plans in 2027"],risk=["Low transaction volume","GSE IPO timing and terms"],
 read="FNMA and FMCC are -64% to -65% YTD on IPO doubts. Title tracks sales volume.",next="Mid-Feb: FNF, FAF (est.)  |  2027: GSE IPO (no date)"),
dict(n="PORTALS + BROKERS",s="Listing and selling homes",st="Levered",short="Home-search portals, brokerages and iBuyers.",
 what="Home-search sites, brokerages and iBuyers. They earn on transactions, so low sales volume hits them hard.",
 how=["Portals sell leads and ads to agents","Brokerages take a cut of each sale","iBuyers buy and flip homes"],
 solid=[p("Z","Zillow: largest home portal"),p("CSGP","CoStar: Homes.com + commercial data")],spec=[p("COMP","Compass: largest brokerage"),p("OPEN","Opendoor: iBuyer, -82% YTD")],
 cat=["Sales volume recovery","Listing rule changes"],risk=["Zillow forecasts sales -5.4% in 2027","Commission pressure"],
 read="Z and CSGP are -55% to -61% YTD; Z is 10% under its 50-day, CSGP 3%.",next="Mid-Feb: Z, CSGP, COMP (est.)  |  Late Feb: OPEN (est.)"),
dict(n="SINGLE-FAMILY RENTAL",s="Renting houses",st="Steady",short="Landlords that own and rent tens of thousands of houses.",
 what="Real estate trusts that own and rent tens of thousands of single-family homes. High mortgage rates keep would-be buyers renting longer.",
 how=["Own homes across Sun Belt cities","Raise rents each year on renewal","Build new rental communities"],
 solid=[p("INVH","Invitation Homes: largest landlord"),p("AMH","American Homes 4 Rent")],spec=[],none_note="Rental landlords are steady REITs. Nothing speculative needed.",
 cat=["Renters staying longer","Rent growth"],risk=["Rising bond yields","Supply of new rentals"],
 read="Both sit at or over the 50-day. The way to own housing if rates stay high.",next="Mid-Feb: INVH, AMH (est.)"),
]
cfg=dict(layers=L,styles=S,series="HOUSING MAP",map_title="HOUSING",flag=("Catalyst within 60 days",GOLD),
 map_foot1="Mortgage rates 7.21%, 10-year near 5%. Remodel and builders hold up; lenders and portals don't.",map_foot2="Rate-sensitive = Fed  |  Quality = pricing power  |  Levered = volume")
if __name__=="__main__":
    import os; os.makedirs("housing",exist_ok=True)
    build_map(cfg,"housing/Housing_Map.png")
    for i,d in enumerate(L): build_layer(cfg,i,f"housing/Housing_Layer_{i+1:02d}_{slug(d['n'])}.png")
    print("done")
