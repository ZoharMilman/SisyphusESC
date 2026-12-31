"""Write .pcba-workflow/circuit-sim.json from the runs in results/: is the circuit right, without any layout guess?

Run from the project root: python docs/design/motor-sim/evidence.py DESIGN_SHA256
(`pcbp check circuit-sim` prints the value of the current schematic).
"""
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
names, table = None, {}
for line in (HERE / "results/am32-runs.txt").read_text().splitlines():
    f = line.split()
    if f and f[0] == "case":
        names = f[1:]
    elif f:
        table[f[0]] = dict(zip(names, f[1:]))
detail, cur = {}, None
for line in (HERE / "results/circuit-runs.txt").read_text().splitlines():
    if line.startswith("=="):
        cur = detail.setdefault(line.split()[1], {})
    elif m := re.match(r"\s+(\w+)\s+(-?[\d.]+(?:e[+-]?\d+)?)$", line):
        cur[m[1]] = float(m[2])
events, cur = {}, None
for line in (HERE / "results/am32-events.txt").read_text().splitlines():
    if line.startswith("=="):
        cur = events.setdefault(line.split()[1], [])
    else:
        t, what = line.split(" ", 1)
        cur.append((float(t), what))


boot = {f[0]: float(f[1]) for f in map(str.split, (HERE / "results/am32-bootstrap.txt").read_text().splitlines()[1:])}


def off(case, start):
    """Seconds from the fault, or from the first motor start, until AM32 switches off."""
    if start is None:
        start = next(t for t, w in events[case] if w == "AM32: running 1")
    return round(next(t for t, w in events[case] if t > start and w in ("AM32: running 0", "AM32: armed 0")) - start, 3)


def am(case, key, what, unit, source, **limits):
    return dict(quantity=what, value=float(table[case][key]), unit=unit, limit_source=source, **limits)


def ckt(case, key, what, unit, source, **limits):
    return dict(quantity=what, value=round(detail[case][key], 3), unit=unit, limit_source=source, **limits)


TRIP = "earliest trip of a hot, sensitive driver, motor-drive.md"
BUS = "SAFE-5: 80 % of the transistors' 40 V"
CASES = []


def add(key, kind, firmware, *results):
    CASES.append(dict(id=key, kind=kind, firmware=firmware, results=list(results)))


for c in ("start_6s", "cruise_6s", "full_6s", "burst_6s", "full_4s_low", "fast_6s", "fast_4s_low"):
    add(c, "running", True, am(c, "Ipk", "peak phase current", "A", TRIP, max=160), am(c, "Vmax", "supply peak", "V", BUS, max=32),
        dict(quantity="lowest bootstrap voltage once running", value=boot[c], unit="V", limit_source="motor-drive.md: 6 V or more", min=6),
        am(c, "both-on", "both transistors on", "steps", "never", max=0))
for c in ("punch_6s", "small_punch_6s", "punch_early_trip", "small_punch_early_trip"):
    add(c, "transition", True, am(c, "Ipk", "peak phase current", "A", TRIP, max=160), am(c, "Vmax", "supply peak", "V", BUS, max=32),
        am(c, "both-on", "both transistors on", "steps", "never", max=0))
for c in ("cruise", "full", "punch", "low_battery", "cruise_weak", "cruise_strong", "punch_weak", "punch_strong", "low_battery_weak"):
    add("circuit_" + c, "corner" if c.endswith(("weak", "strong")) else "transition" if c == "punch" else "running", False,
        ckt(c, "in_low_max", "driver input held low", "V", "STDRIVE101 input low 0.8 V", max=0.8),
        ckt(c, "in_high_min", "driver input held high", "V", "STDRIVE101 input high 2.0 V", min=2.0),
        ckt(c, "hs_on_min", "high gate while on", "V", "motor-drive.md: 6 V or more", min=6),
        ckt(c, "out_min", "driver OUT pin", "V", "STDRIVE101 absolute minimum -2 V", min=-2),
        ckt(c, "reg_min", "gate supply", "V", "STDRIVE101 lockout 5.5 V", min=5.5))
off_by = "SAFE-2: off after 0.5 s without a command, 0.1 s allowed for the timer"
add("lost_6s", "fault", True, dict(quantity="outputs off after signal loss", value=off("lost_6s", 3.5), max=0.6, unit="s", limit_source=off_by))
for c, t, what in (("stuck_6s", 3.5, "off after the motor is blocked"), ("blocked_start_6s", None, "off after a blocked start")):
    add(c, "fault", True, dict(quantity=what, value=off(c, t), max=1.0, unit="s", limit_source="SAFE-7, chosen: 1 s"))
for c in ("short_wires", "short_wires_slow_cold", "short_pads", "short_ground"):
    add("circuit_" + c, "corner" if "cold" in c else "fault", False,
        ckt(c, "trip_us", "driver switches off after the short", "us", "chosen: 50 us, before the capacitor bank is empty", max=50))
files = [p for p in sorted(HERE.rglob("*")) if p.suffix in (".py", ".c", ".txt") and "__pycache__" not in p.parts]
out = dict(design_sha256=sys.argv[1], method="AM32 on a circuit model of motor 1, then its gate pattern through the netlist in ngspice, no board inductance",
           layout_estimates=False, firmware=dict(name="AM32, SITL target with this board's values and a motor current limit", commit="c2e7fd7"),
           assumptions=["No motor is chosen: 900 KV and 1300 KV with 14 magnets, and a 1750 KV racing model",
                        "Battery 20 mohm and 0.5 uH including its leads", "Transistor and driver are behaviour models fitted to datasheet values",
                        "Motor 1 only: the drawing script makes the other three the same",
                        "AM32 with demagnetisation protection 3 and throttle slew 0.9 % per ms; as delivered it falls out of step (README)",
                        "NOT judged: a hard short passes 850 to 1730 A, over the transistor's 400 A pulse rating. Survival needs the prototype test (SAFE-6)"],
           files={p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}, cases=CASES)
(ROOT / ".pcba-workflow/circuit-sim.json").write_text(json.dumps(out, indent=1) + "\n")
