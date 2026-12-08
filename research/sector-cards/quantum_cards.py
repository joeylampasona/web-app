from cards import *
from data import D
from engine import _fig,_box,_w
from matplotlib.patches import FancyBboxPatch
# Mon Dec 7 close (TradingView): close, ytd, m1, m3, sma50, rsi, hi52
D.update({
"IBM":(268.08,-9.9,10.4,15.1,240.6882,65.7,332.46),"GOOGL":(287.75,-9.2,1.0,-14.2,310.23,47.1,408.61),"RGTI":(10.88,-51.8,6.3,-33.6,11.5631,53.4,28.46),
"HON":(230.245,12.2,8.6,10.2,219.2713,56.1,260.15),"QNT":(50.47,-25.8,59.5,-3.0,38.5183,64.4,86.79),"IONQ":(31.21,-32.2,11.4,-26.3,32.2572,54.3,73.65),
"INFQ":(9.05,-43.0,15.6,-32.5,9.3688,53.9,21.28),"XNDU":(2.64,-75.8,6.5,-73.5,2.9906,49.9,42.44),"QUBT":(5.485,-48.0,-6.2,-34.2,6.3716,47.7,14.45),
"MSFT":(458.57,-5.3,-12.8,-7.0,515.5891,32.5,559.15),"AMZN":(255.26,10.3,-1.8,-0.6,255.9102,48.6,287.2),"QBTS":(9.86,-63.4,4.3,-44.3,11.2821,51.8,32.39),
"NVDA":(130.87,-31.1,-31.5,-43.9,192.8276,31.8,243.37),"HQ":(10.28,-21.1,-8.7,-33.2,12.8818,45.4,45),"KEYS":(290.51,41.5,4.8,-12.0,319.9024,47.5,389.93),
"COHR":(238.95,27.1,26.1,-15.0,244.0274,51.7,440),"FORM":(76.47,32.2,-5.6,-28.6,102.0426,42.4,160.27),"PANW":(455.14,146.3,37.3,38.9,372.4512,70.3,476),
"LAES":(3.72,-5.0,190.6,48.2,1.79382,81.3,5.48),"ARQQ":(20.77,-8.8,60.3,-6.3,16.9674,58.7,30.98),"BTQ":(2.45,-52.9,40.0,-21.0,2.1122,60.9,7.22),
"QTUM":(125.18,12.0,1.6,-16.0,135.533,47.3,170),"QTUP":(11.18,-44.8,11.6,-33.3,11.6623,54.6,24.58),"CQTM":(18.92,-30.8,17.0,-21.1,18.4256,57.2,35.04),
"CHPX":(71.5653,26.5,-4.7,-25.6,85.8138,42.3,112),
})
N="Prices: Mon Dec 7 close."
sol=[("IBM","Superconducting"),("GOOGL","Superconducting"),("HON","Trapped ion (QNT owner)"),("MSFT","Topological"),("AMZN","Cat qubits"),
     ("NVDA","Quantum software, GPUs"),("KEYS","Control + test"),("COHR","Lasers"),("PANW","Post-quantum security")]
spc=[("RGTI","Superconducting"),("QNT","Trapped ion"),("IONQ","Trapped ion"),("INFQ","Neutral atom"),("XNDU","Photonic"),("QUBT","Photonic chips"),
     ("QBTS","Annealing"),("HQ","Quantum software"),("FORM","Cryogenic probing"),("LAES","Post-quantum chips"),("ARQQ","Quantum-safe encryption"),("BTQ","Post-quantum security")]
watchlist("QUANTUM WATCHLIST","Solid picks: status vs the 50-day",sol,"SOLID",NAVY,
  ("IBM, HON and PANW hold the 50-day. The rest are under it.","Big tech gives quantum exposure without the pure-play risk. Quantum is a small slice of each."),"quantum/Quantum_Watchlist_Solid.png",note=N)
watchlist("QUANTUM WATCHLIST","Speculative picks: status vs the 50-day",spc,"SPECULATIVE",PURP,
  ("QNT and the post-quantum names are stretched. The pure plays are under the 50-day.","IONQ, INFQ and RGTI sit 3-6% under. A reclaim is the setup; size small."),"quantum/Quantum_Watchlist_Spec.png",note=N)
etf_card("QUANTUM ETFs","Ways to own quantum computing",
 [("QTUM","Defiance","~70 names: quantum plus the chips and cloud behind it.","Broad, lower risk",NAVY),
  ("QTUP","Defiance","Pure-play quantum companies only.","Pure-play exposure",PURP),
  ("CQTM","Corgi","Quantum computing names, concentrated.","Concentrated quantum",TEAL),
  ("CHPX","Global X","AI semiconductors plus quantum.","Chips with a quantum tilt",GOLD)],
 "QPUX (2x pure quantum, -90% YTD: trade only, never hold)  •  XQBT (very thin volume)",
 ("QTUM is +12% YTD; the pure-play QTUP is -45%. Diversification mattered.","CQTM holds its 50-day after the NSA rally. QTUM needs 135.53."),"quantum/Quantum_ETFs.png",note=N)
fig=_fig(); T=lambda x,y,s,**k: fig.text(x,y,s,**k); B=lambda *a,**k:_box(fig,*a,**k)
T(0.05,0.957,"QUANTUM CATALYST CALENDAR",fontsize=14,weight="bold",color=INK)
T(0.05,0.931,"What moved quantum lately, and the reports ahead, Dec 2026 to Mar 2027",fontsize=7.2,color=INK2)
T(0.95,0.960,"Joey_Trades",fontsize=7.5,color=MUTED,ha="right",weight="bold")
B(0.05,0.902,0.088,0.014,fc=NAVY,r=0.003,z=-1); T(0.094,0.909,"DONE",fontsize=4.4,color="white",ha="center",va="center",weight="bold"); T(0.146,0.909,"Already happened",fontsize=5.4,color=INK2,va="center")
B(0.40,0.902,0.050,0.014,fc=GOLD,r=0.003,z=-1); T(0.425,0.909,"EST.",fontsize=4.8,color="white",ha="center",va="center",weight="bold"); T(0.458,0.909,"Estimated from past timing; confirm before trading",fontsize=5.4,color=INK2,va="center")
E=[("WHAT JUST HAPPENED",[("Wed Dec 2","NSA","Told national security systems: go post-quantum now",True),
                          ("Dec 2-3","QNT","Rallied on the NSA push; +60% in a month",True),
                          ("Dec 5-7","IONQ","UK national quantum center deal; Utah partnership",True)]),
   ("JANUARY 2027",[("Late Jan","IBM  MSFT","Quantum roadmaps inside the big reports",False),
                    ("Late Jan","HON","Honeywell: Quantinuum's majority owner",False)]),
   ("FEBRUARY 2027",[("Early Feb","GOOGL  AMZN","Willow and Ocelot updates, if any",False),
                     ("Late Feb","IONQ  RGTI","Pure-play revenue and backlog",False),
                     ("Late Feb","QBTS  QUBT","Annealing, photonic chips",False),
                     ("Late Feb","NVDA","CUDA-Q and NVQLink",False)]),
   ("MARCH 2027",[("Mar","QNT","Quantinuum's first full-year report",False),
                  ("Mar","INFQ  XNDU  HQ","2026 IPO class reports",False)])]
y=0.885; rh=0.043
for sec,rows in E:
    hh=0.024+len(rows)*rh; B(0.05,y-hh,0.90,hh)
    T(0.07,y-0.016,sec,fontsize=6.6,weight="bold",color=NAVY)
    for k,(dt,tk,ev,conf) in enumerate(rows):
        yy=y-0.024-k*rh-rh/2+0.002
        if k%2==0: fig.patches.append(FancyBboxPatch((0.06,yy-rh/2),0.88,rh,boxstyle="round,pad=0,rounding_size=0.003",transform=fig.transFigure,fc="#C6B9A3",ec="none",zorder=-4))
        T(0.075,yy,dt,fontsize=6.2,weight="bold",color=INK,va="center")
        T(0.20,yy,tk,fontsize=7.0,weight="bold",color=NAVY,va="center")
        T(0.38,yy,ev,fontsize=5.9,color=INK,va="center")
        lb,c=("DONE",NAVY) if conf else ("EST.",GOLD); w=0.05
        B(0.93-w,yy-0.0065,w,0.013,fc=c,r=0.003,z=-1); T(0.93-w/2,yy,lb,fontsize=4.4,color="white",ha="center",va="center",weight="bold")
    y-=hh+0.008
B(0.05,0.045,0.90,y-0.045,fc=NAVY); fh=y-0.045
T(0.5,0.045+fh*0.70,"No confirmed quantum reports until late January.",fontsize=7,color="white",ha="center",weight="bold")
T(0.5,0.045+fh*0.45,"Until then quantum trades on headlines: contracts, milestones, policy.",fontsize=6,color=SUB,ha="center")
T(0.5,0.045+fh*0.22,"Pure plays move 10%+ on news. Size small.",fontsize=6,color=SUB,ha="center")
T(0.05,0.018,"@SpareTimeEquity",fontsize=6.3,color=INK2,weight="bold")
T(0.95,0.018,"Dates as of Dec 7. Not financial advice.",fontsize=5.4,color=MUTED,ha="right")
fig.savefig("quantum/Quantum_Catalyst_Calendar.png",dpi=200,facecolor=BG); plt.close(fig)
print("ok")
