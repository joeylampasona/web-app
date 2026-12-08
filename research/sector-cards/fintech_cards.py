from cards import *
from data import D
from engine import _fig,_box,_w
from matplotlib.patches import FancyBboxPatch
# Mon Dec 7 close (TradingView): close, ytd, m1, m3, sma50, rsi, hi52
D.update({
"JPM":(314.78,-2.4,-5.5,-11.9,332.0894,37.3,366.5),"BAC":(46.54,-15.4,-6.1,-25.5,50.7984,30.7,65.23),"WFC":(79.85,-14.4,-4.2,-10.9,82.524,39.9,97.76),
"C":(115.24,-1.7,-2.4,-16.0,122.2766,41.2,147.96),"GS":(801.5,-9.3,-7.9,-23.0,879.0962,37.4,1153.99),"MS":(167.29,-6.3,-8.3,-23.0,182.887,36.9,232.25),
"BLK":(1134.03,5.8,-2.1,2.4,1137.8452,44.3,1242.12),"BX":(119.55,-22.9,0.8,-11.8,116.4802,50.3,165.14),"APO":(117.95,-18.7,0.4,-10.7,117.4142,46.9,153.29),
"KKR":(92.84,-28.0,-4.8,-12.9,93.2604,45.0,144.84),"PNC":(210.85,1.0,-6.2,-14.0,222.6418,34.6,258.96),"USB":(56.15,5.3,-4.9,-10.9,58.5994,37.4,66.08),
"TFC":(45.73,-7.2,-7.1,-11.0,47.7388,36.7,56.2),"WAL":(64.52,-23.3,-14.2,-20.0,73.7908,27.6,97.23),"NU":(12.08,-29.2,2.3,-22.4,13.1467,45.2,18.98),
"SOFI":(12.69,-52.4,-21.3,-30.4,15.0637,34.6,29.86),"CHYM":(36.13,43.0,21.1,7.2,30.6693,70.2,36.29),"UPST":(16.94,-61.5,-23.3,-39.0,21.2473,35.6,52.1),
"DAVE":(236.11,6.4,-15.1,-36.8,305.8572,38.5,458.25),"MA":(674.55,18.2,5.0,17.8,626.1411,63.6,682.16),"AXP":(308.43,-16.5,-3.6,-4.9,314.4258,43.2,387.49),
"COF":(177.74,-27.3,-11.9,-18.3,194.8158,31.3,259.64),"AFRM":(62.98,-16.0,-4.6,-12.8,68.8473,46.1,90.44),"KLAR":(14.51,-50.1,7.7,1.3,13.3464,57.2,33.1),
"SEZL":(159.27,146.8,2.6,32.5,136.0775,60.3,195.71),"FISV":(54.71,-19.0,-10.2,4.1,53.2396,44.1,70.41),"GPN":(93.75,20.8,-0.3,3.4,88.6094,52.6,102.91),
"FIS":(25.78,-61.2,-10.0,-37.8,31.9418,34.7,68.37),"TOST":(34.74,-2.9,0.0,3.3,32.671,55.2,37.43),"FOUR":(42.13,-33.5,2.2,-7.0,40.6074,49.7,70.74),
"ICE":(178.01,10.3,4.6,11.3,166.1658,59.9,181.57),"NDAQ":(112.36,15.5,6.9,17.3,102.2399,65.7,113.67),"SPGI":(475.33,-3.7,3.0,8.0,442.5314,61.9,522.35),
"MSCI":(659.6,15.4,2.7,15.9,610.8536,59.7,681.04),
"XLF":(56.25,2.6,-0.8,-2.5,56.0612,47.0,60.04),"KRE":(65.72,1.2,-8.9,-12.4,70.5954,27.7,78.35),"KBE":(60.73,0.0,-7.6,-12.0,64.5018,30.4,71.92),
"FINX":(22.14,-25.3,-7.9,-18.7,23.8549,40.3,30.99),"ARKF":(38.83,-19.7,-6.9,-16.8,42.9169,42.4,51.25),
})
N="Prices: Mon Dec 7 close."
sol=[("JPM","Money-center bank"),("BAC","Money-center bank"),("WFC","Money-center bank"),("GS","Investment bank"),("MS","Investment bank"),
     ("BLK","Asset manager"),("BX","Alternatives"),("APO","Private credit"),("KKR","Private equity"),("PNC","Regional bank"),("USB","Regional bank"),
     ("TFC","Regional bank"),("NU","Digital bank"),("SOFI","Digital bank"),("MA","Card network"),("AXP","Premium cards"),("COF","Cards + Discover"),
     ("FISV","Processor"),("GPN","Processor"),("FIS","Bank tech"),("ICE","Exchange"),("NDAQ","Exchange"),("SPGI","Ratings + indexes")]
spc=[("C","Bank turnaround"),("WAL","Regional bank"),("CHYM","Digital bank"),("UPST","AI lending"),("DAVE","Cash advances"),("AFRM","BNPL"),
     ("KLAR","BNPL"),("SEZL","BNPL"),("TOST","Restaurant POS"),("FOUR","Hospitality payments"),("MSCI","Indexes")]
watchlist("FINTECH + BANKS WATCHLIST","Solid picks: status vs the 50-day",sol,"SOLID",NAVY,
  ("Banks are 3-9% under the 50-day after November. Exchanges, MA and GPN lead.","KRE's RSI of 28 is oversold. Bank earnings mid-January are the test."),"fintech/Fintech_Watchlist_Solid.png",note=N)
watchlist("FINTECH + BANKS WATCHLIST","Speculative picks: status vs the 50-day",spc,"SPECULATIVE",PURP,
  ("CHYM, SEZL, KLAR, TOST, FOUR and MSCI hold the 50-day.","UPST and DAVE are 20-23% under. Rate hikes hurt lenders valued like tech."),"fintech/Fintech_Watchlist_Spec.png",note=N)
etf_card("FINTECH + BANKS ETFs","Ways to own banks and fintech",
 [("XLF","SPDR","S&P 500 financials: JPM, BRK, V, MA, BAC.","Core financials",NAVY),
  ("KBE","SPDR","Equal-weight US banks.","Banks broadly",BLUE),
  ("KRE","SPDR","Equal-weight regional banks.","Regional banks",GOLD),
  ("FINX","Global X","Fintech: payments, digital banks, software.","Fintech",PURP),
  ("ARKF","ARK","Fintech and blockchain, high beta.","High-beta fintech",RED)],
 "FAS (3x financials: trade only, never hold)",
 ("XLF sits on its 50-day. KRE is 7% under with an RSI of 28.","Oversold banks bounce first. Wait for JPM's mid-January report to confirm."),"fintech/Fintech_ETFs.png",note=N)
fig=_fig(); T=lambda x,y,s,**k: fig.text(x,y,s,**k); B=lambda *a,**k:_box(fig,*a,**k)
T(0.05,0.957,"FINTECH + BANKS CATALYST CALENDAR",fontsize=13.5,weight="bold",color=INK)
T(0.05,0.931,"Rates and the reports that move financials, Dec 2026 to Feb 2027",fontsize=7.2,color=INK2)
T(0.95,0.960,"Joey_Trades",fontsize=7.5,color=MUTED,ha="right",weight="bold")
B(0.05,0.902,0.050,0.014,fc=NAVY,r=0.003,z=-1); T(0.075,0.909,"SET",fontsize=4.6,color="white",ha="center",va="center",weight="bold"); T(0.108,0.909,"Date is set or already happened",fontsize=5.4,color=INK2,va="center")
B(0.40,0.902,0.050,0.014,fc=GOLD,r=0.003,z=-1); T(0.425,0.909,"EST.",fontsize=4.8,color="white",ha="center",va="center",weight="bold"); T(0.458,0.909,"Estimated from past timing; confirm before trading",fontsize=5.4,color=INK2,va="center")
E=[("WHAT JUST HAPPENED",[("Fri Nov 20","BANKS","Worst week since Apr 2025: KBW -9.5%, GS and MS -13%",True)]),
   ("THIS WEEK",[("Wed Dec 9","FED","Rate decision: a hike is ~95% priced",True),
                 ("Thu Dec 10","CPI","November inflation",True)]),
   ("JANUARY 2027",[("Mid-Jan","JPM  C  WFC","Big banks open earnings season",False),
                    ("Mid-Jan","BAC  GS  MS","Trading, deals, wealth",False),
                    ("Mid-Jan","PNC  USB  TFC","Regional banks",False),
                    ("Late Jan","MA  AXP  COF","Cards: holiday spending, credit",False),
                    ("Late Jan","BX  SOFI","Private credit; digital banking",False)]),
   ("FEBRUARY 2027",[("Early Feb","ICE  NDAQ  SPGI","Exchanges and data",False),
                     ("Early Feb","FISV  FIS  AFRM","Processors, BNPL",False),
                     ("Mid-Feb","UPST  TOST","AI lending, restaurant POS",False)])]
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
T(0.5,0.045+fh*0.70,"This week: Fed Wednesday, CPI Thursday. JPM opens earnings mid-January.",fontsize=6.8,color="white",ha="center",weight="bold")
T(0.5,0.045+fh*0.45,"Higher rates help bank lending margins but hurt credit and fintech lenders.",fontsize=6,color=SUB,ha="center")
T(0.5,0.045+fh*0.22,"Exchanges and data are the steadiest way to own financials right now.",fontsize=6,color=SUB,ha="center")
T(0.05,0.018,"@SpareTimeEquity",fontsize=6.3,color=INK2,weight="bold")
T(0.95,0.018,"Dates as of Dec 7. Not financial advice.",fontsize=5.4,color=MUTED,ha="right")
fig.savefig("fintech/Fintech_Catalyst_Calendar.png",dpi=200,facecolor=BG); plt.close(fig)
print("ok")
