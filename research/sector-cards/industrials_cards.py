from cards import *
from data import D
from engine import _fig,_box,_w
from matplotlib.patches import FancyBboxPatch
# Mon Dec 7 close (TradingView): close, ytd, m1, m3, sma50, rsi, hi52
D.update({
"ROK":(390.82,-0.3,0.9,-10.0,416.8036,45.1,497.36),"EMR":(163.09,22.4,-1.0,6.5,162.6872,49.9,172.29),"AME":(235.81,14.5,4.0,-0.8,241.9228,48.1,261.16),
"CGNX":(48.86,34.1,-0.2,-21.8,54.5315,44.9,72.88),"CAT":(563.69,-2.4,-1.4,-31.5,667.5464,41.3,1073.46),"DE":(661.22,41.9,0.2,-3.8,656.1222,52.3,721.22),
"PH":(948.06,7.5,4.4,-1.0,938.6153,53.5,1099.94),"TEX":(58.9,10.0,7.3,-7.0,55.268,53.4,74.69),"FAST":(53.04,31.7,1.4,7.2,52.3433,49.8,56.27),
"GWW":(1467.9,45.7,1.8,11.2,1378.2092,59.6,1521.41),"DXPE":(154.87,41.1,14.6,-15.8,166.4715,46.3,208),"UNP":(299.25,29.3,2.4,4.2,292.3166,52.2,315.99),
"CSX":(51.68,42.0,3.4,5.5,49.9838,53.8,53.6),"NSC":(334.78,15.9,3.2,2.1,326.4862,55.7,358.6),"ODFL":(176.31,11.8,5.2,-5.2,177.99,49.0,252.03),
"JBHT":(231.23,18.9,6.3,-14.9,227.8126,50.9,299.76),"XPO":(197.43,45.7,11.2,2.2,184.795,61.1,232.05),"NUE":(266.56,61.4,7.2,2.6,255.6973,55.9,287.7),
"STLD":(224.76,31.0,0.0,-6.9,233.0307,48.1,288.74),"CLF":(11.6,-14.1,1.4,-7.2,12.4288,45.7,15.35),"VMC":(280.97,-1.4,1.1,8.2,269.455,49.8,331.09),
"MLM":(538.68,-13.0,4.5,3.6,512.6882,54.3,710.97),"CRH":(93.65,-25.4,0.9,0.9,89.2402,50.9,131.55),"USLM":(113.23,-5.6,-5.2,-2.8,110.532,55.6,141.44),
"ACM":(86.29,-9.8,32.1,29.0,68.2844,75.6,109),"J":(151.86,14.5,4.5,4.1,148.1404,50.2,162),"GVA":(126.73,9.1,3.1,6.7,119.2048,54.8,162.08),
"PRIM":(64.15,-48.4,4.0,-15.1,70.5998,47.6,205.5),
"XLI":(166.91,7.3,2.6,-4.7,167.4148,49.6,188.19),"AIRR":(92.05,-7.0,-0.3,-15.8,98.0668,43.9,135.05),"PAVE":(52.8,9.8,3.5,-4.1,52.8804,50.1,60.43),
"IYT":(82.22,9.8,1.0,-1.9,81.4181,49.3,90.06),"SLX":(94.9912,10.8,-0.9,-15.2,98.7384,48.2,114.0),
})
N="Prices: Mon Dec 7 close."
sol=[("ROK","Automation"),("EMR","Automation"),("AME","Instruments"),("CAT","Machinery"),("DE","Machinery"),("PH","Motion control"),("FAST","Distribution"),
     ("GWW","Distribution"),("UNP","Rail"),("CSX","Rail"),("NSC","Rail"),("ODFL","Trucking"),("JBHT","Intermodal"),("NUE","Steel"),("STLD","Steel"),
     ("VMC","Aggregates"),("MLM","Aggregates"),("CRH","Materials"),("ACM","Engineering"),("J","Engineering")]
spc=[("CGNX","Machine vision"),("TEX","Lifts + cranes"),("DXPE","Industrial services"),("XPO","LTL trucking"),("CLF","Steel"),("USLM","Lime"),("GVA","Roads + bridges"),("PRIM","Utility builds")]
watchlist("RESHORING + INDUSTRIALS WATCHLIST","Solid picks: status vs the 50-day",sol,"SOLID",NAVY,
  ("15 of 20 solid names hold the 50-day. The broadest uptrend after medtech.","Entry zone: rail, FAST, DE, PH, NUE, aggregates. ACM is stretched; CAT is broken."),"industrials/Industrials_Watchlist_Solid.png",note=N)
watchlist("RESHORING + INDUSTRIALS WATCHLIST","Speculative picks: status vs the 50-day",spc,"SPECULATIVE",PURP,
  ("XPO, TEX, GVA and USLM hold the 50-day. CGNX, DXPE, CLF and PRIM don't.","Speculative here means cyclical, not pre-revenue. Size for the cycle."),"industrials/Industrials_Watchlist_Spec.png",note=N)
etf_card("INDUSTRIALS ETFs","Ways to own reshoring and infrastructure",
 [("XLI","SPDR","S&P 500 industrials: GE, CAT, UNP, RTX.","Core industrials",NAVY),
  ("PAVE","Global X","US infrastructure: materials, machinery, construction.","Infrastructure build",GOLD),
  ("AIRR","First Trust","US industrial renaissance: small and mid caps.","Reshoring small caps",PURP),
  ("IYT","iShares","Transports: rail, trucking, airlines.","Freight cycle",TEAL),
  ("SLX","VanEck","Steel producers worldwide.","Steel + tariffs",RED)],
 "MADE (US manufacturing)  •  XAR, ITA (aerospace, see Defense + Space)",
 ("XLI, PAVE and IYT sit on the 50-day. AIRR is 6% under.","ISM 55.4 says the cycle is up. A close over the 50-day is the trigger."),"industrials/Industrials_ETFs.png",note=N)
fig=_fig(); T=lambda x,y,s,**k: fig.text(x,y,s,**k); B=lambda *a,**k:_box(fig,*a,**k)
T(0.05,0.957,"INDUSTRIALS CATALYST CALENDAR",fontsize=14,weight="bold",color=INK)
T(0.05,0.931,"Data and reports that move industrials, Dec 2026 to Feb 2027",fontsize=7.2,color=INK2)
T(0.95,0.960,"Joey_Trades",fontsize=7.5,color=MUTED,ha="right",weight="bold")
B(0.05,0.902,0.050,0.014,fc=NAVY,r=0.003,z=-1); T(0.075,0.909,"SET",fontsize=4.6,color="white",ha="center",va="center",weight="bold"); T(0.108,0.909,"Date is set or already happened",fontsize=5.4,color=INK2,va="center")
B(0.40,0.902,0.050,0.014,fc=GOLD,r=0.003,z=-1); T(0.425,0.909,"EST.",fontsize=4.8,color="white",ha="center",va="center",weight="bold"); T(0.458,0.909,"Estimated from past timing; confirm before trading",fontsize=5.4,color=INK2,va="center")
E=[("DECEMBER 2026",[("Tue Dec 1","ISM","November PMI 55.4: 11th month of growth",True),
                     ("Wed Dec 9","FED","Rate decision: a hike is ~95% priced",True)]),
   ("JANUARY 2027",[("Early Jan","ISM","December manufacturing PMI",False),
                    ("Mid-Jan","FAST  JBHT","First industrial reads of the season",False),
                    ("Late Jan","CSX  UNP  NSC","Railroads; UP-NS merger update",False),
                    ("Late Jan","ROK  EMR  CAT","Automation, machinery",False),
                    ("Late Jan","NUE  STLD","Steel: tariff pricing",False)]),
   ("FEBRUARY 2027",[("Early Feb","GWW  ODFL  XPO","Distribution, LTL trucking",False),
                     ("Early Feb","ACM  J","Engineering backlogs",False),
                     ("Mid-Feb","DE  VMC  MLM","Farm, aggregates",False)])]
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
T(0.5,0.045+fh*0.70,"FAST in mid-January is the first real read on factory activity.",fontsize=7,color="white",ha="center",weight="bold")
T(0.5,0.045+fh*0.45,"ISM prices at 70: tariffs still raise costs, but orders are growing.",fontsize=6,color=SUB,ha="center")
T(0.5,0.045+fh*0.22,"A rate hike Wednesday is the near-term risk for cyclicals.",fontsize=6,color=SUB,ha="center")
T(0.05,0.018,"@SpareTimeEquity",fontsize=6.3,color=INK2,weight="bold")
T(0.95,0.018,"Dates as of Dec 7. Not financial advice.",fontsize=5.4,color=MUTED,ha="right")
fig.savefig("industrials/Industrials_Catalyst_Calendar.png",dpi=200,facecolor=BG); plt.close(fig)
print("ok")
