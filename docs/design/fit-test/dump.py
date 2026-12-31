import pcbnew,json,re,glob
nl=json.load(open('/tmp/w/nl.json')); P='/home/user/SisyphusESC/sisyphus.pretty'; L='/tmp/w/k9footprints/'
sheet={}
for f in glob.glob('/home/user/SisyphusESC/*.kicad_sch'):
    for r in re.findall(r'\(property "Reference" "([A-Z]+\d+)"',open(f).read()): sheet[r]=f.split('/')[-1][:-10]
pn={}
for n,ps in nl['nets'].items():
    for x in ps: pn[x['ref'],str(x['pin'])]=n
out={}
for r,c in nl['components'].items():
    lib,n=c['footprint'].split(':'); f=pcbnew.FootprintLoad(P if lib=='sisyphus' else L+lib+'.pretty',n); f.BuildCourtyardCaches()
    q=f.GetCourtyard(pcbnew.F_CrtYd); bb=q.BBox() if q.OutlineCount() else f.GetBoundingBox(False)
    pads=[]; 
    for p in f.Pads():
        b=p.GetBoundingBox(); pads.append([p.GetNumber(),p.GetPosition().x/1e6,p.GetPosition().y/1e6,b.GetWidth()/1e6,b.GetHeight()/1e6,pn.get((r,p.GetNumber()),'')])
    xs=[(p[1]-p[3]/2,p[2]-p[4]/2,p[1]+p[3]/2,p[2]+p[4]/2) for p in pads] or [(0,0,0,0)]
    e=[min(x[0] for x in xs),min(x[1] for x in xs),max(x[2] for x in xs),max(x[3] for x in xs)]
    out[r]=dict(sheet=sheet.get(r),fp=n,value=c['value'],cy=[bb.GetLeft()/1e6,bb.GetTop()/1e6,bb.GetRight()/1e6,bb.GetBottom()/1e6],pe=e,pads=pads)
json.dump(out,open('/tmp/w/place/parts.json','w'))
