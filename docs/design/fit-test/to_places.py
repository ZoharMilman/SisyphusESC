import json,sys
P=json.load(open('/tmp/w/place/parts.json')); o={"_side":float(sys.argv[2])}
for l in open(sys.argv[1]):
    r,x,y,k,s,c,*_=l.split()
    if r[0]=='_': continue
    x,y,k,s=float(x),float(y),int(k),int(s); s=0 if s==2 else s
    b=P[r]['cy']; dx,dy=(b[0]+b[2])/2,(b[1]+b[3])/2      # courtyard centre relative to the origin
    if s: dx=-dx
    for _ in range(k): dx,dy=dy,-dx
    o[r]=[round(x-dx,3),round(y-dy,3),k*90,"FB"[s]]
e=o["_side"]/2
o["J3"]=[e+6.5,0,90,"B"]; o["D17"]=[e+2.2,-4,90,"B"]; o["D18"]=[e+2.2,4,90,"B"]
json.dump(o,open('/home/user/SisyphusESC/tools/placement.json','w')); s=open('/home/user/SisyphusESC/tools/placement.json').read().replace('], "','],\n "'); open('/home/user/SisyphusESC/tools/placement.json','w').write(s+'\n')
