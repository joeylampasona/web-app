from cards import *
from data import D
# Mon Dec 7 close (TradingView): close, ytd, m1, m3, sma50, rsi, hi52
D.update({
"CRWD":(245.47,107.1,6.4,17.0,244.283,53.1,286.99),"S":(32.22,113.4,44.9,63.2,24.267,76.5,33.57),"PANW":(455.14,146.3,37.3,38.9,372.4512,70.3,476.0),
"FTNT":(168.39,110.6,33.2,9.7,156.4732,64.3,197.13),"CHKP":(177.84,-4.3,20.4,32.0,148.0202,71.1,199.9),"RDWR":(41.29,70.8,33.4,46.6,32.6103,70.5,43.455),
"ZS":(273.85,20.8,30.7,65.4,223.9558,63.2,309.58),"NET":(362.3,82.2,26.3,30.3,316.655,61.7,389.0),"NTSK":(34.96,97.0,56.8,153.5,23.1544,72.3,37.70),
"AKAM":(107.22,22.8,28.6,4.4,94.4626,66.5,165.45),"OKTA":(208.74,139.5,18.3,23.6,203.7239,52.3,244.99),"MSFT":(458.57,-5.3,-12.8,-7.0,515.5891,32.5,559.15),
"SAIL":(23.57,14.4,24.1,27.2,21.045,54.5,27.86),"YOU":(56.68,61.9,1.5,29.3,49.3736,58.1,69.07),"CVLT":(174.05,37.4,9.7,28.3,158.8211,60.2,184.0),
"RBRK":(110.47,42.3,0.0,18.4,116.102,48.7,139.92),"VRNS":(49.78,51.7,2.1,8.8,48.8011,58.8,50.31),"QLYS":(232.26,75.2,14.9,36.8,199.9983,61.6,249.15),
"TENB":(54.2,128.7,20.4,60.9,43.4545,66.2,57.45),"RPD":(17.48,14.9,13.6,61.7,14.7134,60.1,19.11),"CSCO":(110.64,44.4,14.5,1.2,104.7884,63.8,130.37),
"FFIV":(395.88,54.7,24.3,1.4,386.333,66.9,483.3),"ATEN":(36.66,106.0,48.2,49.1,28.2604,74.3,38.49),"GEN":(31.55,15.9,4.1,3.7,27.0427,61.8,32.898),
"RMBS":(78.47,-17.8,3.5,-10.1,88.0314,48.4,174.1),"LSCC":(139.93,85.3,32.3,18.8,114.128,64.2,157.01),"LAES":(3.72,-5.0,190.6,48.2,1.79382,81.3,5.48),
"ARQQ":(20.77,-8.8,60.3,-6.3,16.9674,58.7,30.98),"LDOS":(137.85,-23.2,4.0,5.2,129.4754,59.3,205.0),"CACI":(719.04,34.8,21.1,16.4,632.0738,72.3,724.405),
"BAH":(105.71,25.5,21.2,46.0,81.4772,81.1,109.1),"SAIC":(167.0,65.9,16.4,32.9,143.0534,70.7,176.57),"TLS":(9.43,82.4,97.3,100.2,6.0155,70.9,10.3244),
"CIBR":(107.64,49.6,14.7,14.7,101.0696,61.9,112.5),"HACK":(138.59,71.6,20.9,26.0,123.061,65.3,143.96),"BUG":(55.49,81.1,23.3,35.7,47.8489,65.3,58.71),
"IHAK":(82.99,71.6,21.5,32.9,71.4174,68.4,86.3),"WCBR":(52.59,87.3,21.9,33.2,46.581974,63.9,55.53),
})
N="Prices: Mon Dec 7 close."
sol=[("CRWD","Endpoint"),("PANW","Network"),("FTNT","Network"),("ZS","Zero-trust cloud"),("NET","Zero-trust cloud"),("OKTA","Identity"),
     ("MSFT","Identity + platform"),("CVLT","Data + recovery"),("QLYS","Exposure mgmt"),("TENB","Exposure mgmt"),("CSCO","Security ops"),
     ("FFIV","App + API"),("GEN","Consumer"),("RMBS","Security chips"),("LSCC","Security chips"),("LDOS","Government"),("CACI","Government")]
spc=[("S","Endpoint"),("CHKP","Network"),("RDWR","Network"),("NTSK","Zero-trust cloud"),("AKAM","Edge security"),("SAIL","Identity"),
     ("YOU","Identity"),("RBRK","Data + recovery"),("VRNS","Data security"),("RPD","Exposure mgmt"),("ATEN","App + API"),("LAES","Security chips"),
     ("ARQQ","Post-quantum"),("BAH","Government"),("SAIC","Government"),("TLS","Government")]
import os; os.makedirs("cyber",exist_ok=True)
watchlist("CYBERSECURITY WATCHLIST","Solid picks: status vs the 50-day",sol,"SOLID",NAVY,
  ("15 of 17 hold the 50-day. PANW, ZS, TENB and LSCC are 22-25% over.","MSFT and RMBS are 11% under. Extended names: wait for a pullback."),"cyber/Cyber_Watchlist_Solid.png",note=N)
watchlist("CYBERSECURITY WATCHLIST","Speculative picks: status vs the 50-day",spc,"SPECULATIVE",PURP,
  ("Only RBRK is under the 50-day. LAES is 107% over, NTSK and TLS 51-57%.","Most are stretched after a +20% month. Let them base first."),"cyber/Cyber_Watchlist_Spec.png",note=N)
etf_card("CYBERSECURITY ETFs","Ways to own the whole theme",
 [("CIBR","First Trust","Large caps: AVGO, CSCO, CRWD, PANW.","Core cyber",NAVY),
  ("HACK","Amplify","Cyber software and hardware, broad.","Broad cyber",BLUE),
  ("BUG","Global X","Pure-play cyber software.","Pure play",GREEN),
  ("IHAK","iShares","Global cyber and data security.","Global",GOLD),
  ("WCBR","WisdomTree","Cloud-first cyber, smaller names.","Higher beta",PURP)],
 "UCYB (2x cyber: trade only, never hold)",
 ("HACK and IHAK are +21% in a month. CIBR is 7% over its 50-day.","CIBR is the least extended way in. The rest need a pullback."),"cyber/Cyber_ETFs.png",note=N)
print("ok")
