# What brings back the 45 A burst with the copper of the 47 mm placement?
from sizing import H,PAD,burst
from routed_copper import PLANES,PHASE,DUTY
from concurrent.futures import ProcessPoolExecutor
def f(a):
    n,v,sink,khz,oz,pl,ph=a; b=H.Board(1,side=47,oz=oz,**{"phase copper":PHASE*ph,"f":khz*1e3}); b.r_plane=PLANES*DUTY**2*pl
    return f"{n:34} {v} m/s: {H.rating(b,v,sink=sink,pad=PAD):.0f} A continuous, 45 A burst {burst(b,v,25,sink)}"
J=[("32 kHz PWM",5,12,32,2,1,1),("32 kHz, 15 mm sink",5,15,32,2,1,1),("32 kHz, 18 mm sink",5,18,32,2,1,1),("as placed, 12 mm sink, 48 kHz",5,12,48,2,1,1),("15 mm sink",5,15,48,2,1,1),("18 mm sink",5,18,48,2,1,1),("24 kHz PWM",5,12,24,2,1,1),("24 kHz, 15 mm sink",5,15,24,2,1,1),("8 layers, 2 oz",5,12,48,2,.6,.72),("7 m/s air",7,12,48,2,1,1),("8 m/s air",8,12,48,2,1,1),("1 oz inner",5,12,48,1,1.9,1.7)]
with ProcessPoolExecutor(4) as p: print(*p.map(f,J),sep='\n')
