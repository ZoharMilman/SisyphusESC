import sys
new=[l.split() for l in open(sys.argv[1]).read().split('\n')[1:]]; new={q[0]:q for q in new if len(q)>8}; out=[]
import json
ST=json.load(open('start.json'))
for l in open(sys.argv[2]):
    q=l.split(); n=new[q[0]]
    if n[5]=='1': q[1:5]=n[6:10]
    elif q[0] in ST: q[1:5]=map(str,ST[q[0]])
    q[7],q[8]=n[3],n[4]; out.append(' '.join(q))
open(sys.argv[3],'w').write('\n'.join(out)+'\n')
