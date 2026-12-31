"""Raise one board inductance at a time and see which rating gives way first: the limits for the layout.

Run: python sweep.py NETLIST.json CASES_OUT_DIR WORK_DIR [R_GATE]
"""
import itertools
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import detail

BASE = dict(l_loop=0.6e-9, l_cap=0.5e-9, l_shunt=2e-9, l_src=0.1e-9, l_bank=5e-9, l_gate=3e-9)
SWEEP = dict(l_loop=(0.3, 0.6, 1.0, 1.5), l_cap=(0.3, 0.5, 1.0, 2.0), l_shunt=(0.5, 2, 5), l_src=(0.05, 0.1, 0.2, 0.4),
             l_bank=(2, 5, 10, 20), l_gate=(1, 3, 6, 10))
SHOW = ("out_min", "sw_max", "vb_max", "lift", "both_ns", "hs_on_min", "loss_w", "fet_max")


if __name__ == "__main__":
    nl, src, work, *rest = sys.argv[1:]
    if rest:
        os.environ["CHANGE"] = ",".join(f"R{k}={rest[0]} ohm" for k in (1, 2, 3))
    jobs = [("base", None, BASE)] + [(k, v, dict(BASE, **{k: v * 1e-9})) for k, vs in SWEEP.items() for v in vs if v * 1e-9 != BASE[k]]
    jobs = [(k, v, c, n) for (k, v, c), n in itertools.product(jobs, ("cruise", "punch"))]
    args = []
    for k, v, c, n in jobs:
        w = Path(work) / f"{k}_{v}"
        w.mkdir(parents=True, exist_ok=True)
        args.append((nl, src, w, n, c))
    with ProcessPoolExecutor(int(os.environ.get("JOBS", 4))) as ex:
        print(f"{'path':8s} {'nH':>5s} {'case':6s}", *(f"{s:>9s}" for s in SHOW))
        for (k, v, _, n), (_, r, bad) in zip(jobs, ex.map(detail.one, args)):
            print(f"{k:8s} {v or '':>5} {n:6s}", *(f"{r[s]:9.3g}" for s in SHOW) if r else bad[-1:], flush=True)
