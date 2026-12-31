"""Resistance of motor phase C from transistor to motor pad, through several copper layers in parallel.
0.1 mm grid, copper at 100 C. Motor 1 quadrant, mm from board centre."""
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as la, sys
H=.1; X0,X1,Y0,Y1=-22.2,-6,-15,-1; nx,ny=int((X1-X0)/H),int((Y1-Y0)/H)
xs=X0+H*(np.arange(nx)+.5); ys=Y0+H*(np.arange(ny)+.5); XX,YY=np.meshgrid(xs,ys)
R2=1.72e-8*(1+.00393*80)/70e-6*1e3          # mohm per square, 2 oz
box=lambda x0,y0,x1,y1:(XX>x0)&(XX<x1)&(YY>y0)&(YY<y1)
hole=lambda r:np.hypot(XX+12.75,YY+12.75)<r
VC=box(-10.8,-7.3,-9.2,-2.6)                # via field at the transistor
PAD=box(-21.95,-11.2,-18.95,-8.2)           # motor pad, vias inside it
def run(layers,gtop,vtop,ohm_via):
    inner=np.ones_like(XX,bool)&~hole(1.6+.3)&~box(-12.6,gtop-.2,-10.95,-2.6)&~box(-17.2,vtop-.2,-13.55,-2.6)&(YY<-2.6)&(XX<-8.6)
    inner|=VC
    inner&=~box(-22.2,-7.7,-18.2,-1)       # phase B pad and its copper
    top=(box(-22,-15,-8.6,-8.95)&~hole(3.45))|PAD|VC|box(-10.8,-9.3,-8.6,-2.6)   # L1 beside the screw, past transistor B
    top&=~box(-22,-15,-18.9,-11.4)
    masks=[top if l=='L1' else inner for l in layers]
    N=nx*ny; L=len(masks); idx=-np.ones((L,ny,nx),int); n=0
    for k,m in enumerate(masks): idx[k][m]=np.arange(m.sum())+n; n+=m.sum()
    I,J,G=[],[],[]
    g=1/R2
    for k in range(L):
        a=idx[k]
        for p,q in((a[:,:-1],a[:,1:]),(a[:-1],a[1:])):
            w=(p>=0)&(q>=0); I+=[p[w]];J+=[q[w]];G+=[np.full(w.sum(),g)]
        if k:
            for F in(VC,PAD):              # vias tie the layers: 1 per 0.64 mm2
                w=F&(idx[0]>=0)&(a>=0); I+=[idx[0][w]];J+=[a[w]];G+=[np.full(w.sum(),H*H/.64/ohm_via)]
    I,J,G=map(np.concatenate,(I,J,G)); src=box(-9.2,-7.35,-8.6,-2.8)&(idx[0]>=0) if 'L1'==layers[0] else VC
    A=sp.coo_matrix((np.r_[G,G,-G,-G],(np.r_[I,J,I,J],np.r_[I,J,J,I])),(n,n)).tolil() if 0 else sp.csr_matrix((np.r_[G,G,-G,-G],(np.r_[I,J,I,J],np.r_[I,J,J,I])),(n,n))
    s=idx[0][src]; t=idx[0][box(-21.95,-11.2,-18.95,-8.2)&(idx[0]>=0)]
    big=1e6; d=np.full(n,1e-12); d[t]+=big; d[s]+=big; b=np.zeros(n); b[s]=big
    v=la.spsolve((A+sp.diags(d)).tocsc(),b); cur=(big*(1-v[s])).sum()
    share=[]                                 # peak sheet current per layer and share through x=-15
    for k in range(L):
        a=idx[k]; V=np.full((ny,nx),np.nan); V[a>=0]=v[a[a>=0]]
        jx=np.nan_to_num((V[:,1:]-V[:,:-1])*g/H/cur); c=int((-15-X0)/H); share.append((round(abs(jx[:,c].sum()*H),2),round(np.percentile(abs(jx[abs(jx)>0]),99),2)))
    return 1/cur,share
via=.55*1.3   # mohm of one 0.3 mm via, 1.0 mm of barrel, 25 um: about 0.7 hot
for name,l in(('L1 only',['L1']),('L1+L4',['L1','L4']),('L1+L3+L4',['L1','L3','L4']),('L1+L3+L4+L6',['L1','L3','L4','L6'])):
    for gt,vt in((-8.2,-8.2),(-6.2,-6.2)):
        r,s=run(l,gt,vt,via); print(f"{name:13} vias up to y={gt}: {r:.2f} mohm | 25 A: {25*25*r/1000*2/3:.2f} W, 45 A: {45*45*r/1000*2/3:.2f} W per motor | share and peak A/mm per A by layer {s}")
