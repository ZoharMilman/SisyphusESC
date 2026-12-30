"""Build the AM32 firmware for a computer, wired to the circuit in channel.c.

Run: python build.py NETLIST.json AM32_CHECKOUT WORK_DIR [phase]
"phase" makes AM32 limit the motor current instead of the battery current.
NETLIST.json is the KiCad netlist as {"components", "nets"}. AM32_CHECKOUT is
https://github.com/am32-firmware/AM32 at commit c2e7fd7; it is copied, never changed.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
MOTOR = "/Motor 1/"
UNIT = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3, "": 1}


def value(comp):
    v = comp["value"].replace("4 x ", "")
    m = re.match(r"([\d.]+)\s*(mohm|ohm|[pnu]F|k|R)?", v)
    n, unit = float(m[1]), m[2] or ""
    return n * (UNIT[unit[0]] if unit in ("pF", "nF", "uF", "mohm", "k") else 1)


def two_terminal(net, a, b, kind):
    """Value of the part of this kind that joins nets a and b in the drawing."""
    refs = lambda n: {(p["ref"], p["pin"]) for p in net["nets"][n]}
    full = lambda n: n if n in net["nets"] else MOTOR + n
    ra, rb = {r for r, _ in refs(full(a))}, {r for r, _ in refs(full(b))}
    hit = [r for r in sorted(ra & rb) if re.match(kind + r"\d", r) and net["components"][r]["value"] != "empty"]
    if not hit:
        sys.exit(f"the drawing has no {kind} between {a} and {b}")
    vals = [value(net["components"][r]) for r in hit]
    return (sum(vals) if kind == "C" else 1 / sum(1 / v for v in vals)), hit


def main(netlist, am32, work, patch=""):
    net = json.loads(Path(netlist).read_text())
    rows = [
        ("R_BEMF_TOP", "PHASE_A", "BEMF_A", "R"), ("R_BEMF_BOT", "BEMF_A", "GND", "R"),
        ("C_BEMF", "BEMF_A", "GND", "C"), ("R_STAR", "BEMF_A", "NEUTRAL", "R"),
        ("R_SHUNT", "+BATT", "VM", "RS"), ("R_ISENSE", "I_RAW", "I_SENSE", "R"),
        ("C_ISENSE", "I_SENSE", "GND", "C"), ("R_VBUS_TOP", "+BATT", "VBUS_SENSE", "R"),
        ("R_VBUS_BOT", "VBUS_SENSE", "GND", "R"), ("C_VBUS", "VBUS_SENSE", "GND", "C"),
        ("R_BOOTSUPPLY", "REG12", "BOOT_SUPPLY", "R"), ("C_BOOT_PRINTED", "BOOT_A", "SH_A", "C"),
        ("R_GATE_PULLDOWN", "GH_A", "SH_A", "R"), ("C_REG12_PRINTED", "REG12", "GND", "C"),
        ("R_TRIP_TOP", "+3V3", "SCREF", "R"), ("R_TRIP_BOT", "SCREF", "GND", "R"),
    ]
    out = ["// written by build.py from the KiCad netlist, do not edit"]
    for name, a, b, kind in rows:
        v, refs = two_terminal(net, a, b, kind)
        # the same places on phases B and C must hold the same value
        for ph in "BC":
            if any(x.endswith("_A") for x in (a, b)):
                w, _ = two_terminal(net, *(re.sub("_A$", "_" + ph, x) for x in (a, b)), kind)
                assert w == v, (name, ph)
        out.append(f"#define {name} {float(v)!r}  // {'+'.join(refs)}")
    out.append("#define INA_GAIN 100.0  // U9 INA186A3")
    work = Path(work)
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(am32, work, ignore=shutil.ignore_patterns(".git", "obj", "tools"))
    sim = work / "Mcu/SITL/sim"
    shutil.copy(here / "channel.c", sim / "motor.c")
    (sim / "board_values.h").write_text("\n".join(out) + "\n")
    # our board's values in the simulator target
    t = work / "Inc/targets.h"
    s = t.read_text()
    a = s.index("#ifdef AM32_SITL_CAN")
    b = s.index("#endif", a)
    blk = s[a:b].replace("#define DEAD_TIME 80", "#define DEAD_TIME 120")
    blk = re.sub(r"#define (MILLIVOLT_PER_AMP|CURRENT_OFFSET) .*\n", "", blk)
    blk += "#define MILLIVOLT_PER_AMP 20\n#define CURRENT_OFFSET 0\n"
    assert "TARGET_VOLTAGE_DIVIDER 110" in blk and "DEAD_TIME 120" in blk
    t.write_text(s[:a] + blk + s[b:])
    # our board's AM32 changes, see phase-current-limit in README.md
    m = work / "Src/main.c"
    s = m.read_text()
    old = "use_current_limit_adjust -= (int16_t)(doPidCalculations(&currentPid, actual_current,"
    assert s.count(old) == 2
    if patch == "phase":
        s = s.replace(old, "use_current_limit_adjust -= (int16_t)(doPidCalculations(&currentPid,\n"
                      "                    actual_current * 2000 / (duty_cycle > 100 ? duty_cycle : 100),", 1)
        m.write_text(s)
    print("\n".join(out))
    r = subprocess.run(["make", "AM32_SITL_CAN"], cwd=work, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout[-1500:] + r.stderr[-4000:])
    print(next((work / "obj").glob("*.elf")))


if __name__ == "__main__":
    main(*sys.argv[1:])
