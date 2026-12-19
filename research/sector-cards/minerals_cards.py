from cards import *
from data import D
from engine import _fig,_box,_w
from matplotlib.patches import FancyBboxPatch
# Mon Dec 7 close (TradingView): close, ytd, m1, m3, sma50, rsi, hi52
D.update({
"FCX":(52.54,1.6,-11.1,-30.9,62.2804,41.9,80.24),"SCCO":(148.69,5.6,-11.6,-27.3,176.4332,41.2,218.46),"TECK":(55.81,14.5,-7.8,-21.9,60.9003,46.3,72.56),
"TMQ":(1.49,-66.1,-27.0,-55.7,2.201,33.8,7.25),"BHP":(75.99,23.4,-3.9,-18.3,79.5132,50.0,98.71),"RIO":(79.92,-1.5,-3.4,-24.1,84.9722,48.3,112.58),
"VALE":(10.22,-22.9,-10.2,-34.9,11.7834,40.0,17.94),"AA":(36.15,-33.2,-6.9,-29.6,39.4275,43.2,84.38),"CENX":(29.58,-26.0,-9.9,-38.7,33.6096,40.4,70.43),
"NEM":(112.52,11.4,-5.9,-11.1,112.3756,53.7,135.29),"AEM":(179.67,5.5,-2.6,-12.2,178.3406,53.9,255.24),"B":(36.55,-17.2,-7.9,-18.2,38.404,48.5,54.69),
"CDE":(13.42,-27.5,-7.6,-36.2,14.5536,49.7,27.77),"PAAS":(35.75,-32.4,-11.1,-30.6,40.005,46.0,69.99),"AG":(12.76,-25.1,-12.8,-39.2,14.7304,45.6,32.04),
"HL":(13.12,-33.2,-8.7,-36.6,14.2842,50.6,34.17),"FNV":(267.01,28.0,7.7,0.3,243.3884,62.0,285.67),"WPM":(138.74,16.6,6.7,-10.2,129.8306,59.8,165.76),
"MP":(37.52,-27.1,7.4,-31.6,39.8642,47.8,76.8),"USAR":(6.7,-45.4,-13.8,-61.7,9.5505,39.0,32.8),"CRML":(2.61,-63.2,-54.6,-64.3,5.655,29.0,21.86),
"ALB":(84.42,-41.3,-14.7,-33.0,93.753,40.7,221),"SQM":(48.18,-31.3,-16.2,-36.6,56.3532,36.3,98),"LAC":(1.19,-73.3,-36.7,-60.6,1.9088,26.1,6.96),
"SGML":(3.98,-70.6,-27.9,-63.1,6.7028,33.8,24.48),"PPTA":(17.69,-28.7,4.7,-29.3,18.1335,52.6,37.37),"TMC":(2.13,-66.4,1.4,-52.3,2.5955,46.3,10.05),
"GDX":(82.2,-5.6,-2.6,-16.9,82.6438,53.7,117.18),"SIL":(73.81,-13.8,-3.4,-25.4,76.7408,52.7,119.24),"COPX":(63.01,-14.3,-10.6,-32.9,73.3326,41.8,99.99),
"REMX":(45.42,-39.4,-10.9,-40.5,52.7682,40.3,111.55),"LIT":(54.4,-17.4,-9.9,-26.3,61.5486,38.8,91.98),
})
N="Prices: Mon Dec 7 close."
sol=[("FCX","Copper"),("SCCO","Copper"),("TECK","Copper + zinc"),("BHP","Diversified"),("RIO","Diversified"),("VALE","Iron ore + nickel"),
     ("NEM","Gold"),("AEM","Gold"),("B","Gold + copper"),("PAAS","Silver"),("FNV","Royalties"),("WPM","Streaming"),("MP","Rare earths"),("ALB","Lithium"),("SQM","Lithium")]
spc=[("TMQ","Alaska copper"),("AA","Aluminum"),("CENX","Aluminum"),("CDE","Gold + silver"),("AG","Silver"),("HL","Silver"),("USAR","Rare earth magnets"),
     ("CRML","Rare earths, Greenland"),("LAC","Lithium, US stake"),("SGML","Lithium"),("PPTA","Antimony + gold"),("TMC","Deep-sea nodules")]
watchlist("CRITICAL MINERALS WATCHLIST","Solid picks: status vs the 50-day",sol,"SOLID",NAVY,
  ("Only FNV and WPM hold the 50-day. Copper and lithium are 9-14% under.","NEM and AEM slipped 4-5% under. Gold names still hold up best."),"minerals/Minerals_Watchlist_Solid.png",note=N)
watchlist("CRITICAL MINERALS WATCHLIST","Speculative picks: status vs the 50-day",spc,"SPECULATIVE",PURP,
  ("Every speculative name is under its 50-day. TMC and AA are closest at -5%.","Policy names (USAR, CRML, LAC, TMQ) move on Washington headlines. Size small."),"minerals/Minerals_Watchlist_Spec.png",note=N)
etf_card("CRITICAL MINERALS ETFs","Ways to own miners and metals",
 [("GDX","VanEck","Large gold miners: NEM, AEM, B.","Gold miners",GOLD),
  ("SIL","Global X","Silver miners: PAAS, WPM, AG, HL.","Silver miners",BLUE),
  ("COPX","Global X","Copper miners worldwide.","Copper miners",RED),
  ("REMX","VanEck","Rare earth and strategic metals.","Rare earths",PURP),
  ("LIT","Global X","Lithium miners and battery makers.","Lithium + batteries",TEAL)],
 "GLD, SLV (physical gold, silver)  •  CPER (copper futures)  •  GDXJ (junior gold miners)",
 ("GDX is 5% under its 50-day; gold miners held up better than silver.","COPX, REMX and LIT are 6-12% under. Wait for copper to turn."),"minerals/Minerals_ETFs.png",note=N)
fig=_fig(); T=lambda x,y,s,**k: fig.text(x,y,s,**k); B=lambda *a,**k:_box(fig,*a,**k)
T(0.05,0.957,"METALS CATALYST CALENDAR",fontsize=14,weight="bold",color=INK)
T(0.05,0.931,"How metals got here, and what's ahead, Dec 2026 to Feb 2027",fontsize=7.2,color=INK2)
T(0.95,0.960,"Joey_Trades",fontsize=7.5,color=MUTED,ha="right",weight="bold")
B(0.05,0.902,0.050,0.014,fc=NAVY,r=0.003,z=-1); T(0.075,0.909,"SET",fontsize=4.6,color="white",ha="center",va="center",weight="bold"); T(0.108,0.909,"Date is set or already happened",fontsize=5.4,color=INK2,va="center")
B(0.40,0.902,0.050,0.014,fc=GOLD,r=0.003,z=-1); T(0.425,0.909,"EST.",fontsize=4.8,color="white",ha="center",va="center",weight="bold"); T(0.458,0.909,"Estimated from past timing; confirm before trading",fontsize=5.4,color=INK2,va="center")
E=[("HOW WE GOT HERE",[("Jan 29","SILVER","Record \\$121.67, then a leveraged unwind",True),
                       ("Early 2026","GOLD","Peak near \\$5,600; now 32% lower",True),
                       ("September","COPPER","Record above \\$14,800/t; -17% in November",True),
                       ("Fri Dec 4","MP  USAR","Pentagon waivers on Chinese minerals reported",True)]),
   ("THIS WEEK",[("Wed Dec 9","FED","Rate decision: a hike pressures every metal",True),
                 ("Thu Dec 10","CPI","November inflation",True)]),
   ("JAN - FEB 2027",[("Fri Jan 1","DEFENSE","US limits on Chinese minerals in defense begin",True),
                      ("Late Jan","FCX  SCCO","Copper: output and costs",False),
                      ("Mid-Feb","AEM  B  BHP","Gold miners, BHP half-year",False),
                      ("Mid-Feb","ALB  SQM","Lithium: is the bottom in?",False),
                      ("Late Feb","NEM  MP  RIO","Gold, rare earths, Rio full year",False)])]
y=0.885; rh=0.043
for sec,rows in E:
    hh=0.024+len(rows)*rh; B(0.05,y-hh,0.90,hh)
    T(0.07,y-0.016,sec,fontsize=6.6,weight="bold",color=NAVY)
    for k,(dt,tk,ev,conf) in enumerate(rows):
        yy=y-0.024-k*rh-rh/2+0.002
        if k%2==0: fig.patches.append(FancyBboxPatch((0.06,yy-rh/2),0.88,rh,boxstyle="round,pad=0,rounding_size=0.003",transform=fig.transFigure,fc="#C6B9A3",ec="none",zorder=-4))
        T(0.075,yy,dt,fontsize=6.2,weight="bold",color=INK,va="center")
        T(0.20,yy,tk,fontsize=7.0,weight="bold",color=NAVY,va="center")
        T(0.37,yy,ev,fontsize=5.9,color=INK,va="center")
        lb,c=("SET",NAVY) if conf else ("EST.",GOLD); w=0.05
        B(0.93-w,yy-0.0065,w,0.013,fc=c,r=0.003,z=-1); T(0.93-w/2,yy,lb,fontsize=4.4,color="white",ha="center",va="center",weight="bold")
    y-=hh+0.008
B(0.05,0.045,0.90,y-0.045,fc=NAVY); fh=y-0.045
T(0.5,0.045+fh*0.70,"This week: Fed Wednesday, CPI Thursday.",fontsize=7,color="white",ha="center",weight="bold")
T(0.5,0.045+fh*0.45,"Leverage broke silver; rates and a firm dollar kept metals down. A hike adds pressure.",fontsize=6,color=SUB,ha="center")
T(0.5,0.045+fh*0.22,"Royalty names (FNV, WPM) are the defensive way to stay in metals.",fontsize=6,color=SUB,ha="center")
T(0.05,0.018,"@SpareTimeEquity",fontsize=6.3,color=INK2,weight="bold")
T(0.95,0.018,"Dates as of Dec 7. Not financial advice.",fontsize=5.4,color=MUTED,ha="right")
fig.savefig("minerals/Minerals_Catalyst_Calendar.png",dpi=200,facecolor=BG); plt.close(fig)
print("ok")
