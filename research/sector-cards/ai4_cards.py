from cards import *
from data import D
from engine import _fig,_box,_w
from matplotlib.patches import FancyBboxPatch
# Mon Dec 7 close (TradingView): close, ytd, m1, m3, sma50, rsi, hi52
D.update({
"MSFT":(458.57,-5.3,-12.8,-7.0,515.5891,32.5,559.15),"AMZN":(255.26,10.3,-1.8,-0.6,255.9102,48.6,287.2),"GOOGL":(287.75,-9.2,1.0,-14.2,310.23,47.1,408.61),
"BABA":(86.44,-43.4,-19.1,-23.2,99.5278,38.5,181.1),"META":(650.6,-1.8,7.1,5.6,659.6417,55.1,779.82),"AAPL":(349.46,28.4,3.2,10.2,344.8649,50.8,360.83),
"APP":(389.04,-43.1,9.3,21.8,324.2656,55.2,738.01),"RDDT":(96.57,-58.4,1.5,-37.7,121.0162,41.8,263.5),"PLTR":(177.56,-2.1,11.9,2.3,181.4624,53.6,212.94),
"AI":(6.1,-55.1,-46.4,-40.2,10.9972,23.7,16.4),"BBAI":(1.78,-68.2,-21.6,-39.2,2.2042,41.4,7.0),"SOUN":(2.88,-72.0,-30.4,-57.3,4.2001,35.8,12.74),
"SNOW":(282.53,28.5,0.9,-15.3,308.6676,46.4,384.56),"DDOG":(174.64,27.2,-3.8,-15.6,224.8369,41.5,300.68),"MDB":(257.13,-39.1,-19.0,-28.7,337.789,33.2,473.1),
"ESTC":(79.6,5.5,-6.1,-11.5,90.288,40.4,108),"ISRG":(419.33,-26.0,-8.2,16.1,429.7662,45.8,603.88),"ROK":(390.82,-0.3,0.9,-10.0,416.8036,45.1,497.36),
"SYM":(36.95,-39.2,2.5,-14.4,38.7722,47.1,73.97),"SERV":(2.29,-78.8,-12.9,-54.0,3.1456,39.0,16.08),"TSLA":(368.12,-19.6,5.5,3.1,382.198,43.1,498.83),
"UBER":(63.86,-22.2,-6.3,-15.5,67.9261,37.6,92.01),"MBLY":(4.23,-59.7,-19.3,-50.9,6.1068,31.5,14.33),"PONY":(2.99,-80.0,-34.3,-58.2,4.7374,22.9,17.67),
"AVAV":(99.59,-59.9,-4.6,-32.0,118.793,42.5,408.25),"KTOS":(29.66,-61.3,-12.1,-38.6,36.9667,37.8,134),"RCAT":(2.17,-73.7,-39.5,-74.3,4.1736,34.9,18.78),
"AIQ":(55.15,6.5,-3.2,-14.5,60.5753,42.6,70.26),"CHAT":(67.5,11.8,-1.4,-25.5,77.5466,44.6,105.2),"IGV":(98.76,-7.3,-1.1,-4.8,103.9034,46.6,113.7),
"BOTZ":(29.77,-18.8,-3.9,-17.0,32.5112,42.1,41.71),"ARKQ":(98.57,-15.4,-3.7,-19.6,111.0694,41.3,144.42),
# AI losers
"CRM":(180.21,-32.0,-16.8,-29.0,219.1265,29.5,269.11),"NOW":(83.49,-45.5,-18.5,-38.9,118.0508,24.6,175),"ADBE":(214.91,-38.7,-10.1,-18.2,239.1197,34.2,362.71),
"INTU":(273.77,-58.6,-20.8,-16.0,310.9494,34.4,681.2),"HUBS":(186.5,-53.3,-7.2,-24.0,219.1582,37.0,406.94),"MNDY":(67.62,-54.4,-26.4,-24.3,84.5106,30.9,163.56),
"TEAM":(133.37,-17.7,-13.9,-27.7,178.005,28.7,229.96),"WIX":(62.99,-39.7,-16.2,-16.2,71.6493,40.7,108.7),"PATH":(10.32,-37.5,-20.4,-31.9,12.8502,30.5,19.56),
"FVRR":(7.53,-61.9,-8.7,-17.4,8.1624,45.2,21.99),"UPWK":(8.15,-58.8,-18.7,-6.0,8.8659,40.8,22.84),"CHGG":(0.5,-47.1,-19.4,-39.0,0.637294,37.7,1.56),
})
N="Prices: Mon Dec 7 close."
cat={"AVAV","MSFT","META","AAPL","TSLA","ISRG","ROK","MBLY"}
sol=[("MSFT","Hyperscaler"),("AMZN","Hyperscaler"),("GOOGL","Hyperscaler"),("META","AI ads"),("AAPL","Consumer AI"),("PLTR","AI software"),
     ("SNOW","Data platform"),("DDOG","Monitoring"),("ISRG","Surgical robots"),("ROK","Factory automation"),("TSLA","Robotaxi, Optimus"),
     ("UBER","Robotaxi network"),("AVAV","Drones"),("KTOS","Drone jets")]
spc=[("BABA","China cloud"),("APP","AI ads"),("RDDT","Data licensing"),("AI","AI software"),("BBAI","Defense AI"),("SOUN","Voice AI"),
     ("MDB","Database"),("ESTC","Search + retrieval"),("SYM","Warehouse robots"),("SERV","Delivery robots"),("MBLY","Driver-assist chips"),
     ("PONY","China robotaxis"),("RCAT","Army drones")]
watchlist("AI PLATFORMS WATCHLIST","Part 4 of 4  |  Solid picks: status vs the 50-day",sol,"SOLID",NAVY,
  ("Only META and AVAV hold the 50-day. AAPL, AMZN and PLTR are within 2%.","MSFT is -9% YTD on capex and AI-office competition. Late Jan reports decide it."),"ai4/AI4_Watchlist_Solid.png",catalyst=cat,note=N)
watchlist("AI PLATFORMS WATCHLIST","Part 4 of 4  |  Speculative picks: status vs the 50-day",spc,"SPECULATIVE",PURP,
  ("APP is the only speculative name above its 50-day.","Small-cap AI, robotaxis and drones are -56% to -81% YTD. Size small."),"ai4/AI4_Watchlist_Spec.png",catalyst=cat,note=N)
etf_card("AI PLATFORMS ETFs","Ways to own AI software, robotics and autonomy",
 [("AIQ","Global X","AI and tech: hyperscalers, chips, software.","Broad AI exposure",NAVY),
  ("CHAT","Roundhill","Generative AI: model builders and AI platforms.","Generative AI theme",PURP),
  ("IGV","iShares","Software: MSFT, CRM, NOW, PLTR, ADBE.","Software rebound bet",TEAL),
  ("BOTZ","Global X","Robotics and AI: ISRG, Nvidia, automation.","Robotics exposure",GOLD),
  ("ARKQ","ARK","Autonomy and robotics: TSLA, drones, robotaxis.","High-beta autonomy",RED)],
 "ROBO (robotics index)  •  Leveraged software ETFs: trade only, never hold",
 ("Every AI platform ETF is below its 50-day. CHAT is -24% in 3 months.","IGV is closest to a reclaim (103.37). Wait for it."),"ai4/AI4_ETFs.png",note=N)
# AI losers
los=[("CRM","Seat-based CRM"),("NOW","Workflow seats"),("ADBE","Creative tools"),("INTU","Tax + accounting"),("HUBS","Marketing software"),
     ("MNDY","Work management"),("TEAM","Developer seats"),("WIX","Website builder"),("PATH","Old-style automation"),("FVRR","Freelance work"),
     ("UPWK","Freelance work"),("CHGG","Homework help")]
watchlist("AI LOSERS","Bonus  |  Business models AI agents threaten, status vs the 50-day",los,"AI LOSERS",RED,
  ("Seat-based software and freelance sites: -25% to -63% YTD.","AI agents do the work, so fewer seats get sold. NOW is 34% under the 50-day."),"ai4/AI4_AI_Losers.png",catalyst={"ADBE"},note=N)
# calendar
fig=_fig(); T=lambda x,y,s,**k: fig.text(x,y,s,**k); B=lambda *a,**k:_box(fig,*a,**k)
T(0.05,0.957,"AI PLATFORMS EARNINGS CALENDAR",fontsize=14,weight="bold",color=INK)
T(0.05,0.931,"Part 4 of 4  |  The reports that move AI platforms and physical AI, Dec 2026 to Feb 2027",fontsize=7.2,color=INK2)
T(0.95,0.960,"Joey_Trades",fontsize=7.5,color=MUTED,ha="right",weight="bold")
B(0.05,0.902,0.088,0.014,fc=NAVY,r=0.003,z=-1); T(0.094,0.909,"CONFIRMED",fontsize=4.4,color="white",ha="center",va="center",weight="bold"); T(0.146,0.909,"Company announced the date",fontsize=5.4,color=INK2,va="center")
B(0.40,0.902,0.050,0.014,fc=GOLD,r=0.003,z=-1); T(0.425,0.909,"EST.",fontsize=4.8,color="white",ha="center",va="center",weight="bold"); T(0.458,0.909,"Estimated from past timing; confirm before trading",fontsize=5.4,color=INK2,va="center")
E=[("DECEMBER 2026",[("Tue Dec 8","AVAV","AeroVironment: drones, the defense AI test",True),
                     ("Wed Dec 9","ADBE","Adobe: the AI-loser debate in one report",True),
                     ("Thu Dec 17","ACN","Accenture: IT services, AI winner or loser?",True)]),
   ("JANUARY 2027",[("Late Jan","MSFT  META","Capex guides: the whole AI trade listens",False),
                    ("Late Jan","TSLA  AAPL","Robotaxi, Optimus; on-device AI",False),
                    ("Late Jan","ISRG  ROK","Surgical robots, factory automation",False),
                    ("Late Jan","NOW","ServiceNow: seats vs agents",False)]),
   ("FEBRUARY 2027",[("Early Feb","AMZN  GOOGL","AWS and Google Cloud growth, capex",False),
                     ("Early Feb","PLTR  UBER","AI software, robotaxi partners",False),
                     ("Early Feb","RDDT  SYM","Data licensing, warehouse robots",False),
                     ("Mid-Feb","APP  DDOG","AI ads, monitoring",False),
                     ("Feb 17","BABA","Alibaba: China cloud (tentative)",False),
                     ("Late Feb","SNOW  KTOS","Data platform, drone jets",False)])]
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
T(0.5,0.045+fh*0.70,"This week: AVAV Tuesday, ADBE Wednesday.",fontsize=7,color="white",ha="center",weight="bold")
T(0.5,0.045+fh*0.45,"Late Jan capex guides from MSFT and META move all four parts.",fontsize=6,color=SUB,ha="center")
T(0.5,0.045+fh*0.22,"Options price the move in. IV crush hits after the report either way.",fontsize=6,color=SUB,ha="center")
T(0.05,0.018,"@SpareTimeEquity",fontsize=6.3,color=INK2,weight="bold")
T(0.95,0.018,"Dates as of Dec 7. Not financial advice.",fontsize=5.4,color=MUTED,ha="right")
fig.savefig("ai4/AI4_Earnings_Calendar.png",dpi=200,facecolor=BG); plt.close(fig)
print("ok")
