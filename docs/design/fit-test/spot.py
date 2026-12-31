"""spot.py RESULT REF MAXMM ANCHOR : free places for REF nearest ANCHOR; lists places blocked only by small parts too"""
import sys,math
L=[l.split() for l in open(sys.argv[1])]; ref,mx,an=sys.argv[2],float(sys.argv[3]),sys.argv[4]
Q={l[0]:l for l in L}; me=Q[ref]; W,H=float(me[7]),float(me[8]); ax,ay=float(Q[an][1]),float(Q[an][2])
def bx(l):
    x,y,w,h=map(float,(l[1],l[2],l[7],l[8])); w,h=(h,w) if int(l[3])&1 else (w,h); return x-w/2,y-h/2,x+w/2,y+h/2
B=[(l[0],l[5],int(l[4]),bx(l)) for l in L if l[0]!=ref and l[5] not in 'H']
R=[]
for s in(0,1):
  for o in(0,1):
    w,h=(H,W) if o else (W,H)
    for i in range(-int(mx/.1),int(mx/.1)+1):
      for j in range(-int(mx/.1),int(mx/.1)+1):
        x,y=ax+i*.1,ay+j*.1
        if math.hypot(x-ax,y-ay)>mx or max(abs(x)+w/2,abs(y)+h/2)>23.43: continue
        if any(math.hypot(max(0,abs(x-a)-w/2),max(0,abs(y-b)-h/2))<3.52 for a in(-12.75,12.75) for b in(-12.75,12.75)): continue
        hit=[]
        for n,c,t,b in B:
            if (t==s or t==2 or(t==3 and s==1)) and min(x+w/2,b[2])-max(x-w/2,b[0])>.02 and min(y+h/2,b[3])-max(y-h/2,b[1])>.02:
                hit.append((n,c)); 
                if len(hit)>3 or c not in "LT": hit=None; break
        if hit is not None: R.append((len(hit),math.hypot(x-ax,y-ay),round(x,2),round(y,2),o,s,[n for n,_ in hit]))
R.sort(key=lambda r:(r[0],r[1])); seen=set()
for r in R:
    k=tuple(r[6]),r[5]
    if k not in seen: seen.add(k); print(r)
    if len(seen)>9: break
