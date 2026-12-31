"""parts.json -> flat text for pack.cpp. argv: drop-list name"""
import json,sys,re
p=json.load(open('parts.json')); d=json.load(open('/home/user/SisyphusESC/.pcba-workflow/routing-constraints.json'))
drop=set(['J3','D17','D18'])   # on the snap-off section
v=sys.argv[1]
if 'g' in v: drop|={f'R{i}' for i in range(25,49)}
if 'z' in v: drop|={f'R{i}' for i in range(13,25)}
if 'd' in v: drop|={f'R{i}' for i in range(137,149)}|{f'C{i}' for i in range(130,142)}
refs=[r for r in p if r not in drop]; ix={r:i for i,r in enumerate(refs)}
def cls(r,x):
    f=x['fp']
    if r[0]=='H': return 'H'
    if f.startswith('CSD'): return 'F'          # heatsink side, under the heatsink
    if r in('J1','J2','J16','J17'): return 'E'  # control side, at the edge
    if 'TestPoint_Pad_3.0' in f: return 'M'     # motor wire, any side, edge
    if '0402_1005' in f: return 'L'             # low, any side any place
    if '0603_1608' in f: return 'L'             # 0.8 to 0.9 mm, under the 1.05 mm transistor
    if 'TestPoint' in f or 'Fiducial' in f: return 'L'
    if '1206' in f or 'SOD' in f or 'SOT' in f or 'Array' in f or '0805' in f or 'TPD4' in f or 'Crystal' in f or 'SX1M' in f: return 'T' # control side, or heatsink side outside the heatsink
    return 'B'                                   # control side
out=[str(len(refs))]
for r in refs:
    x=p[r];c=x['cy']; m={'motor1':1,'motor2':2,'motor3':3,'motor4':4}.get(x['sheet'],0)
    if r in [f'J{i}' for i in range(4,16)]: m=(int(r[1:])-4)//3+1 if m==0 else m
    shrink=float(sys.argv[2]) if len(sys.argv)>2 else 0
    pads=[q for q in x['pads'] if q[5]]
    cx,cy=(c[0]+c[2])/2,(c[1]+c[3])/2
    out.append(f"{r} {cls(r,x)} {m} {c[2]-c[0]-shrink:.3f} {c[3]-c[1]-shrink:.3f}")
nets={}
for r in refs:
    x=p[r];c=x['cy'];cx,cy=(c[0]+c[2])/2,(c[1]+c[3])/2
    for q in x['pads']:
        if q[5]: nets.setdefault(q[5],[]).append((ix[r],q[1]-cx,q[2]-cy))
sig=[(n,q) for n,q in nets.items() if len({a for a,_,_ in q})>1 and n not in('GND','+3V3','+BATT') and not n.endswith('VM') and '+3' not in n]
sys.stderr.write(f"{len(nets)} nets, {len(sig)} counted; left out: {[n for n in nets if n not in dict(sig) and len(nets[n])>8]}\n")
out.append(str(len(sig)))
for n,q in sig: out.append(f"{len(q)} "+' '.join(f"{a} {b:.3f} {c:.3f}" for a,b,c in q))
g=[(ix[a],ix[k['anchor']],k['max_dist_mm']) for k in d['part_groups'] for a in k['parts'] if a in ix and k['anchor'] in ix]
out.append(str(len(g))); out+=[f"{a} {b} {c}" for a,b,c in g]
print('\n'.join(out))
