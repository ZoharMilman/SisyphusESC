import re,sys,collections
d=collections.Counter(); wh=collections.defaultdict(set)
for l in open(sys.argv[1]):
    m=re.match(r'at (\S+) x(\S+) y(\S+?): (.*)',l)
    if m:
        k=(m[1],float(m[2])//3*3+1.5,float(m[3])//3*3+1.5); 
        for z in m[4].split(): n,c=z.rsplit(':',1); d[k]+=int(c); wh[k].add(n)
for k,c in d.most_common(int(sys.argv[2])): print(k,c,sorted(wh[k]))
