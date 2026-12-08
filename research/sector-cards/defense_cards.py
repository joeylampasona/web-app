from cards import *
from data import D
from engine import _fig,_box,_w
from matplotlib.patches import FancyBboxPatch
# Mon Dec 7 close (TradingView): close, ytd, m1, m3, sma50, rsi, hi52
D.update({
"LMT":(618.24,27.9,8.7,16.2,573.4882,58.8,692),"NOC":(575.09,1.0,11.6,11.5,531.705,61.6,774),"GD":(372.52,10.7,6.2,3.9,351.7163,61.1,400),
"BA":(164.99,-24.4,-4.1,-22.2,177.5424,41.2,254.35),"RTX":(203.16,10.7,7.3,1.7,193.8624,57.9,226.88),"LHX":(264.15,-10.2,3.9,4.2,255.7396,51.3,379.23),
"KTOS":(29.66,-61.3,-12.1,-38.6,36.9667,37.8,134),"KRMN":(29.8,-59.9,-17.0,-27.6,34.8654,40.5,118.38),"HII":(306.53,-9.9,6.9,6.8,287.1886,55.8,460),
"BWXT":(129.59,-25.7,9.7,-18.0,129.0386,56.0,241.82),"TDY":(649.61,26.6,8.2,6.6,632.5928,52.0,697.67),"DRS":(34.27,0.4,3.4,-7.0,35.2896,47.7,50.59),
"MRCY":(85.225,15.9,27.3,2.7,78.8322,57.5,128.45),"CACI":(719.04,34.8,21.1,16.4,632.0738,72.3,724.41),"LDOS":(137.85,-23.2,4.0,5.2,129.4754,59.3,205),
"SAIC":(167.0,65.9,16.4,32.9,143.0534,70.7,176.57),"BAH":(105.71,25.5,21.2,46.0,81.4772,81.1,109.1),"PSN":(56.87,-8.0,14.9,20.2,48.733,66.2,74.63),
"AVAV":(99.59,-59.9,-4.6,-32.0,118.793,42.5,408.25),"RCAT":(2.17,-73.7,-39.5,-74.3,4.1736,34.9,18.78),"GE":(332.61,7.4,4.9,-1.6,316.5602,55.2,388.84),
"TDG":(1193.88,-10.2,0.7,2.9,1155.0844,53.4,1463.03),"HEI":(353.54,9.4,7.2,9.1,323.0236,59.7,376.86),"ATRO":(63.1,39.2,15.8,-16.8,61.452,54.8,94.46),
"LOAR":(70.19,2.5,-3.0,3.9,66.5088,53.2,82.49),"SPCX":(128.2,-14.5,-2.1,-14.0,144.368,41.6,225.64),"RKLB":(54.49,-22.9,12.9,-16.5,58.406,48.6,151.0),
"FLY":(21.1,-8.7,23.4,-4.3,20.2663,51.4,62.17),"IRDM":(45.33,158.7,6.3,-4.0,45.4557,51.9,57.18),"VSAT":(71.58,104.0,16.8,-5.6,68.0143,53.6,93.03),
"ASTS":(26.89,-63.8,-12.0,-57.4,39.4578,39.4,133.86),"PL":(10.75,-45.9,-8.7,-39.8,13.7808,37.5,51.76),"BKSY":(15.03,-21.7,-23.3,-27.4,19.4156,36.2,52.88),
"SPIR":(7.17,-6.3,-9.1,-39.7,9.1203,37.0,25.93),"LUNR":(9.87,-41.1,8.0,-34.1,11.5374,44.0,46.75),"RDW":(6.63,-16.3,2.0,-38.2,8.2204,43.5,26.64),
"VOYG":(21.33,-20.3,0.3,-37.3,25.2146,44.8,52.4),
"ITA":(71.94,0.1,6.0,-4.2,69.8092,54.6,85.53),"XAR":(225.82,-7.0,4.1,-10.6,225.7932,50.4,297.79),"SHLD":(62.56,-4.6,8.5,-0.4,60.5796,59.0,78.49),
"EUAD":(40.19,-6.2,4.9,-7.2,39.9065,54.7,48.44),"UFO":(39.04,-0.4,3.1,-11.1,40.3453,47.4,68.21),"ARKX":(26.96,-8.0,-2.3,-16.4,29.6217,42.8,37.89),
"PPA":(160.2,1.9,6.0,-2.8,156.3656,54.4,186.3),"ROKT":(98.54,14.7,5.1,-9.3,100.7554,48.6,137.63),
})
N="Prices: Mon Dec 7 close."
cat={"AVAV","PL","HEI","SPCX","LMT","NOC","GD","RTX","LHX","BA","GE","BAH","CACI","TDY"}
sol=[("LMT","Prime"),("NOC","Prime"),("GD","Prime"),("RTX","Missile defense"),("LHX","Missiles, space"),("HII","Shipbuilding"),("BWXT","Naval reactors"),
     ("TDY","Defense electronics"),("DRS","Defense electronics"),("CACI","Defense IT"),("LDOS","Defense IT"),("SAIC","Defense IT"),("AVAV","Drones"),
     ("KTOS","Drone jets"),("GE","Jet engines"),("TDG","Aerospace parts"),("HEI","Aerospace parts"),("SPCX","Launch + Starlink"),("IRDM","Satellite comms"),("VSAT","Satellite comms")]
spc=[("BA","Defense + jets"),("KRMN","Missile subsystems"),("MRCY","Defense computing"),("BAH","Defense IT"),("PSN","Defense + infrastructure"),
     ("RCAT","Army drones"),("ATRO","Aircraft electrical"),("LOAR","Aircraft parts"),("RKLB","Launch"),("FLY","Launch + lunar"),("ASTS","Direct-to-cell"),
     ("PL","Earth imaging"),("BKSY","Earth imaging"),("SPIR","Space data"),("LUNR","Lunar landers"),("RDW","Space hardware"),("VOYG","Space station")]
watchlist("DEFENSE + SPACE WATCHLIST","Solid picks: status vs the 50-day, plus catalyst flags",sol,"SOLID",NAVY,
  ("15 of 20 solid names hold the 50-day. The opposite of AI.","Dec 11 funding deadline and the FY27 budget fight are the risk. CACI is extended."),"defense/Defense_Watchlist_Solid.png",catalyst=cat,note=N)
watchlist("DEFENSE + SPACE WATCHLIST","Speculative picks: status vs the 50-day, plus catalyst flags",spc,"SPECULATIVE",PURP,
  ("Space small caps are 7-32% under the 50-day. FLY is the exception.","BAH is stretched (+30%) and PSN extended. Wait for a pullback."),"defense/Defense_Watchlist_Spec.png",catalyst=cat,note=N)
etf_card("DEFENSE + SPACE ETFs","Ways to own defense, aerospace and space",
 [("ITA","iShares","US aerospace and defense, cap-weighted: GE, RTX, BA, LMT.","Core US defense",NAVY),
  ("XAR","SPDR","Equal-weight aerospace and defense, more mid caps.","Mid-cap defense",BLUE),
  ("SHLD","Global X","Defense tech worldwide: primes, electronics, cyber.","Global defense tech",GREEN),
  ("EUAD","Select STOXX","European aerospace and defense: Rheinmetall, BAE, Safran.","European rearmament",GOLD),
  ("UFO","Procure","Space companies: satellites, launch, ground systems.","Space exposure",TEAL)],
 "PPA (aerospace + defense)  •  ARKX (ARK space)  •  ROKT (SPDR space)",
 ("Defense ETFs hold the 50-day. Space ETFs (UFO, ARKX) are under it.","ITA and SHLD are in the entry zone. Dec 11 is the near-term risk."),"defense/Defense_ETFs.png",note=N)
# catalyst calendar
fig=_fig(); T=lambda x,y,s,**k: fig.text(x,y,s,**k); B=lambda *a,**k:_box(fig,*a,**k)
T(0.05,0.957,"DEFENSE + SPACE CATALYST CALENDAR",fontsize=13.5,weight="bold",color=INK)
T(0.05,0.931,"Budget deadlines, earnings and space events, Dec 2026 to Feb 2027",fontsize=7.2,color=INK2)
T(0.95,0.960,"Joey_Trades",fontsize=7.5,color=MUTED,ha="right",weight="bold")
B(0.05,0.902,0.088,0.014,fc=NAVY,r=0.003,z=-1); T(0.094,0.909,"CONFIRMED",fontsize=4.4,color="white",ha="center",va="center",weight="bold"); T(0.146,0.909,"Date is set",fontsize=5.4,color=INK2,va="center")
B(0.40,0.902,0.050,0.014,fc=GOLD,r=0.003,z=-1); T(0.425,0.909,"EST.",fontsize=4.8,color="white",ha="center",va="center",weight="bold"); T(0.458,0.909,"Estimated or targeted; confirm before trading",fontsize=5.4,color=INK2,va="center")
E=[("DECEMBER 2026",[("Tue Dec 8","AVAV","AeroVironment earnings: the drone test",True),
                     ("Tue Dec 8","SPCX","Final IPO lockup tranche ends",True),
                     ("Thu Dec 10","PL","Planet Labs earnings",True),
                     ("Fri Dec 11","ALL","Stopgap funding expires: shutdown risk",True),
                     ("Tue Dec 15","HEI","HEICO earnings: aerospace aftermarket",True),
                     ("Before Xmas","SPCX  TSLA","SpaceX-Tesla merger terms targeted",False),
                     ("December","ALL","FY27 NDAA final text (\\$1.14-1.15T)",False)]),
   ("JANUARY 2027",[("Sun Jan 3","ALL","New Democratic Congress sits",True),
                    ("Late Jan","LMT  NOC  GD","Primes: backlog and 2027 guides",False),
                    ("Late Jan","RTX  LHX  BA","Missiles, space, Boeing defense",False),
                    ("Late Jan","GE  BAH  CACI","Engines, defense IT",False)]),
   ("FEBRUARY 2027",[("Early Feb","HII  TDG  VSAT","Ships, parts, satellite comms",False),
                     ("Mid-Feb","IRDM  LDOS","Satellite phones, defense IT",False),
                     ("Late Feb","RKLB  KTOS","Launch, drone jets",False)])]
y=0.885; rh=0.038
for sec,rows in E:
    hh=0.024+len(rows)*rh; B(0.05,y-hh,0.90,hh)
    T(0.07,y-0.016,sec,fontsize=6.6,weight="bold",color=NAVY)
    for k,(dt,tk,ev,conf) in enumerate(rows):
        yy=y-0.024-k*rh-rh/2+0.002
        if k%2==0: fig.patches.append(FancyBboxPatch((0.06,yy-rh/2),0.88,rh,boxstyle="round,pad=0,rounding_size=0.003",transform=fig.transFigure,fc="#C6B9A3",ec="none",zorder=-4))
        T(0.075,yy,dt,fontsize=6.2,weight="bold",color=INK,va="center")
        T(0.20,yy,tk,fontsize=7.0,weight="bold",color=NAVY,va="center")
        T(0.40,yy,ev,fontsize=5.9,color=INK,va="center")
        lb,c=("CONFIRMED",NAVY) if conf else ("EST.",GOLD); w=0.088 if conf else 0.05
        B(0.93-w,yy-0.0065,w,0.013,fc=c,r=0.003,z=-1); T(0.93-w/2,yy,lb,fontsize=4.4,color="white",ha="center",va="center",weight="bold")
    y-=hh+0.008
B(0.05,0.045,0.90,y-0.045,fc=NAVY); fh=y-0.045
T(0.5,0.045+fh*0.70,"This week: AVAV and the SPCX lockup Tuesday, PL Thursday, funding Friday.",fontsize=6.6,color="white",ha="center",weight="bold")
T(0.5,0.045+fh*0.45,"Democrats won both chambers. The budget fight is \\$1T vs the \\$1.5T request.",fontsize=6,color=SUB,ha="center")
T(0.5,0.045+fh*0.22,"A shutdown delays contract awards, not the programs themselves.",fontsize=6,color=SUB,ha="center")
T(0.05,0.018,"@SpareTimeEquity",fontsize=6.3,color=INK2,weight="bold")
T(0.95,0.018,"Dates as of Dec 7. Not financial advice.",fontsize=5.4,color=MUTED,ha="right")
fig.savefig("defense/Defense_Catalyst_Calendar.png",dpi=200,facecolor=BG); plt.close(fig)
print("ok")
