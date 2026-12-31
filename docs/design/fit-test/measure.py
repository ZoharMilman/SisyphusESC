import pcbnew,math,re
b=pcbnew.LoadBoard('/home/user/SisyphusESC/sisyphus.kicad_pcb'); F={f.GetReference():f for f in b.GetFootprints()}
def P(r,n): return [p for p in F[r].Pads() if p.GetNumber()==str(n)]
def gap(p,q):
    a,c=p.GetBoundingBox(),q.GetBoundingBox(); M=pcbnew.ToMM
    return math.hypot(max(0,M(a.GetLeft()-c.GetRight()),M(c.GetLeft()-a.GetRight())),max(0,M(a.GetTop()-c.GetBottom()),M(c.GetTop()-a.GetBottom())))
def g(r,n,s,m): return min(gap(p,q) for p in P(r,n) for q in P(s,m))
S=lambda r:'B' if F[r].IsFlipped() else 'F'
xy=lambda p:(pcbnew.ToMM(p.x)-100,pcbnew.ToMM(p.y)-100)
for m in(1,2,3,4):
    print(f'motor {m}: driver supply C{40+m}',round(g(f'C{40+m}',1,f'U{4+m}',4),1),S(f'C{40+m}'),'| REG12',[round(g(c,1,f'U{4+m}',5),1) for c in(f'C{36+m}',f'C{113+m}')],'| boot',[round(g(f'C{24+3*(m-1)+k+1}',1,f'U{4+m}',(21,17,13)[k]),1) for k in range(3)],'| 3V3 pins',[round(min(g(f'C{54+5*m+k}',1,f'U{m}',p) for k in range(5)),1) for p in(48,35,23,1,20)],'| osc cap',round(g(f'C{90+m}',1,f'Y{m}',4),1),S(f'C{90+m}'),'| NTC',S(f'RT{m}'),'amp',S(f'U{8+m}'),'osc-PF0',round(g(f'Y{m}',3,f'U{m}',5),1))
    n=[]
    for k,ph in enumerate('ABC'):
        q=f'Q{3*(m-1)+k+1}'
        for t,pin,drv in(('H',1,(22,18,14)[k]),('L',22,(24,20,16)[k])):
            net=P(q,pin)[0].GetNetname(); r=next(f for f in F if re.match(r'R\d+$',f) and any(p.GetNetname()==net for p in F[f].Pads()) and any(p.GetNetname()==P(f'U{4+m}',drv)[0].GetNetname() for p in F[f].Pads()))
            a=[p for p in F[r].Pads() if p.GetNetname()==net][0]; c=[p for p in F[r].Pads() if p.GetNetname()!=net][0]
            man=lambda p,q:sum(abs(u-v) for u,v in zip(xy(p.GetPosition()),xy(q.GetPosition()))); n.append(round(man(a,P(q,pin)[0])+man(c,P(f'U{4+m}',drv)[0]),1))
    print('   gate runs mm',n)
print('D2-J2',round(g('D2',1,'J2',2),1),'D4-J1',round(g('D4',2,'J1',6),1),'D3-J1',round(min(g('D3',1,'J1',i) for i in range(1,9)),1))
# clocks against switching copper, ceramics against edges and holes
noisy=re.compile(r'/(PHASE_|SH_|GH_|GL_|BOOT_[ABC]|SW$)')
for m in(1,2,3,4):
    d=min((min(gap(p,q) for q in F[f'Y{m}'].Pads()),f) for f in F if S(f)==S(f'Y{m}') for p in F[f].Pads() if noisy.search(p.GetNetname())); print(f'Y{m} to switching pad',round(d[0],1),d[1])
E=23.5; bad=[]
for f in F:
    if f[0]=='C' and re.match(r'C\d+$',f):
        nets=[p.GetNetname() for p in F[f].Pads()]
        for p in F[f].Pads():
            B=p.GetBoundingBox(); x0,x1,y0,y1=[pcbnew.ToMM(v)-100 for v in(B.GetLeft(),B.GetRight(),B.GetTop(),B.GetBottom())]
            e=min(E+x0,E-x1,E+y0,E-y1); h=min(math.hypot(max(0,abs(hx-(x0+x1)/2)-(x1-x0)/2),max(0,abs(hy-(y0+y1)/2)-(y1-y0)/2))-1.6 for hx in(-12.75,12.75) for hy in(-12.75,12.75))
            if '+3V3' in nets and min(e,h)<2.9 or any(n=='+BATT' or n.endswith('/VM') for n in nets) and e<.9: bad.append((f,round(e,1),round(h,1))); break
print('ceramics near edge or hole',bad)
