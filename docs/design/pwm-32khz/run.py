"""AM32 at a fixed 32 kHz against the setting that follows the speed (up to about 47 kHz).

Run: python run.py AM32_WORK_DIR OUT_DIR   (work directory from ../motor-sim/build.py, with its "phase" option)
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motor-sim"))
import cases as C

# Part throttle on the faster motors: the fewest PWM periods per step while the transistors still switch.
C.CASES["fast_part"] = (C.FAST, C.FULL6, C.at(0.85), {}, 3.4)
C.CASES["small_part"] = (C.SMALL, C.FULL6, C.at(0.85), {}, 3.4)
work, out = sys.argv[1:3]
names = ["cruise_6s", "full_6s", "burst_6s", "fast_6s", "small_punch_6s", "full_4s_low", "fast_part", "small_part"]
jobs = [(n, s) for n in (sys.argv[3:] or names) for s in ("auto", "32")]


def one(job):
    n, s = job
    return job, C.run(work, Path(out) / s, n, C.CASES[n], ee=dict(b21=0, b24=32) if s == "32" else {})


print("     " + C.HEAD[17:])
with ThreadPoolExecutor(2) as p:
    for (n, s), d in p.map(one, jobs):
        print(f"{s:5s}{C.summary(d)}  {n}", flush=True)
