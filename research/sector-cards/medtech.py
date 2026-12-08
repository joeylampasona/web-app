from engine import *
S={"Growth":BLUE,"Steady":GREEN,"Turnaround":GOLD,"Spec growth":PURP}
def p(t,r,b=False): return (t,r,b)
L=[
dict(n="SURGICAL ROBOTICS",s="Robots in the OR",st="Growth",hot=True,short="Robots that assist surgeons. Paid per procedure for years.",
 what="Robot systems that assist surgeons. The real money is the instruments and service paid on every procedure for years after the sale.",
 how=["Place the robot (sell or lease)","Earn on instruments used in every surgery","Service contracts for the life of the system"],
 solid=[p("ISRG","Intuitive: da Vinci, procedures +13-15%")],spec=[p("PRCT","Procept: robotic prostate surgery")],
 cat=["JPM Healthcare conference (Jan)","Procedure growth in late Jan report"],risk=["Medtronic and others entering","Slower growth than 2025"],
 read="ISRG is -26% YTD but only 2% under its 50-day. PRCT is +26% over.",next="Mid-Jan: JPM conference  |  Late Jan: ISRG (est.)  |  Late Feb: PRCT (est.)"),
dict(n="HEART + VASCULAR",s="Valves, rhythm, ablation",st="Turnaround",hot=True,short="Heart valves, AFib ablation, rhythm monitoring.",
 what="Heart valves, AFib ablation, stroke prevention and heart monitoring. The fastest-growing big device market, and the most competitive.",
 how=["Replace valves without open-heart surgery","Ablate AFib with pulsed field energy","Monitor rhythm with wearable patches"],
 solid=[p("BSX","Boston Sci: -54% YTD, buying Penumbra"),p("EW","Edwards: heart valves, near highs"),p("MDT","Medtronic: ablation, pacing")],spec=[p("IRTC","iRhythm: heart-rhythm patches"),p("TMDX","TransMedics: organ transport")],
 cat=["BSX's restructuring","Penumbra deal closing"],risk=["Rivals taking AFib share from BSX","Watchman referrals slowing"],
 read="Split: EW is 13% over its 50-day; BSX is -54% YTD on EP and Watchman.",next="Late Jan: EW (est.)  |  Early Feb: BSX (est.)  |  Mid-Feb: MDT (est.)"),
dict(n="DIABETES TECH",s="Sensors and pumps",st="Spec growth",hot=True,short="Glucose sensors and insulin pumps.",
 what="Continuous glucose monitors and insulin pumps. Growth is moving into type 2 diabetes, which is a bigger market but harder to keep customers in.",
 how=["Sensors read glucose every few minutes","Pumps adjust insulin automatically","Recurring revenue on disposable sensors and pods"],
 solid=[p("ABT","Abbott: FreeStyle Libre"),p("DXCM","Dexcom: G7 sensors")],spec=[p("PODD","Insulet: Omnipod, -53% YTD"),p("TNDM","Tandem: insulin pumps")],
 cat=["Type 2 adoption","Late Jan / Feb earnings"],risk=["Type 2 users dropping off (PODD)","GLP-1 drugs changing the market"],
 read="ABT holds its 50-day. PODD is -53% YTD after its type 2 stumble.",next="Late Jan: ABT (est.)  |  Mid-Feb: DXCM, PODD (est.)"),
dict(n="ORTHOPEDICS + SPINE",s="Joints and backs",st="Steady",hot=True,short="Knee, hip and spine implants. Aging populations drive volume.",
 what="Knee, hip and spine implants plus the robots that place them. Volume grows steadily with aging populations.",
 how=["Implants sold per surgery","Robots (Mako) lock in surgeons","Steady, mid-single-digit growth"],
 solid=[p("SYK","Stryker: Mako robot, implants"),p("ZBH","Zimmer Biomet: knees + hips"),p("GMED","Globus: spine")],spec=[p("SIBN","SI-BONE: pelvic and spine implants")],
 cat=["Procedure volumes","Late Jan earnings"],risk=["Hospital capital budgets","Pricing pressure"],
 read="Healthy: SYK, ZBH and SIBN hold the 50-day. ZBH is +21% YTD.",next="Late Jan: SYK (est.)  |  Early Feb: ZBH (est.)  |  Late Feb: GMED, SIBN (est.)"),
dict(n="IMAGING",s="Scanners and ultrasound",st="Steady",short="CT, MRI, X-ray and ultrasound systems.",
 what="CT, MRI, X-ray and ultrasound systems, increasingly with AI built in to read the images faster.",
 how=["Sell scanners to hospitals","Earn on service contracts","AI software speeds up reading"],
 solid=[p("GEHC","GE HealthCare: imaging leader")],spec=[p("BFLY","Butterfly: handheld ultrasound")],
 cat=["Hospital equipment upgrades","AI-assisted imaging"],risk=["China sales","Tariffs on components"],
 read="GEHC is 11% over its 50-day, +24% in 3 months.",next="Early Feb: GEHC (est.)"),
dict(n="SLEEP, NEURO + EYE",s="Specialty devices",st="Spec growth",short="Sleep apnea, neuromodulation and glaucoma devices.",
 what="Specialty devices: sleep apnea machines and implants, nerve stimulation and glaucoma implants. GLP-1 drugs are reshaping the sleep market.",
 how=["CPAP machines and masks (recurring)","Implants that stimulate nerves","Micro-implants for glaucoma"],
 solid=[p("RMD","ResMed: CPAP leader"),p("LIVN","LivaNova: neuromodulation, +60% YTD")],spec=[p("INSP","Inspire: sleep apnea implant"),p("GKOS","Glaukos: glaucoma, +136% YTD")],
 cat=["New product cycles","Glaucoma and neuro growth"],risk=["GLP-1 drugs shrinking sleep apnea","INSP -36% YTD"],
 read="GKOS is +136% YTD and 28% over its 50-day. INSP is the GLP-1 casualty.",next="Late Jan: RMD (est.)  |  Late Feb: GKOS, INSP, LIVN (est.)"),
dict(n="HOSPITAL SUPPLIES",s="What every hospital uses",st="Steady",short="Syringes, IV systems, sterilization. Steady demand.",
 what="The supplies and equipment every hospital uses daily: syringes, IV systems, catheters and sterilization. Defensive and steady.",
 how=["Sell consumables used every day","Long contracts with hospital systems","Low growth, high predictability"],
 solid=[p("BDX","Becton Dickinson: +44% YTD"),p("BAX","Baxter: IV systems, turnaround"),p("STE","Steris: sterilization")],spec=[p("TFX","Teleflex: catheters, +38% YTD")],
 cat=["Defensive rotation","Cost cuts and spin-offs"],risk=["Tariffs on imported supplies","Low growth"],
 read="The strongest layer: every name is over its 50-day. BDX sits near highs.",next="Early Feb: BDX, BAX, STE (est.)"),
]
cfg=dict(layers=L,styles=S,series="MEDTECH MAP",map_title="MEDTECH",flag=("Catalyst within 60 days",GOLD),
 map_foot1="Medtech is the healthy corner: most names near or over the 50-day. BSX and PODD are the exceptions.",map_foot2="Steady = defensive  |  Growth = procedures  |  Spec growth = high beta")
if __name__=="__main__":
    import os; os.makedirs("medtech",exist_ok=True)
    build_map(cfg,"medtech/Medtech_Map.png")
    for i,d in enumerate(L): build_layer(cfg,i,f"medtech/Medtech_Layer_{i+1:02d}_{slug(d['n'])}.png")
    print("done")
