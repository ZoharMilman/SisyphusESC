"""Draws the whole Sisyphus schematic: the root sheet, one sheet per motor, power and connectors.

All four motor sheets come from the same function, so a change is made once and lands on all four.
Every pin gets a short wire and a net name. Run it through `pcbp edit apply tools/draw_schematic.py`.
Reads .pcba-workflow/sourcing-lock.csv for value, maker, part number and footprint.
"""
import csv
import os
import re
import uuid
from pathlib import Path

ROOT = Path(os.environ.get("PCBP_PROJECT", Path(__file__).resolve().parent.parent))
SYMS = Path(os.environ.get("KICAD10_SYMBOL_DIR", r"C:\Program Files\KiCad\10.0\share\kicad\symbols"))
NS = uuid.UUID("5fa4c99b-7e38-4fb0-b17a-1e375e21dcfa")
uid = lambda *a: str(uuid.uuid5(NS, "/".join(map(str, a))))
q = lambda s: '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
n_ = lambda v: ("%.4f" % v).rstrip("0").rstrip(".") if v else "0"
TOK = re.compile(r'"(?:\\.|[^"\\])*"|[()]')


def block(text, start):
    depth = 0
    for m in TOK.finditer(text, start):
        if m[0] in "()":
            depth += 1 if m[0] == "(" else -1
            if not depth:
                return text[start:m.end()]
    raise ValueError("unbalanced")


def library(lib_id, cache={}):
    """(symbol text renamed to lib_id, {pin number: (x, y, angle)})"""
    if lib_id not in cache:
        lib, name = lib_id.split(":")
        path = ROOT / "sisyphus.kicad_sym" if lib == "sisyphus" else SYMS / f"{lib}.kicad_symdir" / f"{name}.kicad_sym"
        if not path.is_file():
            path = SYMS / f"{lib}.kicad_sym"
        text = path.read_text(encoding="utf-8")
        b = block(text, text.index(f"(symbol {q(name)}"))
        pins = {}
        for m in re.finditer(r"\(pin \w+ \w+", b):
            p = block(b, m.start())
            x, y, a = re.search(r"\(at ([-\d.]+) ([-\d.]+) (\d+)\)", p).groups()
            pins[re.search(r'\(number "([^"]*)"', p)[1]] = (float(x), float(y), int(a))
        cache[lib_id] = b.replace(f"(symbol {q(name)}", f"(symbol {q(lib_id)}", 1), pins
    return cache[lib_id]


LOCK = {}
with open(ROOT / ".pcba-workflow" / "sourcing-lock.csv", encoding="utf-8-sig", newline="") as f:
    for row in csv.DictReader(f):
        for r in row["refs"].split(","):
            LOCK[r.strip()] = row

SYMBOL = {"R": "Device:R", "C": "Device:C", "RN": "Device:R_Pack04", "RT": "Device:Thermistor_NTC", "F": "Device:Fuse", "L": "Device:L",
          "RS": "Device:R", "D": "Device:D_Schottky"}
OWN = {"C529356", "C2969847", "C22445415", "C2870127", "C2683056", "C2901607", "C138714", "C160407", "C189895", "C2683602"}
POWER = {"GND": "power:GND", "+3V3": "power:+3V3", "+BATT": "power:+BATT"}
GLOBAL = re.compile(r"(DSHOT|TLM|SWDIO|SWCLK|NRST)\d|CANH|CANL|CUR_AVG")
used = set()
STUB = 2.54
K = 1.4                                   # positions below are written for A3 and stretched onto A2
grid = lambda v: round(v / 1.27) * 1.27


class Sheet:
    def __init__(self, file, title, page):
        self.file, self.title, self.page, self.out, self.libs, self.k = file, title, page, [], {}, 0
        self.id = uid(file)
        self.path = f"/{NS}" + ("" if page == 1 else f"/{uid('sheet', file)}")

    def u(self, *a):
        self.k += 1
        return uid(self.file, self.k, *a)

    def symbol(self, ref, lib_id, value, x, y, angle=0, footprint="", fields=(), dnp=False, bom=True, pos=None, hide=False, side=None):
        text, pins = library(lib_id)
        self.libs[lib_id] = text
        ys = [p[1] for p in pins.values()] or [0]
        small = len(pins) <= 3
        ry, vy = (y - 1.27, y + 1.27) if small else (y - max(ys) - 6.5, y - max(ys) - 4)
        rx = x + 2.54 if small else x
        fa = 0
        if side:                                    # a power symbol: its value is the visible net name
            rx, vy, fa = x + {"left": -3.4, "right": 3.4}.get(side, 0), y + {"up": -4.6, "down": 4.6}.get(side, 0), 90 if angle in (90, 270) else 0
        elif "R_Pack" in lib_id:
            rx, ry, vy, small = x + 8, y - 1.27, y + 1.27, True
        elif not small and any(p_[2] == 270 for p_ in pins.values()):
            ry, vy = ry - 7, vy - 7
        prop = lambda name, v, px, py, h, just="": (f'(property {q(name)} {q(v)} (at {n_(px)} {n_(py)} {fa}) {"(hide yes) " if h else ""}'
                                                   f'(effects (font (size 1.27 1.27)){just}))')
        left = {"left": " (justify right)", "right": " (justify left)", "up": "", "down": ""}[{"left": "right", "right": "left"}.get(side, side) if angle == 90 else side] if side else " (justify left)" if small else ""
        p = [prop("Reference", ref, rx, ry, hide, left), prop("Value", value, rx, vy, ref.startswith("#FLG") or (hide and not lib_id.startswith("power:")), left),
             prop("Footprint", footprint, x, y, True), prop("Datasheet", "", x, y, True), prop("Description", "", x, y, True)]
        p += [prop(k, v, x, y, True) for k, v in fields]
        yn = lambda b: "yes" if b else "no"
        self.out.append(f'(symbol (lib_id {q(lib_id)}) (at {n_(x)} {n_(y)} {angle}) (unit 1) (exclude_from_sim no) (in_bom {yn(bom)}) (on_board yes) '
                        f'(in_pos_files {yn(bom if pos is None else pos)}) (dnp {yn(dnp)}) (uuid {q(uid(self.file, ref))}) ' + " ".join(p) + " "
                        + " ".join(f"(pin {q(k)} (uuid {q(uid(self.file, ref, k))}))" for k in pins)
                        + f' (instances (project "sisyphus" (path {q(self.path)} (reference {q(ref)}) (unit 1)))))')
        return pins

    def wire(self, a, b):
        self.out.append(f'(wire (pts (xy {n_(a[0])} {n_(a[1])}) (xy {n_(b[0])} {n_(b[1])})) (stroke (width 0) (type default)) (uuid {q(self.u("w"))}))')

    def dot(self, p):
        self.out.append(f'(junction (at {n_(p[0])} {n_(p[1])}) (diameter 0) (color 0 0 0 0) (uuid {q(self.u("j"))}))')

    def net(self, name, at, side):
        """A net name or power symbol at a wire end. side: the direction away from the part."""
        x, y = at
        if name in POWER:
            self.pwr = getattr(self, "pwr", 0) + 1
            turn = {"GND": {"down": 0, "right": 90, "up": 180, "left": 270}}.get(name, {"up": 0, "left": 90, "down": 180, "right": 270})[side]
            self.symbol(f"#PWR{self.page}{self.pwr:03d}", POWER[name], name, x, y, turn, bom=False, hide=True, side=side)
            return
        turn, just = {"right": (0, "left"), "left": (180, "right"), "up": (90, "left"), "down": (270, "right")}[side]
        if GLOBAL.fullmatch(name):
            self.out.append(f'(global_label {q(name)} (shape bidirectional) (at {n_(x)} {n_(y)} {turn}) (effects (font (size 1.27 1.27)) (justify {just})) '
                            f'(uuid {q(self.u("l"))}) (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {n_(x)} {n_(y)} 0) (hide yes) (effects (font (size 1.27 1.27)))))')
        else:
            self.out.append(f'(label {q(name)} (at {n_(x)} {n_(y)} {turn}) (effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid {q(self.u("l"))}))')

    def part(self, ref, x, y, nets, lib_id=None, value=None, footprint=None, fitted=True, bom=True):
        """nets: {pin: name}; None = deliberately not connected. Every pin must be named."""
        assert ref not in used, ref
        used.add(ref)
        fields = ()
        if fitted and bom:
            row = LOCK[ref]
            kind = re.match(r"[A-Z]+", ref)[0]
            footprint = row["footprint"]
            if lib_id is None:
                name = next((n for n in (row["mpn"], row["mpn"].split("(")[0]) if row["lcsc"] in OWN), None)
                lib_id = f"sisyphus:{row['mpn']}" if name else SYMBOL[kind]
            value = value or (row["mpn"] if kind in ("U", "Q", "Y", "D", "J", "L") else row["value"].split(",")[0].replace(" 1 %", ""))
            fields = (("Manufacturer", row["manufacturer"]), ("MPN", row["mpn"]), ("LCSC", row["lcsc"]))
        lib_id = lib_id or SYMBOL[re.match(r"[A-Z]+", ref)[0]]
        x, y = grid(x * K), grid(y * K)
        pins = self.symbol(ref, lib_id, value, x, y, 0, footprint, fields, dnp=not fitted, bom=bom and fitted)
        assert set(map(str, nets)) == set(pins), (ref, set(pins) ^ set(map(str, nets)))
        nets = {str(k): v for k, v in nets.items()}
        sides = {}
        for num, (px, py, a) in pins.items():
            side = {0: "left", 180: "right", 90: "down", 270: "up"}[a]
            sides.setdefault(side, []).append((x + px, y - py, nets[num]))
        for side, ends in sides.items():
            dx, dy = {"left": (-STUB, 0), "right": (STUB, 0), "up": (0, -STUB), "down": (0, STUB)}[side]
            flat = side in ("up", "down")
            ends.sort(key=lambda e: e[0] if flat else e[1])
            i = 0
            while i < len(ends):
                j = i
                while j + 1 < len(ends) and ends[j + 1][2] == ends[i][2] is not None and abs(ends[j + 1][0] - ends[j][0]) + abs(ends[j + 1][1] - ends[j][1]) < 2.6:
                    j += 1
                run = ends[i:j + 1]
                if run[0][2] is None:
                    self.out.append(f'(no_connect (at {n_(run[0][0])} {n_(run[0][1])}) (uuid {q(self.u("nc"))}))')
                    i += 1
                    continue
                tips = [(e[0] + dx, e[1] + dy) for e in run]
                for e, t in zip(run, tips):
                    self.wire(e[:2], t)
                for a_, b_ in zip(tips, tips[1:]):
                    self.wire(a_, b_)
                for t in tips[1:-1]:
                    self.dot(t)
                mid = tips[len(tips) // 2]
                if len(tips) > 1:
                    far = (mid[0] + dx, mid[1] + dy)
                    self.wire(mid, far)
                    if mid in (tips[0], tips[-1]) or len(tips) == 2:
                        self.dot(mid)
                    mid = far
                self.net(run[0][2], mid, side)
                i = j + 1

    def flag(self, name, x, y):
        x, y = grid(x * K), grid(y * K)
        self.fl = getattr(self, "fl", 0) + 1
        self.symbol(f"#FLG{self.page}{self.fl:02d}", "power:PWR_FLAG", "PWR_FLAG", x, y, bom=False, hide=True)
        self.wire((x, y), (x + 5.08, y))
        self.net(name, (x + 5.08, y), "right")

    def text(self, s, x, y, size=1.8):
        x, y = x * K, y * K
        self.out.append(f'(text {q(s)} (exclude_from_sim no) (at {n_(x)} {n_(y)} 0) (effects (font (size {size} {size})) (justify left top)) (uuid {q(self.u("t"))}))')

    def box(self, title, x0, y0, x1, y1, note=""):
        self.out.append(f'(rectangle (start {n_(x0 * K)} {n_(y0 * K)}) (end {n_(x1 * K)} {n_(y1 * K)}) (stroke (width 0.2) (type dash)) (fill (type none)) (uuid {q(self.u("b"))}))')
        self.text(title, x0 + 2, y0 + 2, 2.8)
        if note:
            self.text(note, x0 + 2, y0 + 6)

    def row(self, x, y, step, items):
        """Two-pin parts side by side: (ref, top net, bottom net[, options])"""
        for i, it in enumerate(items):
            self.part(it[0], x + i * step, y, {1: it[1], 2: it[2]}, **(it[3] if len(it) > 3 else {}))

    def save(self, extra="", paper="A2"):
        head = (f'(kicad_sch (version 20260306) (generator "eeschema") (generator_version "10.0") (uuid {q(NS if self.page == 1 else self.id)}) (paper {q(paper)})\n'
                f'(title_block (title {q(self.title)}) (rev "A0") (company "Sisyphus 4-in-1 motor controller"))\n(lib_symbols\n' + "\n".join(self.libs.values()) + "\n)\n")
        tail = f'(sheet_instances (path "/" (page "1")))\n' if self.page == 1 else ""
        (ROOT / self.file).write_text(head + "\n".join(self.out) + extra + "\n" + tail + ")\n", encoding="utf-8", newline="\n")


C0402, R0402 = "Capacitor_SMD:C_0402_1005Metric", "Resistor_SMD:R_0402_1005Metric"
SPARE_C = dict(value="empty", footprint=C0402, fitted=False)
SPARE_R = dict(value="empty", footprint=R0402, fitted=False)


def motor(n):
    s = Sheet(f"motor{n}.kicad_sch", f"Motor {n}", n + 1)
    i = n - 1
    three = [("A", 1), ("B", 2), ("C", 3)]

    s.box("Processor", 10, 10, 104, 190, f"STM32G431 with AM32, pin group G4_E.\nPWM on TIM1, throttle on PB4, back-EMF on the comparators.")
    pins = {7: f"NRST{n}", 5: "HSE_8MHZ", 1: "+3V3", 20: "+3V3", 21: "+3V3", 48: "+3V3", 35: "+3V3", 23: "+3V3", 49: "GND",
            28: "INL_A", 27: "INL_B", 26: "INL_C", 32: "INH_A", 31: "INH_B", 30: "INH_C", 13: "BEMF_A", 12: "BEMF_B", 8: "BEMF_C",
            9: "NEUTRAL", 11: "NEUTRAL", 14: "VBUS_SENSE", 15: "I_SENSE", 18: "TEMP", 42: f"DSHOT{n}", 44: f"TLM{n}", 33: "CAN_RX", 34: "CAN_TX",
            36: f"SWDIO{n}", 37: f"SWCLK{n}", 46: "BOOT0", 41: "nFAULT"}
    s.part(f"U{1 + i}", 56, 102, {k: pins.get(k) for k in range(1, 50)})

    s.box("Gate driver", 108, 8, 200, 92, "STDRIVE101. DT/MODE and CP to the driver ground: separate inputs, comparator unused.\n"
          "It shares the ground of the processor: the shunt sits on the battery side.\n"
          "A short makes it switch off by itself.")
    s.part(f"U{5 + i}", 152, 58, {1: "GND", 2: "GND", 3: "SCREF", 4: "VM", 5: "REG12", 6: "nFAULT", 7: "IN_HA", 8: "IN_HB", 9: "IN_HC",
                                  10: "IN_LA", 11: "IN_LB", 12: "IN_LC", 13: "BOOT_C", 14: "GHS_C", 15: "SH_C", 16: "GLS_C", 17: "BOOT_B",
                                  18: "GHS_B", 19: "SH_B", 20: "GLS_B", 21: "BOOT_A", 22: "GHS_A", 23: "SH_A", 24: "GLS_A", 25: "GND"})

    s.box("Driver supply, trip level, fault", 108, 96, 200, 136, "Trip level 3.3 V x 1.5k / 13.5k = 0.37 V across a transistor: above the\ncurrent peaks of sudden full throttle, about 160 A at worst when hot")
    s.row(114, 120, 11.6, [(f"C{41 + i}", "VM", "GND"), (f"C{37 + i}", "REG12", "GND"), (f"C{114 + i}", "REG12", "GND"),
                         (f"R{93 + i}", "+3V3", "SCREF"), (f"R{97 + i}", "SCREF", "GND"), (f"C{156 + i}", "SCREF", "GND"), (f"R{101 + i}", "+3V3", "nFAULT")])
    s.part(f"R{150 + i}", 194, 120, {1: "REG12", 2: "BOOT_SUPPLY"})

    s.box("Power stage", 204, 8, 412, 92, "Three half bridges on the heatsink side. SH returns the high gate current to the driver on its own path.")
    for k, (p, d) in enumerate(three):
        nets = {27: "VM", 22: f"GL_{p}", 1: f"GH_{p}", 2: f"SH_{p}", **{m: None for m in (21, 23, 24, 25, 26)},
                **{m: f"PHASE_{p}" for m in range(3, 12)}, **{m: "GND" for m in range(12, 21)}}
        s.part(f"Q{3 * i + d}", 240 + 66 * k, 54, nets)

    s.box("Gate resistors, bootstrap, pull-downs", 204, 96, 412, 170, "4.7 ohm at the high gate, 0 ohm at the low gate: starting values, set on the bench.\n"
          "The Schottky helps the diode inside the driver: without it the high gate runs out of voltage near full throttle.\nR150 to R153 limit its first charging pulse.")
    for k, (p, d) in enumerate(three):
        x, j = 212 + 68 * k, 3 * i + d
        s.row(x, 120, 17, [(f"R{j}", f"GHS_{p}", f"GH_{p}"), (f"R{12 + j}", f"GLS_{p}", f"GL_{p}"), (f"C{24 + j}", f"BOOT_{p}", f"SH_{p}")])
        s.row(x, 148, 17, [(f"R{23 + 2 * j}", f"GH_{p}", f"SH_{p}"), (f"R{24 + 2 * j}", f"GL_{p}", "GND")])
        s.part(f"D{4 + j}", x + 41, 148, {1: f"BOOT_{p}", 2: "BOOT_SUPPLY"}, value="BAT46WS")

    s.box("Edge capacitors and spare dampers", 204, 174, 412, 232, "From VM to ground, right at each half bridge. Dampers are empty until ringing is measured.")
    s.row(236, 222, 20, [(f"C{45 + 2 * i}", "VM", "GND"), (f"C{46 + 2 * i}", "VM", "GND")])
    for k, (p, d) in enumerate(three):
        x, j = 212 + 68 * k, 3 * i + d
        s.row(x, 194, 14, [(f"C{j}", "VM", "GND"), (f"C{12 + j}", "VM", "GND")])
        s.row(x + 28, 194, 14, [(f"R{136 + j}", f"PHASE_{p}", f"DAMP_{p}", SPARE_R), (f"C{129 + j}", f"DAMP_{p}", "GND", SPARE_C)])
        s.part(f"J{3 + j}", x + 4, 222, {1: f"PHASE_{p}"}, lib_id="Connector:TestPoint", value=f"Motor {n} {p}", footprint="TestPoint:TestPoint_Pad_3.0x3.0mm", bom=False)

    s.box("Current sensing", 108, 140, 200, 190, "0.2 mohm x 100 = 20 mV per ampere, on the battery side: the bridge stands on\nsolid ground. C152 to C155 keep edges out, 10k and 100 nF average over 1 ms.")
    s.part(f"U{9 + i}", 126, 168, {1: "GND", 2: "GND", 3: "+3V3", 4: "INA_P", 5: "INA_N", 6: "I_RAW"}, lib_id="sisyphus:INA186A3IDCKR")
    s.row(150, 158, 12, [(f"RS{1 + i}", "+BATT", "VM"), (f"R{109 + 2 * i}", "+BATT", "INA_P"), (f"R{110 + 2 * i}", "VM", "INA_N"), (f"C{99 + i}", "+3V3", "GND")])
    s.row(150, 180, 12, [(f"R{133 + i}", "I_RAW", "I_SENSE"), (f"C{110 + i}", "I_SENSE", "GND"), (f"R{121 + i}", "I_RAW", "CUR_AVG"), (f"C{152 + i}", "INA_P", "INA_N")])

    s.box("Voltage and temperature sensing", 8, 194, 200, 254, "Phase dividers 20k / 2k, star point through 3 x 10k. Battery 100k / 10k. 330 pF at each phase input takes off the switching edge.")
    for k, (p, d) in enumerate(three):
        x, j = 16 + 48 * k, 3 * i + d
        s.row(x, 212, 12, [(f"R{48 + j}", f"PHASE_{p}", f"BEMF_{p}"), (f"R{60 + j}", f"BEMF_{p}", "GND"), (f"R{72 + j}", f"BEMF_{p}", "NEUTRAL"),
                           (f"C{117 + j}", f"BEMF_{p}", "GND")])
    s.row(166, 212, 14, [(f"R{85 + i}", "+BATT", "VBUS_SENSE"), (f"R{89 + i}", "VBUS_SENSE", "GND")])
    s.part(f"C{143 + i}", 166, 240, {1: "VBUS_SENSE", 2: "GND"})
    s.row(16, 240, 14, [(f"R{117 + i}", "+3V3", "TEMP"), (f"RT{1 + i}", "TEMP", "GND"), (f"C{106 + i}", "TEMP", "GND")])
    s.text("RT sits next to the middle half bridge.", 60, 240)

    s.box("Processor supply, reset, boot", 8, 258, 200, 284)
    s.row(14, 272, 14, [(f"C{59 + 5 * i + m}", "+3V3", "GND") for m in range(5)] + [(f"C{79 + i}", "+3V3", "GND"), (f"C{83 + i}", "+3V3", "GND"),
                        (f"C{87 + i}", f"NRST{n}", "GND"), (f"R{105 + i}", "BOOT0", "GND")])
    s.part(f"TP{3 * i + 1}", 150, 270, {1: f"SWDIO{n}"}, lib_id="Connector:TestPoint", value=f"SWDIO{n}", footprint="TestPoint:TestPoint_Pad_D1.0mm", bom=False)
    s.part(f"TP{3 * i + 2}", 166, 270, {1: f"SWCLK{n}"}, lib_id="Connector:TestPoint", value=f"SWCLK{n}", footprint="TestPoint:TestPoint_Pad_D1.0mm", bom=False)
    s.part(f"TP{3 * i + 3}", 182, 270, {1: f"NRST{n}"}, lib_id="Connector:TestPoint", value=f"NRST{n}", footprint="TestPoint:TestPoint_Pad_D1.0mm", bom=False)

    s.box("Clock and CAN", 204, 236, 325, 284, "8 MHz oscillator: CAN at 1 Mbit/s needs better than 0.39 %.")
    s.part(f"Y{1 + i}", 240, 250, {1: "+3V3", 2: "GND", 3: "HSE_8MHZ", 4: "+3V3"})
    s.part(f"U{13 + i}", 240, 272, {1: "CAN_TX", 2: "GND", 3: "+3V3", 4: "CAN_RX", 5: "+3V3", 6: "CANL", 7: "CANH", 8: "GND", 9: "GND"})
    s.row(284, 262, 13, [(f"C{91 + i}", "+3V3", "GND"), (f"C{95 + i}", "+3V3", "GND"), (f"C{147 + i}", "+3V3", "GND")])
    s.box("Driver input resistors", 329, 236, 412, 267, "They keep the processor alive if a driver fails.")
    s.part(f"RN{5 + 2 * i}", 346, 256, {1: "INH_A", 2: "INH_B", 3: "INH_C", 4: "INL_A", 5: "IN_LA", 6: "IN_HC", 7: "IN_HB", 8: "IN_HA"})
    s.part(f"RN{6 + 2 * i}", 384, 256, {1: "INL_B", 2: "INL_C", 3: None, 4: None, 5: None, 6: None, 7: "IN_LC", 8: "IN_LB"})
    s.save()
    return s


def power():
    s = Sheet("power.kicad_sch", "Battery input and 3.3 V supply", 6)
    s.box("Battery input", 10, 10, 200, 110, "4S to 6S, 12.0 to 25.2 V. No fuse in this path (owner decision SAFE-4).\n"
          "NEVER power the board without the capacitor bank: 6 x 470 uF 35 V (C46550433), soldered off the board at these pads.")
    pad = "sisyphus:SolderPad_6.0x6.0mm"
    s.part("J16", 24, 40, {1: "+BATT"}, lib_id="Connector:TestPoint", value="Battery +", footprint=pad, bom=False)
    s.part("J17", 48, 40, {1: "GND"}, lib_id="Connector:TestPoint", value="Battery -", footprint=pad, bom=False)
    s.flag("+BATT", 80, 38.1)
    s.flag("GND", 110, 38.1)
    s.box("3.3 V supply", 8, 114, 290, 210, "The diode and C53 keep 3.3 V up for about 0.1 ms when a shorted motor stage pulls the battery voltage down.\n"
          "RT to VCC sets 1 MHz. Output 1.0 V x (1 + 100k / 43.2k) = 3.31 V.")
    s.part("D1", 30, 140, {2: "+BATT", 1: "V_HOLD"})
    s.row(60, 140, 20, [("R127", "V_HOLD", "BUCK_IN"), ("C53", "BUCK_IN", "GND"), ("C54", "BUCK_IN", "GND")])
    s.part("U17", 150, 145, {1: "VCC", 2: None, 3: "BUCK_IN", 4: "BUCK_IN", 5: "SW", 6: "BOOT", 7: "VCC", 8: "FB", 9: "GND"})
    s.row(200, 140, 20, [("C56", "VCC", "GND"), ("C55", "BOOT", "SW"), ("L1", "SW", "+3V3")])
    s.row(200, 180, 20, [("R125", "+3V3", "FB"), ("R126", "FB", "GND"), ("C57", "+3V3", "GND"), ("C58", "+3V3", "GND")])
    s.row(60, 180, 20, [("R149", "SW", "SNUB", SPARE_R), ("C142", "SNUB", "GND", SPARE_C)])
    s.text("Empty damper place for the switch node", 50, 194)
    s.flag("+3V3", 120, 180.34)
    s.box("Heatsink", 294, 114, 412, 210, "The heatsink is insulated from the transistors and tied to ground\nfor noise only. The 1 Mohm resistors let you test the insulation.")
    s.part("J18", 306, 146, {1: "HEATSINK"}, lib_id="Connector:TestPoint", value="Heatsink contact", footprint="TestPoint:TestPoint_Pad_2.0x2.0mm", bom=False)
    s.part("J19", 306, 176, {1: "HEATSINK"}, lib_id="Connector:TestPoint", value="Heatsink contact", footprint="TestPoint:TestPoint_Pad_2.0x2.0mm", bom=False)
    s.row(334, 160, 18, [("C104", "HEATSINK", "GND"), ("R131", "HEATSINK", "GND"), ("C105", "HEATSINK", "GND"), ("R132", "HEATSINK", "GND")])
    s.save()
    return s


def links():
    s = Sheet("links.kicad_sch", "Connectors: flight controller, CAN, debug", 7)
    s.box("Flight controller", 10, 10, 260, 110, "J1 follows the Betaflight order: battery, GND, current, telemetry, M1 to M4.\nCheck the cable with a meter: the ARK order and mirrored cables put ground on a signal.")
    fc = ["FC_BAT", "GND", "CUR_AVG", "FC_TLM", "FC_M1", "FC_M2", "FC_M3", "FC_M4", "GND", "GND"]
    s.part("J1", 40, 50, dict(enumerate(fc, 1)))
    s.part("F1", 80, 40, {1: "+BATT", 2: "FC_BAT"}, lib_id="Device:Fuse")
    s.part("D3", 120, 45, {1: "FC_M1", 2: "FC_M2", 3: "GND", 4: "FC_M3", 5: "FC_M4", 6: "FC_M4", 7: "FC_M3", 8: "GND", 9: "FC_M2", 10: "FC_M1"})
    s.part("D4", 120, 80, {1: "CUR_AVG", 2: "FC_TLM", 3: "GND", 4: None, 5: None, 6: None, 7: None, 8: "GND", 9: "FC_TLM", 10: "CUR_AVG"})
    s.part("RN1", 180, 45, {**{k: f"DSHOT{k}" for k in range(1, 5)}, **{9 - k: f"FC_M{k}" for k in range(1, 5)}})
    s.part("RN4", 180, 85, {**{k: f"TLM{k}" for k in range(1, 5)}, **{9 - k: "FC_TLM" for k in range(1, 5)}})
    s.part("C151", 80, 80, {1: "CUR_AVG", 2: "GND"})
    s.text("Four telemetry pins share one wire: the flight controller asks one motor at a time.", 150, 104)
    s.box("CAN", 8, 114, 260, 200, "Pin 1 stays open: we neither take nor give bus power.\nClose JP1 across all three pads only when this board is at the end of the cable.")
    s.part("J2", 40, 150, {1: None, 2: "CANH", 3: "CANL", 4: "GND", 5: "GND", 6: "GND"})
    s.part("D2", 80, 150, {1: "CANH", 2: "CANL", 3: "GND"}, lib_id="Power_Protection:NUP2105L")
    s.row(120, 140, 20, [("R129", "CANH", "TERM_H"), ("R130", "TERM_L", "CANL"), ("C103", "TERM_MID", "GND")])
    s.part("JP1", 200, 150, {1: "TERM_H", 2: "TERM_MID", 3: "TERM_L"}, lib_id="Jumper:SolderJumper_3_Open", value="CAN end resistor",
           footprint="Jumper:SolderJumper-3_P1.3mm_Open_Pad1.0x1.5mm", bom=False)
    s.box("Debug, on the snap-off section", 264, 8, 412, 200, "Only J3, D17 and D18 sit beyond the break line. Pin 1 tells the ST-Link the voltage level.\nIt must not be used to power the board.")
    dbg = ["DBG_VREF"] + [f"DBG_{k}{m}" for m in range(1, 5) for k in ("DIO", "CLK")] + ["GND", "GND", "GND"]
    s.part("J3", 300, 60, dict(enumerate(dbg, 1)))
    s.part("R128", 340, 45, {1: "+3V3", 2: "DBG_VREF"})
    for r, x, (a, b) in (("RN2", 300, (1, 2)), ("RN3", 360, (3, 4))):
        s.part(r, x, 130, {1: f"SWDIO{a}", 2: f"SWCLK{a}", 3: f"SWDIO{b}", 4: f"SWCLK{b}", 5: f"DBG_CLK{b}", 6: f"DBG_DIO{b}", 7: f"DBG_CLK{a}", 8: f"DBG_DIO{a}"})
    for r, x, (a, b) in (("D17", 300, (1, 2)), ("D18", 360, (3, 4))):
        w = [f"DBG_DIO{a}", f"DBG_CLK{a}", "GND", f"DBG_DIO{b}", f"DBG_CLK{b}"]
        s.part(r, x, 92, dict(enumerate(w + w[::-1], 1)))
    s.part("TP13", 300, 180, {1: "+3V3"}, lib_id="Connector:TestPoint", value="3.3 V", footprint="TestPoint:TestPoint_Pad_D1.0mm", bom=False)
    s.part("TP14", 330, 180, {1: "GND"}, lib_id="Connector:TestPoint", value="GND", footprint="TestPoint:TestPoint_Pad_D1.0mm", bom=False)
    s.box("Mechanical", 8, 204, 260, 250)
    for k in range(4):
        s.part(f"H{k + 1}", 24 + 26 * k, 228, {}, lib_id="Mechanical:MountingHole", value="M3", footprint="MountingHole:MountingHole_3.2mm_M3", bom=False)
    for k in range(3):
        s.part(f"FID{k + 1}", 140 + 26 * k, 228, {}, lib_id="Mechanical:Fiducial", value="Fiducial", footprint="Fiducial:Fiducial_1mm_Mask2mm", bom=False)
    s.save()
    return s


sheets = [motor(n) for n in (1, 2, 3, 4)] + [power(), links()]
missing = set(LOCK) - used
assert not missing, f"in the parts list but not drawn: {sorted(missing)}"
root = Sheet("sisyphus.kicad_sch", "Sisyphus: overview", 1)
root.text("Sisyphus, 4-in-1 motor controller, revision A0", 20, 14, 4)
root.text("Each motor has its own processor, gate driver, transistors and current sensing. The four sheets are identical.\n"
          "They share only the battery, 3.3 V, CAN and the flight controller plug. All values are calculated, nothing is measured yet.", 20, 24, 2)
extra = ""
for k, s in enumerate(sheets):
    x, y = 40 + 90 * (k % 4), 90 + 70 * (k // 4)
    extra += (f'\n(sheet (at {x} {y}) (size 50 30) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (stroke (width 0.2) (type solid)) (fill (color 0 0 0 0)) '
              f'(uuid {q(uid("sheet", s.file))}) (property "Sheetname" {q(s.title.split(":")[0])} (at {x} {y - 1} 0) (effects (font (size 1.8 1.8)) (justify left bottom))) '
              f'(property "Sheetfile" {q(s.file)} (at {x} {y + 31} 0) (effects (font (size 1.27 1.27)) (justify left top))) '
              f'(instances (project "sisyphus" (path "/{NS}" (page {q(s.page)})))))')
root.save(extra)
print(f"{len(used)} parts on {len(sheets)} sheets")
