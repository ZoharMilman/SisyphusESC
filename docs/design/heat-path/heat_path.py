"""Heat path of the 4-in-1 ESC: bare board and with a clamp-on heatsink.

Run: python heat_path.py      (standard library only, under a minute)

The board is a flat sheet of 2 x 2 mm cells. Copper spreads heat sideways, air
takes it away from the faces. Each of the 12 transistor packages sends heat down
into the board and, if fitted, up through the pad into one heatsink.
Every resistance is updated with temperature until the result settles.

Values from a document are marked [doc], see README.md. The rest are estimates.
"""
from math import log, pi, sqrt

V = 25.2
CASES = {  # favourable, expected, unfavourable
    #                    good   mid   bad
    "f":                (24e3, 48e3, 48e3),    # PWM frequency
    "bridge factor":    (1.00, 1.00, 1.17),    # TI states 3.5 W where the loss formula gives 3.0 W [doc]
    "rds":              (0.80, 0.95, 0.95),    # mohm cold; 0.95 is the datasheet maximum [doc]
    "phase copper":     (0.3, 0.5, 0.9),       # mohm at 100 C, both phases, bridge to wire
    "air on board":     (1.4, 1.0, 0.75),      # against the smooth-plate formula
    "contact":          (30, 22, 15),          # mm2 of each package that touches the pad
    "sink derate":      (1.0, 1.25, 1.6),      # catalogue figure to real mounting
    "to board":         (2.1, 3.1, 5.1),       # K/W, junction to board copper: 1.1 [doc] + spreading, vias
}
R_TOP = 2.1                                    # K/W, junction to package top [doc]
SINK = {12: 1.36, 15: 1.18, 18: 0.98}          # K/W at 3.05 m/s, 40 x 40 mm, by height [doc]
Z_PAD = {"5 W/mK, 0.5 mm": 1.12, "5 W/mK, 1.0 mm": 1.94, "7.5 W/mK, 1.0 mm": 1.28,
         "TI's Sil-Pad 980": 7.9}              # K cm2/W: [doc] or scaled from it, see README
OZ = {0.5: 15.2e-6, 1: 30.4e-6, 2: 61e-6}      # finished inner copper, m
SHUNT, LOGIC = 0.2e-3, 1.0                     # ohm [doc]; W for processors, supply, CAN
CELL = 2.0                                     # mm
TJ_MAX, TB_MAX = 125, 100                      # junction [doc: recommended]; board under the processors


def sheet(t):                                  # ohm per square at 100 C
    return 2.26e-8 / t


class Board:
    def __init__(s, case=1, side=42, oz=2, patches=True, board_pad=0, full=False, **change):
        s.c = {k: v[case] for k, v in CASES.items()} | change
        if full:                                   # full throttle: nothing switches
            s.c["f"] = 0
        s.side, s.n = side, round(side / CELL)
        t = OZ[oz]
        # sideways conduction: outer layers half covered, four inner layers 85 %
        s.g = 385 * (2 * 70e-6 * 0.5 + 4 * t * 0.85) + 0.0013
        n, a = s.n, (CELL * 1e-3) ** 2
        cu = (2 * 70e-6 * 0.6 + 4 * t * 0.85) * 3.45e6
        s.cap = a * (cu + 1.45e-3 * 2.0e6) + 1.8 / n ** 2     # J/K per cell, 1.8 J/K of parts
        s.pk = []
        for x in (-6, 6):
            for k in range(6):
                s.pk.append(s.cover(x, (k - 2.5) * 5.7, 6, 5))
        # optional second pad: heatsink also touches `board_pad` cm2 of board copper, 1.4 mm of 5 W/mK
        busy = {c for d in s.pk for c in d}
        free = [c for c in range(n * n) if c not in busy]
        s.g_pad = [0.0] * n ** 2
        for c in free:
            s.g_pad[c] = board_pad / (1.4e-3 / 5 * 1e4 + 0.31) / len(free)
        # where copper loss lands
        s.phase = [s.cover(x, (k - 2.5) * 5.7, 6, 4) for x in (-13, 13) for k in range(6)]
        s.pads = [s.cover(x, -side / 2 + 3, 9, 6) for x in (-7, 7)]
        w = [((n - j) / n) ** 2 for i in range(n) for j in range(n)]
        s.plane = [x / sum(w) for x in w]
        # battery plane fed from one edge: I2 R/3, ground half as much again (emc.md section 3)
        s.r_plane = 1.5 * sheet(t) / 3
        # current squeezing into the two wire pads, radius 4 to 12 mm, half circle
        out = 2 / sheet(70e-6) if patches else 0
        s.r_pad = log(3) / pi * (1 / (1 / sheet(t) + out) + 1 / (3 / sheet(t) + out))

    def cover(s, x, y, w, h):
        """Share of a w x h mm part at (x, y) lying on each cell."""
        o = {}
        for i in range(s.n):
            for j in range(s.n):
                cx, cy = (i + .5) * CELL - s.side / 2, (j + .5) * CELL - s.side / 2
                dx = min(cx + 1, x + w / 2) - max(cx - 1, x - w / 2)
                dy = min(cy + 1, y + h / 2) - max(cy - 1, y - h / 2)
                if dx > 0 and dy > 0:
                    o[i * s.n + j] = dx * dy
        tot = sum(o.values())
        return {k: v / tot for k, v in o.items()}

    def h(s, v):
        """Smooth plate, laminar, plus radiation. W/m2K for one face."""
        L = s.side * 1e-3
        return s.c["air on board"] * 0.664 * 0.028 / L * sqrt(v * L / 1.9e-5) * 0.888 + 5

    def bridge(s, i, tj):
        """Loss of one package, average over a turn. Same formula as motor-stage."""
        c = s.c
        r = c["rds"] * 1e-3 * (1 + 0.0045 * (tj - 25))
        sw = V * i * 76e-9 * c["f"] + 2 * 500e-9 * c["f"] * i * 0.75 + 34e-9 * V * c["f"]
        return c["bridge factor"] * (2 * i * i * r + sw) / 3

    def copper(s, i, tb):
        """phase copper and shunt per motor; planes; battery pads"""
        k = (1 + 0.0039 * (tb - 20)) / (1 + 0.0039 * 80)
        ib = 4 * i
        return (i * i * s.c["phase copper"] * 1e-3 * k, i * i * SHUNT,
                ib * ib * s.r_plane * k, ib * ib * s.r_pad * k)

    def heat(s, i, tj, tb):
        """W into each cell except the packages, which are returned apart"""
        ph, sh, pl, pd = s.copper(i, tb)
        n2 = s.n ** 2
        q = [pl * w + (LOGIC + 4 * (sh + 2 * 137e-9 * V * s.c["f"])) / n2 for w in s.plane]
        for d in s.phase:
            for k, f in d.items():
                q[k] += 4 * ph / 12 * f
        for d in s.pads:
            for k, f in d.items():
                q[k] += pd / 2 * f
        return q, [s.bridge(i, t) for t in tj]


def sink_r(height, v, derate):
    return SINK[height] * sqrt(3.05 / v) * derate + 0.05


def run(b, i, v, air=30.0, sink=None, pad="5 W/mK, 0.5 mm", start=None, seconds=None):
    """Steady state, or `seconds` from `start`. Returns temperatures and heat flows."""
    n, n2, a = b.n, b.n ** 2, (CELL * 1e-3) ** 2
    gp = b.g_pad if sink else [0.0] * n2
    g_air = [b.h(v) * a * (1 if sink else 2)] * n2     # the heatsink covers one face
    r_up = R_TOP + Z_PAD[pad] / (b.c["contact"] / 100)
    r_dn = b.c["to board"]
    r_sa = sink_r(sink, v, b.c["sink derate"]) if sink else None
    st = start or dict(t=[air + 40] * n2, tj=[air + 60] * 12, ts=air + 30)
    t, tj, ts = st["t"][:], st["tj"][:], st["ts"]
    dt = 0.35 * b.cap / (4 * b.g)
    steps = int(seconds / dt) if seconds else 4000
    trace, now, q, p = [], 0.0, None, None
    for it in range(steps):
        if it % 5 == 0:
            q, p = b.heat(i, tj, sum(t) / n2)
        old = (max(t), ts)
        up = sum(g * (x - ts) for g, x in zip(gp, t))
        qq = q[:]
        for k, d in enumerate(b.pk):
            tb = sum(t[c] * f for c, f in d.items())
            if sink:
                tj[k] = (p[k] + tb / r_dn + ts / r_up) / (1 / r_dn + 1 / r_up)
                up += (tj[k] - ts) / r_up
            else:
                tj[k] = tb + p[k] * r_dn
            for c, f in d.items():
                qq[c] += (tj[k] - tb) / r_dn * f
        if seconds:                                     # explicit time step
            new = t[:]
            for c in range(n2):
                x, y = divmod(c, n)
                f = qq[c] + g_air[c] * (air - t[c]) + gp[c] * (ts - t[c])
                if x: f += b.g * (t[c - n] - t[c])
                if x < n - 1: f += b.g * (t[c + n] - t[c])
                if y: f += b.g * (t[c - 1] - t[c])
                if y < n - 1: f += b.g * (t[c + 1] - t[c])
                new[c] = t[c] + dt * f / b.cap
            t = new
            if sink:
                ts += dt * (up - (ts - air) / r_sa) / (0.9 * sink)   # J/K: about 1 g per mm of height
            now += dt
            trace.append((now, max(tj), max(t)))
        else:                                           # over-relaxed sweep
            for c in range(n2):
                x, y = divmod(c, n)
                s, w = qq[c] + g_air[c] * air + gp[c] * ts, g_air[c] + gp[c]
                if x: s += b.g * t[c - n]; w += b.g
                if x < n - 1: s += b.g * t[c + n]; w += b.g
                if y: s += b.g * t[c - 1]; w += b.g
                if y < n - 1: s += b.g * t[c + 1]; w += b.g
                t[c] += 1.5 * (s / w - t[c])
            if sink:
                ts += 0.3 * (air + up * r_sa - ts)
            if max(tj) > 400:
                return dict(hot=True, tj=tj, t=t, ts=ts, tjm=999, tbm=999, tba=999, total=999)
            if it > 40 and abs(max(t) - old[0]) < 5e-3 and abs(ts - old[1]) < 5e-3:
                break
    ph, sh, pl, pd = b.copper(i, sum(t) / n2)
    pad_t = max(sum(t[c] * f for c, f in d.items()) for d in b.pads)
    ph_t = max(sum(t[c] * f for c, f in d.items()) for d in b.phase)
    return dict(hot=False, t=t, tj=tj, ts=ts, tjm=max(tj), tbm=max(t), tba=sum(t) / n2,
                pad_t=pad_t, ph_t=ph_t, up=up, bridges=sum(p), phase=4 * ph, shunt=4 * sh,
                plane=pl, pads=pd, total=sum(q) + sum(p), trace=trace)


def ok(r):
    return r["tjm"] <= TJ_MAX and r["tbm"] <= TB_MAX


def rating(b, v, **kw):
    lo, hi = 3.0, 90.0
    for _ in range(8):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if ok(run(b, m, v, **kw)) else (lo, m)
    return lo


def line(r):
    if r["hot"]:
        return "runs away"
    return (f"junction {r['tjm']:4.0f}  board max {r['tbm']:4.0f} mean {r['tba']:4.0f}  "
            f"sink {r['ts']:4.0f}  heat {r['total']:3.0f} W  {'ok' if ok(r) else 'too hot'}")


def seconds_at(b, i, v, start, longest=25):
    """Time until a limit is passed, from a board at one temperature."""
    st = dict(t=[start] * b.n ** 2, tj=[start] * 12, ts=start)
    for now, tj, tb in run(b, i, v, start=st, seconds=longest)["trace"]:
        if tj > TJ_MAX or tb > TB_MAX:
            return f"{now:.0f} s"
    return f"over {longest} s"


def ten_seconds(b, v, start):
    """Highest current for 10 s from a board at one temperature."""
    lo, hi = 3.0, 90.0
    st = dict(t=[start] * b.n ** 2, tj=[start] * 12, ts=start)
    for _ in range(7):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if ok(run(b, m, v, start=st, seconds=10)) else (lo, m)
    return lo


NAMES = ("favourable", "expected", "unfavourable")


def three(f):
    return ", ".join(f"{nm} {f(k)}" for k, nm in enumerate(NAMES))


if __name__ == "__main__":
    print(f"Limits: junction {TJ_MAX} C, board {TB_MAX} C. Air 30 C, 10 m/s, 42 x 42 mm, 2 oz inner, 48 kHz,"
          "\n5 W/mK pad of 0.5 mm, 'expected' case, unless a line says otherwise. Currents are per motor, all four loaded.")
    print("\nCHECK loss formula: 45 A, 48 kHz, 125 C bridge loss per motor "
          f"{3 * Board().bridge(45, 125):.1f} W (motor_stage.py: 11.4 W)")
    print("CHECK plate formula, TI board TIDA-01485, 50 x 36 mm, 2.5 m/s, 25.7 A, 93 C, air taken as 25 C:")
    print(f"  TI needs {13.1/68/.0036:.0f} W/m2K if all 13 W of measured loss heats the board, "
          f"{5/68/.0036:.0f} if 5 W does; the formula gives {0.664*.028/.036*sqrt(2.54*.036/1.9e-5)*.888+5:.0f}")

    print("\n1. HEATSINK, 45 A. A: pad on the transistors only. B: also 4 cm2 of board copper on the heatsink")
    for bp in (0, 4):
        for hgt in (12, 15, 18):
            for v in (5, 10, 15):
                print(f"  {'B' if bp else 'A'} {hgt} mm, {v:2d} m/s: {line(run(Board(board_pad=bp), 45, v, sink=hgt))}")
    print("  B, 18 mm: highest continuous current")
    for v, air in ((5, 30), (10, 30), (10, 40), (15, 30)):
        print(f"    {v:2d} m/s, {air} C: " + three(lambda k: f"{rating(Board(k, board_pad=4), v, air=air, sink=18):.0f} A"))
    print("    10 m/s, 30 C, 7.5 W/mK pad of 1.0 mm instead: " + three(
        lambda k: f"{rating(Board(k, board_pad=4), 10, sink=18, pad='7.5 W/mK, 1.0 mm'):.0f} A"))
    print("  A, 18 mm: highest continuous current\n    10 m/s, 30 C: "
          + three(lambda k: f"{rating(Board(k), 10, sink=18):.0f} A"))
    print("  What else helps, A, 18 mm, 45 A")
    for nm, kw in (("24 kHz", dict(f=24e3)), ("full throttle, no switching", dict(full=True))):
        print(f"    {nm}: {line(run(Board(**kw), 45, 10, sink=18))}")
    print("  Interface pad, B, 18 mm, 45 A")
    for p, z in Z_PAD.items():
        print(f"    {p:18s}{z/.22:5.1f} K/W per package: {line(run(Board(board_pad=4), 45, 10, sink=18, pad=p))}")

    print("\n2. BARE BOARD, highest continuous current")
    for v in (2, 5, 10, 15):
        print(f"  {v:2d} m/s: " + three(lambda k: f"{rating(Board(k), v):.0f} A"))
    print(f"  10 m/s, 40 C air: {rating(Board(), 10, air=40):.0f} A.  24 kHz: {rating(Board(f=24e3), 10):.0f} A."
          f"  Full throttle: {rating(Board(full=True), 10):.0f} A")
    print("  At the limit, 16 A: " + line(run(Board(), 16, 10)))
    print("  The requirement, 25 A: " + line(run(Board(), 25, 10)))
    print("  Time at 45 A until a limit is passed, by starting temperature of the whole board")
    for st in (30, 45, 60, 75):
        print(f"    from {st} C: " + three(lambda k: seconds_at(Board(k), 45, 10, st)))
    print("  Highest current for 10 s: from 45 C " + three(lambda k: f"{ten_seconds(Board(k), 10, 45):.0f} A")
          + f"; from 60 C, expected {ten_seconds(Board(), 10, 60):.0f} A")

    print("\n3. WHERE THE HEAT IS, W for the whole board, and temperatures")
    for nm, r in (("45 A, heatsink A", run(Board(), 45, 10, sink=18)),
                  ("45 A, heatsink B", run(Board(board_pad=4), 45, 10, sink=18)),
                  ("15 A, bare", run(Board(), 15, 10))):
        print(f"  {nm}: transistors {r['bridges']:.1f}, phase copper {r['phase']:.1f}, planes {r['plane']:.1f}, "
              f"battery pads {r['pads']:.1f}, shunts {r['shunt']:.1f}, up into heatsink {r['up']:.0f}")
        print(f"    junction {r['tjm']:.0f} hottest, {min(r['tj']):.0f} coolest; at the battery pads {r['pad_t']:.0f}, "
              f"motor pads {r['ph_t']:.0f}, board hottest {r['tbm']:.0f}, mean {r['tba']:.0f} C")

    print("\n4. INNER COPPER, 45 A, heatsink B, 18 mm")
    for oz in OZ:
        for patch in (True, False):
            b = Board(oz=oz, patches=patch, board_pad=4)
            r = run(b, 45, 10, sink=18)
            print(f"  {oz:3} oz, {'with' if patch else ' NO '} outer pours at battery pads: planes {r['plane']:4.1f} W, "
                  f"pads {r['pads']:4.1f} W, {line(r)}"
                  + (f"; heatsink rating {rating(b, 10, sink=18):.0f} A, bare {rating(b, 10):.0f} A" if patch else ""))

    print("\n5. PEAK 55 A for 10 s from steady 45 A, heatsink B, 18 mm")
    for k, nm in enumerate(NAMES):
        b = Board(k, board_pad=4)
        print(f"  {nm:13s}{line(run(b, 55, 10, sink=18, start=run(b, 45, 10, sink=18), seconds=10))}")
    print("\n6. STACKED 36 x 36 mm power board, bare, both faces in free air: "
          f"{rating(Board(side=36), 10):.0f} A")
