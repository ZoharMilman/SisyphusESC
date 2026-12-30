"""Run AM32 against the board model for a list of cases and print a table.

Run: python cases.py AM32_WORK_DIR OUT_DIR [case ...]
"""
import csv
import json
import os
import queue
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from math import pi
from pathlib import Path

# Assumed motor: none is chosen yet. About 15000 rpm under load on a full 6S
# battery, 14 magnets, 45 A in the motor wires at full throttle.
SLOW = dict(kv=900, poles=14, resistance=0.030, inductance=15e-6, mutual_inductance=0.0, inertia=1.0e-4,
            damping=1e-6, static_friction=0.004, load_k_omega2=3.2e-7)
# A faster motor, to stress timing: about 27000 rpm.
FAST = dict(kv=1300, poles=14, resistance=0.027, inductance=9e-6, mutual_inductance=0.0, inertia=3.4e-5,
            damping=1e-6, static_friction=0.003, load_k_omega2=7.5e-8)
# A light racing motor (ESCSim's calibrated 6S 6-inch model): fastest current changes, 27000 rpm.
SMALL = dict(kv=1750, poles=14, resistance=0.025, inductance=8e-6, mutual_inductance=0.0, inertia=1.2e-5,
             damping=5e-7, static_friction=0.002, load_k_omega2=3e-8)
FULL6, EMPTY4 = 25.2, 12.0
ARM = [(2.0, 0.0)]                       # AM32 arms after 1 s of zero throttle


def at(level, ramp=0.5, start=2.0):
    return ARM + [(start + 0.01, 0.08), (start + 0.4, 0.08), (start + 0.4 + ramp, level)]


CASES = {
    # name: (motor, battery, throttle points, extra values, end)
    "start_6s": (SLOW, FULL6, at(0.10), {}, 3.2),
    "cruise_6s": (SLOW, FULL6, at(0.62), {}, 3.8),
    "full_6s": (SLOW, FULL6, at(1.0), {}, 4.5),
    "burst_6s": (SLOW, FULL6, at(0.62) + [(3.5, 0.62), (3.52, 1.0), (4.3, 1.0), (4.32, 0.62)], dict(copies=4), 4.8),
    "full_4s_low": (SLOW, EMPTY4, at(1.0), {}, 4.5),
    "fast_6s": (FAST, FULL6, at(1.0), {}, 4.5),
    "fast_4s_low": (FAST, EMPTY4, at(1.0), {}, 4.5),
    "punch_6s": (SLOW, FULL6, at(0.10) + [(3.5, 0.10), (3.501, 1.0), (4.2, 1.0), (4.201, 0.10), (4.8, 0.10), (4.801, 1.0)], {}, 5.5),
    "small_punch_6s": (SMALL, FULL6, at(0.10) + [(3.2, 0.10), (3.201, 1.0)], {}, 3.8),
    "std_punch_6s": (SMALL, FULL6, at(0.10) + [(3.2, 0.10), (3.201, 1.0)], dict(settings=0), 3.8),
    # trips at 179 A, the lowest level of a hot, sensitive driver
    "punch_early_trip": (SLOW, FULL6, at(0.10) + [(3.5, 0.10), (3.501, 1.0)], dict(vth_trip=0.247), 4.0),
    "small_punch_early_trip": (SMALL, FULL6, at(0.10) + [(3.2, 0.10), (3.201, 1.0)], dict(vth_trip=0.247), 3.6),
    "stuck_6s": (SLOW, FULL6, at(0.62), dict(stuck_t=3.5), 5.0),
    "blocked_start_6s": (SLOW, FULL6, at(0.65), dict(stuck_t=0.0), 4.5),
    "lost_6s": (SLOW, FULL6, at(0.65), dict(lost_t=3.5), 4.5),
    "short_ab_6s": (SLOW, FULL6, at(0.65), dict(short_t=3.5), 4.5),
    "short_gnd_6s": (SLOW, FULL6, at(0.65), dict(short_t=3.5, short_kind=1), 4.5),
    # short recordings of the gate pattern for spice.py
    "trace_cruise": (SLOW, FULL6, at(0.62), dict(trace_t0=3.4, trace_t1=3.4004), 3.401),
    "trace_full": (SLOW, FULL6, at(1.0), dict(trace_t0=3.6, trace_t1=3.6004), 3.601),
    "trace_punch": (SLOW, FULL6, at(0.10) + [(3.0, 0.10), (3.001, 1.0)], dict(trace_t0=3.03, trace_t1=3.0304, settings=0), 3.031),
    "trace_wake": (SLOW, FULL6, at(0.10), dict(trace_wake=0.003), 2.0),
    "trace_wake_4s": (SLOW, EMPTY4, at(0.10), dict(trace_wake=0.003), 2.0),
    "trace_4s": (SLOW, EMPTY4, at(1.0), dict(trace_t0=3.6, trace_t1=3.6004), 3.601),
}
# simulated CAN buses 0 to 9 exist: give a second batch running at the same time SLOT0=4
SLOT0 = int(os.environ.get("SLOT0", 0))
DT = 100                                 # ns per circuit step


# Settings for this board, found with these runs. b5: throttle slew 9 = 0.9 % per ms, b14: demagnetisation
# protection 3 (AM32 ships with it off), b44: current limit in 2 A steps, on the motor current with build.py "phase"
BOARD = dict(b5=9, b14=3, b44=24)


def eeprom(motor, **change):
    """AM32 settings as its configurator would store them for this board."""
    d = bytearray(b"\xff" * 192)
    d[:48] = bytes.fromhex("01030101 23a00400 0a640032 02000031 20000000 0101011a 1864370e 00000500"
                           "80808032 00320000 0f0a0a8d 66060100")
    d[20] = 1                            # complementary PWM
    d[21] = 2                            # PWM frequency follows speed
    d[22] = 1                            # stuck rotor protection
    d[26] = round((motor["kv"] - 20) / 40)
    d[27] = motor["poles"]
    d[30] = 5
    d[44] = 0                            # current limit in 2 A steps, 0 = off
    d[46] = 1                            # DShot
    for k, v in change.items():
        d[int(k[1:])] = v
    return bytes(d)


FREE = queue.SimpleQueue()               # each running case needs a throttle port and a CAN bus of its own
for _k in range(4):
    FREE.put(SLOT0 + _k)


def run(work, out, name, case, slot=None, dt=DT, ee=None):
    slot = FREE.get()
    try:
        return run_in(slot, work, out, name, case, dt, ee)
    finally:
        FREE.put(slot)


def run_in(slot, work, out, name, case, dt, ee):
    motor, volts, thr, extra, end = case
    extra = dict(extra)
    if extra.pop("settings", 1):
        ee = {**BOARD, **(ee or {})}         # settings=0: AM32 as delivered
    d = Path(out) / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "case.txt").write_text("\n".join([f"throttle {t} {v}" for t, v in thr] +
                                          [f"ocv {volts}", f"t_end {end}"] + [f"{k} {v}" for k, v in extra.items()]) + "\n")
    cfg = {"motor": motor, "battery": {"voltage": volts, "resistance": 0.02},
           "esc": {"rds_on": 0.001, "diode_vf": 0.7, "commutation_transfer": 0, "temperature_c": 40},
           "sim": {"physics_dt_ns": dt, "watchdog_enabled": True}}
    (d / "sim.json").write_text(json.dumps(cfg, indent=1))
    (d / "eeprom.bin").write_bytes(eeprom(motor, **(ee or {})))
    elf = next((Path(work) / "obj").glob("*.elf")).resolve()
    cmd = [str(elf), "--config", "sim.json", "--eeprom", "eeprom.bin", "--speedup", "0", "--exit-on-reset",
           "--input-port", str(21000 + slot), "--state-port", "0", "--can-uri", f"mcast:{slot}", "--input-type", "1"]
    env = dict(os.environ, CHANNEL_CASE="case.txt", CHANNEL_OUT=".")
    with open(d / "run.log", "w") as f:
        try:
            subprocess.run(cmd, cwd=d, env=env, stderr=f, stdout=f, timeout=280)
        except subprocess.TimeoutExpired:
            print(name, "stopped after 280 s of computing")
    return d


def rows(d):
    return [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open(Path(d) / "stat.csv")) if r["ripple_rms"]]


def summary(d):
    r = rows(d)
    if not r:
        return "no data"
    last = r[-200:]
    m = lambda k: sum(x[k] for x in last) / len(last)
    run_ = [x for x in r if x["running"]]
    lo = lambda k: min((x[k] for x in run_ if x[k] < 98), default=0)
    hi = lambda k: max((x[k] for x in run_), default=0)
    return (f"{m('rpm'):7.0f} {m('duty'):5.2f} {m('ibus'):6.1f} {(m('iarms')**2/3+m('ibrms')**2/3+m('icrms')**2/3)**.5*1.2247:6.1f} {hi('ipk'):6.0f}"
            f" {lo('vbmin'):6.2f} {hi('vbmax'):6.2f} {lo('bootmin'):6.2f} {lo('reg12min'):6.2f} {m('loss'):6.1f} {m('ripple_rms'):5.1f}"
            f" {m('am32_current')/100:6.1f} {m('am32_volts')/100:6.2f} {int(r[-1]['desync']):3d} {int(hi('uvboot'))} {int(hi('uvreg'))} {int(sum(x['shoot'] for x in r)):6d}")


HEAD = (f"{'case':17s} {'rpm':>7s} {'duty':>5s} {'Ibat':>6s} {'Imot':>6s} {'Ipk':>6s} {'Vmin':>6s} {'Vmax':>6s} {'boot':>6s} {'reg12':>6s}"
        f" {'W':>6s} {'ripA':>5s} {'AM32A':>6s} {'AM32V':>6s} dsy b r  both-on")

if __name__ == "__main__":
    work, out, *names = sys.argv[1:]
    names = names or list(CASES)
    with ThreadPoolExecutor(int(os.environ.get("JOBS", 2))) as ex:
        print(HEAD)
        for n, d in zip(names, ex.map(lambda a: run(work, out, a[1], CASES[a[1]], a[0]), enumerate(names))):
            print(f"{n:17s}", summary(d), flush=True)
