"""Fixed skeleton + annealer input. argv: SIZE OUT [droplist]"""
import json,sys,math
S=float(sys.argv[1]); out=sys.argv[2]; drop=set(sys.argv[3].split(',')) if len(sys.argv)>3 else set()
e=S/2; P=json.load(open('parts.json')); g=(S-43)/2
D=set()
def exp(a,b): return {f'{a[0]}{i}' for i in range(int(a[1:]),int(b[1:])+1)}
for d in drop:
    if '-' in d: a,b=d.split('-'); D|=exp(a,b)
P={r:x for r,x in P.items() if r not in D and r not in('J3','D17','D18')}
fix={}      # ref -> courtyard-centre x,y,quarter turns ccw,side
block=[]    # x,y,w,h,side
def rot(x,y,k):            # k quarter turns clockwise on the screen
    for _ in range(k): x,y=-y,x
    return x,y
def put(ref,x,y,o,s,k): X,Y=rot(x,y,k); fix[ref]=(X,Y,(o-k)%4,s)
def blk(x,y,w,h,s,k): X,Y=rot(x,y,k); block.append((X,Y,h if k%2 else w,w if k%2 else h,s))
# pad pitch helpers: FET native: phase left, ground right, gates at the top end, VIN leaves at the bottom end
for m in range(4):
    q=lambda i:f'Q{3*m+i}'; c=lambda i:f'C{3*m+i}'; d=lambda i:f'C{12+3*m+i}'; j=lambda i:f'J{3+3*m+i}'
    k=m
    ax,ay=-3.8,-e+4.13+3.0                      # A: phase up (3 quarter turns ccw)
    put(q(1),ax,ay,3,0,k); put(c(1),ax-3.54-.8,ay+1.3,3,0,k); put(d(1),ax-3.54-.8,ay-1.77,1,0,k)
    bx,by=-e+4.13+3.0,-5.5                       # B: phase left
    put(q(2),bx,by,0,0,k); put(c(2),bx+1.3,by+3.54+.8,0,0,k)
    put(d(2),bx-1.75,by+3.54+.8,2,0,k)
    cx,cy=-6.15,-5.1-g*.0                          # C: phase up, inside
    put(q(3),cx,cy,0,0,k); put(c(3),cx+1.3,cy+3.54+.8,0,0,k); put(d(3),cx-1.75,cy+3.54+.8,2,0,k)
    put(j(1),-4.0,-e+2.05,0,0,k); put(j(3),-e+2.05,-9.7,0,0,k); put(j(2),-e+2.05,-5.4,0,0,k); put(f'U{m+1}',-3.8,ay+4.35,0,1,k)
    for x,y,w,h,pw,ph in((ax,ay+3.85,5.4,1.7,5.4,3.3),(bx+3.85,by,1.7,5.4,3.3,5.4),(cx+3.85,cy+.45,1.7,4.7,3.3,5.4)):
        blk(x,y,w,h,0,k); blk(x,y,w,h,'G',k)
    for x,y,w,h in((ax,ay,5.4,3.3),(bx,by,3.3,5.4),(cx,cy,3.3,5.4)):
        blk(x,y,w,h,'V',k)
        if x==ax: block[-1]+=('A',)
    put(f'RS{m+1}',-e+4.7,-e+2.2,0,0,k)
    blk(cx-3.85,cy+.45,1.7,4.9,2,k)            # phase C vias
hs=[(-1,-1),(1,-1),(1,1),(-1,1)]
for i,(a,b) in enumerate(hs): fix[f'H{i+1}']=(12.75*a,12.75*b,0,2)
def edge(ref,x,y,o):                 # shared parts, control side; x mirrored courtyard handled by the packer
    fix[ref]=(x,y,o,1)
def half(ref): c=P[ref]['cy']; return (c[2]-c[0])/2,(c[3]-c[1])/2
edge('J16',-e+3.6,-e+3.6,0); edge('J17',-e+13.4,-e+3.35,0)
edge('J1',0,e-half('J1')[1]+.05,0); edge('J2',-e+half('J2')[1]-.05,0,3)
BLOCK={"U17": [0, 0, 180, "B"], "C54": [-0.4, -2.33, 180, "B"], "C53": [-0.4, -4.31, 180, "B"], "C55": [2.02, -0.5, 270, "B"], "C56": [2.02, 1.47, 90, "B"], "R126": [0.5, 2.07, 0, "B"], "R125": [2.48, 2.96, 0, "B"], "L1": [5.19, -0.8, 180, "B"], "C57": [6.93, 3.26, 90, "B"], "C58": [4.84, 3.26, 90, "B"], "R149": [2.48, -4.09, 270, "B"], "C142": [3.53, -4.09, 90, "B"]}   # 3.3 V converter as one rigid group, from U17's origin
import os
BX,BY=map(float,os.environ.get("REG","2.64,-16.75").split(","))
CORE=('U17','C54','C53','C55','C56','L1'); START={}
for r,(dx,dy,d,_) in BLOCK.items():
    b=P[r]['cy']; cx,cy=-(b[0]+b[2])/2,(b[1]+b[3])/2
    for _ in range(d//90): cx,cy=cy,-cx
    (fix if r in CORE else START)[r]=(dx+cx+BX,dy+cy+BY,d//90%4,1)
json.dump(START,open('start.json','w'))
block.append((e-1.0,0,2.0,8,1))       # tracks to the snap-off section leave here
for k in range(4):
    m=k
    blk(-e+8.65,-e+2.6,2.5,4.2,1,k)            # VM vias in and beside the shunt's motor pad
    blk(-e+9.45,-e+2.6,1.4,4.2,0,k)            # the same on top, next to the shunt
    blk(-e+1.65,-9.7+(0 if m else .42),2.2,3.0-(0 if m else .84),1,k)    # vias in the phase C motor pad
    if m: blk(-e+2.2,-e+2.2,2.5,3.4,1,k)       # vias in the shunt's battery pad; motor 1 has the battery pad there
near=[(r,'TAB') for r in('RN2','RN3','R128') if r in P]
def cls(r,x):
    f=x['fp']
    if r[0]=='H': return 'H'
    if r in('J1','J2','J16','J17'): return 'E'
    if r in('J18','J19') or 'Fiducial' in f: return 'K'
    if '0402_1005' in f or '0603_1608' in f or 'Fiducial' in f or 'TestPoint' in f: return 'L'
    if any(t in f for t in('1206','SOD','SOT','Array','0805','TPD4','SX1M','Jumper','2512')): return 'T'
    return 'B'
near_done=1
R=json.load(open('/home/user/SisyphusESC/.pcba-workflow/routing-constraints.json'))
refs=list(P); ix={r:i for i,r in enumerate(refs)}; L=[]; tab=len(refs)+[i for i,b in enumerate(block) if b[3]==8 and b[2]==2.0][0]
for r in refs:
    c=P[r]['cy']; w,h=c[2]-c[0],c[3]-c[1]
    if r[0]=='H': w=h=0.01
    elif r in('J16','J17'): w+=1.6; h+=1.6
    else: w+=.02; h+=.02
    m={'motor1':1,'motor2':2,'motor3':3,'motor4':4}.get(P[r]['sheet'],0); m={'FID1':1,'FID2':2,'FID3':3,'FID4':1,'FID5':3,'FID6':4,'J18':1,'J19':3}.get(r,m)
    f=fix.get(r); L.append(f"{r} {cls(r,P[r])} {m} {w:.3f} {h:.3f} "+(f"{3 if r in('U1','U2','U3','U4') else 1} {f[0]:.3f} {f[1]:.3f} {f[2]} {f[3]}" if f else "0 0 0 0 0"))
for i,b in enumerate(block):
    if b[4]=='V': L.append(f"_{i} V 0 3.0 1.4 2 {b[0]:.3f} {b[1]:.3f} {int(b[3]>b[2])} 1 {b[2]} {b[3]}") if b[5:]!=('A',) else L.append(f"_{i} V 0 5.0 1.0 2 {b[0]:.3f} {b[1]:.3f} {int(b[3]>b[2])} 1 {b[2]} {b[3]}")
    elif b[4]=='F': L.append(f"_{i} V 0 4.2 2.3 2 {b[0]:.3f} {b[1]:.3f} {int(b[3]>b[2])} 1 {b[2]} {b[3]}")
    elif b[4]=='G': L.append(f"_{i} G 0 {b[2]} {b[3]} 1 {b[0]:.3f} {b[1]:.3f} 0 3")
    else: L.append(f"_{i} X 0 {b[2]} {b[3]} 1 {b[0]:.3f} {b[1]:.3f} 0 {b[4]}")
nets={}
for r in refs:
    c=P[r]['cy'];cx,cy=(c[0]+c[2])/2,(c[1]+c[3])/2
    for p in P[r]['pads']:
        if p[5]: nets.setdefault(p[5],[]).append((ix[r],p[1]-cx,p[2]-cy))
sig=[q for n,q in nets.items() if len({a for a,_,_ in q})>1 and n not in('GND','+3V3','+BATT')]
sig=[(q,1) for q in sig]
def last(n): return n.split('/')[-1]
for i,(q,_) in enumerate(sig):
    n=last(next(k for k,v in nets.items() if v is q))
    w=1
    if n.startswith('HSE_8MHZ'): w=60
    elif n=='FB': w=20
    elif n[:3] in('GH_','GL_','GHS','GLS'): w=4
    elif n[:5]=='BOOT_' and n!='BOOT_SUPPLY': w=8
    elif n=='REG12': w=10
    elif n in('INA_P','INA_N'): w=4
    sig[i]=(q,w)
def pin(ref,num):
    c=P[ref]['cy']; p=next(p for p in P[ref]['pads'] if p[0]==str(num)); return (ix[ref],p[1]-(c[0]+c[2])/2,p[2]-(c[1]+c[3])/2)
def pull(a,pa,b,pb,w):                       # a pad that must sit at a pin: supply nets are not pulled otherwise
    if a in ix and b in ix: sig.append(([pin(a,pa),pin(b,pb)],w))
for m in(1,2,3,4):
    for k,p in enumerate((48,35,23,1,20)): pull(f'C{54+5*m+k}',1,f'U{m}',p,14)
    pull(f'C{40+m}',1,f'U{4+m}',4,20)        # driver supply
    pull(f'C{40+m}',2,f'U{4+m}',2,6)
    pull(f'C{90+m}',1,f'Y{m}',4,24); pull(f'C{94+m}',1,f'U{12+m}',3,10); pull(f'C{146+m}',1,f'U{12+m}',5,10); pull(f'C{98+m}',1,f'U{8+m}',3,10)

pull('D2',1,'J2',2,16); pull('D4',2,'J1',6,18)
G=[(ix[a],ix[k['anchor']],max(.3,k['max_dist_mm']-(1.6 if k['anchor'][0]=='U' and int(k['anchor'][1:])<5 else 1.1))) for k in R['part_groups'] for a in k['parts'] if a in ix and k['anchor'] in ix]
N=lambda a,b,d:G.append((ix[a],ix[b],d)) if a in ix and b in ix else None
for m in (1,2,3,4):
    N(f'RT{m}',f'Q{3*m}',2.5); N(f'C{151+m}',f'U{8+m}',1); N(f'C{98+m}',f'U{8+m}',1); N(f'C{90+m}',f'Y{m}',1); N(f'R{108+2*m-1}',f'U{8+m}',2); N(f'R{108+2*m}',f'U{8+m}',2)
N('C57','L1',1); N('C58','L1',1.5)
for r in ('RN1','RN4','D3','D4','C151','F1'): N(r,'J1',5)
N('R127','C53',1.5); N('D1','R127',1.5)
for r in ('D2','R129','R130','JP1','C103'): N(r,'J2',6)
G+=[(ix[r],tab,2) for r,_ in near]


open(out,'w').write('\n'.join([str(len(L))]+L+[str(len(sig))]+[f"{len(q)} {w} "+' '.join(f"{a} {b:.3f} {c:.3f}" for a,b,c in q) for q,w in sig]+[str(len(G))]+[f"{a} {b} {c}" for a,b,c in G])+'\n')
