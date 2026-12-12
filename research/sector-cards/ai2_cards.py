from cards import *
from data import D
from engine import _fig,_box,_w
from matplotlib.patches import FancyBboxPatch
# Mon Dec 7 close (TradingView): close, ytd, m1, m3, sma50, rsi, hi52
D.update({
"ANET":(191.2,42.6,10.6,-2.9,188.9592,52.4,217.41),"CSCO":(110.64,44.4,14.5,1.2,104.7884,63.8,130.37),"HPE":(43.97,81.1,-7.1,-15.9,54.5844,43.1,73.56),
"EXTR":(27.95,66.2,16.3,28.3,24.2482,60.7,33.73),"AVGO":(310.22,-12.1,-0.3,-14.7,336.5528,44.0,495),"MRVL":(146.71,69.1,1.1,-35.4,200.3449,43.0,329.88),
"ALAB":(186.61,8.7,-4.5,-38.6,263.2858,40.6,499.48),"CRDO":(94.99,-36.0,-23.8,-44.3,153.9118,35.4,308.67),"COHR":(238.95,27.1,26.1,-15.0,244.0274,51.7,440),
"FN":(312.71,-32.7,-1.6,-24.3,364.6624,45.6,748.89),"AAOI":(35.45,-2.5,-27.7,-67.3,68.9662,33.6,233.67),"LITE":(552.29,45.6,0.3,-38.5,753.2193,43.6,1143),
"MTSI":(219.99,25.9,6.2,-19.4,253.6612,46.8,418.9),"SMTC":(101.16,34.2,-0.7,-32.6,133.9508,44.2,201.99),"TSEM":(123.58,2.6,-13.8,-44.4,174.8664,40.2,319.94),
"POET":(3.94,-40.8,-12.4,-50.8,5.4522,40.9,20.81),"LWLG":(2.99,-8.0,-25.2,-44.9,4.089,41.4,18.71),"CIEN":(270.39,12.2,6.9,-17.4,319.5968,46.3,637.51),
"NOK":(7.75,17.6,0.0,-25.9,8.7214,45.5,17.45),"ADTN":(5.54,-37.2,28.5,-22.8,5.8231,55.1,19.98),"GLW":(107.1,20.5,-1.6,-32.7,127.251,44.4,271.78),
"APH":(76.15,11.1,1.2,-8.9,80.0291,46.8,89.93),"CLFD":(27.18,-7.9,-7.8,-6.2,30.3093,42.8,52.73),"KEYS":(290.51,41.5,4.8,-12.0,319.9024,47.5,389.93),
"VIAV":(30.02,66.3,8.3,-15.4,34.2909,47.4,60.43),"LUMN":(3.77,-52.3,-7.6,-44.9,4.5982,39.1,11.3),"UNIT":(3.92,-44.2,-26.6,-61.5,5.4039,37.9,12.94),
"LYTE":(14.62,-41.5,5.6,-40.7,18.4885,44.4,28.91),"LAZR":(27.42,-45.2,1.0,-37.2,34.3818,44.8,50.82),"FOTO":(12.79,-47.3,1.8,-27.4,15.171,45.6,27.86),
"DTCR":(23.41,8.4,-6.5,-17.0,25.446,40.8,32.79),"SMH":(423.32,14.7,-10.6,-26.8,521.1036,39.8,671.83),"SPY":(721.14,5.2,-1.9,-6.2,752.8896,42.0,781.62),
})
N="Prices: Mon Dec 7 close."
cat={"AVGO","CIEN","NOK","GLW","APH","VIAV"}
sol=[("ANET","Switches"),("CSCO","Switches + routers"),("AVGO","Switch chips"),("MRVL","Optical DSPs"),("COHR","Transceivers"),("FN","Optics maker"),
     ("LITE","Lasers (MRVL deal)"),("MTSI","Optical chips"),("TSEM","Photonics foundry"),("CIEN","Optical systems"),("NOK","Optical systems"),
     ("GLW","Fiber"),("APH","Connectors"),("KEYS","Network test")]
spc=[("HPE","Networking (Juniper)"),("EXTR","Enterprise networking"),("ALAB","Retimers / UALink"),("CRDO","Active cables"),("AAOI","Transceivers"),
     ("SMTC","Optical chips"),("POET","Photonics"),("LWLG","Photonics, pre-rev"),("ADTN","Fiber access"),("CLFD","Fiber management"),
     ("VIAV","Network test"),("LUMN","Fiber carrier"),("UNIT","Fiber carrier")]
watchlist("AI CONNECTIVITY WATCHLIST","Part 2 of 4  |  Solid picks: status vs the 50-day",sol,"SOLID",NAVY,
  ("ANET, CSCO, AVGO and COHR hold the 50-day. APH and KEYS are 6% under.","CIEN and LITE are still 20-22% under. Optics has not bottomed yet."),"ai2/AI2_Watchlist_Solid.png",catalyst=cat,note=N)
watchlist("AI CONNECTIVITY WATCHLIST","Part 2 of 4  |  Speculative picks: status vs the 50-day",spc,"SPECULATIVE",PURP,
  ("EXTR is the only speculative name above its 50-day.","Optics small caps are down 43-67% in 3 months. Trade the reclaim, size small."),"ai2/AI2_Watchlist_Spec.png",catalyst=cat,note=N)
etf_card("AI CONNECTIVITY ETFs","Ways to own networking and photonics",
 [("LYTE","Roundhill","Photonics and optics names. The most traded of the new photonics ETFs.","Pure optics exposure",RED),
  ("LAZR","Tema","Photonics and optical, active. Global names included.","Active optics pick",PURP),
  ("FOTO","Tuttle","Pure-play photonics, concentrated.","Concentrated optics",GOLD),
  ("DTCR","Global X","Data center and digital infrastructure: REITs, towers, networking.","Broad infrastructure",TEAL),
  ("SMH","VanEck","Semis incl. AVGO, MRVL. Chips, not optics.","Network chips via semis",NAVY)],
 "PHOX (photonics, very thin volume: avoid)  •  No leveraged optics ETF worth holding",
 ("Every photonics ETF is down 40-46% YTD and below the 50-day.","No uptrend yet. Wait for LYTE to reclaim its 50-day (17.70)."),"ai2/AI2_ETFs.png",note=N)
# earnings calendar card
fig=_fig(); T=lambda x,y,s,**k: fig.text(x,y,s,**k); B=lambda *a,**k:_box(fig,*a,**k)
T(0.05,0.957,"AI CONNECTIVITY EARNINGS CALENDAR",fontsize=14,weight="bold",color=INK)
T(0.05,0.931,"Part 2 of 4  |  The reports that move networking and optics, Dec 2026 to Mar 2027",fontsize=7.2,color=INK2)
T(0.95,0.960,"Joey_Trades",fontsize=7.5,color=MUTED,ha="right",weight="bold")
B(0.05,0.902,0.088,0.014,fc=NAVY,r=0.003,z=-1); T(0.094,0.909,"CONFIRMED",fontsize=4.4,color="white",ha="center",va="center",weight="bold"); T(0.146,0.909,"Company announced the date",fontsize=5.4,color=INK2,va="center")
B(0.40,0.902,0.050,0.014,fc=GOLD,r=0.003,z=-1); T(0.425,0.909,"EST.",fontsize=4.8,color="white",ha="center",va="center",weight="bold"); T(0.458,0.909,"Estimated from past timing; confirm before trading",fontsize=5.4,color=INK2,va="center")
E=[("DECEMBER 2026",[("Wed Dec 9","AVGO","Broadcom: switch chips, CPO, custom AI chips",True),
                     ("Thu Dec 10","CIEN","Ciena: data center interconnect, the optics test",True)]),
   ("JANUARY 2027",[("Late Jan","GLW  APH","Corning fiber, Amphenol connectors",False),
                    ("Late Jan","VIAV","Viavi: network and optical test",False),
                    ("Thu Jan 28","NOK","Nokia: optical networks (Infinera)",False)]),
   ("FEBRUARY 2027",[("Early Feb","COHR  FN","Transceivers: Coherent, Fabrinet",False),
                     ("Early Feb","LITE  MTSI","Lasers and optical chips",False),
                     ("Early Feb","ALAB","Astera Labs: retimers, UALink",False),
                     ("Mid-Feb","ANET  CSCO","AI switches: the strongest layer",False),
                     ("Mid-Feb","TSEM","Silicon photonics foundry",False),
                     ("Late Feb","KEYS  AAOI","Test, US-made transceivers",False)]),
   ("MARCH 2027",[("Early Mar","MRVL  CRDO","Optical DSPs, active cables",False),
                  ("Early Mar","HPE","HPE: Juniper networking, AI servers",False)])]
y=0.885; rh=0.040
for sec,rows in E:
    hh=0.024+len(rows)*rh; B(0.05,y-hh,0.90,hh)
    T(0.07,y-0.016,sec,fontsize=6.6,weight="bold",color=NAVY)
    for k,(dt,tk,ev,conf) in enumerate(rows):
        yy=y-0.024-k*rh-rh/2+0.002
        if k%2==0: fig.patches.append(FancyBboxPatch((0.06,yy-rh/2),0.88,rh,boxstyle="round,pad=0,rounding_size=0.003",transform=fig.transFigure,fc="#C6B9A3",ec="none",zorder=-4))
        T(0.075,yy,dt,fontsize=6.2,weight="bold",color=INK,va="center")
        T(0.20,yy,tk,fontsize=7.2,weight="bold",color=NAVY,va="center")
        T(0.36,yy,ev,fontsize=5.9,color=INK,va="center")
        lb,c=("CONFIRMED",NAVY) if conf else ("EST.",GOLD); w=0.088 if conf else 0.05
        B(0.93-w,yy-0.0065,w,0.013,fc=c,r=0.003,z=-1); T(0.93-w/2,yy,lb,fontsize=4.4,color="white",ha="center",va="center",weight="bold")
    y-=hh+0.008
B(0.05,0.045,0.90,y-0.045,fc=NAVY); fh=y-0.045
T(0.5,0.045+fh*0.70,"This week: AVGO Wednesday, CIEN Thursday.",fontsize=7,color="white",ha="center",weight="bold")
T(0.5,0.045+fh*0.45,"CRDO beat and raised last week, then fell 11%. Guidance is the bar.",fontsize=6,color=SUB,ha="center")
T(0.5,0.045+fh*0.22,"Options price the move in. IV crush hits after the report either way.",fontsize=6,color=SUB,ha="center")
T(0.05,0.018,"@SpareTimeEquity",fontsize=6.3,color=INK2,weight="bold")
T(0.95,0.018,"Dates as of Dec 7. Not financial advice.",fontsize=5.4,color=MUTED,ha="right")
fig.savefig("ai2/AI2_Earnings_Calendar.png",dpi=200,facecolor=BG); plt.close(fig)
print("ok")
