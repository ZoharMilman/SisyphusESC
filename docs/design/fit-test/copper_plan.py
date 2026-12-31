"""Battery, motor supply (VM) and phase C copper on L1, L3 and L4, solved together from the placement.

0.2 mm grid, 2 oz copper at 100 C. Input: the packer's result (FINAL). Every via field of another net is a solid obstacle.
Areas are drawn for motor 1 and turned by 90 degrees for motors 2 to 4.
  L3  battery everywhere (phase C strips cut into it more than double its loss: run with --strips-on-L3 to see)
  L4  one VM area per motor, plus a phase C strip
  L1  only the via fields at transistor C and its motor pad
Usage: copper_plan.py FINAL PICTURE [--strips-on-L3]
"""
import sys
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as la

S, H = 47.0, 0.2
N = int(S / H)
c = -S / 2 + H * (np.arange(N) + .5)
XX, YY = np.meshgrid(c, c)
SQ = 1.72e-8 * (1 + .00393 * 80) / 70e-6          # ohm per square, 2 oz
VIA = 0.7e-3                                       # ohm, 0.3 mm via, 1 mm of barrel, hot
PER = 0.7 * 0.7                                    # mm2 per via in a field
B = {l.split()[0]: l.split() for l in open(sys.argv[1])}


def rot(k):                                        # coordinates of motor k+1 seen from motor 1
    x, y = XX, YY
    for _ in range(k):
        x, y = y, -x
    return x, y


def box(x0, y0, x1, y1, k=0):
    x, y = rot(k)
    return (x > x0) & (x < x1) & (y > y0) & (y < y1)


def rect(ref, grow=0.0):
    q = B[ref]
    x, y, w, h = float(q[1]), float(q[2]), float(q[7]), float(q[8])
    if int(q[3]) & 1:
        w, h = h, w
    return (abs(XX - x) < w / 2 + grow) & (abs(YY - y) < h / 2 + grow)


CL = 0.25
holes = np.zeros((N, N), bool)
for sx in (-1, 1):
    for sy in (-1, 1):
        holes |= np.hypot(XX - 12.75 * sx, YY - 12.75 * sy) < 1.6 + .4
edge = (abs(XX) > S / 2 - .4) | (abs(YY) > S / 2 - .4)
gnd = np.zeros((N, N), bool)                       # ground via fields at the transistors; field B is shortened for the strip
for k in range(4):
    gnd |= box(-6.5 - CL, -13.4 - CL, -1.1 + CL, -11.65 + CL, k) | box(-13.4 - CL, -6.4 - CL, -11.65 + CL, -2.8 + CL, k) | box(-3.15 - CL, -7 - CL, -1.45 + CL, -2.3 + CL, k)
VIN = [[f"_{10 * k + 6 + i}" for i in range(3)] for k in range(4)]
vin = [[rect(r) for r in row] for row in VIN]
vin_all = [[rect(r, CL) for r in row] for row in VIN]
VC = [box(-10.85, -7.1, -9.15, -2.2, k) for k in range(4)]
VC_all = [box(-10.85 - CL, -7.1 - CL, -9.15 + CL, -2.2 + CL, k) for k in range(4)]
PAD = [box(-22.9, -11.2, -19.9, -8.2, k) for k in range(4)]
VMV = [box(-16.1, -23, -13.6, -18.8, k) for k in range(4)]     # vias in and beside the shunt's motor pad (kept free by the packer)
BAV = [box(-22.55, -23, -20.05, -19.6, k) for k in range(4)]   # filled vias in its battery pad
BAV_all = [box(-22.55 - CL, -23.3, -20.05 + CL, -19.6 + CL, k) for k in range(4)]
strip = [(box(-23, -10.95, -9.15, -7.65, k) | VC[k] | box(-11.1, -10.95, -9.15, -2.2, k) | PAD[k]) for k in range(4)]
blocked_strip = [(box(-23.3, -11.2, -8.9, -7.4, k) | VC_all[k]) for k in range(4)]


def solve(layers, joins, src, sinks):
    """layers: masks; joins: via fields between all layers; 1 V at src, currents drawn at sinks [(layer, mask, amps)]."""
    idx, n = [], 0
    for m in layers:
        a = -np.ones((N, N), int)
        a[m] = np.arange(m.sum()) + n
        n += m.sum()
        idx.append(a)
    I, J, G = [], [], []
    for a in idx:
        for p, q in ((a[:, :-1], a[:, 1:]), (a[:-1], a[1:])):
            w = (p >= 0) & (q >= 0)
            I.append(p[w]); J.append(q[w]); G.append(np.full(w.sum(), 1 / SQ))
    for m in joins:
        for a, b in zip(idx, idx[1:]):
            w = m & (a >= 0) & (b >= 0)
            I.append(a[w]); J.append(b[w]); G.append(np.full(w.sum(), H * H / PER / VIA))
    I, J, G = map(np.concatenate, (I, J, G))
    A = sp.csr_matrix((np.r_[G, G, -G, -G], (np.r_[I, J, I, J], np.r_[I, J, J, I])), (n, n))
    d, b = np.full(n, 1e-9), np.zeros(n)
    s = idx[src[0]][src[1]]
    d[s[s >= 0]] += 1e5
    for l, m, amp in sinks:
        t = idx[l][m]
        t = t[t >= 0]
        assert len(t), "sink without copper"
        b[t] -= amp / len(t)
    v = la.spsolve((A + sp.diags(d)).tocsc(), b)
    vols = []
    dens = []
    for a in idx:
        V = np.full((N, N), np.nan)
        V[a >= 0] = v[a[a >= 0]]
        jx = np.nan_to_num(np.diff(V, axis=1, append=np.nan)) / SQ / H
        jy = np.nan_to_num(np.diff(V, axis=0, append=np.nan)) / SQ / H
        vols.append(V); dens.append(np.hypot(jx, jy))
    loss = -(v * b).sum()
    drops = []
    for l, m, amp in sinks:
        t = idx[l][m]
        drops.append(-v[t[t >= 0]].mean())
    return loss, drops, dens


L3 = ~holes & ~edge & ~gnd
L4 = L3.copy()
ON3 = "--strips-on-L3" in sys.argv
for k in range(4):
    L3 &= ~(blocked_strip[k] if ON3 else VC_all[k] | box(-23.3, -11.4, -19.7, -8, k))
    for m in vin_all[k]:
        L3 &= ~m
    L3 &= ~box(-16.1 - CL, -23.3, -13.6 + CL, -18.8 + CL, k)
quad = [box(-24, -24, -.2, -.2, k) for k in range(4)]
J16 = box(-22.9, -22.9, -16.9, -16.9)
for y in (-22.5, -20.9, -19.3, -17.7):             # battery minus: 40 filled vias in four rows along the current
    row = box(-13.1, y - .4, -7.1, y + .4)
    L3 &= ~row
    L4 &= ~row
if __name__ == "__main__":
    amp = 25.0
    loss, drops, dB = solve([L3], [], (0, J16 & L3), [(0, BAV[k] & L3, amp) for k in range(4)])
    print(f"battery on L3, 100 A: loss {-loss:.2f} W, drop to shunts {[round(float(d) * 1e3, 1) for d in drops]} mV, 99 % of the area below {np.percentile(dB[0][L3], 99):.0f} A/mm, peak {dB[0].max():.0f}")
    tot, dV = 0, np.zeros((N, N))
    for k in range(4):
        m = L4 & quad[k] & ~blocked_strip[k] & ~BAV_all[k] & ~(J16 & (k == 0))
        loss, drops, d = solve([m], [], (0, VMV[k] & m), [(0, v & m, amp / 3) for v in vin[k]])
        tot += loss; dV += d[0]
        if k == 0:
            print(f"VM on L4, motor 1, 25 A: loss {-loss:.2f} W, drop to bridges A, B, C {[round(float(x) * 1e3, 1) for x in drops]} mV, 99 % below {np.percentile(d[0][m], 99):.0f} A/mm")
    print(f"VM of all four motors: {-tot:.2f} W")
    dC = np.zeros((N, N)); tot = 0
    for k in range(4):
        st = strip[k] & ~holes & ~edge & ~gnd
        l1 = (VC[k] | PAD[k]) & ~edge                # the top layer beside the screw is full of gate resistors: not counted
        src = (0, VC[k] & l1)
        loss, drops, d = solve([l1] + [st] * (2 if ON3 else 1), [VC[k], PAD[k]], src, [(0, PAD[k], amp)])
        tot += loss; dC += d[1]
        if k == 0:
            print(f"phase C on {"L3 and " if ON3 else ""}L4, motor 1: {drops[0] / amp * 1e3:.2f} mohm, {-loss:.2f} W while it carries 25 A, 99 % of the strip below {np.percentile(d[1][st], 99):.0f} A/mm")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(13, 6.3), layout="constrained")
    for a, d, t in ((ax[0], dB[0], "L3: battery, 100 A"), (ax[1], dV + dC, "L4: supply of each motor after its shunt, and phase C strips")):
        im = a.imshow(np.where(d > 0, d, np.nan), extent=(-S / 2, S / 2, S / 2, -S / 2), cmap="Blues", vmin=0, vmax=12)
        a.set_title(t, fontsize=11); a.set_xlabel("mm"); a.set_facecolor("#eee")
    fig.colorbar(im, ax=ax, label="current per mm of width (A/mm), 25 A per motor", shrink=.8)
    fig.savefig(sys.argv[2], dpi=110)
