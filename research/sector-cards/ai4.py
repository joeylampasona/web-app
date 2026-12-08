from engine import *
S={"Platform":BLUE,"Software":TEAL,"Industrial":GOLD,"Moonshot":PURP}
def p(t,r,b=False): return (t,r,b)
L=[
dict(n="HYPERSCALERS",s="Renting out the AI",st="Platform",hot=True,short="The giant clouds that fund most of the AI build-out.",
 what="The giant clouds that build and rent AI at the largest scale. Their capex pays for most of Parts 1 to 3, so their guidance moves every layer.",
 how=["Spend $100B+ a year each on AI data centers","Rent compute and models to businesses","Bundle AI into products they already sell"],
 solid=[p("MSFT","Microsoft: Azure +48%, ~$170B capex"),p("AMZN","Amazon: AWS, Anthropic partner"),p("GOOGL","Alphabet: Google Cloud, TPUs, Gemini")],spec=[p("BABA","Alibaba: China cloud + Qwen, -43% YTD")],
 cat=["Late Jan capex guides","Cloud growth rates"],risk=["Capex outrunning revenue","Political push to limit data centers"],
 read="MSFT is 11% under its 50-day. AMZN sits right on it.",next="Late Jan: MSFT (est.)  |  Early Feb: AMZN, GOOGL (est.)  |  Feb 17: BABA (tentative)"),
dict(n="AI ADS + CONSUMER",s="Where AI pays for itself",st="Platform",hot=True,short="AI-driven ads and consumer devices. AI makes ads work better.",
 what="Companies turning AI into better ad targeting and consumer products. AI makes ads convert better, which pays for the spending.",
 how=["AI ranks feeds and targets ads","Better targeting raises ad prices","Devices put AI in billions of hands"],
 solid=[p("META","Meta: AI ad targeting, Llama"),p("AAPL","Apple: on-device AI, +28% YTD")],spec=[p("APP","AppLovin: AI ad engine"),p("RDDT","Reddit: data licensing to AI labs")],
 cat=["Ad prices rising on AI targeting","AI data licensing deals"],risk=["Meta's capex","Regulation"],
 read="AAPL holds its 50-day and APP is 20% over it. META is 1% under.",next="Late Jan: META, AAPL (est.)  |  Early Feb: RDDT (est.)  |  Mid-Feb: APP (est.)"),
dict(n="AI SOFTWARE",s="Putting models to work",st="Software",short="Software that puts AI models to work inside companies.",
 what="Software that puts AI models to work inside businesses and governments: connecting them to company data and building agents.",
 how=["Connect AI to a company's own data","Build agents that do the work","Charge by usage, not by seat"],
 solid=[p("PLTR","Palantir: AIP, government + commercial")],spec=[p("AI","C3.ai: withdrew its guidance"),p("BBAI","BigBear.ai: defense AI, small cap"),p("SOUN","SoundHound: voice AI")],
 cat=["Agent adoption","Government AI contracts"],risk=["Valuation (PLTR)","Unproven models (AI, BBAI, SOUN)"],
 read="PLTR sits 2% under its 50-day. The small caps are -55% to -72% YTD.",next="Early Feb: PLTR (est.)  |  Late Feb: SOUN (est.)"),
dict(n="DATA INFRASTRUCTURE",s="The data AI runs on",st="Software",short="Databases, data platforms and monitoring for AI apps.",
 what="Databases, data platforms and monitoring that AI apps run on. More AI apps means more data stored, queried and watched.",
 how=["Store and organize company data","Feed it to AI models and agents","Monitor every app in production"],
 solid=[p("SNOW","Snowflake: Q3 revenue +43%"),p("DDOG","Datadog: monitoring, AI customers")],spec=[p("MDB","MongoDB: database, -39% YTD"),p("ESTC","Elastic: search + AI retrieval")],
 cat=["Usage revenue from AI apps","Feb earnings"],risk=["Software selloff","Hyperscalers bundling their own"],
 read="SNOW raised its forecast on Dec 3 and still fell 5%.",next="Mid-Feb: DDOG (est.)  |  Late Feb: SNOW, ESTC (est.)  |  Early Mar: MDB (est.)"),
dict(n="ROBOTICS + AUTOMATION",s="AI with a body",st="Industrial",hot=True,short="Robots in hospitals, factories and warehouses.",
 what="Robots in hospitals, factories and warehouses. AI lets them see, plan and adapt instead of repeating one motion.",
 how=["Sensors and AI models guide the robot","Software updates add new skills","Sold as systems plus service contracts"],
 solid=[p("ISRG","Intuitive: surgical robots"),p("ROK","Rockwell: factory automation")],spec=[p("SYM","Symbotic: warehouse robots, Walmart"),p("SERV","Serve: delivery robots, -79% YTD")],
 cat=["Factory automation and reshoring","Humanoid robot launches"],risk=["Long sales cycles","Pre-profit names (SERV)"],
 read="ISRG is 2% under its 50-day. Humanoid pure plays aren't public yet.",next="Late Jan: ISRG, ROK (est.)  |  Early Feb: SYM (est.)"),
dict(n="AUTONOMOUS VEHICLES",s="Robotaxis",st="Moonshot",hot=True,short="Self-driving cars and robotaxis.",
 what="Self-driving cars and robotaxis. Waymo (inside Alphabet) leads in the US; Tesla is betting on cameras and its own chips.",
 how=["Cameras, radar and lidar read the road","AI models drive, trained on fleet data","Robotaxis earn per mile with no driver"],
 solid=[p("TSLA","Tesla: FSD, robotaxi, Optimus"),p("UBER","Uber: robotaxi partner network")],spec=[p("MBLY","Mobileye: driver-assist chips, -60% YTD"),p("PONY","Pony AI: China robotaxis, -80% YTD")],
 cat=["Robotaxi city launches","Regulatory approvals"],risk=["Safety incidents","Long road to profit"],
 read="TSLA is 4% under its 50-day. MBLY and PONY are in free fall.",next="Late Jan: TSLA, MBLY (est.)  |  Early Feb: UBER (est.)"),
dict(n="DRONES + DEFENSE AI",s="Autonomy on the battlefield",st="Moonshot",hot=True,short="Military drones and autonomous aircraft.",
 what="Drones and autonomous aircraft for the military. Ukraine showed how much cheap drones change a battlefield.",
 how=["Small drones scout and strike","Drone jets fly beside piloted aircraft","Paid through defense contracts"],
 solid=[p("AVAV","AeroVironment: Switchblade, reports Dec 8"),p("KTOS","Kratos: Valkyrie drone jet")],spec=[p("RCAT","Red Cat: Army drone program")],
 cat=["AVAV earnings Dec 8","Drone spending in the defense budget"],risk=["Contract timing","AVAV and KTOS -60% YTD"],
 read="Down 60-74% YTD. AVAV tomorrow is the test.",next="Dec 8: AVAV earnings (confirmed)  |  Late Feb: KTOS (est.)"),
]
cfg=dict(layers=L,styles=S,series="AI PLATFORMS MAP  |  PART 4 OF 4",map_title="AI PLATFORMS + PHYSICAL AI",flag=("Earnings within 60 days",GOLD),
 map_foot1="AAPL and APP hold the 50-day. Software is in a selloff on AI-agent fears.",map_foot2="Platform = scale  |  Software = seats vs usage  |  Moonshot = high risk")
if __name__=="__main__":
    import os; os.makedirs("ai4",exist_ok=True)
    build_map(cfg,"ai4/AI4_Platforms_Map.png")
    for i,d in enumerate(L): build_layer(cfg,i,f"ai4/AI4_Layer_{i+1:02d}_{slug(d['n'])}.png")
    print("done")
