import sys,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle
items=[l.split() for l in open(sys.argv[1]) if l.startswith('item')]; segs=[l.split() for l in open(sys.argv[2])]
fig,ax=plt.subplots(1,3,figsize=(33,11.5),layout='constrained'); x0,y0,x1,y1=map(float,(sys.argv[4] if len(sys.argv)>4 else '-23.6,-23.6,1.6,1.6').split(','))
col=lambda n:'#999' if n=='-' else '#c9e4c9' if n=='GND' else '#f7c8c8' if n in('+BATT',) or n.endswith('/VM') else '#f7e0a8' if 'PHASE' in n else '#ffd0f0' if n=='+3V3' else '#c8d8f7'
for k,a in enumerate(ax):
    for _,kind,n,l,*r in items:
        if int(l)>>k&1:
            a0,b0,a1,b1=map(float,r[:4])
            if kind=='k': a.add_patch(Rectangle((a0,b0),a1-a0,b1-b0,fc='none',ec='#bbb',ls=':')); continue
            a.add_patch(Circle(((a0+a1)/2,(b0+b1)/2),(a1-a0)/2,fc=col(n),ec='none') if r[4]=='1' else Rectangle((a0,b0),a1-a0,b1-b0,fc=col(n),ec='none'))
    cm=plt.get_cmap('tab20'); ids={}
    for s in segs:
        c=cm(ids.setdefault(s[1],len(ids))%20)
        if s[1]=='GND': c='green'
        if s[0]=='via': a.add_patch(Circle((float(s[2]),float(s[3])),.225,fc=c,ec='k',lw=.5)); continue
        if int(s[2])==k:
            p=list(map(float,s[4:])); px=11.3*72/(x1-x0)
            a.plot([p[0],p[2]],[p[1],p[3]],color=c,lw=float(s[3])*px,solid_capstyle='round',alpha=.75)
            if x0<min(p[0],p[2]) and max(p[0],p[2])<x1 and y0<min(p[1],p[3]) and max(p[1],p[3])<y1 and abs(p[0]-p[2])+abs(p[1]-p[3])>2.5: a.text((p[0]+p[2])/2,(p[1]+p[3])/2,s[1].split('/')[-1],fontsize=7,ha='center',va='center')
    a.set_xlim(x0,x1); a.set_ylim(y1,y0); a.set_aspect('equal'); a.set_title(['L1','L4','L6'][k])
fig.savefig(sys.argv[3],dpi=58)
