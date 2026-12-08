from cards import *
from data import D
from engine import _fig,_box,_w
from matplotlib.patches import FancyBboxPatch
# Mon Dec 7 close (TradingView): close, ytd, m1, m3, sma50, rsi, hi52
D.update({
"DHI":(149.0,3.2,-2.3,5.7,144.346,51.5,170.79),"PHM":(128.21,8.2,-3.0,4.1,122.6484,52.2,144.5),"LEN":(78.57,-23.7,-11.5,-4.9,82.0936,41.1,124.16),
"KBH":(46.08,-18.5,-9.1,-10.2,46.7944,43.2,67.57),"LGIH":(37.42,-12.9,-18.4,-31.7,43.3678,37.6,66.25),"MAS":(85.7,34.6,4.6,19.3,78.5704,57.1,88.6),
"OC":(119.81,6.7,-0.7,-13.5,117.6184,50.9,159.91),"BLDR":(56.88,-44.7,-11.0,-13.3,58.2682,44.2,131.5),"TREX":(53.02,50.4,-4.5,15.6,49.9118,52.6,60.21),
"HD":(352.2,2.6,3.4,9.8,325.9194,57.2,397.63),"LOW":(233.35,-3.4,5.9,14.4,210.4916,60.0,293.06),"SHW":(360.26,11.4,5.7,9.1,340.3888,57.9,377.77),
"FND":(47.06,-23.2,-6.7,-5.1,47.8648,45.2,77.46),"RKT":(15.13,-22.4,4.9,8.5,12.9424,59.7,24.36),"UWMC":(1.07,-75.7,-32.7,-26.7,1.2534,38.9,6.15),
"FNF":(42.69,-21.5,0.6,-5.7,41.7772,46.3,59.3),"FAF":(60.92,-0.6,-8.8,-15.2,64.2948,34.6,79.87),"FNMA":(3.65,-66.2,-14.7,-40.1,4.13913,39.8,12.39),
"FMCC":(3.44,-66.4,-11.6,-36.8,3.78918,40.9,11.8),"Z":(29.66,-56.7,-1.1,-12.0,29.6742,50.0,77.07),"CSGP":(33.24,-50.5,7.9,8.8,30.8285,56.3,70.57),
"COMP":(10.9,2.6,17.8,-0.4,9.7678,56.9,13.96),"OPEN":(1.08,-81.8,-40.0,-65.5,1.739,32.6,7.92),"INVH":(27.56,-0.4,1.7,-2.6,26.919,54.5,30.89),
"AMH":(33.43,5.0,2.5,3.1,31.7824,61.0,35.07),
"ITB":(94.09,-2.7,-2.6,0.7,91.3204,50.2,115.26),"PKB":(86.52,-7.3,1.0,-11.3,88.5676,46.4,115.81),"HOMZ":(42.31,-7.1,-3.5,-3.8,42.0267,47.5,50.01),"XHB":(102.12,-1.3,-0.8,-0.8,99.4294,51.9,123.13),"REZ":(96.38,16.7,2.9,3.8,91.7646,61.2,100.43),
})
N="Prices: Mon Dec 7 close."
sol=[("DHI","Homebuilder"),("PHM","Homebuilder"),("LEN","Homebuilder"),("MAS","Building products"),("OC","Roofing + insulation"),("BLDR","Lumber + framing"),
     ("HD","Home improvement"),("LOW","Home improvement"),("SHW","Paint"),("RKT","Mortgage + servicing"),("FNF","Title"),("FAF","Title"),
     ("Z","Home portal"),("CSGP","Homes.com"),("INVH","Rental homes"),("AMH","Rental homes")]
spc=[("KBH","First-time buyers"),("LGIH","Entry-level homes"),("TREX","Decking"),("FND","Flooring"),("UWMC","Wholesale lender"),("FNMA","Fannie Mae (OTC)"),
     ("FMCC","Freddie Mac (OTC)"),("COMP","Brokerage"),("OPEN","iBuyer")]
watchlist("HOUSING WATCHLIST","Solid picks: status vs the 50-day, plus catalyst flags",sol,"SOLID",NAVY,
  ("12 of 16 solid names hold the 50-day even with mortgage rates above 7%.","Remodel (HD, LOW, SHW) leads. LEN reports Dec 16; the Fed decides Wednesday."),"housing/Housing_Watchlist_Solid.png",catalyst={"LEN","RKT"},note=N)
watchlist("HOUSING WATCHLIST","Speculative picks: status vs the 50-day",spc,"SPECULATIVE",PURP,
  ("Volume-driven names are broken: UWMC, OPEN, FNMA and FMCC are -66% to -82% YTD.","TREX and COMP hold the 50-day. KBH reports mid-December."),"housing/Housing_Watchlist_Spec.png",catalyst={"KBH"},note=N)
etf_card("HOUSING ETFs","Ways to own the housing market",
 [("ITB","iShares","Homebuilders, cap-weighted: DHI, LEN, PHM, NVR.","Pure homebuilders",GOLD),
  ("XHB","SPDR","Equal-weight: builders, products and retailers.","Broad housing",NAVY),
  ("PKB","Invesco","Building and construction: materials and contractors.","Construction",TEAL),
  ("HOMZ","Hoya","The whole housing chain: builders to lenders to REITs.","All of housing",PURP),
  ("REZ","iShares","Residential REITs: rentals, apartments.","Housing via rent",GREEN)],
 "NAIL (3x homebuilders, -35% YTD: trade only, never hold)",
 ("ITB and XHB sit 3% over the 50-day. REZ is +17% YTD on rental demand.","Housing moves on mortgage rates. A Fed hike Wednesday is the swing factor."),"housing/Housing_ETFs.png",note=N)
fig=_fig(); T=lambda x,y,s,**k: fig.text(x,y,s,**k); B=lambda *a,**k:_box(fig,*a,**k)
T(0.05,0.957,"HOUSING CATALYST CALENDAR",fontsize=14,weight="bold",color=INK)
T(0.05,0.931,"Rates, builder reports and housing data, Dec 2026 to Feb 2027",fontsize=7.2,color=INK2)
T(0.95,0.960,"Joey_Trades",fontsize=7.5,color=MUTED,ha="right",weight="bold")
B(0.05,0.902,0.050,0.014,fc=NAVY,r=0.003,z=-1); T(0.075,0.909,"SET",fontsize=4.6,color="white",ha="center",va="center",weight="bold"); T(0.108,0.909,"Date is set",fontsize=5.4,color=INK2,va="center")
B(0.40,0.902,0.050,0.014,fc=GOLD,r=0.003,z=-1); T(0.425,0.909,"EST.",fontsize=4.8,color="white",ha="center",va="center",weight="bold"); T(0.458,0.909,"Estimated from past timing; confirm before trading",fontsize=5.4,color=INK2,va="center")
E=[("DECEMBER 2026",[("Mon Dec 7","TOL","Toll Brothers: reports after the close",True),
                     ("Wed Dec 9","FED","Rate decision: a hike is ~95% priced",True),
                     ("Thu Dec 10","CPI","November inflation",True),
                     ("Wed Dec 16","LEN","Lennar: margins and incentives",True),
                     ("Mid-Dec","KBH","KB Home: first-time buyers",False)]),
   ("JAN - FEB 2027",[("Late Jan","DHI  PHM  NVR","Builders: orders and incentives",False),
                      ("Late Jan","SHW","Paint: remodel demand",False),
                      ("Mid-Feb","Z  RKT  INVH","Portals, mortgages, rentals",False),
                      ("Late Feb","HD  LOW","Home improvement: the remodel read",False),
                      ("2027","FNMA  FMCC","GSE IPOs, no date set",False)])]
y=0.885; rh=0.045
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
T(0.5,0.045+fh*0.70,"This week: TOL tonight, Fed Wednesday, CPI Thursday. LEN next Wednesday.",fontsize=6.6,color="white",ha="center",weight="bold")
T(0.5,0.045+fh*0.45,"Mortgage rates 7.21% and the 10-year near 5%. A hike could push both higher.",fontsize=6,color=SUB,ha="center")
T(0.5,0.045+fh*0.22,"Builder margins are the tell: how much they pay to buy down rates.",fontsize=6,color=SUB,ha="center")
T(0.05,0.018,"@SpareTimeEquity",fontsize=6.3,color=INK2,weight="bold")
T(0.95,0.018,"Dates as of Dec 7. Not financial advice.",fontsize=5.4,color=MUTED,ha="right")
fig.savefig("housing/Housing_Catalyst_Calendar.png",dpi=200,facecolor=BG); plt.close(fig)
print("ok")
