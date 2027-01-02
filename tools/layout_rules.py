"""Layer stack, net classes and layer rules of the board. Run from the project root: python tools/layout_rules.py

Writes the stack into sisyphus.kicad_pcb, the classes into sisyphus.kicad_pro and the rules into sisyphus.kicad_dru.
Stack: 6 layers, 2 oz on all, from .pcba-workflow/design/emc.md; confirm it in the board maker's order form.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTER, INNER = 0.07, 0.061
DIELECTRIC = [("prepreg", 0.1375), ("core", 0.35), ("prepreg", 0.231), ("core", 0.35), ("prepreg", 0.1375)]
COPPER = ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"]


def stack():
    out = ['\t\t(stackup', '\t\t\t(layer "F.SilkS" (type "Top Silk Screen"))', '\t\t\t(layer "F.Mask" (type "Top Solder Mask") (thickness 0.02))']
    for i, c in enumerate(COPPER):
        out.append(f'\t\t\t(layer "{c}" (type "copper") (thickness {OUTER if i in (0, 5) else INNER}))')
        if i < 5:
            kind, t = DIELECTRIC[i]
            out.append(f'\t\t\t(layer "dielectric {i + 1}" (type "{kind}") (thickness {t}) (material "FR4") (epsilon_r 4.2) (loss_tangent 0.02))')
    return "\n".join(out + ['\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.02))', '\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen"))',
                            '\t\t\t(copper_finish "ENIG")', '\t\t\t(dielectric_constraints no)', '\t\t)']) + "\n"


def board():
    p = ROOT / "sisyphus.kicad_pcb"
    t = p.read_text()
    t = re.sub(r"\t\t\(stackup\n.*?\n\t\t\)\n", "", t, flags=re.S)
    t = t.replace("\t(setup\n", "\t(setup\n" + stack(), 1)
    t = t.replace("(capping no)", "(capping yes)").replace("(filling no)", "(filling yes)")
    for n in ("In1.Cu", "In2.Cu", "In4.Cu"):                 # planes only; In3.Cu also carries gate tracks
        t = t.replace(f'"{n}" signal)', f'"{n}" power)')
    p.write_text(t)


CLASSES = [  # name, clearance, track, nets
    ("Battery", 0.2, 1.0, ["+BATT", "*/VM", "*/PHASE_*"]),
    ("Gate", 0.15, 0.5, ["*/GH_*", "*/GL_*", "*/GHS_*", "*/GLS_*", "*/SH_*"]),
    ("Boot", 0.15, 0.3, ["*/BOOT_?", "*/BOOT_SUPPLY", "*/REG12", "*/DAMP_*"]),
    ("Supply", 0.15, 0.35, ["+3V3", "*/V_HOLD", "*/BUCK_IN", "*/SW"]),
    ("Fine", 0.15, 0.15, ["*/DBG_*"]),
]


def project():
    p = ROOT / "sisyphus.kicad_pro"
    d = json.loads(p.read_text())
    ns = d["net_settings"]
    base = {**next(c for c in ns["classes"] if c["name"] == "Default"), "clearance": 0.15, "track_width": 0.2, "via_diameter": 0.45, "via_drill": 0.3, "wire_width": 6, "bus_width": 12, "line_style": 0}
    ns["classes"] = [base] + [{**base, "name": n, "priority": i, "clearance": c, "track_width": w} for i, (n, c, w, _) in enumerate(CLASSES)]
    ns["netclass_patterns"] = [{"netclass": n, "pattern": x} for n, _, _, nets in CLASSES for x in nets]
    p.write_text(json.dumps(d, indent=2) + "\n")


SENSITIVE = ["*/BEMF_*", "*/NEUTRAL", "*/I_SENSE", "*/I_RAW", "*/INA_?", "*/HSE_8MHZ", "*/VBUS_SENSE", "*/TEMP", "DSHOT*", "CANH", "CANL", "CUR_AVG"]
RULES = f"""(version 1)
# Written by tools/layout_rules.py. The reasons are in .pcba-workflow/design/emc.md.
# Pads of one 4 x 0402 resistor array are 0.15 mm apart by design
(rule "resistor array pads"
	(condition "A.memberOfFootprint('RN*') && B.memberOfFootprint('RN*') && A.Reference == B.Reference")
	(constraint clearance (min 0.15mm)))
(rule "no tracks on the ground layer under the transistors"
	(layer "In1.Cu")
	(constraint disallow track))
(rule "no tracks on the battery layer"
	(layer "In2.Cu")
	(constraint disallow track))
(rule "no tracks on the ground layer under the processors"
	(layer "In4.Cu")
	(constraint disallow track))
(rule "sensitive signals stay off the motor supply layer"
	(layer "In3.Cu")
	(condition "{' || '.join(f"A.NetName == '{n}'" for n in SENSITIVE)}")
	(constraint disallow track))
(rule "battery copper to the screw holes"
	(layer "In2.Cu")
	(condition "A.memberOfFootprint('H*') || B.memberOfFootprint('H*')")
	(constraint hole_clearance (min 0.7mm)))
"""

board()
project()
(ROOT / "sisyphus.kicad_dru").write_text(RULES)
