"""Write .pcba-workflow/layout-budget.json: the most inductance each current path of the layout may add.

Run from the project root: python docs/design/motor-sim/budget.py DESIGN_SHA256
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SWEEP = "docs/design/motor-sim/results/layout-sweep.txt"


def row(key, path, refs, limit, estimate, set_by, geometry):
    return dict(id=key, path=path, refs=refs, quantity="inductance", unit="nH", max=limit, estimate=estimate, set_by=set_by, source=SWEEP, geometry=geometry)


OUT = "driver OUT pin, -2 V in steady running"
rows = [
    row("LB-1", "edge capacitor, both transistors and back, transistor package included", ["C1", "C13", "Q1", "C2", "C14", "Q2", "C3", "C15", "Q3"], 0.7, 0.6, OUT,
        "C1 and C13 on the bridge side within 2 mm, pads facing VIN and PGND, ground return on the next layer directly below"),
    row("LB-2", "shared part of the transistor output and the driver's sense tap", ["Q1", "Q2", "Q3", "U5"], 0.1, 0.1, OUT,
        "OUT tapped at the SH pin only, never from the motor pad or the output copper"),
    row("LB-3", "mounting of each edge capacitor", ["C1", "C13", "C2", "C14", "C3", "C15"], 1.0, 0.5, "ringing of the bridge supply", "two vias per ground pad, no track between pad and copper area"),
    row("LB-4", "shunt with its pads and vias", ["RS1"], 3.0, 2.0, "bridge supply and current reading", "+BATT and VM areas meet the shunt over its full width"),
    row("LB-5", "capacitor bank to the bridges", ["J16", "RS1", "Q1"], 20.0, 20.0, "supply peak 32 V in a sudden throttle (29 V at 20 nH)", "links to the bank 10 mm or less (docs/design/battery-end), then +BATT and ground on neighbouring layers all the way"),
    row("LB-6", "driver to gate and back", ["U5", "R1", "Q1", "Q2", "Q3"], 6.0, 3.0, "low gate lifted, both transistors on", "6 nH: up to 15 mm at 0.3 mm wide, up to 22 mm at 0.5 mm wide, on L1 or L6, one layer change; GH beside its SH return, GL over unbroken ground 0.14 mm away"),
]
out = dict(design_sha256=sys.argv[1], files={p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in (SWEEP, "docs/design/motor-sim/sweep.py", "docs/design/motor-sim/spice.py")},
           note="Motor 1. The same limits hold for the matching parts of motors 2 to 4.", budgets=rows)
(ROOT / ".pcba-workflow/layout-budget.json").write_text(json.dumps(out, indent=1) + "\n")
