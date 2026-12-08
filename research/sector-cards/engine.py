import matplotlib; matplotlib.use("Agg"); matplotlib.rcParams["font.family"]=["Inter","DejaVu Sans"]
import matplotlib.pyplot as plt, textwrap, math, re
from matplotlib.patches import FancyBboxPatch
BG="#D7CCBA";INK="#131722";INK2="#3E3A35";MUTED="#7D7466";TILE="#CDC1AD";NAVY="#0F1B48"
RED="#DF484C";GREEN="#3E8E5A";GOLD="#C98A1B";SUB="#C9CFEC";BLUE="#3960F6";PURP="#7B3FC4";TEAL="#2F7F86";BROWN="#8A5A2B";SHADE="#C2B49A"
def _fig():
    fig=plt.figure(figsize=(5.4,6.75),dpi=200,facecolor=BG); fig.canvas.draw(); return fig
def _box(fig,x,y,w,h,fc=TILE,ec="none",r=0.012,z=-5,lw=1):
    fig.patches.append(FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={r}",transform=fig.transFigure,fc=fc,ec=ec,lw=lw,zorder=z))
def _w(fig,t):
    r=fig.canvas.get_renderer(); bb=t.get_window_extent(r); return bb.width/fig.bbox.width
def slug(s): return re.sub(r"[^A-Za-z0-9]+","_",s).strip("_")
def build_map(cfg,fn):
    fig=_fig(); T=lambda x,y,s,**k: fig.text(x,y,s,**k); B=lambda *a,**k:_box(fig,*a,**k)
    L=cfg["layers"]; N=len(L); STY=cfg["styles"]
    T(0.05,0.957,cfg["map_title"],fontsize=15.5,weight="bold",color=INK)
    T(0.05,0.931,f"{N} layers, what each does, plus solid and speculative picks",fontsize=7.2,color=INK2)
    T(0.95,0.960,"Joey_Trades",fontsize=7.5,color=MUTED,ha="right",weight="bold")
    T(0.05,0.9085,"Trades like:",fontsize=5.4,color=MUTED,weight="bold",va="center")
    x=0.145
    for k,c in STY.items():
        B(x,0.904,0.011,0.009,fc=c,r=0.002,z=-1); t=T(x+0.015,0.9085,k,fontsize=5.2,color=INK2,va="center"); x+=0.015+_w(fig,t)+0.018
    flag=cfg.get("flag")
    if flag:
        t=T(0.95,0.9335,flag[0],fontsize=5.6,color=flag[1],va="center",ha="right",weight="bold"); w=_w(fig,t)
        B(0.95-w-0.020,0.927,0.012,0.013,fc=BG,ec=flag[1],r=0.002,z=-1,lw=1.2)
    rows=math.ceil(N/2); top=0.888; odd=N%2==1; foot=0.040 if odd else 0.105; gap=0.007
    ch=(top-foot-0.012-(rows-1)*gap)/rows; cw=0.442
    for i,d in enumerate(L):
        r,c=divmod(i,2); x=0.05+c*(cw+0.016); y=top-(r+1)*ch-r*gap
        col=STY[d["st"]]; hot=d.get("hot",False)
        B(x,y,cw,ch,fc=TILE,ec=flag[1] if (hot and flag) else "none",lw=1.3 if hot else 0)
        fig.patches.append(FancyBboxPatch((x,y),0.009,ch,boxstyle="round,pad=0,rounding_size=0.003",transform=fig.transFigure,fc=col,ec="none",zorder=-4))
        T(x+0.022,y+ch-0.020,f"{i+1}. {d['n']}",fontsize=6.6,weight="bold",color=INK)
        T(x+cw-0.012,y+ch-0.019,d["s"],fontsize=4.6,color=flag[1] if (hot and flag) else MUTED,ha="right",weight="bold")
        T(x+0.022,y+ch-0.039,d["short"],fontsize=4.75,color=INK2)
        def tk(lst): return "  ".join(t+("*" if b else "") for t,_,b in lst) if lst else "none"
        T(x+0.022,y+0.026,"SOLID",fontsize=4.2,color=NAVY,weight="bold"); T(x+0.066,y+0.026,tk(d["solid"]),fontsize=5.4,color=NAVY,weight="bold")
        T(x+0.022,y+0.009,"SPEC",fontsize=4.2,color=PURP,weight="bold"); T(x+0.066,y+0.009,tk(d["spec"]),fontsize=5.4,color=PURP,weight="bold")
    if odd:
        r,c=divmod(N,2); x=0.05+c*(cw+0.016); y=top-(r+1)*ch-r*gap
        B(x,y,cw,ch,fc=NAVY)
        T(x+0.022,y+ch-0.022,"THE BIG PICTURE",fontsize=5.6,color=SUB,weight="bold")
        T(x+0.022,y+ch-0.036,"\n".join(textwrap.wrap(cfg["map_foot1"],50)),fontsize=5.5,color="white",weight="bold",va="top",linespacing=1.35)
        T(x+0.022,y+0.010,cfg["map_foot2"],fontsize=4.5,color=SUB,va="bottom")
    else:
        fy=0.040; fh=foot-0.008-fy
        B(0.05,fy,0.90,fh,fc=NAVY)
        T(0.5,fy+fh*0.64,cfg["map_foot1"],fontsize=6.2,color="white",ha="center",weight="bold")
        T(0.5,fy+fh*0.26,cfg["map_foot2"],fontsize=5.5,color=SUB,ha="center")
    T(0.05,0.016,"@SpareTimeEquity",fontsize=6.3,color=INK2,weight="bold")
    T(0.95,0.016,("* = binary risk (clinical stage, one event can make or break it).  " if cfg.get("binary") else "")+"Not financial advice.",fontsize=5.0,color=MUTED,ha="right")
    fig.savefig(fn,dpi=200,facecolor=BG); plt.close(fig)
def build_layer(cfg,i,fn):
    d=cfg["layers"][i]; N=len(cfg["layers"]); STY=cfg["styles"]; col=STY[d["st"]]
    fig=_fig(); T=lambda x,y,s,**k: fig.text(x,y,s,**k); B=lambda *a,**k:_box(fig,*a,**k)
    T(0.05,0.962,f"{cfg['series']}  |  LAYER {i+1:02d} / {N}",fontsize=6.2,color=MUTED,weight="bold")
    T(0.95,0.960,"Joey_Trades",fontsize=7.5,color=MUTED,ha="right",weight="bold")
    T(0.05,0.917,d["n"],fontsize=21 if len(d["n"])<15 else (17 if len(d["n"])<22 else 14),weight="bold",color=INK)
    T(0.05,0.885,d["s"],fontsize=8,color=INK2)
    x=0.95; flag=cfg.get("flag")
    if d.get("hot") and flag:
        t=T(0,0,flag[0].upper(),fontsize=5.8,weight="bold"); w=_w(fig,t)+0.03; t.remove()
        B(x-w,0.878,w,0.026,fc=flag[1],r=0.006,z=-1); T(x-w/2,0.891,flag[0].upper(),fontsize=5.8,color="white",ha="center",va="center",weight="bold"); x-=w+0.012
    lab="Trades like "+d["st"].lower(); t=T(0,0,lab,fontsize=5.8,weight="bold"); w=_w(fig,t)+0.03; t.remove()
    B(x-w,0.878,w,0.026,fc=col,r=0.006,z=-1); T(x-w/2,0.891,lab,fontsize=5.8,color="white",ha="center",va="center",weight="bold")
    B(0.05,0.745,0.90,0.118,fc=NAVY)
    T(0.08,0.838,"WHAT IT IS",fontsize=6.4,color=SUB,weight="bold")
    T(0.08,0.818,"\n".join(textwrap.wrap(d["what"],96)),fontsize=6.9,color="white",va="top",linespacing=1.45)
    B(0.05,0.618,0.90,0.115)
    T(0.08,0.710,"HOW IT WORKS",fontsize=6.4,color=MUTED,weight="bold")
    for k,h in enumerate(d["how"]):
        y=0.684-k*0.024
        fig.patches.append(FancyBboxPatch((0.08,y-0.007),0.018,0.016,boxstyle="round,pad=0,rounding_size=0.004",transform=fig.transFigure,fc=col,ec="none",zorder=-1))
        T(0.089,y+0.001,str(k+1),fontsize=5.6,color="white",ha="center",va="center",weight="bold")
        T(0.11,y+0.001,h,fontsize=6.8,color=INK,va="center")
    for j,(lab,c,items) in enumerate([("SOLID",NAVY,d["solid"]),("SPECULATIVE",PURP,d["spec"])]):
        x0=0.05+j*0.458; B(x0,0.395,0.442,0.208)
        fig.patches.append(FancyBboxPatch((x0,0.593),0.442,0.010,boxstyle="round,pad=0,rounding_size=0.004",transform=fig.transFigure,fc=c,ec="none",zorder=-4))
        T(x0+0.025,0.568,lab,fontsize=8,weight="bold",color=c)
        if not items:
            T(x0+0.025,0.520,"None worth owning.",fontsize=7,color=INK2,weight="bold"); T(x0+0.025,0.497,d.get("none_note","Stick with the solid pick."),fontsize=6.3,color=MUTED)
        n=len(items); sp=0.080 if n<=2 else 0.054
        fs=13 if n<=2 else 9.5
        for k,(t,r,b) in enumerate(items):
            y=0.530-k*sp
            tt=T(x0+0.025,y,t,fontsize=fs if len(t)<7 else fs-2.5,weight="bold",color=c)
            if b:
                w=_w(fig,tt); B(x0+0.025+w+0.010,y-0.001,0.068,0.015,fc=RED,r=0.004,z=-1)
                T(x0+0.025+w+0.044,y+0.0065,"BINARY",fontsize=4.8,color="white",ha="center",va="center",weight="bold")
            T(x0+0.025,y-(0.018 if n<=2 else 0.012),"\n".join(textwrap.wrap(r,44 if n<=2 else 58)),fontsize=6.0 if n<=2 else 5.5,color=INK2,va="top")
    for j,(lab,c,items) in enumerate([("CATALYSTS",GREEN,d["cat"]),("RISKS",RED,d["risk"])]):
        x0=0.05+j*0.458; B(x0,0.255,0.442,0.125)
        T(x0+0.025,0.352,lab,fontsize=7,weight="bold",color=c)
        for k,t in enumerate(items):
            T(x0+0.025,0.322-k*(0.030 if len(items)<3 else 0.027),("+  " if j==0 else "-  ")+t,fontsize=6.3,color=INK)
    B(0.05,0.150,0.90,0.090,fc=col)
    T(0.08,0.214,"THE READ",fontsize=6.4,color="white",weight="bold",alpha=0.85)
    T(0.08,0.180,d["read"],fontsize=8.0 if len(d["read"])<70 else 7.2,color="white",weight="bold")
    if d.get("next"):
        B(0.05,0.088,0.90,0.050,fc=BG,ec=GOLD,lw=1.2,r=0.010)
        T(0.075,0.117,"NEXT CATALYST",fontsize=5.6,color=GOLD,weight="bold")
        T(0.075,0.099,d["next"],fontsize=6.1,color=INK,weight="bold")
    ny=0.066 if d.get("next") else 0.090
    for k in range(N):
        wseg=0.90/N; x=0.05+k*wseg
        fig.patches.append(FancyBboxPatch((x+0.002,ny),wseg-0.004,0.010,boxstyle="round,pad=0,rounding_size=0.003",transform=fig.transFigure,fc=(col if k==i else SHADE),ec="none",zorder=-1))
    T(0.95,ny-0.016,f"Layer {i+1} of {N}",fontsize=5.6,color=MUTED,ha="right")
    T(0.05,0.022,"@SpareTimeEquity",fontsize=6.3,color=INK2,weight="bold")
    T(0.95,0.022,cfg.get("card_note","")+"Not financial advice.",fontsize=5.4,color=MUTED,ha="right")
    fig.savefig(fn,dpi=200,facecolor=BG); plt.close(fig)
