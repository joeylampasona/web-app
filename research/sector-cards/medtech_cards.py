from cards import *
from data import D
from engine import _fig,_box,_w
from matplotlib.patches import FancyBboxPatch
# Mon Dec 7 close (TradingView): close, ytd, m1, m3, sma50, rsi, hi52
D.update({
"ISRG":(419.33,-26.0,-8.2,16.1,429.7662,45.8,603.88),"PRCT":(26.81,-15.3,33.1,19.2,21.3048,62.6,37.12),"BSX":(44.2,-53.8,2.0,-6.8,43.8752,50.4,100.9),
"EW":(107.88,26.2,9.0,21.1,95.9154,68.0,108.94),"MDT":(94.12,-2.0,-7.3,0.9,95.3886,41.6,106.2),"IRTC":(107.53,-39.2,-2.6,-11.4,106.9031,57.1,191.4),
"TMDX":(94.46,-24.0,19.4,6.0,82.644,57.2,151.85),"ABT":(106.47,-14.6,-4.2,-1.7,104.4818,51.7,129.64),"DXCM":(76.23,14.4,-7.9,-12.0,82.6059,42.2,92.59),
"PODD":(134.38,-52.9,-13.6,-8.8,141.8218,41.3,306.04),"TNDM":(16.6,-25.6,4.9,-14.9,17.4121,44.9,29.65),"SYK":(313.87,-10.6,-3.2,4.3,304.4566,49.0,389.33),
"ZBH":(109.16,21.3,5.8,12.5,99.2668,60.6,112.55),"GMED":(75.05,-13.8,1.3,-3.5,75.6272,52.9,101.4),"SIBN":(24.69,25.5,4.3,35.3,22.2312,55.2,26.59),
"GEHC":(84.25,2.0,3.1,24.0,75.8422,61.7,89.77),"BFLY":(5.92,52.6,-3.7,-18.9,7.013,44.8,10.21),"RMD":(238.91,-1.2,2.1,5.6,236.834,50.6,277.67),
"LIVN":(98.52,59.9,9.4,21.0,85.1206,71.1,100.36),"INSP":(59.65,-35.5,-9.8,-6.8,64.8052,48.8,147.03),"GKOS":(270.14,136.0,22.0,53.9,211.1122,72.3,276.33),
"BDX":(219.91,44.0,5.1,21.0,201.4926,63.9,222.78),"BAX":(26.98,39.8,8.0,5.4,25.2754,58.9,30.0),"STE":(261.08,3.0,5.3,17.6,237.3831,62.1,269.44),
"TFX":(169.22,38.3,14.0,23.8,144.5696,69.6,170.8),
"IHI":(57.07,-8.3,-1.3,7.5,55.14,53.0,64.71),"XHE":(94.3213,6.4,0.1,0.9,92.5314,52.2,100.75),"XLV":(185.34,19.7,2.2,10.1,179.3926,55.6,192.32),
"IBB":(228.32,34.6,3.6,7.9,211.4736,65.3,229.9),
})
N="Prices: Mon Dec 7 close."
sol=[("ISRG","Surgical robots"),("BSX","Heart, buying PEN"),("EW","Heart valves"),("MDT","Heart + diversified"),("ABT","Diabetes + diversified"),
     ("DXCM","Glucose sensors"),("SYK","Orthopedics"),("ZBH","Orthopedics"),("GMED","Spine"),("GEHC","Imaging"),("RMD","Sleep apnea"),
     ("LIVN","Neuromodulation"),("BDX","Hospital supplies"),("BAX","Hospital supplies"),("STE","Sterilization")]
spc=[("PRCT","Surgical robots"),("IRTC","Heart monitoring"),("TMDX","Organ transport"),("PODD","Insulin pumps"),("TNDM","Insulin pumps"),
     ("SIBN","Spine implants"),("BFLY","Handheld ultrasound"),("INSP","Sleep apnea implant"),("GKOS","Glaucoma"),("TFX","Catheters")]
watchlist("MEDTECH WATCHLIST","Solid picks: status vs the 50-day",sol,"SOLID",NAVY,
  ("Medtech is holding up: 9 of 15 solid names are over the 50-day.","Entry zone: BSX, ZBH, BDX, BAX, STE. LIVN is extended; ABT and SYK slipped."),"medtech/Medtech_Watchlist_Solid.png",note=N)
watchlist("MEDTECH WATCHLIST","Speculative picks: status vs the 50-day",spc,"SPECULATIVE",PURP,
  ("GKOS, PRCT and TFX are stretched after big runs. Wait for a pullback.","PODD and INSP are the broken charts. Wait for a reclaim."),"medtech/Medtech_Watchlist_Spec.png",note=N)
etf_card("MEDTECH ETFs","Ways to own medical devices",
 [("IHI","iShares","US medical devices, cap-weighted: ISRG, ABT, SYK, BSX.","Core medtech",NAVY),
  ("XHE","SPDR","Equal-weight healthcare equipment, more mid caps.","Mid-cap medtech",TEAL),
  ("XLV","SPDR","All of healthcare: pharma, insurers, devices.","Defensive core",GREEN),
  ("IBB","iShares","Biotech, for pairing with medtech.","Biotech pairing",PURP)],
 "XHS (healthcare services)  •  BBH, XBI (biotech, see the Biotech series)",
 ("XLV is +16% YTD and sits on its 50-day. Healthcare still leads while tech lags.","IHI and XHE sit right on the 50-day. A hold there is the entry."),"medtech/Medtech_ETFs.png",note=N)
fig=_fig(); T=lambda x,y,s,**k: fig.text(x,y,s,**k); B=lambda *a,**k:_box(fig,*a,**k)
T(0.05,0.957,"MEDTECH CATALYST CALENDAR",fontsize=14,weight="bold",color=INK)
T(0.05,0.931,"The conference and reports that move devices, Jan to Feb 2027",fontsize=7.2,color=INK2)
T(0.95,0.960,"Joey_Trades",fontsize=7.5,color=MUTED,ha="right",weight="bold")
B(0.40,0.902,0.050,0.014,fc=GOLD,r=0.003,z=-1); T(0.425,0.909,"EST.",fontsize=4.8,color="white",ha="center",va="center",weight="bold"); T(0.458,0.909,"Estimated from past timing; confirm before trading",fontsize=5.4,color=INK2,va="center")
E=[("JANUARY 2027",[("Mid-Jan","ALL","JPM Healthcare conference: early sales previews",False),
                    ("Late Jan","ISRG","Procedure growth: the robot test",False),
                    ("Late Jan","ABT  SYK","Libre, Mako; diversified medtech",False),
                    ("Late Jan","EW  RMD","Heart valves, CPAP",False)]),
   ("FEBRUARY 2027",[("Early Feb","BSX","Boston Sci: 2027 guide after a -54% year",False),
                     ("Early Feb","ZBH  GEHC","Orthopedics, imaging",False),
                     ("Early Feb","BDX  BAX  STE","Hospital supplies",False),
                     ("Mid-Feb","DXCM  PODD","Diabetes: is type 2 working?",False),
                     ("Mid-Feb","MDT","Medtronic fiscal Q3",False),
                     ("Late Feb","GKOS  INSP","Glaucoma, sleep apnea implants",False)]),
   ("PENDING",[("2026-27","BSX  PEN","Penumbra deal: \\$374 a share, closing pending",False)])]
y=0.885; rh=0.045
for sec,rows in E:
    hh=0.024+len(rows)*rh; B(0.05,y-hh,0.90,hh)
    T(0.07,y-0.016,sec,fontsize=6.6,weight="bold",color=NAVY)
    for k,(dt,tk,ev,conf) in enumerate(rows):
        yy=y-0.024-k*rh-rh/2+0.002
        if k%2==0: fig.patches.append(FancyBboxPatch((0.06,yy-rh/2),0.88,rh,boxstyle="round,pad=0,rounding_size=0.003",transform=fig.transFigure,fc="#C6B9A3",ec="none",zorder=-4))
        T(0.075,yy,dt,fontsize=6.2,weight="bold",color=INK,va="center")
        T(0.20,yy,tk,fontsize=7.0,weight="bold",color=NAVY,va="center")
        T(0.37,yy,ev,fontsize=5.9,color=INK,va="center")
        B(0.93-0.05,yy-0.0065,0.05,0.013,fc=GOLD,r=0.003,z=-1); T(0.93-0.025,yy,"EST.",fontsize=4.4,color="white",ha="center",va="center",weight="bold")
    y-=hh+0.008
B(0.05,0.045,0.90,y-0.045,fc=NAVY); fh=y-0.045
T(0.5,0.045+fh*0.70,"No big medtech reports until the JPM conference in mid-January.",fontsize=7,color="white",ha="center",weight="bold")
T(0.5,0.045+fh*0.45,"Companies often preview full-year sales there. That moves stocks first.",fontsize=6,color=SUB,ha="center")
T(0.5,0.045+fh*0.22,"Medtech is a defensive hold while tech, crypto and metals are under pressure.",fontsize=6,color=SUB,ha="center")
T(0.05,0.018,"@SpareTimeEquity",fontsize=6.3,color=INK2,weight="bold")
T(0.95,0.018,"Dates as of Dec 7. Not financial advice.",fontsize=5.4,color=MUTED,ha="right")
fig.savefig("medtech/Medtech_Catalyst_Calendar.png",dpi=200,facecolor=BG); plt.close(fig)
print("ok")
