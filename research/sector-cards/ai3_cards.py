from cards import *
from data import D
from engine import _fig,_box,_w
from matplotlib.patches import FancyBboxPatch
# Mon Dec 7 close (TradingView): close, ytd, m1, m3, sma50, rsi, hi52
D.update({
"ORCL":(94.8,-52.0,-20.7,-43.4,124.4506,33.7,250.25),"CRWV":(45.23,-38.8,-3.6,-51.3,60.6162,43.0,138.25),"NBIS":(93.71,7.7,-28.3,-60.1,155.785,39.8,299.86),
"IREN":(13.27,-66.0,-37.3,-71.2,24.9196,35.3,70.71),"CIFR":(6.8,-54.6,8.6,-62.1,9.0715,45.9,30.14),"APLD":(13.18,-47.9,-14.9,-51.5,18.2974,41.3,50.73),
"EQIX":(1007.85,31.5,0.6,-1.4,1011.932,49.0,1128.68),"DLR":(166.4,7.6,-5.7,-11.3,175.482,41.8,208.14),"IRM":(105.11,26.6,-0.9,-10.2,111.3046,41.9,134.68),
"DELL":(334.14,160.2,-3.4,-35.9,426.6518,44.7,595.51),"SMCI":(23.08,-23.0,-19.9,-41.8,31.8946,38.0,51.4),"STX":(509.63,80.7,0.8,-42.1,639.6657,43.2,1145),
"WDC":(298.83,68.6,4.1,-37.7,346.1698,45.8,799.87),"P":(108.2,58.1,5.9,7.7,121.03,49.0,157.57),"VRT":(174.77,3.1,-8.2,-38.7,211.4854,41.5,379.94),
"NVT":(109.32,6.3,3.8,-30.9,131.3864,43.4,184.64),"MOD":(189.06,50.7,94.8,5.5,143.7451,71.3,297.61),"ETN":(328.21,1.5,-5.0,-22.5,375.6798,42.3,478),
"HUBB":(437.33,-2.3,2.1,-5.3,447.803,49.2,565.5),"POWL":(162.57,50.5,22.3,-11.2,165.6344,50.1,328),"CAT":(563.69,-2.4,-1.4,-31.5,667.5464,41.3,1073.46),
"CMI":(431.11,-15.5,-4.5,-23.7,485.0912,41.4,737.76),"BE":(195.27,115.6,6.5,-27.1,218.2448,49.2,351.28),"EME":(651.76,5.7,5.4,-14.0,692.3842,47.2,951.96),
"FIX":(1138.7,21.3,9.5,-30.5,1325.2128,45.5,2073.99),"STRL":(282.42,-8.7,7.2,-42.8,370.5073,43.0,1005.68),
"DTCR":(23.41,8.4,-6.5,-17.0,25.446,40.8,32.79),"SRVR":(26.88,-6.8,-3.5,-12.3,27.8075,44.2,35.81),"AIPO":(22.3,-0.8,-1.5,-24.4,24.9891,44.3,34.79),
"GRID":(156.76,1.3,1.7,-13.7,165.6274,46.5,199.99),"WGMI":(22.43,-42.7,-11.6,-53.5,30.835,40.7,76.94),
})
N="Prices: Mon Dec 7 close."
cat={"ORCL","APLD","STX","WDC","HUBB","CAT","MOD"}
sol=[("ORCL","AI cloud"),("EQIX","Data center REIT"),("DLR","Data center REIT"),("DELL","AI servers"),("STX","Storage"),("WDC","Storage"),
     ("VRT","Cooling + power"),("NVT","Cooling"),("ETN","Electrical gear"),("HUBB","Electrical gear"),("CAT","On-site power"),("CMI","Backup power"),
     ("EME","Builder"),("FIX","Builder")]
spc=[("CRWV","Neocloud"),("NBIS","Neocloud"),("IREN","Miner to AI host"),("CIFR","Miner to AI host"),("APLD","Miner to AI host"),("IRM","Data center REIT"),
     ("SMCI","AI servers"),("P","Flash storage"),("MOD","Cooling, deal talks"),("POWL","Switchgear"),("BE","Fuel cells"),("STRL","Site prep")]
watchlist("AI DATA CENTER WATCHLIST","Part 3 of 4  |  Solid picks: status vs the 50-day",sol,"SOLID",NAVY,
  ("Every solid name is below its 50-day. EQIX and HUBB are within 3%.","ORCL Dec 14 sets the tone. Wait for reclaims, not for the first bounce."),"ai3/AI3_Watchlist_Solid.png",catalyst=cat,note=N)
watchlist("AI DATA CENTER WATCHLIST","Part 3 of 4  |  Speculative picks: status vs the 50-day",spc,"SPECULATIVE",PURP,
  ("MOD is the only name above its 50-day, on takeover talk.","Neoclouds and miners are -51% to -71% in 3 months. Debt is the risk."),"ai3/AI3_Watchlist_Spec.png",catalyst=cat,note=N)
etf_card("AI DATA CENTER ETFs","Ways to own the build-out",
 [("DTCR","Global X","Data center REITs, towers and digital infrastructure.","Broad data center exposure",TEAL),
  ("SRVR","Pacer","Data center and infrastructure REITs. Dividends.","Landlord exposure",GREEN),
  ("AIPO","Defiance","AI power and infrastructure: cooling, electrical, power.","Picks and shovels",GOLD),
  ("GRID","First Trust","Grid and electrical: ETN, PWR, ABB, Schneider.","Electrical build-out",BLUE),
  ("WGMI","CoinShares","Bitcoin miners and AI hosts: IREN, CIFR, WULF.","Miners turned AI hosts",PURP)],
 "No neocloud ETF yet  •  CRWV and NBIS trade on their own",
 ("Every data center ETF is below its 50-day. WGMI is -54% in 3 months.","SRVR and GRID are closest to a reclaim. Wait for it."),"ai3/AI3_ETFs.png",note=N)
fig=_fig(); T=lambda x,y,s,**k: fig.text(x,y,s,**k); B=lambda *a,**k:_box(fig,*a,**k)
T(0.05,0.957,"AI DATA CENTER EARNINGS CALENDAR",fontsize=14,weight="bold",color=INK)
T(0.05,0.931,"Part 3 of 4  |  The reports that move the build-out, Dec 2026 to Feb 2027",fontsize=7.2,color=INK2)
T(0.95,0.960,"Joey_Trades",fontsize=7.5,color=MUTED,ha="right",weight="bold")
B(0.05,0.902,0.088,0.014,fc=NAVY,r=0.003,z=-1); T(0.094,0.909,"CONFIRMED",fontsize=4.4,color="white",ha="center",va="center",weight="bold"); T(0.146,0.909,"Company announced the date",fontsize=5.4,color=INK2,va="center")
B(0.40,0.902,0.050,0.014,fc=GOLD,r=0.003,z=-1); T(0.425,0.909,"EST.",fontsize=4.8,color="white",ha="center",va="center",weight="bold"); T(0.458,0.909,"Estimated from past timing; confirm before trading",fontsize=5.4,color=INK2,va="center")
E=[("DECEMBER 2026",[("Mon Dec 14","ORCL","Oracle: backlog, capex, debt. The build-out test",True)]),
   ("JANUARY 2027",[("Early Jan","APLD","Applied Digital: CoreWeave leases",False),
                    ("Late Jan","STX  WDC","Hard drives: pricing and AI demand",False),
                    ("Late Jan","HUBB  CAT","Electrical gear, gensets and turbines",False)]),
   ("FEBRUARY 2027",[("Early Feb","ETN  CMI","Data center power, backup generators",False),
                     ("Early Feb","NVT  MOD","Liquid cooling",False),
                     ("Early Feb","SMCI  DLR","AI servers, hyperscale REIT",False),
                     ("Early Feb","IREN  POWL","Miner to AI host, switchgear",False),
                     ("Mid-Feb","VRT  EQIX","Cooling leader, interconnection REIT",False),
                     ("Mid-Feb","CRWV  NBIS","Neoclouds: backlog and financing",False),
                     ("Late Feb","DELL  P","AI servers, flash storage",False),
                     ("Late Feb","EME  FIX","Builders: backlog",False),
                     ("Late Feb","BE  STRL","Fuel cells, site prep",False)])]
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
T(0.5,0.045+fh*0.70,"Next week: ORCL Monday Dec 14.",fontsize=7,color="white",ha="center",weight="bold")
T(0.5,0.045+fh*0.45,"Watch backlog conversion, capex and how the debt gets funded.",fontsize=6,color=SUB,ha="center")
T(0.5,0.045+fh*0.22,"Options price the move in. IV crush hits after the report either way.",fontsize=6,color=SUB,ha="center")
T(0.05,0.018,"@SpareTimeEquity",fontsize=6.3,color=INK2,weight="bold")
T(0.95,0.018,"Dates as of Dec 7. Not financial advice.",fontsize=5.4,color=MUTED,ha="right")
fig.savefig("ai3/AI3_Earnings_Calendar.png",dpi=200,facecolor=BG); plt.close(fig)
print("ok")
