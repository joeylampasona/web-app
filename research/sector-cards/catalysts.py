from engine import *
from engine import _box,_w
E=[("DECEMBER 2026",[("Dec 17","CORT",False,"relacorilant","Cushing's syndrome","FDA"),
                     ("Dec 22","MLYS",True,"lorundrostat","Hypertension","FDA"),
                     ("Dec 23","GILD",False,"anito-cel (CAR-T)","Multiple myeloma","FDA"),
                     ("Dec 27","PRAX",True,"relutrigine","Rare epilepsies","FDA"),
                     ("Dec 30","COGT",True,"bezuclastinib","Systemic mastocytosis","FDA")]),
   ("JANUARY 2027",[("Jan 3","ARGX",False,"efgartigimod","Myasthenia gravis","FDA"),
                    ("Jan 21","DYN",True,"DYNE-251","Duchenne (exon 51)","FDA"),
                    ("Jan 28","INSM",False,"Arikayce","MAC lung disease","FDA"),
                    ("Jan 29","PRAX",True,"PRAX-944","Essential tremor","FDA")]),
   ("FEBRUARY 2027",[("Feb 1","AGIO",False,"mitapivat","Sickle cell (delayed)","FDA"),
                     ("Feb 4","BBIO",False,"infigratinib","Achondroplasia","FDA"),
                     ("Feb","RVMD",True,"daraxonrasib","Pancreatic cancer","DATA"),
                     ("Feb 27","CGEM",True,"zipalertinib","EGFR lung cancer","FDA"),
                     ("Feb 28","BMRN",False,"vosoritide","Achondroplasia (full)","FDA")]),
   ("MARCH 2027",[("Mar 3","EXEL",False,"zanzalintinib","Cancer","FDA"),
                  ("Mar 10","NTLA",True,"lonvo-z (gene editing)","Hereditary angioedema","FDA")]),
   ("1H 2027 BIG READOUTS",[("Q1","AMGN",False,"MariTide (est.)","Obesity Phase 3","DATA"),
                  ("Q1","SRPT",False,"Elevidys","Duchenne","DATA"),
                  ("1H","NVO",False,"CagriSema REDEFINE 11","Obesity Phase 3","DATA"),
                  ("1H","SMMT",True,"ivonescimab vs Keytruda","Lung cancer Phase 3","DATA")])]
fig=plt.figure(figsize=(5.4,6.75),dpi=200,facecolor=BG); fig.canvas.draw()
T=lambda x,y,s,**k: fig.text(x,y,s,**k); B=lambda *a,**k:_box(fig,*a,**k)
T(0.05,0.957,"BIOTECH CATALYST CALENDAR",fontsize=15,weight="bold",color=INK)
T(0.05,0.931,"FDA decisions and trial readouts  |  Dec 2026 to 1H 2027",fontsize=7.2,color=INK2)
T(0.95,0.960,"Joey_Trades",fontsize=7.5,color=MUTED,ha="right",weight="bold")
# legend
B(0.05,0.902,0.040,0.014,fc=NAVY,r=0.003,z=-1); T(0.07,0.909,"FDA",fontsize=4.8,color="white",ha="center",va="center",weight="bold"); T(0.097,0.909,"FDA decision (PDUFA date)",fontsize=5.4,color=INK2,va="center")
B(0.30,0.902,0.040,0.014,fc=GOLD,r=0.003,z=-1); T(0.32,0.909,"DATA",fontsize=4.8,color="white",ha="center",va="center",weight="bold"); T(0.347,0.909,"Trial readout",fontsize=5.4,color=INK2,va="center")
B(0.48,0.902,0.058,0.014,fc=RED,r=0.003,z=-1); T(0.509,0.909,"BINARY",fontsize=4.8,color="white",ha="center",va="center",weight="bold"); T(0.545,0.909,"Clinical stage: one event can make or break it",fontsize=5.4,color=INK2,va="center")
y=0.885; rh=0.0262
for sec,rows in E:
    hh=0.024+len(rows)*rh
    B(0.05,y-hh,0.90,hh)
    T(0.07,y-0.016,sec,fontsize=6.6,weight="bold",color=NAVY)
    for k,(dt,tk,b,drug,ind,typ) in enumerate(rows):
        yy=y-0.024-k*rh-rh/2+0.002
        if k%2==0: fig.patches.append(FancyBboxPatch((0.06,yy-rh/2),0.88,rh,boxstyle="round,pad=0,rounding_size=0.003",transform=fig.transFigure,fc="#C6B9A3",ec="none",zorder=-4))
        T(0.075,yy,dt,fontsize=6.4,weight="bold",color=INK,va="center")
        tt=T(0.155,yy,tk,fontsize=7.2,weight="bold",color=PURP if b else NAVY,va="center")
        if b:
            w=_w(fig,tt); B(0.155+w+0.008,yy-0.0065,0.052,0.013,fc=RED,r=0.003,z=-1); T(0.155+w+0.034,yy,"BINARY",fontsize=4.2,color="white",ha="center",va="center",weight="bold")
        T(0.42,yy,drug,fontsize=5.9,color=INK,va="center",weight="bold")
        T(0.66,yy,ind,fontsize=5.6,color=INK2,va="center")
        c=NAVY if typ=="FDA" else GOLD
        B(0.885,yy-0.0065,0.045,0.013,fc=c,r=0.003,z=-1); T(0.9075,yy,typ,fontsize=4.6,color="white",ha="center",va="center",weight="bold")
    y-=hh+0.008
B(0.05,0.045,0.90,y-0.045,fc=NAVY)
fh=y-0.045
T(0.5,0.045+fh*0.62,"Busiest stretch: Dec 22 to Dec 30, then late Jan into Feb.",fontsize=6.6,color="white",ha="center",weight="bold")
T(0.5,0.045+fh*0.26,"Options price these events in. IV crush hits after the news, win or lose.",fontsize=5.8,color=SUB,ha="center")
T(0.05,0.018,"@SpareTimeEquity",fontsize=6.3,color=INK2,weight="bold")
T(0.95,0.018,"Dates from public PDUFA calendars as of Dec 6. Companies can move them. Not financial advice.",fontsize=4.9,color=MUTED,ha="right")
fig.savefig("biotech/Biotech_Catalysts.png",dpi=200,facecolor=BG)
print("ok")
