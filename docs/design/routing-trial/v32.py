"""v32.py OUT YC ORIENT FREE DRV_GROW: packer input with a 32-pin 5x5 mm processor"""
import sys,json,os
out,YC,O,DG=(sys.argv[1],float(sys.argv[2]),sys.argv[3],float(sys.argv[4])) if __name__=="__main__" else (0,)*4
NET={1:'+3V3',2:'HSE_8MHZ',4:'NRST',5:'BEMF_C',6:'NEUTRAL',8:'NEUTRAL',9:'BEMF_B',10:'BEMF_A',11:'VBUS_SENSE',12:'I_SENSE',13:'TEMP',15:'+3V3',17:'+3V3',18:'INH_C',19:'INH_B',20:'INH_A',21:'CAN_RX',22:'CAN_TX',23:'SWDIO',24:'SWCLK',25:'INL_A',26:'nFAULT',27:'DSHOT',28:'INL_B',29:'TLM',30:'INL_C',31:'BOOT0',7:'CUR_AVG'}
def pos(n):
    s,i=divmod(n-1,8); a=(i-3.5)*.5; e=2.45
    return [(a,e),(e,-a),(-a,-e),(-e,a)][s]
if __name__=='__main__':
    import subprocess,os
    subprocess.run([sys.executable,'var.py',out,'0','0',str(DG)],check=True)
    P=json.load(open('/tmp/w/place/parts.json')); base=lambda n:n.split('/')[-1]
    R=open(f'r{out}.txt').read().split('\n'); H=open(f'h{out}.txt').read().split('\n'); n=int(R[0]); ix={}
    XY=[(-3.8,YC),(-YC,-3.8),(3.8,-YC),(YC,3.8)]
    for i in range(n):
        q=R[i+1].split(); f=H[i].split()
        if q[0] in('U1','U2','U3','U4'):
            k=int(q[0][1])-1; ix[str(i)]=q[0]; q[3]=q[4]=f[7]=f[8]=os.environ.get('U','6.60'); q[6],q[7]=map(str,XY[k]); f[1],f[2]=q[6],q[7]
            if O=='x': q[5]='3'
            else: q[5]='1'; q[8]=f[3]=str((int(O)-k)%4)
            R[i+1]=' '.join(q); H[i]=' '.join(f)
    m=int(R[n+1]); bad=[]
    for j in range(n+2,n+2+m):
        t=R[j].split(); o=t[:2]
        for a,dx,dy in zip(t[2::3],t[3::3],t[4::3]):
            if a in ix:
                u=ix[a]; c=min(P[u]['pads'],key=lambda p:abs(p[1]-float(dx))+abs(p[2]-float(dy))); nm=base(c[5]).rstrip('1234') if c[5]!='+3V3' else '+3V3'
                if nm=='+3V3': k={'48':1,'1':1,'35':17,'23':17,'20':15,'21':15}[c[0]]
                elif nm=='NEUTRAL': k={'9':6,'11':8}[c[0]]
                else: k=next((k for k,v in NET.items() if v==nm),None)
                if k is None: bad.append((u,nm,c[0])); continue
                dx,dy=pos(k)
            o+=[a,str(dx),str(dy)]
        o[0]=str((len(o)-2)//3); R[j]=' '.join(o)
    print('unmapped',set(bad)); open(f'r{out}.txt','w').write('\n'.join(R)); open(f'h{out}.txt','w').write('\n'.join(H))
