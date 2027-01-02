"""Driver-to-gate path of each gate: length per width and layer, layer changes, estimated inductance over ground 0.14 mm away."""
import pcbnew,sys,math,heapq,collections
b=pcbnew.LoadBoard(sys.argv[1]); M=pcbnew.ToMM; m=sys.argv[2] if len(sys.argv)>2 else '1'
l0=lambda w:.2*math.log(8*.1375/w+w/(4*.1375))
def path(net,a,z):
    """shortest copper path between two pads"""
    N=b.FindNet(net).GetNetCode(); T=[t for t in b.GetTracks() if t.GetNetCode()==N]
    P={}
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetCode()==N: P[f.GetReference()+'.'+p.GetNumber()]=(p,'B.Cu' if f.IsFlipped() else 'F.Cu')
    nodes=[]; E=collections.defaultdict(list)
    def nd(x,y,l):
        for i,(u,v,k) in enumerate(nodes):
            if k==l and math.hypot(u-x,v-y)<.02: return i
        nodes.append((x,y,l)); return len(nodes)-1
    # split tracks at every via/track end lying on them
    pts=collections.defaultdict(list)
    for t in T:
        if t.Type()==pcbnew.PCB_VIA_T:
            q=t.GetPosition()
            for l in('F.Cu','In3.Cu','B.Cu'): pts[l].append((M(q.x),M(q.y)))
        else:
            for q in(t.GetStart(),t.GetEnd()): pts[t.GetLayerName()].append((M(q.x),M(q.y)))
    for k,(p,l) in P.items(): q=p.GetPosition(); pts[l].append((M(q.x),M(q.y)))
    for t in T:
        if t.Type()==pcbnew.PCB_VIA_T:
            q=t.GetPosition(); n=[nd(M(q.x),M(q.y),l) for l in('F.Cu','In3.Cu','B.Cu')]
            for i in n:
                for j in n:
                    if i!=j: E[i].append((j,0,0,None,1))
            continue
        s,e=t.GetStart(),t.GetEnd(); x0,y0,x1,y1=M(s.x),M(s.y),M(e.x),M(e.y); L=math.hypot(x1-x0,y1-y0) or 1e-6; w=M(t.GetWidth()); on=[]
        for x,y in pts[t.GetLayerName()]:
            u=((x-x0)*(x1-x0)+(y-y0)*(y1-y0))/L
            if -.01<=u<=L+.01 and abs((x-x0)*(y1-y0)-(y-y0)*(x1-x0))/L<w/2+.02: on.append((u,x,y))
        on.sort()
        for (u,x,y),(v,c,d) in zip(on,on[1:]):
            i,j=nd(x,y,t.GetLayerName()),nd(c,d,t.GetLayerName())
            if i!=j:
                q=max(v-u,1e-4); E[i].append((j,q,w,t.GetLayerName(),0)); E[j].append((i,q,w,t.GetLayerName(),0))
    def near(k):
        p,l=P[k]; bb=p.GetBoundingBox(); bb.Inflate(pcbnew.FromMM(.02))
        return [i for i,(x,y,z_) in enumerate(nodes) if z_==l and bb.Contains(pcbnew.VECTOR2I(pcbnew.FromMM(x),pcbnew.FromMM(y)))]
    S,Z=near(a),set(near(z)); D={i:0 for i in S}; B={}; H=[(0,i) for i in S]
    while H:
        d,i=heapq.heappop(H)
        if d>D[i]: continue
        if i in Z:
            out=[]
            while i in B: j,e=B[i]; out.append(e); i=j
            return out
        for e in E[i]:
            c=d+e[1]+1.5*e[4]
            if c<D.get(e[0],1e9): D[e[0]]=c; B[e[0]]=(i,e); heapq.heappush(H,(c,e[0]))
    return None
def summary(ps):
    if any(p is None for p in ps): return None
    es=[e for p in ps for e in p]; L=sum(e[1] for e in es); v=sum(e[4] for e in es); n=sum(e[1]*l0(e[2]) for e in es if e[2])+1.0*v
    by=collections.Counter()
    for e in es:
        if e[2]: by[f"{e[3]} {e[2]:.2f}"]+=e[1]
    return L,v,n,{k:round(x,1) for k,x in by.items()}
k=int(m)-1; Q=lambda i:f'Q{3*k+i}'; U=f'U{5+k}'; R={1:('R1','R13'),2:('R2','R14'),3:('R3','R15')}
if k: R={i:(f'R{3*k+i}',f'R{12+3*k+i}') for i in(1,2,3)}
pin={1:('22','23','24'),2:('18','19','20'),3:('14','15','16')}
if __name__=='__main__':
    for i,ph in((1,'A'),(2,'B'),(3,'C')):
        N=f'/Motor {m}/'
        for nm,ps in((f'high gate {ph}',lambda:[path(N+'GHS_'+ph,f'{U}.{pin[i][0]}',R[i][0]+'.1'),path(N+'GH_'+ph,R[i][0]+'.2',Q(i)+'.1')]),
                     (f'switch return {ph}',lambda:[path(N+'SH_'+ph,f'{U}.{pin[i][1]}',Q(i)+'.2')]),
                     (f'low gate {ph}',lambda:[path(N+'GLS_'+ph,f'{U}.{pin[i][2]}',R[i][1]+'.1'),path(N+'GL_'+ph,R[i][1]+'.2',Q(i)+'.22')])):
            try: s=summary(ps())
            except KeyError as e: s=e
            print(f'{nm:18s}', 'NOT ROUTED' if s is None else s if isinstance(s,Exception) else f'{s[0]:5.1f} mm, {s[1]} layer changes, {s[2]:4.1f} nH  {s[3]}')
