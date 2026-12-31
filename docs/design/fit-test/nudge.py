"""nudge.py IN OUT REF...: shift each REF by up to 0.6 mm to the place with the least overlap (screw circle 3.27 mm, edge 0.02)"""
import sys,math
L=[l.split() for l in open(sys.argv[1])]; Q={l[0]:l for l in L}
def bx(l,dx=0,dy=0):
    x,y,w,h=map(float,(l[1],l[2],l[7],l[8])); w,h=(h,w) if int(l[3])&1 else (w,h); return x+dx-w/2,y+dy-h/2,x+dx+w/2,y+dy+h/2
for ref in sys.argv[3:]:
    me=Q[ref]; s=me[4]; best=None
    O=[(l[0],bx(l)) for l in L if l[0]!=ref and l[5]!='H' and (l[4]==s or l[4]=='2')]
    for i in range(-30,31):
        for j in range(-30,31):
            d,e=i*.02,j*.02; b=bx(me,d,e)
            if max(-b[0],-b[1],b[2],b[3])>23.45: continue
            if any(math.hypot(max(0,b[0]-a,a-b[2]),max(0,b[1]-c,c-b[3]))<3.27 for a in(-12.75,12.75) for c in(-12.75,12.75)): continue
            t=0;w_=[]
            for n,o in O:
                w=min(b[2],o[2])-max(b[0],o[0]);h=min(b[3],o[3])-max(b[1],o[1])
                if w>.015 and h>.015: t+=min(w,h)*10; w_.append(n)
            k=(t,math.hypot(d,e),d,e,w_)
            if best is None or k<best: best=k
    print(ref,best); me[1]=str(round(float(me[1])+best[2],3)); me[2]=str(round(float(me[2])+best[3],3))
open(sys.argv[2],'w').write('\n'.join(' '.join(l) for l in L)+'\n')
