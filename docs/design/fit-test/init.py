"""init.py OLD INIT: movable parts from OLD, fixed ones from r47.txt"""
import sys
old={l.split()[0]:l for l in open(sys.argv[1]) if l.strip()}
L=open('r47.txt').read().split('\n'); n=int(L[0]); o=[]
for l in L[1:n+1]:
    q=l.split()
    o.append(f"{q[0]} {q[6]} {q[7]} {q[8]} {q[9] if q[1]!='V' else 2} {q[1]} {q[2]} {q[3]} {q[4]}" if (q[5]!='0' and q[1]!='V') or q[0] not in old or q[1]!=old[q[0]].split()[5] else old[q[0]].rstrip())
open(sys.argv[2],'w').write('\n'.join(o)+'\n')
