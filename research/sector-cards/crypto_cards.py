from cards import *
from data import D
from engine import _fig,_box,_w
from matplotlib.patches import FancyBboxPatch
# Mon Dec 7 close (TradingView): close, ytd, m1, m3, sma50, rsi, hi52
D.update({
"COIN":(98.55,-57.3,-27.8,-45.5,146.5906,34.6,284.74),"BLSH":(19.98,-48.0,-4.6,-44.3,25.8336,44.5,48.93),"GEMI":(1.54,-84.8,-36.4,-66.7,2.9693,33.2,15.27),
"HOOD":(69.09,-40.2,-13.2,-44.8,89.0132,39.0,139.75),"IBKR":(75.76,15.8,2.1,-17.4,80.8274,45.6,98.75),"SCHW":(91.2,-8.6,-0.1,-16.3,93.0584,45.1,114.53),
"ETOR":(17.9,-50.3,-21.3,-44.5,22.7449,29.6,43.32),"V":(433.56,23.9,4.6,16.7,406.1079,62.1,442.23),"PYPL":(57.84,-1.4,0.3,6.4,56.9111,50.6,62.82),
"XYZ":(77.87,18.5,-7.4,-4.6,77.9494,49.2,89.4),"CRCL":(45.57,-43.6,-33.7,-54.7,70.0741,29.5,140),"FIGR":(27.37,-34.4,26.7,-24.2,25.6189,56.0,78),
"MSTR":(65.07,-57.9,-49.1,-52.7,124.4236,25.7,198.4),"BMNR":(11.84,-57.7,-37.5,-52.2,19.8818,29.1,42.09),"SBET":(4.27,-53.3,-33.9,-50.9,6.8338,30.0,12.29),
"MARA":(4.75,-48.3,-23.5,-57.3,7.6028,33.7,16.43),"RIOT":(17.54,34.8,10.8,-19.4,16.7397,49.7,30.32),"CLSK":(4.73,-54.5,-22.6,-62.8,8.0301,33.8,19.17),
"BTDR":(3.01,-73.6,-48.5,-75.8,6.7713,34.0,20.72),"CME":(320.22,17.6,5.4,14.0,298.0877,62.3,329.16),"CBOE":(383.52,52.8,10.5,30.2,331.22,69.6,383.8),
"GLXY":(9.91,-56.7,-30.8,-62.3,16.0739,33.6,36.1),
"IBIT":(26.96,-46.5,-36.9,-39.2,41.77,19.1,55.6),"ETHA":(32.94,-52.1,-34.7,-41.0,49.3102,24.2,78.27),"BKCH":(35.35,-45.9,-23.2,-52.7,51.8565,34.8,94.09),
"BLOK":(43.54,-24.8,-11.3,-33.1,52.4916,37.1,69.41),"WGMI":(22.43,-42.7,-11.6,-53.5,30.835,40.7,76.94),
})
N="Prices: Mon Dec 7 close."
sol=[("COIN","Exchange"),("HOOD","Broker"),("IBKR","Broker"),("SCHW","Broker"),("V","Payments"),("PYPL","Payments, PYUSD"),("XYZ","Bitcoin payments"),
     ("MARA","Miner"),("RIOT","Miner, AI pivot"),("CME","Crypto futures"),("CBOE","Options + crypto")]
spc=[("BLSH","Exchange"),("GEMI","Exchange"),("ETOR","Broker"),("CRCL","USDC issuer"),("FIGR","Tokenized lending"),("MSTR","Bitcoin treasury"),
     ("BMNR","Ether treasury"),("SBET","Ether treasury"),("CLSK","Miner"),("BTDR","Miner + rigs"),("GLXY","Trading, lending")]
watchlist("CRYPTO EQUITIES WATCHLIST","Solid picks: status vs the 50-day",sol,"SOLID",NAVY,
  ("Winners of the crash: CME, CBOE, V. Losers: anything tied to the bitcoin price.","Wait for bitcoin to stabilize before COIN and HOOD. Fed decision Wednesday."),"crypto/Crypto_Watchlist_Solid.png",note=N)
watchlist("CRYPTO EQUITIES WATCHLIST","Speculative picks: status vs the 50-day",spc,"SPECULATIVE",PURP,
  ("Treasury companies and miners fell harder than bitcoin. Only FIGR holds the 50-day.","Fear and Greed at 6. Bottoms form here, but wait for a reclaim, not a guess."),"crypto/Crypto_Watchlist_Spec.png",note=N)
etf_card("CRYPTO ETFs","Spot crypto and crypto-stock funds",
 [("IBIT","iShares","Spot bitcoin. The largest bitcoin ETF.","Bitcoin itself",GOLD),
  ("ETHA","iShares","Spot ether.","Ether itself",BLUE),
  ("BKCH","Global X","Crypto stocks: miners, exchanges, treasuries.","Crypto equity basket",PURP),
  ("BLOK","Amplify","Blockchain companies, active, broader mix.","Diversified blockchain",TEAL),
  ("WGMI","CoinShares","Bitcoin miners and AI hosts.","Miners",RED)],
 "FBTC, BITB (spot bitcoin)  •  BITO (futures-based)  •  Leveraged crypto ETFs: trade only, never hold",
 ("Every crypto ETF is below its 50-day. IBIT is 35% under, RSI 19.","IBIT needs 41.77 to reclaim. That's bitcoin back near \\$68K."),"crypto/Crypto_ETFs.png",note=N)
fig=_fig(); T=lambda x,y,s,**k: fig.text(x,y,s,**k); B=lambda *a,**k:_box(fig,*a,**k)
T(0.05,0.957,"CRYPTO CATALYST CALENDAR",fontsize=14,weight="bold",color=INK)
T(0.05,0.931,"What broke crypto, and what's ahead, Dec 2026 to Feb 2027",fontsize=7.2,color=INK2)
T(0.95,0.960,"Joey_Trades",fontsize=7.5,color=MUTED,ha="right",weight="bold")
B(0.05,0.902,0.050,0.014,fc=NAVY,r=0.003,z=-1); T(0.075,0.909,"SET",fontsize=4.6,color="white",ha="center",va="center",weight="bold"); T(0.108,0.909,"Date is set or already happened",fontsize=5.4,color=INK2,va="center")
B(0.40,0.902,0.050,0.014,fc=GOLD,r=0.003,z=-1); T(0.425,0.909,"EST.",fontsize=4.8,color="white",ha="center",va="center",weight="bold"); T(0.458,0.909,"Estimated from past timing; confirm before trading",fontsize=5.4,color=INK2,va="center")
E=[("WHAT JUST HAPPENED",[("Wed Dec 2","GOV","Post-quantum encryption notice: crypto slides ~30%",True),
                          ("Sat Dec 5","BTC","Low near \\$40.8K; ~\\$4B in forced liquidations",True),
                          ("Sat Dec 5","AI","OpenAI and Anthropic: 'no immediate threat' to encryption",True)]),
   ("THIS WEEK",[("Wed Dec 9","FED","Rate decision: a 25bp hike is ~95% priced",True),
                 ("Thu Dec 10","CPI","November inflation",True)]),
   ("JAN - FEB 2027",[("Mid-Jan","SCHW  IBKR","Brokers: retail volumes",False),
                      ("Late Jan","V","Visa: stablecoin settlement",False),
                      ("Early Feb","HOOD  PYPL","Crypto revenue, PYUSD",False),
                      ("Early Feb","CME  CBOE","Record crypto volatility",False),
                      ("Early Feb","MSTR","Strategy: bitcoin holdings and debt",False),
                      ("Mid-Feb","COIN  CRCL","Exchange volume, USDC reserves",False),
                      ("Late Feb","MARA  RIOT","Miners: margins, AI deals",False)])]
y=0.885; rh=0.043
for sec,rows in E:
    hh=0.024+len(rows)*rh; B(0.05,y-hh,0.90,hh)
    T(0.07,y-0.016,sec,fontsize=6.6,weight="bold",color=NAVY)
    for k,(dt,tk,ev,conf) in enumerate(rows):
        yy=y-0.024-k*rh-rh/2+0.002
        if k%2==0: fig.patches.append(FancyBboxPatch((0.06,yy-rh/2),0.88,rh,boxstyle="round,pad=0,rounding_size=0.003",transform=fig.transFigure,fc="#C6B9A3",ec="none",zorder=-4))
        T(0.075,yy,dt,fontsize=6.2,weight="bold",color=INK,va="center")
        T(0.20,yy,tk,fontsize=7.0,weight="bold",color=NAVY,va="center")
        T(0.36,yy,ev,fontsize=5.9,color=INK,va="center")
        lb,c=("SET",NAVY) if conf else ("EST.",GOLD); w=0.05
        B(0.93-w,yy-0.0065,w,0.013,fc=c,r=0.003,z=-1); T(0.93-w/2,yy,lb,fontsize=4.4,color="white",ha="center",va="center",weight="bold")
    y-=hh+0.008
B(0.05,0.045,0.90,y-0.045,fc=NAVY); fh=y-0.045
T(0.5,0.045+fh*0.70,"This week: Fed Wednesday, CPI Thursday.",fontsize=7,color="white",ha="center",weight="bold")
T(0.5,0.045+fh*0.45,"A rate hike hits levered crypto names hardest. Fear and Greed sits at 6.",fontsize=6,color=SUB,ha="center")
T(0.5,0.045+fh*0.22,"Crypto trades 24/7. Weekend gaps hit Monday's open.",fontsize=6,color=SUB,ha="center")
T(0.05,0.018,"@SpareTimeEquity",fontsize=6.3,color=INK2,weight="bold")
T(0.95,0.018,"Dates as of Dec 7. Not financial advice.",fontsize=5.4,color=MUTED,ha="right")
fig.savefig("crypto/Crypto_Catalyst_Calendar.png",dpi=200,facecolor=BG); plt.close(fig)
print("ok")
