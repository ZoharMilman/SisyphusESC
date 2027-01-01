"""The lower and the upper transistor of a package do not heat equally. How much hotter is the worse one?
Conduction per transistor, averaged over a turn: lower (2-D)/3 * I^2 * R, upper D/3 * I^2 * R. Together 2/3 * I^2 * R at any duty D,
so the package total in heat_path.py stays right. Switching loss is put on the upper transistor (worst case)."""
from sizing import H, PAD
from routed_copper import PLANES, PHASE, DUTY
b = H.Board(1, side=47, oz=2, **{"phase copper": PHASE, "f": 32e3}); b.r_plane = PLANES * DUTY ** 2
for i, kw in ((25, {}), (30, {}), (45, dict(seconds=5, start=H.run(b, 25, 5, sink=18, pad=PAD)))):
    r = H.run(b, i, 5, sink=18, pad=PAD, **kw); t = r["tjm"]
    rds = b.c["rds"] * 1e-3 * (1 + 0.0045 * (t - 25)); total = b.bridge(i, t); cond = 2 * i * i * rds / 3
    for d in (0.1, 0.5, 0.95):
        up = d / 3 * i * i * rds + total - cond; low = total - up
        extra = (max(up, low) - total / 2) * H.R_TOP     # one die sees about twice the package resistance (estimate)
        print(f"{i} A, duty {d:.2f}: package {total:.2f} W, lower {low:.2f}, upper {up:.2f} W; board {r['tbm']:.0f} C, junction {t:.0f} + {extra:.1f} C (limit {H.TJ_MAX})")
