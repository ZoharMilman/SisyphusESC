"""Start-up simulation of the 3.3 V supply: battery lead, capacitor bank, input diode, LMR36506, loads.

Run:  uv run --project <pcb-pipeline> python docs/design/power/supply-sim/corners.py [--write]
--write also writes .pcba-workflow/rail-sim.json for the 12 V corner with the current schematic hashes.

The converter is an averaged model, not TI's transistor model: a current source whose size is set by the
voltage error, held between zero and the chip's current limit. It shows start-up time and order, the current limit
and the ride-through. It cannot show loop stability, true overshoot, load-step dip or ripple: measure those.
From the datasheet (SNVSBB6): soft start 1.95/2.58/3.2 ms, turn-on delay about 1 ms, input threshold 3.5 V typical,
upper switch limit 0.87 to 1.11 A, reference 0.985 to 1.01 V.
Assumed: control bandwidth 50 kHz with its zero at 5 kHz, 78 % efficiency, battery lead 0.5 uH and 20 mohm.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SHEET = "/Battery input and 3.3 V supply/"
STEP, STOP, DELAY = 1e-6, 12e-3, 1e-3
RIPPLE = 0.19          # A peak to peak at 25.2 V, power-design.md
DIVIDER = 1 + 100 / 43.2


def models(vbat, vref, tss, ilim, load, cout, dip=False):
    """Three groups of SPICE lines: battery, regulator input, 3.3 V."""
    c = cout * 1e-6
    gm = 2 * math.pi * 50e3 * c              # A per V of output error
    wz = 2 * math.pi * 5e3
    imax = ilim - RIPPLE / 2                 # average current at the peak limit
    vset = vref * DIVIDER
    batt = [f"Vbat emf 0 PWL(0 0 100u 0 110u {vbat})", "Lbat emf lb 0.5u", "Rbat lb batt 20m",
            "Cbank batt cb 2256u", "Rbank cb 0 3m", "Ccer batt cc 30u", "Rcer cc 0 2m"]
    if dip:                                  # a motor stage shorts the bus for 7 us
        batt += ["Vdip dipc 0 PWL(0 0 8m 0 8.0001m 1 8.007m 1 8.0071m 0)",
                 "Bdip batt 0 I=v(dipc)*v(batt)/2m"]
    buckin = ["Dser batt hold dsk", ".model dsk D(IS=2u N=1.05 RS=0.08 CJO=60p)", "Rser hold buckin 2.2",
              "Cin buckin ci 5u", "Rcin ci 0 5m"]
    v33 = [
        # soft start: a ramp that begins when the input passes 3.5 V, delay included, at tss for 90 %
        "Bss 0 ss I=(v(buckin)>3.5) ? 1u : 0", f"Css ss 0 {1e-6 * (tss / 0.9):.6g}", "Rss ss 0 1e9",
        f"Bref ref 0 V={vset:.5f}*min(1,max(0,v(ss)-{DELAY / (tss / 0.9):.6g}))",
        # error, integral part, limited current
        f"Bint 0 int I=1u*(v(ref)-v(out))*((v(int)<{imax / gm:.6g}) || (v(ref)<v(out)) ? 1 : 0)", f"Cint int 0 {1e-6 / wz:.6g}", "Rint int 0 1e9",
        f"Bcmd cmd 0 V=min({imax:.4g},max(0,{gm:.5g}*((v(ref)-v(out))+v(int))))",
        "Bl 0 out I=v(cmd)*((v(buckin)>3.0) ? 1 : 0)",
        "Bin buckin 0 I=v(cmd)*v(out)/(0.78*max(3,v(buckin)))",
        f"Cout out co {c:.5g}", "Rdiv out 0 143.2k", "Rcout co 0 3m",
        # loads start at 1.7 V; at 6 ms all four CAN chips drive into a shorted bus for 6 us
        f"Bload out 0 I={load}*min(1,max(0,(v(out)-1.7)/0.2))",
        f"Ierr out 0 PWL(0 0 6m 0 6.0001m {max(0.75 - load, 0):.3g} 6.0061m {max(0.75 - load, 0):.3g} 6.0062m 0)"]
    return batt, buckin, v33


CORNERS = {
    "12 V battery, low reference, slow start, weak limit, 0.39 A": dict(vbat=12.0, vref=0.985, tss=3.2e-3, ilim=0.87, load=0.39, cout=38),
    "25.2 V battery, high reference, fast start, strong limit, 0.05 A": dict(vbat=25.2, vref=1.01, tss=1.95e-3, ilim=1.11, load=0.05, cout=60),
    "12 V battery, bus shorted for 7 us at 8 ms, 0.39 A": dict(vbat=12.0, vref=0.985, tss=3.2e-3, ilim=0.87, load=0.39, cout=38, dip=True),
}


def config():
    batt, buckin, v33 = models(**next(iter(CORNERS.values())))
    sheets = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(ROOT.glob("*.kicad_sch"))}
    src = "docs/design/power/supply-sim/corners.py: averaged model from the LMR36506 datasheet SNVSBB6 start-up table; bandwidth, efficiency and lead are assumed"
    return {"schematics": sheets, "step_s": STEP, "stop_s": STOP, "rails": [
        {"net": "+BATT", "node": "batt", "regulated": False, "source": "PWR-1 lowest battery 12 V behind 0.5 uH and 20 mohm, bank 6 x 470 uF minus 20 %",
         "model": batt, "min_V": 11.5, "max_V": 32.0, "by_s": 0.002, "after": [], "enable": None},
        {"net": SHEET + "BUCK_IN", "node": "buckin", "regulated": False, "source": "D1 DS16W, R127 2.2 ohm, C53 10 uF with DC bias loss (power-design.md section 3)",
         "model": buckin, "min_V": 10.5, "max_V": 32.0, "by_s": 0.002, "after": [], "enable": None},
        {"net": "+3V3", "node": "out", "regulated": True, "source": src, "model": v33, "min_V": 3.135, "max_V": 3.465, "by_s": 0.006,
         "after": [], "enable": {"net": SHEET + "BUCK_IN", "node": "buckin", "threshold_V": 3.5}}]}


def main():
    from pcbp.checks import simulation
    from pcbp.result import Result
    if "--write" in sys.argv:
        (ROOT / ".pcba-workflow/rail-sim.json").write_text(json.dumps(config(), indent=1) + "\n")
    for name, kw in CORNERS.items():
        for step in (STEP, STEP / 2):
            rows = simulation.transient([x for g in models(**kw) for x in g], step, STOP, ["batt", "buckin", "out"], Result("corner"))
            late = [r for r in rows if r[0] >= 5.8e-3]
            up = next((r[0] for r in rows if r[3] >= 3.135), None)
            print(f"{name} | step {step * 1e6:g} us | battery peak {max(r[1] for r in rows):.2f} V | 3.3 V good at {up * 1e3 if up else float('nan'):.2f} ms, "
                  f"peak {max(r[3] for r in rows):.3f} V, lowest after 5.8 ms {min(r[3] for r in late):.3f} V, end {rows[-1][3]:.3f} V | chip input lowest {min(r[2] for r in late):.2f} V")


if __name__ == "__main__":
    main()
