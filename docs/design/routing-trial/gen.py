import pcbnew,sys,os,re
MERGE=bool(os.environ.get('DROP'))
nn=lambda n:n.replace('/GLS_','/GL_') if MERGE else n
DROP=set(os.environ.get('DROP','').split(','))
b=pcbnew.LoadBoard(sys.argv[1]); M=pcbnew.ToMM; out=open(sys.argv[2],'w')
def cls(n):
    s=n.split('/')[-1]
    if n in('+BATT',) or s=='VM' or s.startswith('PHASE_'): return 3,.2
    if s[:3] in('GH_','GL_','GHS','GLS','SH_'): return 2,.15
    if s.startswith('BOOT_') or s in('REG12','V_HOLD','BUCK_IN','SW') or s.startswith('DAMP') or n in('+3V3','GND'): return 1,.15
    return 0,.15
names={p.GetNetname() for f in b.GetFootprints() for p in f.Pads()}-{''}
for n in sorted(names):
    c,cl=cls(n); s=n.split('/')[-1]; plane=n in('GND','+BATT') or s=='VM'
    sens=s[:4]=='BEMF' or s in('NEUTRAL','I_SENSE','I_RAW','INA_P','INA_N','HSE_8MHZ') or s[:5]=='DSHOT' or s[:3]=='DBG' or s in('CANH','CANL')
    l4=not sens
    print('net',n.replace(' ','~'),c,cl,int(plane),int(l4),file=out)
def it(k,n,l,x0,y0,x1,y1,c=0): print('item',k,(n or '-').replace(' ','~'),l,*(round(v-100,4) for v in(x0,y0,x1,y1)),c,file=out)
for f in b.GetFootprints():
    if f.GetReference() in DROP: continue
    for p in f.Pads():
        bb=p.GetBoundingBox(); d=M(p.GetDrillSize().x); q=p.GetPosition()
        if p.GetAttribute()==pcbnew.PAD_ATTRIB_NPTH:
            r=d/2+.05; it('h','-',7,M(q.x)-r,M(q.y)-r,M(q.x)+r,M(q.y)+r,1); continue
        g=.45 if f.GetReference()[:3]=='FID' else 0
        it('p',nn(p.GetNetname()),7 if d else(4 if f.IsFlipped() else 1),M(bb.GetLeft())-g,M(bb.GetTop())-g,M(bb.GetRight())+g,M(bb.GetBottom())+g,int(g>0))
LY={'F.Cu':1,'In3.Cu':2,'B.Cu':4}
for t in b.GetTracks():
    q=t.GetPosition()
    if t.Type()==pcbnew.PCB_VIA_T: r=.225; it('v',t.GetNetname(),7,M(q.x)-r,M(q.y)-r,M(q.x)+r,M(q.y)+r,1)
    else:
        s,e=t.GetStart(),t.GetEnd(); h=M(t.GetWidth())/2
        it('b',t.GetNetname(),LY[t.GetLayerName()],min(M(s.x),M(e.x))-h,min(M(s.y),M(e.y))-h,max(M(s.x),M(e.x))+h,max(M(s.y),M(e.y))+h)
for z in b.Zones():
    if z.GetIsRuleArea():
        bb=z.GetBoundingBox(); w=M(bb.GetWidth()); ls=z.GetLayerSet(); l=sum(v for k,v in((pcbnew.F_Cu,1),(pcbnew.In3_Cu,2),(pcbnew.B_Cu,4)) if ls.Contains(k))
        it('k','-',l,M(bb.GetLeft()),M(bb.GetTop()),M(bb.GetRight()),M(bb.GetBottom()),int(z.GetZoneName()[:4] in('scre','hole')))
