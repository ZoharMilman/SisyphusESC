"""var.py OUTPREFIX U_ORIENT U_GROW DRV_GROW : patched packer input and warm start"""
import sys
out,UO,UG,DG=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4])
R=open('/tmp/w/place/r47.txt').read().split('\n'); n=int(R[0]); F=[l.split() for l in open('/tmp/w/place/final.txt')]
def rot(x,y,k):
    for _ in range(k): x,y=-y,x
    return x,y
fix={}
for k in range(4):
    fix[f'J{4+3*k}']=rot(-21.45,-4.6,k); fix[f'J{5+3*k}']=rot(-21.45,-8.27,k)
pads={'_43':0,'_46':1,'_50':2,'_54':3}; A={'_6':0,'_17':1,'_26':2,'_37':3}
for i in range(n):
    q=R[i+1].split(); f=F[i]; r=q[0]; assert r==f[0],(r,f[0])
    if r in fix: q[6],q[7]=(f'{v:.3f}' for v in fix[r]); f[1],f[2]=q[6],q[7]
    if r in('U1','U2','U3','U4'):
        k=int(r[1])-1; o=(UO-k)%4; q[3]=q[4]=f[7]=f[8]=f'{8.41+UG:.3f}'; q[8]=f[3]=str(o); q[5]='1'
    if r in('U5','U6','U7','U8'): q[3]=q[4]=f[7]=f[8]=f'{5.41+DG:.3f}'
    if r in pads:
        x,y=rot(-21.45,-8.27,pads[r]); w,h=(2.9,3.0); 
        if pads[r]%2: w,h=h,w
        q[3],q[4],q[6],q[7]=map(str,(w,h,x,y)); f[1],f[2],f[7],f[8]=q[6],q[7],q[3],q[4]
    if r in('_6','_16','_26','_36'): q[3]=f[7]='3.0'; q[4]=f[8]='1.4'
    R[i+1]=' '.join(q)
open(f'r{out}.txt','w').write('\n'.join(R)); open(f'h{out}.txt','w').write('\n'.join(' '.join(f) for f in F)+'\n')
import os
if os.environ.get('NOOPT'):
    drop={f'R{i}' for i in range(25,49)}|{f'R{i}' for i in range(137,149)}|{f'C{i}' for i in range(130,142)}|{f'R{i}' for i in range(13,25)}
    if os.environ['NOOPT']=='can': drop|={f'U{i}' for i in range(13,17)}|{f'Y{i}' for i in range(1,5)}|{f'C{i}' for i in range(91,99)}|{f'C{i}' for i in range(147,151)}
    L=open(f'r{out}.txt').read().split('\n'); H=open(f'h{out}.txt').read().split('\n')
    for i in range(n):
        q=L[i+1].split()
        if q[0] in drop: q[3]=q[4]='0.01'; L[i+1]=' '.join(q); f=H[i].split(); f[7]=f[8]='0.01'; H[i]=' '.join(f)
    open(f'r{out}.txt','w').write('\n'.join(L)); open(f'h{out}.txt','w').write('\n'.join(H))
