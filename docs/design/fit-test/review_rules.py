"""Review rules per part: edge distance, screw distance, forced side, noisy or quiet. Written to rules.txt in the order of the input file."""
import json,re,sys
P=json.load(open('parts.json')); out=[]
names=[l.split()[0] for l in open(sys.argv[1]).read().split('\n')[1:] if len(l.split())>8 and not l[0].isdigit()]
noisy=re.compile(r'/(PHASE_|SH_|GH_|GHS_|GL_|GLS_|BOOT_[ABC]|DAMP_|SW$)')
for r in names:
    e=h=0; side=-1; n=q=0
    if r in P:
        nets=[x[5] for x in P[r]['pads']]; fp=P[r]['fp']
        if r[0]=='C':
            if '+3V3' in nets: e,h=2.6,.9        # 3 mm from copper edge and hole, courtyard is 0.2 mm wider than the pads
            elif any(x=='+BATT' or x.endswith(('/VM','V_HOLD','BUCK_IN')) for x in nets) and ('1206' in fp or '0805' in fp): e,h=.8,.6
            elif any(x=='+BATT' or x.endswith(('/VM','V_HOLD','BUCK_IN')) for x in nets): e,h=.5,.3
        if re.match(r'U(9|10|11|12)$',r) or r[0]=='Y': side=1
        if any(x.split('/')[-1] in('INA_P','INA_N','I_RAW') for x in nets): side=1
        if r[0] in 'RCD' and any(noisy.search(x) for x in nets): n=1
        sens=re.compile(r'(BEMF_[ABC]|NEUTRAL|TEMP|VBUS_SENSE|CUR_AVG|CUR_FILT|CANH|CANL|TERM_H)$')
        if r[0] in 'RC' and any(sens.search(x) for x in nets) and not any(noisy.search(x) for x in nets): side=1; ns=globals().get('ns',0)+1
        if r[0]=='Y': q=1
    if re.match(r'(RT[1-4]|FID[1-3])$',r): side=0
    if re.match(r'FID[4-6]$',r): side=1
    if re.match(r'(C4[1-4]|C9[1-4])$',r): side=1
    out.append(f'{e} {h} {side} {n} {q}')
open('rules.txt','w').write('\n'.join(out)+'\n'); print(len(out),'sensitive forced',ns)
