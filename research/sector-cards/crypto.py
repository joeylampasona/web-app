from engine import *
S={"Exchange":BLUE,"Payments":GREEN,"Levered":PURP,"Miner":GOLD,"Infrastructure":TEAL}
def p(t,r,b=False): return (t,r,b)
L=[
dict(n="CRYPTO EXCHANGES",s="Where crypto trades",st="Exchange",short="Crypto-native exchanges. Revenue rises and falls with trading.",
 what="Exchanges built for crypto. They earn trading fees, custody fees and a share of stablecoin interest, so revenue swings with prices and volume.",
 how=["Charge fees on every trade","Hold assets for funds and ETFs (custody)","Share interest earned on stablecoins"],
 solid=[p("COIN","Coinbase: largest US exchange, ETF custodian")],spec=[p("BLSH","Bullish: institutional exchange"),p("GEMI","Gemini: -85% YTD")],
 cat=["Volatility brings volume","Crypto market-structure rules"],risk=["Bitcoin -62% from its record","Fee pressure from brokers"],
 read="COIN is 33% under its 50-day, -57% YTD. It trades as bitcoin with fees.",next="Mid-Feb: COIN (est.)"),
dict(n="BROKERS + TRADING APPS",s="Crypto inside the app",st="Exchange",hot=True,short="Stock brokers that added crypto trading.",
 what="Brokers that added crypto beside stocks and options. Crypto is one revenue line among many, so they hold up better than pure exchanges.",
 how=["Crypto trading inside a stock app","Earn on spreads and fees","Cross-sell options, margin and cash"],
 solid=[p("HOOD","Robinhood: crypto is a big revenue line"),p("IBKR","Interactive Brokers: low-cost crypto"),p("SCHW","Schwab: adding spot crypto")],spec=[p("ETOR","eToro: social trading, IPO'd 2025")],
 cat=["Mid-Jan earnings (SCHW, IBKR)","Retail volume"],risk=["Rate hike this week","HOOD -22% under the 50-day"],
 read="SCHW sits 2% under its 50-day. HOOD fell 45% in 3 months.",next="Mid-Jan: SCHW, IBKR (est.)  |  Early Feb: HOOD (est.)"),
dict(n="STABLECOINS + PAYMENTS",s="Digital dollars",st="Payments",hot=True,short="Stablecoins and the payment networks that settle them.",
 what="Stablecoins (digital dollars backed by Treasuries) and the payment networks starting to settle in them. Earnings follow interest rates, not bitcoin.",
 how=["Issue a digital dollar, hold Treasuries behind it","Earn the interest on the reserves","Card networks settle in stablecoins"],
 solid=[p("V","Visa: stablecoin settlement"),p("PYPL","PayPal: PYUSD stablecoin"),p("XYZ","Block: bitcoin payments, Cash App")],spec=[p("CRCL","Circle: USDC issuer"),p("FIGR","Figure: tokenized lending")],
 cat=["Rate hike helps reserve income","Stablecoin adoption by banks"],risk=["USDC supply flat year over year","Lower rates later cut income"],
 read="The steady corner: V, PYPL and FIGR hold the 50-day. CRCL is 35% under.",next="Late Jan: V (est.)  |  Early Feb: PYPL (est.)  |  Mid-Feb: CRCL (est.)"),
dict(n="TREASURY COMPANIES",s="Stocks that hold crypto",st="Levered",short="Companies that borrow or issue shares to hold crypto.",
 what="Companies whose main asset is crypto, bought with stock sales and debt. They trade at a premium or discount to what they hold.",
 how=["Raise money with shares and convertibles","Use it to hold bitcoin or ether","Premium to holdings shrinks in selloffs"],
 solid=[],spec=[p("MSTR","Strategy: 852,500 bitcoin"),p("BMNR","BitMine: ether treasury"),p("SBET","SharpLink: ether treasury")],none_note="Levered bets on one asset. No steady name.",
 cat=["A bitcoin rebound","Treasury buying resumes"],risk=["Debt and preferred dividends in a downturn","Forced selling if premiums vanish"],
 read="MSTR is -49% in a month, worse than bitcoin's -37%. Leverage cuts both ways.",next="Early Feb: MSTR (est.)"),
dict(n="BITCOIN MINERS",s="Securing the network",st="Miner",short="Miners earning new bitcoin. Many are pivoting to AI.",
 what="Companies that run machines to secure bitcoin and earn new coins. With bitcoin down, many are turning their power sites into AI data centers.",
 how=["Run mining machines on cheap power","Earn new bitcoin plus fees","Margins collapse when bitcoin falls"],
 solid=[p("MARA","MARA: largest US miner"),p("RIOT","Riot: power sites, AI pivot")],spec=[p("CLSK","CleanSpark: mining, AI pivot"),p("BTDR","Bitdeer: mining + rig maker")],
 cat=["AI hosting deals","Bitcoin rebound"],risk=["Bitcoin -62% from its record","Mining margins near breakeven"],
 read="RIOT holds its 50-day on its AI pivot. The pure miners don't.",next="Late Feb: MARA, RIOT, CLSK (est.)"),
dict(n="MARKET INFRASTRUCTURE",s="Futures, options, liquidity",st="Infrastructure",hot=True,short="Futures exchanges and trading firms. Paid on volatility.",
 what="Exchanges that list crypto futures and options, and firms that trade and lend. Volatility is their product, in either direction.",
 how=["List bitcoin and ether futures and options","Earn on every contract traded","Selloffs often lift volume"],
 solid=[p("CME","CME: crypto futures leader"),p("CBOE","Cboe: options + crypto, at highs")],spec=[p("GLXY","Galaxy: trading, lending, AI sites")],
 cat=["Record volatility","Rate-hike hedging volume"],risk=["Volume fades when calm returns","GLXY -62% in 3 months"],
 read="CME and CBOE are the winners of the crash. CBOE is 16% over its 50-day.",next="Early Feb: CME, CBOE (est.)  |  Early Feb: GLXY (est.)"),
]
cfg=dict(layers=L,styles=S,series="CRYPTO EQUITIES MAP",map_title="CRYPTO EQUITIES",flag=("Catalyst within 60 days",GOLD),
 map_foot1="Bitcoin -62% from its record. Only payments and futures exchanges hold up.",map_foot2="Levered = moves more than bitcoin  |  Payments = rates, not price")
if __name__=="__main__":
    import os; os.makedirs("crypto",exist_ok=True)
    build_map(cfg,"crypto/Crypto_Map.png")
    for i,d in enumerate(L): build_layer(cfg,i,f"crypto/Crypto_Layer_{i+1:02d}_{slug(d['n'])}.png")
    print("done")
