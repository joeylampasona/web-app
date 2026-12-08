from cards import *
from data import D
from engine import _fig,_box,_w
from matplotlib.patches import FancyBboxPatch
from oilgas_data import OG
D.update({k:v for k,v in OG.items() if v[0] is not None})
N="Prices: Mon Dec 7 close."
sol=[("XOM","Integrated major"),("CVX","Integrated major"),("SHEL","Integrated major"),("COP","Shale E&P"),("EOG","Shale E&P"),("FANG","Permian E&P"),
     ("SLB","Oilfield services"),("HAL","Fracking services"),("BKR","Equipment + LNG"),("FTI","Subsea"),("MPC","Refiner"),("VLO","Refiner"),
     ("PSX","Refiner + midstream"),("EPD","Midstream"),("TRGP","Permian NGLs"),("OKE","NGLs + pipelines"),("SU","Oil sands"),("CNQ","Oil sands"),
     ("EQNR","Norway producer"),("VNOM","Royalties")]
spc=[("BP","Major turnaround"),("TTE","Integrated major"),("OXY","Permian + debt"),("PR","Permian E&P"),("APA","E&P"),("PTEN","Drilling rigs"),
     ("WHD","Wellheads"),("LBRT","Frack + power"),("NE","Offshore driller"),("TDW","Supply vessels"),("RIG","Deepwater driller"),("DINO","Refiner"),
     ("PBF","Refiner"),("PARR","Refiner"),("KNTK","Permian gas"),("MPLX","Midstream yield"),("CVE","Oil sands"),("PBR","Brazil, state-run"),
     ("VIST","Argentina shale"),("TPL","Royalties + land")]
watchlist("OIL + GAS WATCHLIST","Solid picks: status vs the 50-day",sol,"SOLID",NAVY,
  ("Only midstream holds the 50-day. Majors and COP/EOG are 1-4% under.","Crude -11% in a month. Wait for oil to stop falling before adding E&Ps."),"oilgas/OilGas_Watchlist_Solid.png",note=N)
watchlist("OIL + GAS WATCHLIST","Speculative picks: status vs the 50-day",spc,"SPECULATIVE",PURP,
  ("KNTK is the only spec name over the 50-day. TTE and PTEN sit on it.","Refiners and LatAm names are 11-20% under. Let them base first."),"oilgas/OilGas_Watchlist_Spec.png",note=N)
etf_card("OIL + GAS ETFs","Ways to own oil and gas",
 [("XLE","SPDR","S&P 500 energy: XOM, CVX, COP, heavy on majors.","Core energy",NAVY),
  ("XOP","SPDR","Equal-weight oil and gas producers.","Oil price beta",GOLD),
  ("OIH","VanEck","Oilfield services: SLB, BKR, HAL.","Services",RED),
  ("AMLP","Alerian","Midstream MLPs: EPD, MPLX, WES.","Income",GREEN),
  ("USO","US Commodity","WTI crude futures, no stocks.","Crude itself",BLUE)],
 "ERX / GUSH (2x energy: trade only, never hold)",
 ("XLE is 3% under its 50-day. XOP is 8% under with an RSI of 40.","USO is +98% YTD but -9% in a month. Midstream (AMLP) pays you to wait."),"oilgas/OilGas_ETFs.png",note=N)
fig=_fig(); T=lambda x,y,s,**k: fig.text(x,y,s,**k); B=lambda *a,**k:_box(fig,*a,**k)
T(0.05,0.957,"OIL + GAS CATALYST CALENDAR",fontsize=13.5,weight="bold",color=INK)
T(0.05,0.931,"Supply reports and the earnings that move energy, Dec 2026 to Feb 2027",fontsize=7.2,color=INK2)
T(0.95,0.960,"Joey_Trades",fontsize=7.5,color=MUTED,ha="right",weight="bold")
B(0.05,0.902,0.050,0.014,fc=NAVY,r=0.003,z=-1); T(0.075,0.909,"SET",fontsize=4.6,color="white",ha="center",va="center",weight="bold"); T(0.108,0.909,"Date is set or already happened",fontsize=5.4,color=INK2,va="center")
B(0.40,0.902,0.050,0.014,fc=GOLD,r=0.003,z=-1); T(0.425,0.909,"EST.",fontsize=4.8,color="white",ha="center",va="center",weight="bold"); T(0.458,0.909,"Estimated from past timing; confirm before trading",fontsize=5.4,color=INK2,va="center")
E=[("WHAT JUST HAPPENED",[("Dec 3-7","CRUDE","Three straight down days: record US output, glut fears",True)]),
   ("THIS WEEK",[("Wed Dec 9","EIA","Weekly crude inventories (every Wednesday)",True),
                 ("Wed Dec 9","FED","Rate decision",True),
                 ("Mid-Dec","OPEC  IEA","Monthly oil market reports",False)]),
   ("JANUARY 2027",[("Mid-Jan","SLB  HAL","Services open energy earnings",False),
                    ("Late Jan","BKR","Equipment, LNG orders",False),
                    ("Late Jan","VLO  PSX","Refining margins",False),
                    ("Late Jan","XOM  CVX","Majors: 2027 budgets, buybacks",False)]),
   ("FEBRUARY 2027",[("Early Feb","COP  EOG  MPC","Shale budgets; refining",False),
                     ("Early Feb","EPD  TRGP","Midstream volumes",False),
                     ("Mid-Feb","FTI  NE  TDW","Offshore backlog",False)])]
y=0.885; rh=0.043
for sec,rows in E:
    hh=0.024+len(rows)*rh; B(0.05,y-hh,0.90,hh)
    T(0.07,y-0.016,sec,fontsize=6.6,weight="bold",color=NAVY)
    for k,(dt,tk,ev,conf) in enumerate(rows):
        yy=y-0.024-k*rh-rh/2+0.002
        if k%2==0: fig.patches.append(FancyBboxPatch((0.06,yy-rh/2),0.88,rh,boxstyle="round,pad=0,rounding_size=0.003",transform=fig.transFigure,fc="#C6B9A3",ec="none",zorder=-4))
        T(0.075,yy,dt,fontsize=6.2,weight="bold",color=INK,va="center")
        T(0.20,yy,tk,fontsize=7.0,weight="bold",color=NAVY,va="center")
        T(0.39,yy,ev,fontsize=5.9,color=INK,va="center")
        lb,c=("SET",NAVY) if conf else ("EST.",GOLD); w=0.05
        B(0.93-w,yy-0.0065,w,0.013,fc=c,r=0.003,z=-1); T(0.93-w/2,yy,lb,fontsize=4.4,color="white",ha="center",va="center",weight="bold")
    y-=hh+0.008
B(0.05,0.045,0.90,y-0.045,fc=NAVY); fh=y-0.045
T(0.5,0.045+fh*0.70,"Crude is the driver. EIA every Wednesday, OPEC and IEA mid-month.",fontsize=6.8,color="white",ha="center",weight="bold")
T(0.5,0.045+fh*0.45,"Hormuz headlines spike oil; record US output pulls it back.",fontsize=6,color=SUB,ha="center")
T(0.5,0.045+fh*0.22,"Midstream gets paid on volume either way.",fontsize=6,color=SUB,ha="center")
T(0.05,0.018,"@SpareTimeEquity",fontsize=6.3,color=INK2,weight="bold")
T(0.95,0.018,"Dates as of Dec 7. Not financial advice.",fontsize=5.4,color=MUTED,ha="right")
fig.savefig("oilgas/OilGas_Catalyst_Calendar.png",dpi=200,facecolor=BG); plt.close(fig)
print("ok")
