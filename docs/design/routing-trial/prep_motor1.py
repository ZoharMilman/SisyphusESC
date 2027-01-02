"""Scratch: motor 1 thick copper as locked tracks and vias, then a DSN with only motor 1's nets."""
import pcbnew,sys,math,re
SRC='/home/user/SisyphusESC/sisyphus.kicad_pcb'; OUT='/tmp/w/tr/m1.kicad_pcb'
b=pcbnew.LoadBoard(SRC); mm=pcbnew.FromMM; M=pcbnew.ToMM
L={1:pcbnew.F_Cu,2:pcbnew.In1_Cu,3:pcbnew.In2_Cu,4:pcbnew.In3_Cu,5:pcbnew.In4_Cu,6:pcbnew.B_Cu}
for l in(2,3,5): b.SetLayerType(L[l],pcbnew.LT_POWER)
b.SetLayerType(L[4],pcbnew.LT_SIGNAL)
P=lambda x,y:pcbnew.VECTOR2I(mm(100+x),mm(100+y))
net=lambda n:b.FindNet(n)
MOV={'J6':(-21.45,-8.27),'J5':(-21.45,-4.6)}
import json
try: MOV.update({k:tuple(v) for k,v in json.load(open('/tmp/w/tr/mov.json')).items()})
except FileNotFoundError: pass
for r,v in MOV.items():
    f=b.FindFootprintByReference(r); f.SetPosition(P(*v[:2]))
    if len(v)>2: f.SetOrientationDegrees(f.GetOrientationDegrees()+v[2])
pads=[]
for f in b.GetFootprints():
    for p in f.Pads():
        q=p.GetPosition(); bb=p.GetBoundingBox()
        pads.append((f.GetReference(),p.GetNumber(),p.GetNetname(),M(bb.GetLeft())-100,M(bb.GetTop())-100,M(bb.GetRight())-100,M(bb.GetBottom())-100,'T' if p.GetDrillSize().x else('B' if f.IsFlipped() else 'F'),p))
placed=[]
def free(x,y,n,r=.225,cl=.16):
    for ref,num,nn,x0,y0,x1,y1,s,_ in pads:
        d=math.hypot(max(x0-x,0,x-x1),max(y0-y,0,y-y1))
        if nn!=n and d<r+(.61 if ref[:3]=='FID' else cl): return False
    if any(math.hypot(x-u,y-v)<.56 for u,v,_ in placed): return False
    for sx in(-1,1):
        for sy in(-1,1):
            if math.hypot(x-12.75*sx,y-12.75*sy)<2.0+r+.05: return False
    return abs(x)<23.5-.3-r and abs(y)<23.5-.3-r
def via(x,y,n):
    v=pcbnew.PCB_VIA(b); v.SetPosition(P(x,y)); v.SetWidth(mm(.45)); v.SetDrill(mm(.3)); v.SetNet(net(n)); v.SetLocked(True); b.Add(v); placed.append((x,y,n))
def field(n,x0,y0,x1,y1,pitch=.6):
    c=0; nx=int((x1-x0-.45)/pitch+1e-6)+1; ny=int((y1-y0-.45)/pitch+1e-6)+1
    ox=x0+(x1-x0-(nx-1)*pitch)/2; oy=y0+(y1-y0-(ny-1)*pitch)/2
    for i in range(nx):
        for j in range(ny):
            if free(ox+i*pitch,oy+j*pitch,n): via(ox+i*pitch,oy+j*pitch,n); c+=1
    print('vias',n,(x0,y0,x1,y1),c,'of',nx*ny)
def bar(n,l,x0,y0,x1,y1,cl=.21,d=.25):
    """a copper area as parallel locked tracks, cut back wherever another net's pad or via is too close"""
    obs=[(a[3],a[4],a[5],a[6]) for a in pads if a[2]!=n and (a[7]=='T' or a[7]==('F' if l==1 else 'B' if l==6 else ''))]
    obs+=[(x-.225,y-.225,x+.225,y+.225) for x,y,m in placed if m!=n]
    vert=(y1-y0)>(x1-x0)
    u0,u1,w0,w1=(y0,y1,x0,x1) if vert else (x0,x1,y0,y1)
    k=max(1,round((w1-w0)/d)); d=(w1-w0)/k
    for i in range(k):
        c=w0+d*(i+.5); iv=[(u0,u1)]
        for a0,b0,a1,b1 in obs:
            if vert: a0,b0,a1,b1=b0,a0,b1,a1
            if b0-cl<c+d/2 and b1+cl>c-d/2:
                iv=[q for p,r in iv for q in((p,min(r,a0-cl)),(max(p,a1+cl),r)) if q[1]-q[0]>.35]
        for p,r in iv:
            t=pcbnew.PCB_TRACK(b); e=(p+d/2,r-d/2); A_,B2=((c,e[0]),(c,e[1])) if vert else ((e[0],c),(e[1],c))
            t.SetStart(P(*A_)); t.SetEnd(P(*B2)); t.SetWidth(mm(d)); t.SetLayer(L[l]); t.SetNet(net(n)); t.SetLocked(True); b.Add(t)
VM,A,B_,C='/Motor 1/VM','/Motor 1/PHASE_A','/Motor 1/PHASE_B','/Motor 1/PHASE_C'
field(VM,-16.1,-23,-13.6,-18.8)
field('+BATT',-22.55,-23,-20.05,-19.6)
field('GND',-6.5,-13.4,-1.1,-11.65); field('GND',-13.4,-6.4,-11.65,-2.8); field('GND',-3.15,-7,-1.45,-2.3)
field(C,-10.85,-6.8,-9.15,-2.2); field(C,-22.9,-9.77,-20.0,-6.8)
field(VM,-7.05,-17.95,-5.35,-16.85); field(VM,-16.846-.7,-4.67376-1.5,-16.846+.7,-4.67376+1.5); field(VM,-7.25,-5.45,-5.8,-2.45)
for y in(-22.5,-20.9,-19.3,-17.7): field('GND',-13.1,y-.3,-7.1,y+.3)
# L1
bar(A,1,-6.5,-23.1,-2.1,-18.5); bar(B_,1,-23.1,-6.1,-19.9,-3.1); bar(B_,1,-19.95,-7.15,-18.5,-2.9); bar(C,1,-11.0,-6.72,-8.3,-2.4)
bar(C,4,-19.2,-10.95,-9.15,-7.65); bar(C,4,-22.9,-9.77,-19.2,-7.0); bar(C,4,-11.1,-7.65,-9.15,-2.2)
bar(VM,1,-8.5,-17.8,-1.15,-14.95) if 0 else bar(VM,1,-8.5,-17.9,-6.4,-15.45)
bar(VM,1,-18.0,-2.8,-15.45,-.8) ; bar(VM,1,-7.75,-2.4,-5.0,-.4)
bar('GND',1,-8.55,-14.45,-2.2,-13.7); bar('GND',1,-14.3,-7.1,-11.7,-2.9); bar('GND',1,-3.9,-6.7,-1.5,-2.5)
bar(VM,1,-16.1,-23.0,-11.6,-20.35)
# nets kept: motor 1 and what leaves its processor; everything else becomes obstacle only
keep=lambda n:n.startswith('/Motor 1/') or n in('DSHOT1','TLM1','SWDIO1','SWCLK1','NRST1','CUR_AVG')
xs=('C57','C58')
for ref,num,n,x0,y0,x1,y1,s,p in pads:
    if keep(n): continue
    cx,cy=(x0+x1)/2,(y0+y1)/2
    m4=ref in('U4','Y4')
    if n in('GND','+3V3') and ((cx<.5 and cy<-.3 and not m4) or (ref in xs)): continue
    if n=='+BATT' and ref in('RS1','J16','D1','R85','R109'): continue
    p.SetNetCode(0)
def zone(n,l,x0,y0,x1,y1,pr=0):
    z=pcbnew.ZONE(b); z.SetLayer(L[l]); z.SetNet(net(n)); z.SetAssignedPriority(pr); o=z.Outline(); o.NewOutline()
    for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1)): o.Append(P(x,y))
    z.SetLocalClearance(mm(.2)); z.SetMinThickness(mm(.2)); b.Add(z)
for l,n in((2,'GND'),(5,'GND'),(3,'+BATT')): zone(n,l,-23.2,-23.2,23.2,23.2)
b.Save(OUT)
