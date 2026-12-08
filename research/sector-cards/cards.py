from engine import *
from engine import _fig,_box,_w
from matplotlib.patches import Rectangle
from data import D


# Weekly refresh: prices.json (written by refresh.py) overrides the prices each
# *_cards.py script hardcodes, so the same scripts redraw with new closes.
import json as _json, os as _os
_PRICES = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "prices.json")
def _fresh():
    if _os.path.exists(_PRICES):
        blob = _json.load(open(_PRICES))
        D.update({k: tuple(v) for k, v in blob["prices"].items()})
        return "Prices: " + blob["label"] + "."
    return None
def status(ext):
    if ext<0: return "BELOW 50D",BLUE
    if ext<=12: return "ENTRY",GREEN
    if ext<=20: return "PULLBACK",GOLD
    return "WAIT",RED
def rect(fig,x,y,w,h,fc,z=-2): fig.patches.append(Rectangle((x,y),w,h,transform=fig.transFigure,fc=fc,ec="none",zorder=z))
def watchlist(title,sub,rows,tier,tcol,foot,fn,catalyst=set(),binary=set(),note="Prices: Fri Dec 4 close."):
    note = _fresh() or note
    fig=_fig(); T=lambda x,y,s,**k: fig.text(x,y,s,**k); B=lambda *a,**k:_box(fig,*a,**k)
    T(0.05,0.957,title,fontsize=15 if len(title)<26 else 13,weight="bold",color=INK)
    T(0.05,0.931,sub,fontsize=7.2,color=INK2)
    T(0.95,0.960,"Joey_Trades",fontsize=7.5,color=MUTED,ha="right",weight="bold")
    # tier badge
    t=T(0,0,tier,fontsize=6.4,weight="bold"); w=_w(fig,t)+0.03; t.remove()
    B(0.95-w,0.922,w,0.022,fc=tcol,r=0.005,z=-1); T(0.95-w/2,0.933,tier,fontsize=6.4,color="white",ha="center",va="center",weight="bold")
    n=len(rows); top=0.905; bottom=0.135; rh=min(0.040,(top-0.035-bottom)/n)
    B(0.05,top-0.030-n*rh-0.010,0.90,0.030+n*rh+0.010)
    hy=top-0.018
    C=dict(t=0.07,l=0.150,p=0.405,y=0.468,b0=0.485,bw=0.13,v=0.660,e=0.728,s=0.735)
    for k,lab,ha in [("t","TICKER","left"),("l","LAYER","left"),("p","PRICE","right"),("y","YTD","right"),("b0","VS 50-DAY","left"),("e","50-DAY","right"),("s","STATUS + FLAGS","left")]:
        T(C[k],hy,lab,fontsize=4.6,color=MUTED,ha=ha,weight="bold")
    mid=C["b0"]+C["bw"]/2
    for i,(tk,layer) in enumerate(rows):
        c,ytd,m1,m3,s50,rsi,hi=D[tk]; ext=(c/s50-1)*100
        yy=top-0.030-i*rh-rh/2
        if i%2==0: rect(fig,0.06,yy-rh/2,0.88,rh,"#C6B9A3",z=-4)
        T(C["t"],yy,tk,fontsize=6.8 if rh>0.026 else 6.2,weight="bold",color=INK,va="center")
        T(C["l"],yy,layer,fontsize=5.0,color=INK2,va="center")
        T(C["p"],yy,f"{c:,.2f}",fontsize=5.8,color=INK,ha="right",va="center")
        T(C["y"],yy,("0%" if abs(ytd)<0.5 else f"{ytd:+.0f}%"),fontsize=5.8,color=GREEN if ytd>=0 else RED,ha="right",va="center",weight="bold")
        lab,col=status(ext)
        rect(fig,C["b0"],yy-0.0035,C["bw"],0.007,SHADE,z=-2)
        L=max(-40,min(40,ext))/40*(C["bw"]/2)
        rect(fig,mid if L>=0 else mid+L,yy-0.0035,abs(L),0.007,col,z=-1)
        rect(fig,mid-0.0006,yy-0.006,0.0012,0.012,INK,z=0)
        T(C["v"],yy,("0%" if abs(ext)<0.5 else f"{ext:+.0f}%"),fontsize=5.6,color=col,ha="right",va="center",weight="bold")
        T(C["e"],yy,f"{s50:,.2f}",fontsize=5.6,color=NAVY,ha="right",va="center")
        x=C["s"]+0.005
        for lb,cc in [(lab,col)]+([("CATALYST",GOLD)] if tk in catalyst else [])+([("BINARY",PURP)] if tk in binary else []):
            t=T(0,0,lb,fontsize=4.3,weight="bold"); w=_w(fig,t)+0.012; t.remove()
            B(x,yy-0.0065,w,0.013,fc=cc,r=0.003,z=-1); T(x+w/2,yy,lb,fontsize=4.3,color="white",ha="center",va="center",weight="bold"); x+=w+0.004
    # legend + foot
    ly=0.118
    T(0.05,ly,"STATUS:",fontsize=4.9,color=MUTED,weight="bold")
    items=[("ENTRY",GREEN,"0-12% over 50d"),("PULLBACK",GOLD,"12-20%"),("WAIT",RED,">20%"),("BELOW 50D",BLUE,"downtrend, wait for reclaim")]
    if catalyst: items.append(("CATALYST",GOLD,"event in 60d"))
    if binary: items.append(("BINARY",PURP,"clinical stage"))
    x=0.115
    for lb,cc,ds in items:
        t=T(0,0,lb,fontsize=4.1,weight="bold"); w=_w(fig,t)+0.010; t.remove()
        B(x,ly-0.005,w,0.012,fc=cc,r=0.003,z=-1); T(x+w/2,ly+0.001,lb,fontsize=4.1,color="white",ha="center",va="center",weight="bold")
        t=T(x+w+0.005,ly+0.001,ds,fontsize=4.4,color=INK2,va="center"); x+=w+0.012+_w(fig,t)
    B(0.05,0.040,0.90,0.062,fc=NAVY)
    T(0.5,0.078,foot[0],fontsize=6.4,color="white",ha="center",weight="bold")
    T(0.5,0.055,foot[1],fontsize=5.6,color=SUB,ha="center")
    T(0.05,0.016,"@SpareTimeEquity",fontsize=6.3,color=INK2,weight="bold")
    T(0.95,0.016,note+" Data: TradingView. Not financial advice.",fontsize=5.0,color=MUTED,ha="right")
    fig.savefig(fn,dpi=200,facecolor=BG); plt.close(fig)
def etf_card(title,sub,E,shelf,foot,fn,note="Prices: Fri Dec 4 close."):
    note = _fresh() or note
    fig=_fig(); T=lambda x,y,s,**k: fig.text(x,y,s,**k); B=lambda *a,**k:_box(fig,*a,**k)
    T(0.05,0.957,title,fontsize=16,weight="bold",color=INK)
    T(0.05,0.931,sub,fontsize=7.2,color=INK2)
    T(0.95,0.960,"Joey_Trades",fontsize=7.5,color=MUTED,ha="right",weight="bold")
    B(0.05,0.700,0.90,0.215)
    T(0.075,0.893,"PERFORMANCE",fontsize=7.5,weight="bold",color=INK)
    UP="#6A9AEF"
    for j,(lab,c) in enumerate([("YTD",NAVY),("3 month",UP),("1 month",GOLD)]):
        xx=0.55+j*0.13; rect(fig,xx,0.891,0.014,0.010,c,z=-1); T(xx+0.020,0.896,lab,fontsize=5.6,color=INK2,va="center")
    ax=fig.add_axes([0.10,0.722,0.83,0.155]); ax.set_facecolor("none")
    vals=[]
    for i,e in enumerate(E):
        c,ytd,m1,m3,s50,rsi,hi=D[e[0]]
        for j,(v,cc) in enumerate([(ytd,NAVY),(m3,UP),(m1,GOLD)]):
            x=i+(j-1)*0.26; ax.bar(x,v,width=0.24,color=cc,zorder=3); vals.append(v)
            ax.text(x,v+(2 if v>=0 else -2),f"{v:+.0f}%",ha="center",va="bottom" if v>=0 else "top",fontsize=4.6,color=INK2,weight="bold" if j==0 else "normal")
    lo=min(0,min(vals))*1.25-4; hi_=max(0,max(vals))*1.2+6
    ax.set_ylim(lo,hi_); ax.set_yticks([]); ax.tick_params(length=0)
    ax.set_xticks(range(len(E))); ax.set_xticklabels([e[0] for e in E],fontsize=7,weight="bold",color=INK)
    for s in ax.spines.values(): s.set_visible(False)
    ax.axhline(0,color=MUTED,lw=0.6)
    T(0.075,0.672,"THE LINEUP",fontsize=7.5,weight="bold",color=INK)
    for x,l,ha in [(0.50,"PRICE","right"),(0.565,"RSI","right"),(0.59,"VS 50-DAY","left"),(0.85,"50-DAY","right"),(0.925,"52W HIGH","right")]:
        T(x,0.672,l,fontsize=4.6,color=MUTED,weight="bold",ha=ha)
    n=len(E); rh=min(0.083,(0.655-0.115)/n); y0=0.655
    for i,(t,iss,desc,best,col) in enumerate(E):
        c,ytd,m1,m3,s50,rsi,hi=D[t]
        y=y0-(i+1)*rh+0.006; B(0.05,y,0.90,rh-0.008)
        fig.patches.append(FancyBboxPatch((0.05,y),0.010,rh-0.008,boxstyle="round,pad=0,rounding_size=0.003",transform=fig.transFigure,fc=col,ec="none",zorder=-4))
        T(0.075,y+rh-0.030,t,fontsize=11,weight="bold",color=col)
        T(0.175,y+rh-0.028,iss,fontsize=5.4,color=MUTED,weight="bold")
        T(0.075,y+rh-0.050,desc,fontsize=5.3,color=INK2)
        T(0.075,y+0.010,"Best for: "+best,fontsize=5.6,color=INK,weight="bold")
        ym=y+rh-0.028
        T(0.50,ym,f"{c:.2f}",fontsize=7,color=INK,ha="right",weight="bold")
        T(0.565,ym,f"{rsi:.0f}",fontsize=7,color=RED if rsi>=70 else (BLUE if rsi<40 else INK2),ha="right",weight="bold")
        ext=(c/s50-1)*100; lab,cc=status(ext)
        mid=0.645; rect(fig,0.59,ym-0.005,0.11,0.010,SHADE); L=max(-30,min(30,ext))/30*0.055
        rect(fig,mid if L>=0 else mid+L,ym-0.005,abs(L),0.010,cc,z=-1); rect(fig,mid-0.0006,ym-0.008,0.0012,0.016,INK,z=0)
        T(0.707,ym,("0%" if abs(ext)<0.5 else f"{ext:+.0f}%"),fontsize=6.4,color=cc,va="center",weight="bold")
        T(0.85,ym,f"{s50:.2f}",fontsize=7,color=NAVY,ha="right",weight="bold")
        T(0.925,ym,f"{hi:.2f}",fontsize=6.2,color=INK2,ha="right")
        lbl={"ENTRY":"ENTRY ZONE","PULLBACK":"BUY ON DIP","WAIT":"WAIT FOR 50-DAY","BELOW 50D":"BELOW 50-DAY"}[lab]
        B(0.80,y+0.006,0.125,0.016,fc=cc,r=0.004,z=-1); T(0.8625,y+0.014,lbl,fontsize=4.8,color="white",ha="center",va="center",weight="bold")
    ys=y0-n*rh-0.004
    B(0.05,ys-0.050,0.90,0.050)
    T(0.075,ys-0.018,"ALSO ON THE SHELF",fontsize=6.2,weight="bold",color=INK)
    T(0.075,ys-0.036,shelf,fontsize=5.5,color=INK2)
    fy=0.045; fh=ys-0.058-fy
    B(0.05,fy,0.90,fh,fc=NAVY)
    T(0.5,fy+fh*0.60,foot[0],fontsize=6.6,color="white",ha="center",weight="bold")
    T(0.5,fy+fh*0.27,foot[1],fontsize=5.8,color=SUB,ha="center")
    T(0.05,0.018,"@SpareTimeEquity",fontsize=6.3,color=INK2,weight="bold")
    T(0.95,0.018,note+" Data: TradingView. Not financial advice.",fontsize=5.2,color=MUTED,ha="right")
    fig.savefig(fn,dpi=200,facecolor=BG); plt.close(fig)
