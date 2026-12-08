from cards import *
from data import D
from engine import _fig,_box,_w
# Mon Dec 7 close: close, ytd, m1, m3, sma50, rsi, hi52
D.update({
"NVDA":(130.87,-31.1,-31.5,-43.9,192.8276,31.8,243.37),"AMD":(428.69,95.8,-3.5,-12.3,526.8572,42.9,658.52),"CBRS":(98.28,-71.9,15.2,-54.7,121.6929,45.5,386.34),
"AVGO":(310.22,-12.1,-0.3,-14.7,336.5528,44.0,495),"MRVL":(146.71,69.1,1.1,-35.4,200.3449,43.0,329.88),"TSM":(340.8,9.2,-10.4,-22.2,406.9217,40.1,487.47),
"INTC":(55.64,47.3,1.2,-44.8,79.3116,40.0,142.35),"GFS":(36.39,2.4,-4.8,-21.4,43.2824,40.7,92.55),"AMKR":(31.63,-22.9,-5.3,-35.8,40.4852,41.4,96.68),
"ASX":(32.16,92.9,-0.8,-18.0,38.5168,45.4,47.93),"KLIC":(58.76,25.5,-9.2,-28.7,75.3118,40.0,135.8),"BESIY":(153.23,-10.5,-5.0,-31.0,177.99721,40.4,374.33),
"ASML":(1333.57,17.6,-7.8,-24.8,1556.4503,41.8,1999.96),"AMAT":(312.06,16.8,-9.8,-32.7,401.5777,40.0,739.67),"LRCX":(190.42,7.1,-8.7,-39.5,248.7002,40.8,438.5),
"ACMR":(39.7,-3.2,-7.7,-48.4,54.1112,39.5,127.19),"KLAC":(140.18,11.3,-0.2,-26.3,161.8162,44.9,307.37),"TER":(221.81,11.3,-4.3,-39.2,300.7666,41.2,487.91),
"ONTO":(178.15,9.6,1.8,-34.4,223.8904,42.6,386.46),"FORM":(76.47,32.2,-5.6,-28.6,102.0426,42.4,160.27),"AEHR":(45.89,118.3,-15.9,-49.2,64.585,42.7,147.4),
"LIN":(522.16,22.5,2.2,10.2,506.8476,53.5,548.2),"ENTG":(152.73,77.3,16.9,8.3,148.5456,53.0,186.94),"UCTT":(35.17,34.5,-13.7,-52.6,51.6293,37.7,144.22),
"ICHR":(26.22,36.6,-14.8,-55.1,40.9087,36.4,113.58),"MU":(678.12,129.8,-4.3,-34.6,847.209,43.9,1255),"SKHY":(124.67,-26.7,-3.5,-32.5,145.2108,46.2,199.87),
"SNDK":(90.83,197.4,-19.1,-58.9,143.5169,40.4,294.30),"SIMO":(147.92,56.4,-12.5,-43.4,201.0946,41.6,355),"SNPS":(399.9,-16.5,-11.1,0.8,452.8748,38.4,539.48),
"CDNS":(290.14,-8.1,-8.0,-0.4,323.5487,39.5,416.69),"ARM":(153.85,36.4,-13.2,-41.2,216.0214,38.0,452.7),"RMBS":(78.47,-17.8,3.5,-10.1,88.0314,48.4,174.1),
"CEVA":(24.66,11.1,-5.1,-11.5,28.7188,45.7,51.6),"MPWR":(1307.28,40.9,8.8,6.2,1304.5398,49.8,1714.09),"ADI":(339.26,23.3,-9.5,-7.0,390.436,42.2,445.91),
"VICR":(131.81,18.3,-10.0,-31.2,195.4656,39.9,382.65),"NVTS":(7.37,-1.7,-12.5,-39.5,9.0895,44.4,34.17),"POWI":(41.07,13.0,0.8,-19.8,46.041,44.3,91.18),
"CLS":(188.73,-36.7,-14.1,-40.7,275.4018,36.1,474.03),"JBL":(236.45,2.2,-4.6,-24.4,270.319,42.2,428.93),"TTMI":(60.24,-13.8,-12.7,-52.9,87.98,40.1,223.83),
"SANM":(150.86,-2.0,6.1,-24.5,173.4445,45.9,288.68),
"SMH":(423.32,14.7,-10.6,-26.8,521.1036,39.8,671.83),"SOXX":(131.86,28.2,-5.5,-25.4,159.6337,41.9,218.65),"XSD":(398.95,21.5,-3.7,-20.2,461.025,43.7,658.14),
"PSI":(101.52,25.5,-2.5,-26.8,123.1644,43.3,189.24),"SOXQ":(70.84,23.9,-6.1,-24.7,85.0936,41.9,115.34),"SOXL":(33.36,-26.1,-31.6,-73.3,84.929,37.5,302),
})
N="Prices: Mon Dec 7 close."
cat={"AVGO","MU","TSM","INTC","ASML","LRCX","KLAC","TER","CLS","JBL","AMD"}
sol=[("NVDA","GPUs"),("AMD","GPUs"),("AVGO","Custom chips"),("TSM","Foundry"),("AMKR","Packaging"),("ASX","Packaging"),("ASML","Equipment: EUV"),
     ("AMAT","Equipment"),("LRCX","Equipment"),("KLAC","Inspection"),("TER","Chip test"),("ONTO","Inspection"),("LIN","Industrial gases"),("ENTG","Fab materials"),
     ("MU","Memory / HBM"),("SKHY","Memory / HBM"),("SNPS","Design software"),("CDNS","Design software"),("ARM","Chip IP"),("MPWR","Power chips"),("ADI","Analog / power"),
     ("CLS","AI hardware maker"),("JBL","AI hardware maker")]
spc=[("CBRS","Wafer-scale AI chips"),("MRVL","Custom chips"),("INTC","Foundry turnaround"),("GFS","Foundry"),("KLIC","Bonding tools"),("BESIY","Hybrid bonding (OTC)"),
     ("ACMR","Cleaning tools"),("FORM","Probe cards"),("AEHR","Burn-in test"),("UCTT","Equipment parts"),("ICHR","Equipment parts"),("SNDK","NAND flash"),
     ("SIMO","SSD controllers"),("RMBS","Memory interface IP"),("CEVA","Edge AI IP"),("VICR","Power modules"),("NVTS","GaN power"),("POWI","GaN power"),
     ("TTMI","Circuit boards"),("SANM","AI racks")]
watchlist("AI SILICON WATCHLIST","Part 1 of 4  |  Solid picks: status vs the 50-day",sol,"SOLID",NAVY,
  ("Almost all of AI silicon is below the 50-day. Only LIN, ENTG, MPWR hold it.","Wait for reclaims. Earnings on Dec 9 (AVGO) and Dec 17 (MU) are the first tests."),"ai1/AI1_Watchlist_Solid.png",catalyst=cat,note=N)
watchlist("AI SILICON WATCHLIST","Part 1 of 4  |  Speculative picks: status vs the 50-day",spc,"SPECULATIVE",PURP,
  ("Every speculative silicon name is below its 50-day.","Small caps are down 30-59% in 3 months. Size small and trade the reclaim only."),"ai1/AI1_Watchlist_Spec.png",catalyst=cat,note=N)
etf_card("AI SILICON ETFs","Broad ways to own semiconductors",
 [("SMH","VanEck","25 largest chip names, heavy NVDA and TSM.","Core semis holding",NAVY),
  ("SOXX","iShares","30 US chip names, less concentrated than SMH.","Balanced semis",BLUE),
  ("SOXQ","Invesco","PHLX semiconductor index, low fee.","Cheapest core option",TEAL),
  ("PSI","Invesco","Dynamic semis: equipment-heavy mix.","Equipment tilt",GOLD),
  ("XSD","SPDR","Equal-weight semis, more small caps.","Small-cap upside",PURP)],
 "SOXL (3x semis, down 73% in 3 months: trade only, never hold)",
 ("Every semis ETF is below its 50-day. SMH is -27% in 3 months.","Wait for SMH to reclaim the 50-day (521) before buying the core."),"ai1/AI1_ETFs.png",note=N)
# catalyst card
fig=_fig(); T=lambda x,y,s,**k: fig.text(x,y,s,**k); B=lambda *a,**k:_box(fig,*a,**k)
T(0.05,0.957,"AI SILICON EARNINGS CALENDAR",fontsize=14.5,weight="bold",color=INK)
T(0.05,0.931,"Part 1 of 4  |  The reports that move semis, Dec 2026 to Feb 2027",fontsize=7.2,color=INK2)
T(0.95,0.960,"Joey_Trades",fontsize=7.5,color=MUTED,ha="right",weight="bold")
B(0.05,0.902,0.088,0.014,fc=NAVY,r=0.003,z=-1); T(0.094,0.909,"CONFIRMED",fontsize=4.4,color="white",ha="center",va="center",weight="bold"); T(0.146,0.909,"Company announced the date",fontsize=5.4,color=INK2,va="center")
B(0.40,0.902,0.050,0.014,fc=GOLD,r=0.003,z=-1); T(0.425,0.909,"EST.",fontsize=4.8,color="white",ha="center",va="center",weight="bold"); T(0.458,0.909,"Estimated from past timing; confirm before trading",fontsize=5.4,color=INK2,va="center")
E=[("DECEMBER 2026",[("Wed Dec 9","AVGO","Broadcom Q4: custom AI chips, sets tone for ASICs",True),
                     ("~Dec 10","TSM","TSMC November sales",False),
                     ("Thu Dec 17","MU","Micron Q1: HBM pricing, memory cycle check",True),
                     ("Mid-Dec","JBL","Jabil Q1: AI data center manufacturing",False)]),
   ("JANUARY 2027",[("Mid-Jan","TSM","TSMC Q4 + 2027 capex guide: the biggest semis event",False),
                    ("Wed Jan 27","ASML","ASML Q4: EUV orders, sets equipment tone",True),
                    ("Late Jan","LRCX","Lam Research: etch, memory capex",False),
                    ("Late Jan","KLAC  TER","Inspection and chip test",False),
                    ("Late Jan","INTC","Intel: foundry turnaround",False),
                    ("Late Jan","CLS","Celestica: AI switches and servers",False)]),
   ("FEBRUARY 2027",[("Early Feb","AMD  ARM","AMD data center GPUs, Arm royalties",False),
                     ("Mid-Feb","AMAT","Applied Materials Q1",False),
                     ("Feb","SNPS  CDNS","Design software",False),
                     ("Late Feb","NVDA","Nvidia Q4: the whole AI trade reacts",False)])]
y=0.885; rh=0.041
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
T(0.5,0.045+fh*0.70,"This week: AVGO Wednesday. Next week: MU Thursday.",fontsize=7,color="white",ha="center",weight="bold")
T(0.5,0.045+fh*0.45,"With semis -27% in 3 months, guidance matters more than the beat.",fontsize=6,color=SUB,ha="center")
T(0.5,0.045+fh*0.22,"Options price the move in. IV crush hits after the report either way.",fontsize=6,color=SUB,ha="center")
T(0.05,0.018,"@SpareTimeEquity",fontsize=6.3,color=INK2,weight="bold")
T(0.95,0.018,"Dates as of Dec 7. Not financial advice.",fontsize=5.4,color=MUTED,ha="right")
fig.savefig("ai1/AI1_Earnings_Calendar.png",dpi=200,facecolor=BG); plt.close(fig)
print("ok")
