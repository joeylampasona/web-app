from cards import *
from data import D
from engine import _fig,_box,_w
from matplotlib.patches import FancyBboxPatch
from div_data import DV
D.update(DV)
N="Prices: Mon Dec 7 close."
# Tonight's yields when refresh.py has fetched them; otherwise the yield written
# when the series was researched, which stays in the role text below.
import json as _j, os as _o, re as _re
_Y = _j.load(open("yields.json")) if _o.path.exists("yields.json") else {}
def _live(rows):
    out = []
    for t, role in rows:
        if t in _Y:
            role = _re.sub(r", [0-9.]+%", f", {_Y[t]:.1f}%", role, count=1)
        out.append((t, role))
    return out
sol=[("PG","Staples, 2.5%"),("KO","Staples, 2.2%"),("PEP","Staples, 4.3%"),("MO","Tobacco, 5.6%"),("JNJ","Healthcare, 2.0%"),
     ("ABBV","Healthcare, 2.5%"),("MRK","Healthcare, 2.5%"),("DUK","Utility, 3.3%"),("SO","Utility, 3.2%"),("NEE","Utility, 2.9%"),
     ("O","REIT, 5.4% monthly"),("PLD","REIT, 3.4%"),("VZ","Telecom, 5.8%"),("XOM","Energy, 2.6%"),("EPD","Pipelines, 6.1%"),
     ("JPM","Bank, 2.1%"),("CB","Insurer, 1.1%"),("MSFT","Tech, 0.9%"),("ITW","Industrial, 2.4%"),("MCD","Restaurants, 2.7%")]
spc=[("KMB","Staples, 4.7%"),("CLX","Staples, 4.4%"),("GIS","Staples, 7.3%"),("PM","Tobacco, 3.4%"),("BTI","Tobacco, 5.5%"),
     ("PFE","Healthcare, 5.9%"),("BMY","Healthcare, 3.9%"),("D","Utility, 3.9%"),("ED","Utility, 2.9%"),("VICI","REIT, 7.5%"),
     ("ADC","REIT, 4.5% monthly"),("T","Telecom, 4.8%"),("CMCSA","Cable, 5.2%"),("MPLX","Pipelines, 8.5%"),("TROW","Asset mgr, 5.1%"),
     ("IBM","Tech, 2.5%"),("UPS","Industrial, 5.7%"),("TGT","Retail, 2.6%"),("ARCC","BDC, 10.2%"),("AGNC","mREIT, 18.6%")]
sol, spc = _live(sol), _live(spc)
watchlist("DIVIDEND WATCHLIST","Solid picks: status vs the 50-day, yield in the layer column",sol,"SOLID",NAVY,
  ("Defensives hold the 50-day: PG is 9% over, DUK 6%, VZ 7%.","MSFT is 11% under, JPM and XOM 4-5%. Those are the ones to watch for a turn."),"dividends/Dividends_Watchlist_Solid.png",note=N)
watchlist("DIVIDEND WATCHLIST","Speculative picks: status vs the 50-day, yield in the layer column",spc,"SPECULATIVE",PURP,
  ("CLX is 19% over the 50-day after an 18% month. Let it rest.","AGNC is 9% under and GIS 2% under. A big yield on a falling stock is a warning."),"dividends/Dividends_Watchlist_Spec.png",note=N)
etf_card("DIVIDEND ETFs","Ways to own dividends in one fund",
 [("SCHD","Schwab","100 quality payers: cash flow + dividend growth.","Core income",NAVY),
  ("VIG","Vanguard","Stocks with 10+ years of raises.","Dividend growth",GOLD),
  ("VYM","Vanguard","Broad high-yield US stocks.","Higher yield",GREEN),
  ("HDV","iShares","75 high-yield, financially strong payers.","Defensive yield",BLUE),
  ("JEPI","JPMorgan","Large caps plus covered calls. Monthly.","Monthly income",PURP)],
 "NOBL, SDY (aristocrats)  |  DGRO  |  SPYD (top 80 yielders)",
 ("SCHD is +29% YTD and 2% over its 50-day. HDV is +26%.","JEPI pays monthly but caps the upside: -2% YTD."),"dividends/Dividends_ETFs.png",note=N)

fig=_fig(); T=lambda x,y,s,**k: fig.text(x,y,s,**k); B=lambda *a,**k:_box(fig,*a,**k)
T(0.05,0.957,"DIVIDEND CALENDAR",fontsize=13.5,weight="bold",color=INK)
T(0.05,0.931,"Ex-dividend dates and raises, Dec 2026 to Feb 2027",fontsize=7.2,color=INK2)
T(0.95,0.960,"Joey_Trades",fontsize=7.5,color=MUTED,ha="right",weight="bold")
B(0.05,0.902,0.050,0.014,fc=NAVY,r=0.003,z=-1); T(0.075,0.909,"SET",fontsize=4.6,color="white",ha="center",va="center",weight="bold"); T(0.108,0.909,"Declared by the company",fontsize=5.4,color=INK2,va="center")
B(0.40,0.902,0.050,0.014,fc=GOLD,r=0.003,z=-1); T(0.425,0.909,"EST.",fontsize=4.8,color="white",ha="center",va="center",weight="bold"); T(0.458,0.909,"Estimated from past timing; confirm before trading",fontsize=5.4,color=INK2,va="center")
E=[("THIS WEEK",[("Tue Dec 8","BLK  MAIN","Ex-dividend",True),("Wed Dec 9","FED","Rate decision: moves every yield stock",True),
                 ("Thu Dec 10","SPG  TRV  SRE","Ex-dividend",True),("Fri Dec 11","ADP  CB  WMB  WMT","Ex-dividend",True)]),
   ("MID-DECEMBER",[("Mid-Dec","AVGO","Earnings + yearly dividend raise",False),("Tue Dec 15","MRK  ARCC  CCI  PSA","Ex-dividend",True),
                    ("Wed Dec 16","PLD  VICI","Ex-dividend",True)]),
   ("YEAR-END",[("Dec 23-31","MDT  BTI  AMT  ITW","Ex-dividend",True)]),
   ("JANUARY 2027",[("Jan 4-8","CSCO  CMCSA  VZ","Ex-dividend",True),("Jan 15","ABBV  GD","Ex-dividend",True),("Jan 20","LOW","Ex-dividend",True)]),
   ("FEBRUARY 2027",[("Feb","KO  PEP","Yearly dividend raises",False)])]
y=0.885; rh=0.040
for sec,rows in E:
    hh=0.024+len(rows)*rh; B(0.05,y-hh,0.90,hh)
    T(0.07,y-0.016,sec,fontsize=6.6,weight="bold",color=NAVY)
    for k,(dt,tk,ev,conf) in enumerate(rows):
        yy=y-0.024-k*rh-rh/2+0.002
        if k%2==0: fig.patches.append(FancyBboxPatch((0.06,yy-rh/2),0.88,rh,boxstyle="round,pad=0,rounding_size=0.003",transform=fig.transFigure,fc="#C6B9A3",ec="none",zorder=-4))
        T(0.075,yy,dt,fontsize=6.2,weight="bold",color=INK,va="center")
        T(0.20,yy,tk,fontsize=7.0,weight="bold",color=NAVY,va="center")
        T(0.50,yy,ev,fontsize=5.9,color=INK,va="center")
        lb,c=("SET",NAVY) if conf else ("EST.",GOLD); w=0.05
        B(0.93-w,yy-0.0065,w,0.013,fc=c,r=0.003,z=-1); T(0.93-w/2,yy,lb,fontsize=4.4,color="white",ha="center",va="center",weight="bold")
    y-=hh+0.008
B(0.05,0.045,0.90,y-0.045,fc=NAVY); fh=y-0.045
T(0.5,0.045+fh*0.70,"Own the stock before the ex-date to get the next payout.",fontsize=6.8,color="white",ha="center",weight="bold")
T(0.5,0.045+fh*0.45,"The price usually drops by about the dividend on the ex-date.",fontsize=6,color=SUB,ha="center")
T(0.5,0.045+fh*0.22,"Ex-dates from The Tape's catalyst feed.",fontsize=6,color=SUB,ha="center")
T(0.05,0.018,"@SpareTimeEquity",fontsize=6.3,color=INK2,weight="bold")
T(0.95,0.018,"Dates as of Dec 7. Not financial advice.",fontsize=5.4,color=MUTED,ha="right")
fig.savefig("dividends/Dividends_Calendar.png",dpi=200,facecolor=BG); plt.close(fig)
print("ok")
