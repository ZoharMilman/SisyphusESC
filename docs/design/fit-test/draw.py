import sys,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
S=float(sys.argv[2]); fig,ax=plt.subplots(1,2,figsize=(15,7.8)); col={'F':'#c0392b','B':'#2c6fad','L':'#9fb6c6','T':'#d8a24a','E':'#5b8c5a','M':'#5b8c5a','X':'#ddd','H':'#555','K':'#8a6d3b'}
for l in open(sys.argv[1]):
    r,x,y,o,s,c,m,w,h=l.split(); x,y,w,h=map(float,(x,y,w,h)); 
    if int(o)&1: w,h=h,w
    for k in (0,1):
        if c in 'XVG':
            if int(s) in(k,2) or (c=='G' and k==1): ax[k].add_patch(plt.Rectangle((x-w/2,y-h/2),w,h,fc='#e8c9c4',ec='#c0392b',lw=.4,alpha=.6,zorder=5))
            continue
        if c=='H': ax[k].add_patch(plt.Circle((x,y),3.5,color='#555')); continue
        if int(s)!=k: continue
        ax[k].add_patch(plt.Rectangle((x-w/2,y-h/2),w,h,fc=col[c],ec='white',lw=.5))
        if w*h>6: ax[k].text(x,y,r,ha='center',va='center',fontsize=7,color='white')
for k,t in enumerate(('Transistor side (dashed: heatsink)','Control side, seen through the board')):
    a=ax[k]; a.add_patch(plt.Rectangle((-S/2,-S/2),S,S,fill=False,lw=1.5)); a.set_xlim(-S/2-1,S/2+1); a.set_ylim(S/2+1,-S/2-1); a.set_aspect('equal'); a.set_title(t); a.axis('off')
ax[0].add_patch(plt.Rectangle((-18,-18),36,36,fill=False,ls='--')); plt.tight_layout(); plt.savefig(sys.argv[3],dpi=130)
