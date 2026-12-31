"""Draws the whole Sisyphus schematic: the root sheet, one sheet per motor, power and connectors.

All four motor sheets come from the same function, so a change is made once and lands on all four.
Parts of one circuit are wired to each other; names mark the block edges. Run it through `pcbp edit apply tools/draw_schematic.py`.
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
G = 1.27                                  # the drawing grid, mm; all positions below are in grid units


class Sheet:
    def __init__(self, file, title, page):
        self.file, self.title, self.page, self.out, self.libs, self.k = file, title, page, [], {}, 0
        self.id = uid(file)
        self.path = f"/{NS}" + ("" if page == 1 else f"/{uid('sheet', file)}")
        self.pins, self.parts, self.segs, self.names, self.wired, self.pwr, self.fl = {}, [], [], [], set(), 0, 0

    def u(self, *a):
        self.k += 1
        return uid(self.file, self.k, *a)

    def symbol(self, ref, lib_id, value, x, y, angle=0, footprint="", fields=(), dnp=False, bom=True, pos=None, hide=False, side=None, text=None):
        lib_text, pins = library(lib_id)
        self.libs[lib_id] = lib_text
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
        just_ = None
        turned = {p_[2] for p_ in pins.values()}
        flat = not side and len(pins) == 2 and turned <= ({0, 180} if angle in (0, 180) else {90, 270})
        if flat:                                    # a two-pin part lying down: text above and below, centred
            rx, ry, vy, small, just_ = x, y - 2.8, y + 2.8, False, ""
            fa = 90 if angle in (90, 270) else 0
        if text == "left":
            rx, just_ = x - 2.54, " (justify right)"
        elif text:
            rx, ry, vy, just_, fa = x + text[0] * G, y + text[1] * G, y + (text[1] + 2) * G, "", 90 if angle in (90, 270) else 0
        prop = lambda name, v, px, py, h, just="": (f'(property {q(name)} {q(v)} (at {n_(px)} {n_(py)} {fa}) {"(hide yes) " if h else ""}'
                                                   f'(effects (font (size 1.27 1.27)){just}))')
        left = {"left": " (justify right)", "right": " (justify left)", "up": "", "down": ""}[{"left": "right", "right": "left"}.get(side, side) if angle == 90 else side] if side else " (justify left)" if small else ""
        if just_ is not None:
            left = just_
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

    # Everything below is placed in grid units of 1.27 mm (50 mil), directly on the A2 page.
    def part(self, ref, x, y, nets, rot=0, lib_id=None, value=None, footprint=None, fitted=True, bom=True, text=None):
        """nets: {pin: name}; None = deliberately not connected. Every pin must be named.
        A pin that no wire() path reaches gets a short stub and its net name when the sheet is saved.
        text: "left" puts reference and value left of a part; (dx, dy) centres them that far above it."""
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
        pins = self.symbol(ref, lib_id, value, x * G, y * G, rot, footprint, fields, dnp=not fitted, bom=bom and fitted, text=text)
        assert set(map(str, nets)) == set(pins), (ref, set(pins) ^ set(map(str, nets)))
        nets = {str(k): v for k, v in nets.items()}
        c, sn = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[rot]
        ends = []
        for num, (px, py, a) in pins.items():
            rx, ry = px * c - py * sn, px * sn + py * c
            end = (round(x + rx / G), round(y - ry / G))
            self.pins[f"{ref}.{num}"] = (end, nets[num])
            ends.append((end, {0: "left", 180: "right", 90: "down", 270: "up"}[(a + rot) % 360], nets[num], f"{ref}.{num}"))
        self.parts.append(ends)

    def at(self, p):
        return self.pins[p][0] if isinstance(p, str) else p

    def wire(self, *path):
        """Points are (x, y) or "REF.pin". A diagonal step runs horizontally first."""
        pts = [self.at(p) for p in path]
        for p in path:
            if isinstance(p, str):
                self.wired.add(p)
        for a, b in zip(pts, pts[1:]):
            if a[0] != b[0] and a[1] != b[1]:
                self.segs.append((a, (b[0], a[1])))
                a = (b[0], a[1])
            if a != b:
                self.segs.append((a, b))

    def net(self, name, at, side):
        """A net name or power symbol. side: the direction away from the circuit."""
        at = self.at(at)
        self.names.append((at, name))
        x, y = at[0] * G, at[1] * G
        if name in POWER:
            self.pwr += 1
            turn = {"GND": {"down": 0, "right": 90, "up": 180, "left": 270}}.get(name, {"up": 0, "left": 90, "down": 180, "right": 270})[side]
            self.symbol(f"#PWR{self.page}{self.pwr:03d}", POWER[name], name, x, y, turn, bom=False, hide=True, side=side)
            return
        turn, just = {"right": (0, "left"), "left": (180, "right"), "up": (90, "left"), "down": (270, "right")}[side]
        if GLOBAL.fullmatch(name):
            self.out.append(f'(global_label {q(name)} (shape bidirectional) (at {n_(x)} {n_(y)} {turn}) (effects (font (size 1.27 1.27)) (justify {just})) '
                            f'(uuid {q(self.u("l"))}) (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {n_(x)} {n_(y)} 0) (hide yes) (effects (font (size 1.27 1.27)))))')
        else:
            self.out.append(f'(label {q(name)} (at {n_(x)} {n_(y)} {turn}) (effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid {q(self.u("l"))}))')

    def flag(self, name, x, y):
        self.fl += 1
        ref = f"#FLG{self.page}{self.fl:02d}"
        self.symbol(ref, "power:PWR_FLAG", "PWR_FLAG", x * G, y * G, bom=False, hide=True)
        self.pins[ref + ".1"] = ((x, y), name)

    def finish(self):
        """Stubs for the pins that no path reaches, junctions, and a check that no wire joins two nets."""
        for ends in self.parts:
            sides = {}
            for end, side, name, pin in ends:
                if pin not in self.wired:
                    if name is None:
                        self.out.append(f'(no_connect (at {n_(end[0] * G)} {n_(end[1] * G)}) (uuid {q(self.u("nc"))}))')
                    else:
                        sides.setdefault(side, []).append((end, name, pin))
            for side, es in sides.items():
                dx, dy = {"left": (-2, 0), "right": (2, 0), "up": (0, -2), "down": (0, 2)}[side]
                flat = side in ("up", "down")
                es.sort(key=lambda e: e[0][0] if flat else e[0][1])
                runs = []
                for e in es:
                    if runs and runs[-1][-1][1] == e[1] and abs(e[0][0] - runs[-1][-1][0][0]) + abs(e[0][1] - runs[-1][-1][0][1]) <= 2:
                        runs[-1].append(e)
                    else:
                        runs.append([e])
                for run in runs:
                    tips = [(e[0][0] + dx, e[0][1] + dy) for e in run]
                    for e, t in zip(run, tips):
                        self.wire(e[2], t)
                    self.wire(*tips) if len(tips) > 1 else None
                    mid = tips[len(tips) // 2]
                    if len(tips) > 1:
                        far = (mid[0] + dx, mid[1] + dy)
                        self.wire(mid, far)
                        mid = far
                    self.net(run[0][1], mid, side)
        stops = {p for s in self.segs for p in s} | {p for p, _ in self.pins.values()} | {p for p, _ in self.names}
        segs = set()
        for a, b in self.segs:
            axis = 0 if a[1] == b[1] else 1
            inside = [p for p in stops if p[1 - axis] == a[1 - axis] and min(a[axis], b[axis]) < p[axis] < max(a[axis], b[axis])]
            chain = sorted([a, b] + inside, key=lambda p: p[axis])
            segs |= set(zip(chain, chain[1:]))
        root = {}

        def find(p):
            while root.setdefault(p, p) != p:
                root[p] = p = root[root[p]]
            return p

        ends = {}
        for a, b in sorted(segs):
            root[find(a)] = find(b)
            ends[a] = ends.get(a, 0) + 1
            ends[b] = ends.get(b, 0) + 1
            self.out.append(f'(wire (pts (xy {n_(a[0] * G)} {n_(a[1] * G)}) (xy {n_(b[0] * G)} {n_(b[1] * G)})) (stroke (width 0) (type default)) (uuid {q(self.u("w"))}))')
        on_pin = {p for p, _ in self.pins.values()}
        for p, k in sorted(ends.items()):
            if k + (p in on_pin) >= 3:
                self.out.append(f'(junction (at {n_(p[0] * G)} {n_(p[1] * G)}) (diameter 0) (color 0 0 0 0) (uuid {q(self.u("j"))}))')
        nets, named = {}, set()
        for pin, (p, name) in self.pins.items():
            if name is not None:
                nets.setdefault(find(p), set()).add(name)
        for p, name in self.names:
            nets.setdefault(find(p), set()).add(name)
            named.add(find(p))
        for g, group in nets.items():
            assert len(group) == 1, (self.file, "wires join", group)
            assert g in named, (self.file, "a wired group has no name", group)

    def text(self, s, x, y, size=1.8):
        self.out.append(f'(text {q(s)} (exclude_from_sim no) (at {n_(x * G)} {n_(y * G)} 0) (effects (font (size {size} {size})) (justify left top)) (uuid {q(self.u("t"))}))')

    def box(self, title, x0, y0, x1, y1, note=""):
        x0, y0, x1, y1 = max(x0, 10), max(y0, 11), min(x1, 457), min(y1, 320)    # inside the page border
        self.out.append(f'(rectangle (start {n_(x0 * G)} {n_(y0 * G)}) (end {n_(x1 * G)} {n_(y1 * G)}) (stroke (width 0.2) (type dash)) (fill (type none)) (uuid {q(self.u("b"))}))')
        self.text(title, x0 + 2, y0 + 1, 2.8)
        if note:
            self.text(note, x0 + 2, y0 + 5)

    def bank(self, x, y, step, refs, top, bottom="GND"):
        """Capacitors side by side on a shared pair of rail wires."""
        for i, r in enumerate(refs):
            self.part(r, x + i * step, y, {1: top, 2: bottom})
        end = x + (len(refs) - 1) * step
        self.wire((x, y - 3), (end, y - 3))
        self.wire((x, y + 3), (end, y + 3))
        for i, r in enumerate(refs):
            self.wired |= {f"{r}.1", f"{r}.2"}
        self.net(top, (x, y - 3), "up")
        self.net(bottom, (x, y + 3), "down")

    def to_gnd(self, pin, side="down"):
        self.wired.add(pin)
        self.net("GND", pin, side)

    def save(self, extra="", paper="A2"):
        self.finish()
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

    s.box("Processor", 8, 8, 92, 150, "STM32G431 with AM32, pin group G4_E.\nPWM on TIM1, throttle on PB4,\nback-EMF on the comparators.")
    pins = {7: f"NRST{n}", 5: "HSE_8MHZ", 1: "+3V3", 20: "+3V3", 21: "+3V3", 48: "+3V3", 35: "+3V3", 23: "+3V3", 49: "GND",
            28: "INL_A", 27: "INL_B", 26: "INL_C", 32: "INH_A", 31: "INH_B", 30: "INH_C", 13: "BEMF_A", 12: "BEMF_B", 8: "BEMF_C",
            9: "NEUTRAL", 11: "NEUTRAL", 14: "VBUS_SENSE", 15: "I_SENSE", 18: "TEMP", 42: f"DSHOT{n}", 44: f"TLM{n}", 33: "CAN_RX", 34: "CAN_TX",
            36: f"SWDIO{n}", 37: f"SWCLK{n}", 46: "BOOT0", 41: "nFAULT"}
    s.part(f"U{1 + i}", 50, 90, {k: pins.get(k) for k in range(1, 50)}, text=(-14, -46))

    # gate driver: supplies and trip level at the pins, one bootstrap cell per phase below
    s.box("Gate driver", 96, 8, 196, 190, "STDRIVE101. DT/MODE and CP to the driver ground: separate inputs,\n"
          "comparator unused. It shares the ground of the processor: the shunt sits\n"
          "on the battery side. A short makes it switch off by itself.\n"
          "Trip level 3.3 V x 1.5k / 13.5k = 0.37 V across a transistor: above the\n"
          "current peaks of sudden full throttle, about 160 A at worst when hot.")
    u = f"U{5 + i}"
    s.part(u, 150, 90, {1: "GND", 2: "GND", 3: "SCREF", 4: "VM", 5: "REG12", 6: "nFAULT", 7: "IN_HA", 8: "IN_HB", 9: "IN_HC",
                        10: "IN_LA", 11: "IN_LB", 12: "IN_LC", 13: "BOOT_C", 14: "GHS_C", 15: "SH_C", 16: "GLS_C", 17: "BOOT_B",
                        18: "GHS_B", 19: "SH_B", 20: "GLS_B", 21: "BOOT_A", 22: "GHS_A", 23: "SH_A", 24: "GLS_A", 25: "GND"})
    s.wire(f"{u}.25", (166, 78), (166, 74))
    s.net("GND", (166, 74), "up")
    s.bank(102, 55, 16, [f"C{37 + i}", f"C{114 + i}"], "REG12")
    s.wire((102, 52), (99, 52), (99, 88), f"{u}.5")
    s.part(f"C{41 + i}", 136, 55, {1: "VM", 2: "GND"})
    s.wire(f"C{41 + i}.1", (131, 52), (131, 86), f"{u}.4")
    s.net("VM", f"C{41 + i}.1", "up")
    s.to_gnd(f"C{41 + i}.2")
    top, bot, cap = f"R{93 + i}", f"R{97 + i}", f"C{156 + i}"
    s.part(top, 160, 50, {1: "+3V3", 2: "SCREF"})
    s.part(bot, 160, 62, {1: "SCREF", 2: "GND"})
    s.part(cap, 174, 62, {1: "SCREF", 2: "GND"})
    s.wire(f"{top}.2", f"{bot}.1")
    s.wire((160, 56), (174, 56), f"{cap}.1")
    s.wire(f"{u}.3", (135, 84), (135, 70), (156, 70), (156, 56), (160, 56))
    s.net("SCREF", (166, 56), "right")
    s.to_gnd(f"{bot}.2")
    s.to_gnd(f"{cap}.2")
    r = f"R{101 + i}"
    s.part(r, 116, 80, {1: "+3V3", 2: "nFAULT"})
    s.wire(f"{u}.6", (116, 90), f"{r}.2")
    s.net("nFAULT", (116, 90), "left")
    r = f"R{150 + i}"
    s.part(r, 110, 124, {1: "REG12", 2: "BOOT_SUPPLY"}, rot=90)
    s.net("REG12", f"{r}.1", "left")
    s.wired.add(f"{r}.1")
    s.wire(f"{r}.2", (178, 124))
    s.net("BOOT_SUPPLY", (116, 124), "right")
    for k, (p, d) in enumerate(three):
        x, j = 122 + 28 * k, 3 * i + d
        s.part(f"D{4 + j}", x, 134, {1: f"BOOT_{p}", 2: "BOOT_SUPPLY"}, rot=90, value="BAT46WS", text=(6, -1))
        s.part(f"C{24 + j}", x, 150, {1: f"BOOT_{p}", 2: f"SH_{p}"})
        s.wire((x, 124), f"D{4 + j}.2")
        s.wire(f"D{4 + j}.1", f"C{24 + j}.1")
        s.wire((x, 142), (x - 3, 142))
        s.net(f"BOOT_{p}", (x - 3, 142), "left")
    s.text("The Schottky helps the diode inside the driver: without it the high\ngate runs out of voltage near full throttle. The resistor from REG12\nlimits the first charging pulse.", 98, 164)

    # power stage: three half bridges in a row on one VM rail
    s.box("Power stage", 200, 8, 459, 112)
    s.text("Three half bridges on the heatsink side. SH returns the high gate current to the driver on its own path.\n"
           "4.7 ohm at the high gate, 0 ohm at the low gate: starting values, set on the bench.\n"
           "Edge capacitors from VM to ground, right at each half bridge. Dampers are empty until ringing is measured.", 202, 97)
    rail = 28
    for k, c in enumerate((f"C{45 + 2 * i}", f"C{46 + 2 * i}")):
        x = 209 + 17 * k
        s.part(c, x, 36, {1: "VM", 2: "GND"})
        s.wire((x, rail), f"{c}.1")
        s.to_gnd(f"{c}.2")
    s.wire((209, rail), (441, rail))
    s.net("VM", (209, rail), "up")
    for k, (p, d) in enumerate(three):
        x, j = 200 + 83 * k, 3 * i + d
        fet = f"Q{3 * i + d}"
        nets = {27: "VM", 22: f"GL_{p}", 1: f"GH_{p}", 2: f"SH_{p}", **{m: None for m in (21, 23, 24, 25, 26)},
                **{m: f"PHASE_{p}" for m in range(3, 12)}, **{m: "GND" for m in range(12, 21)}}
        s.part(fet, x + 44, 64, nets)
        s.wire(f"{fet}.27", (x + 52, rail))
        for c, cx in ((f"C{j}", 58), (f"C{12 + j}", 75)):
            s.part(c, x + cx, 36, {1: "VM", 2: "GND"})
            s.wire((x + cx, rail), f"{c}.1")
            s.to_gnd(f"{c}.2")
        # switch node bus, ground buses
        for m in range(3, 12):
            s.wire(f"{fet}.{m}", (x + 30, s.at(f"{fet}.{m}")[1]))
        s.wire((x + 30, 56), (x + 30, 72))
        for m in range(14, 21):
            s.wire(f"{fet}.{m}", (x + 54, s.at(f"{fet}.{m}")[1]))
        s.wire((x + 54, 64), (x + 54, 80))
        s.net("GND", (x + 54, 80), "down")
        for m in (12, 13):
            s.wire(f"{fet}.{m}", (x + 32, s.at(f"{fet}.{m}")[1]))
        s.wire((x + 32, 74), (x + 32, 79))
        s.net("GND", (x + 32, 79), "down")
        # motor pad and damper
        pad = f"J{3 + j}"
        s.part(pad, x + 8, 64, {1: f"PHASE_{p}"}, lib_id="Connector:TestPoint", value=f"Motor {n} {p}", footprint="TestPoint:TestPoint_Pad_3.0x3.0mm", bom=False, text=(0, -8))
        s.wire(f"{pad}.1", (x + 30, 64))
        s.net(f"PHASE_{p}", (x + 16, 64), "right")
        rd, cd = f"R{136 + j}", f"C{129 + j}"
        s.part(rd, x + 14, 74, {1: f"PHASE_{p}", 2: f"DAMP_{p}"}, **SPARE_R)
        s.part(cd, x + 14, 86, {1: f"DAMP_{p}", 2: "GND"}, **SPARE_C)
        s.wire((x + 14, 64), f"{rd}.1")
        s.wire(f"{rd}.2", f"{cd}.1")
        s.net(f"DAMP_{p}", (x + 14, 80), "left")
        s.to_gnd(f"{cd}.2")
        # gate resistors and pull-downs
        rh, rl, ph, pl = f"R{j}", f"R{12 + j}", f"R{23 + 2 * j}", f"R{24 + 2 * j}"
        s.part(rh, x + 18, 46, {1: f"GHS_{p}", 2: f"GH_{p}"}, rot=90)
        s.wired.add(f"{rh}.1")
        s.net(f"GHS_{p}", f"{rh}.1", "left")
        s.part(ph, x + 26, 51, {1: f"GH_{p}", 2: f"SH_{p}"}, text="left")
        s.wire(f"{rh}.2", (x + 34, 46), f"{fet}.1")
        s.wire((x + 26, 46), f"{ph}.1")
        s.net(f"GH_{p}", (x + 27, 46), "right")
        s.wire(f"{ph}.2", (x + 26, 54), f"{fet}.2")
        s.wire((x + 26, 54), (x + 20, 54))
        s.net(f"SH_{p}", (x + 20, 54), "left")
        s.part(rl, x + 70, 60, {1: f"GLS_{p}", 2: f"GL_{p}"}, rot=270)
        s.wire(f"{fet}.22", f"{rl}.2")
        s.wired.add(f"{rl}.1")
        s.net(f"GLS_{p}", f"{rl}.1", "right")
        s.part(pl, x + 60, 68, {1: f"GL_{p}", 2: "GND"})
        s.wire((x + 60, 60), f"{pl}.1")
        s.net(f"GL_{p}", (x + 61, 60), "right")
        s.to_gnd(f"{pl}.2")

    # phase, battery and temperature dividers
    s.box("Voltage and temperature sensing", 200, 115, 459, 212, "Phase dividers 20k / 2k, star point through 3 x 10k. Battery 100k / 10k. 330 pF at each phase input takes off the switching edge.")
    for k, (p, d) in enumerate(three):
        x, j = 204 + 84 * k, 3 * i + d
        rt, rb, star, c = f"R{48 + j}", f"R{60 + j}", f"R{72 + j}", f"C{117 + j}"
        s.part(rt, x + 12, 142, {1: f"PHASE_{p}", 2: f"BEMF_{p}"})
        s.part(rb, x + 12, 156, {1: f"BEMF_{p}", 2: "GND"})
        s.part(c, x + 28, 156, {1: f"BEMF_{p}", 2: "GND"})
        s.part(star, x + 52, 149, {1: f"BEMF_{p}", 2: "NEUTRAL"}, rot=90)
        s.wire(f"{rt}.2", f"{rb}.1")
        s.wire((x + 12, 149), f"{star}.1")
        s.wire((x + 28, 149), f"{c}.1")
        s.net(f"BEMF_{p}", (x + 34, 149), "right")
        s.wire(f"{star}.2", (x + 60, 149), (x + 60, 170))
        s.to_gnd(f"{rb}.2")
        s.to_gnd(f"{c}.2")
    s.wire((264, 170), (432, 170))
    s.net("NEUTRAL", (264, 170), "left")
    for x, top, bot, c, net, rail_, c_x in ((214, f"R{85 + i}", f"R{89 + i}", f"C{143 + i}", "VBUS_SENSE", "+BATT", 16),
                                            (300, f"R{117 + i}", f"RT{1 + i}", f"C{106 + i}", "TEMP", "+3V3", 18)):
        s.part(top, x, 186, {1: rail_, 2: net})
        s.part(bot, x, 200, {1: net, 2: "GND"})
        s.part(c, x + c_x, 200, {1: net, 2: "GND"})
        s.wire(f"{top}.2", f"{bot}.1")
        s.wire((x, 193), (x + c_x, 193), f"{c}.1")
        s.net(net, (x + c_x, 193), "right")
        s.to_gnd(f"{bot}.2")
        s.to_gnd(f"{c}.2")
    s.text("RT sits next to the middle half bridge.", 340, 200)

    # current sensing, one chain left to right
    s.box("Current sensing", 200, 216, 459, 292, "0.2 mohm x 100 = 20 mV per ampere, on the battery side: the bridge stands on solid ground.\n"
          "C152 to C155 keep edges out, 10k and 100 nF average over 1 ms.")
    sh, rp, rm, amp = f"RS{1 + i}", f"R{109 + 2 * i}", f"R{110 + 2 * i}", f"U{9 + i}"
    s.part(sh, 232, 236, {1: "+BATT", 2: "VM"}, rot=90)
    s.part(rp, 220, 246, {1: "+BATT", 2: "INA_P"})
    s.part(rm, 244, 246, {1: "VM", 2: "INA_N"})
    s.wire((212, 236), f"{sh}.1")
    s.net("+BATT", (212, 236), "up")
    s.wire(f"{sh}.2", (252, 236))
    s.net("VM", (252, 236), "right")
    s.wire((220, 236), f"{rp}.1")
    s.wire((244, 236), f"{rm}.1")
    s.part(amp, 272, 256, {1: "GND", 2: "GND", 3: "+3V3", 4: "INA_P", 5: "INA_N", 6: "I_RAW"}, lib_id="sisyphus:INA186A3IDCKR")
    cf = f"C{152 + i}"
    s.part(cf, 253, 257, {1: "INA_P", 2: "INA_N"}, text="left")
    s.wire(f"{rp}.2", (220, 253), f"{amp}.4")
    s.wire((253, 253), f"{cf}.1")
    s.net("INA_P", (226, 253), "right")
    s.wire(f"{rm}.2", (244, 262), (260, 262), (260, 256), f"{amp}.5")
    s.wire(f"{cf}.2", (253, 262))
    s.net("INA_N", (246, 262), "right")
    s.wire(f"{amp}.1", (262, 259))
    s.net("GND", (262, 259), "left")
    s.wire(f"{amp}.2", (282, 259))
    s.net("GND", (282, 259), "down")
    c = f"C{99 + i}"
    s.part(c, 294, 241, {1: "+3V3", 2: "GND"})
    s.wire(f"{amp}.3", (284, 253), (284, 238), f"{c}.1")
    s.net("+3V3", (288, 238), "up")
    s.to_gnd(f"{c}.2")
    ro, co, ra = f"R{133 + i}", f"C{110 + i}", f"R{121 + i}"
    s.part(ro, 318, 256, {1: "I_RAW", 2: "I_SENSE"}, rot=90)
    s.part(co, 332, 263, {1: "I_SENSE", 2: "GND"})
    s.part(ra, 318, 276, {1: "I_RAW", 2: "CUR_AVG"}, rot=90)
    s.wire(f"{amp}.6", f"{ro}.1")
    s.net("I_RAW", (288, 256), "right")
    s.wire((308, 256), (308, 276), f"{ra}.1")
    s.wire(f"{ro}.2", (346, 256))
    s.net("I_SENSE", (346, 256), "right")
    s.wire((332, 256), f"{co}.1")
    s.to_gnd(f"{co}.2")
    s.wire(f"{ra}.2", (332, 276))
    s.net("CUR_AVG", (332, 276), "right")

    s.box("Processor supply, reset, boot", 8, 154, 92, 232)
    s.bank(18, 172, 14, [f"C{59 + 5 * i + m}" for m in range(5)], "+3V3")
    s.bank(18, 193, 18, [f"C{79 + i}", f"C{83 + i}"], "+3V3")
    s.part(f"C{87 + i}", 56, 193, {1: f"NRST{n}", 2: "GND"})
    s.part(f"R{105 + i}", 78, 193, {1: "BOOT0", 2: "GND"})
    for k, (net, x) in enumerate(((f"SWDIO{n}", 20), (f"SWCLK{n}", 44), (f"NRST{n}", 68))):
        s.part(f"TP{3 * i + k + 1}", x, 214, {1: net}, lib_id="Connector:TestPoint", value=net, footprint="TestPoint:TestPoint_Pad_D1.0mm", bom=False)

    s.box("Clock and CAN", 8, 236, 196, 322, "8 MHz oscillator: CAN at 1 Mbit/s needs better than 0.39 %.")
    s.part(f"Y{1 + i}", 48, 260, {1: "+3V3", 2: "GND", 3: "HSE_8MHZ", 4: "+3V3"})
    s.part(f"U{13 + i}", 48, 296, {1: "CAN_TX", 2: "GND", 3: "+3V3", 4: "CAN_RX", 5: "+3V3", 6: "CANL", 7: "CANH", 8: "GND", 9: "GND"})
    s.wire(f"U{13 + i}.4", (28, 299))
    s.net("CAN_RX", (28, 299), "left")
    s.wire(f"Y{1 + i}.3", (74, 261))
    s.net("HSE_8MHZ", (74, 261), "right")
    s.bank(112, 280, 16, [f"C{91 + i}", f"C{95 + i}", f"C{147 + i}"], "+3V3")

    s.box("Driver input resistors", 96, 194, 196, 232, "They keep the processor alive if a driver fails.")
    s.part(f"RN{5 + 2 * i}", 122, 217, {1: "INH_A", 2: "INH_B", 3: "INH_C", 4: "INL_A", 5: "IN_LA", 6: "IN_HC", 7: "IN_HB", 8: "IN_HA"})
    s.part(f"RN{6 + 2 * i}", 164, 217, {1: "INL_B", 2: "INL_C", 3: None, 4: None, 5: None, 6: None, 7: "IN_LC", 8: "IN_LB"})
    s.save()
    return s


def power():
    s = Sheet("power.kicad_sch", "Battery input and 3.3 V supply", 6)
    pad = "sisyphus:SolderPad_6.0x6.0mm"
    tp = dict(lib_id="Connector:TestPoint", bom=False)
    s.box("Battery input", 8, 8, 200, 74, "4S to 6S, 12.0 to 25.2 V. No fuse in this path (owner decision SAFE-4).\n"
          "NEVER power the board without the capacitor bank: 6 x 470 uF 35 V (C46550433), soldered off the board at these pads.")
    for ref, net, value, y in (("J16", "+BATT", "Battery +", 34), ("J17", "GND", "Battery -", 56)):
        s.part(ref, 30, y, {1: net}, value=value, footprint=pad, **tp)
        s.wire(f"{ref}.1", (48, y))
        s.flag(net, 40, y)
        s.net(net, (48, y), "right")

    s.box("3.3 V supply", 8, 80, 300, 190, "The diode and C53 keep 3.3 V up for about 0.1 ms when a shorted motor stage pulls the battery voltage down.\n"
          "RT to VCC sets 1 MHz. Output 1.0 V x (1 + 100k / 43.2k) = 3.31 V.")
    s.part("D1", 34, 126, {2: "+BATT", 1: "V_HOLD"}, rot=180)
    s.wire("D1.2", (24, 126))
    s.net("+BATT", (24, 126), "up")
    s.part("R127", 52, 126, {1: "V_HOLD", 2: "BUCK_IN"}, rot=90)
    s.wire("D1.1", "R127.1")
    s.net("V_HOLD", (40, 126), "right")
    s.part("U17", 112, 124, {1: "VCC", 2: None, 3: "BUCK_IN", 4: "BUCK_IN", 5: "SW", 6: "BOOT", 7: "VCC", 8: "FB", 9: "GND"})
    s.wire("R127.2", "U17.4")
    s.wire("U17.3", (98, 124), (98, 126))
    for c, x in (("C53", 66), ("C54", 84)):
        s.part(c, x, 134, {1: "BUCK_IN", 2: "GND"})
        s.wire((x, 126), f"{c}.1")
        s.to_gnd(f"{c}.2")
    s.net("BUCK_IN", (70, 126), "right")
    s.part("C55", 140, 136, {1: "BOOT", 2: "SW"})
    s.part("C56", 152, 132, {1: "VCC", 2: "GND"})
    s.part("L1", 176, 146, {1: "SW", 2: "+3V3"}, rot=90)
    s.wire("U17.6", (140, 127), "C55.1")
    s.net("BOOT", (128, 127), "right")
    s.wire("U17.7", (152, 125), "C56.1")
    s.net("VCC", (128, 125), "right")
    s.to_gnd("C56.2")
    s.wire("U17.5", (96, 128), (96, 146), "L1.1")
    s.wire("C55.2", (140, 146))
    s.net("SW", (156, 146), "right")
    s.part("R149", 120, 155, {1: "SW", 2: "SNUB"}, **SPARE_R)
    s.part("C142", 120, 168, {1: "SNUB", 2: "GND"}, **SPARE_C)
    s.wire((120, 146), "R149.1")
    s.wire("R149.2", "C142.1")
    s.net("SNUB", (120, 162), "right")
    s.to_gnd("C142.2")
    s.text("Empty damper place for the switch node", 102, 178)
    s.part("R125", 200, 154, {1: "+3V3", 2: "FB"})
    s.part("R126", 200, 168, {1: "FB", 2: "GND"})
    for c, x in (("C57", 224), ("C58", 242)):
        s.part(c, x, 154, {1: "+3V3", 2: "GND"})
        s.wire((x, 146), f"{c}.1")
        s.to_gnd(f"{c}.2")
    s.wire("L1.2", (270, 146))
    s.wire((200, 146), "R125.1")
    s.net("+3V3", (270, 146), "up")
    s.flag("+3V3", 260, 146)
    s.wire("R125.2", "R126.1")
    s.wire("U17.8", (164, 123), (164, 161), (200, 161))
    s.net("FB", (176, 161), "right")
    s.to_gnd("R126.2")

    s.box("Heatsink", 8, 196, 200, 262, "The heatsink is insulated from the transistors and tied to ground\nfor noise only. The 1 Mohm resistors let you test the insulation.")
    for ref, x in (("J18", 28), ("J19", 56)):
        s.part(ref, x, 224, {1: "HEATSINK"}, value="Heatsink contact", footprint="TestPoint:TestPoint_Pad_2.0x2.0mm", **tp)
        s.wired.add(f"{ref}.1")
    s.wire((28, 224), (138, 224))
    for k, ref in enumerate(("C104", "R131", "C105", "R132")):
        x = 84 + 18 * k
        s.part(ref, x, 234, {1: "HEATSINK", 2: "GND"})
        s.wire((x, 224), f"{ref}.1")
        s.to_gnd(f"{ref}.2")
    s.net("HEATSINK", (64, 224), "right")
    s.save()
    return s


def links():
    s = Sheet("links.kicad_sch", "Connectors: flight controller, CAN, debug", 7)
    tp = dict(lib_id="Connector:TestPoint", footprint="TestPoint:TestPoint_Pad_D1.0mm", bom=False)
    s.box("Flight controller", 8, 8, 240, 100, "J1 follows the Betaflight order: battery, GND, current, telemetry, M1 to M4.\nCheck the cable with a meter: the ARK order and mirrored cables put ground on a signal.")
    fc = ["FC_BAT", "GND", "CUR_AVG", "FC_TLM", "FC_M1", "FC_M2", "FC_M3", "FC_M4", "GND", "GND"]
    s.part("J1", 206, 56, dict(enumerate(fc, 1)))
    s.part("F1", 168, 50, {1: "+BATT", 2: "FC_BAT"}, rot=90, lib_id="Device:Fuse")
    s.wired.add("F1.1")
    s.net("+BATT", "F1.1", "up")
    s.wire("F1.2", "J1.1")
    s.net("FC_BAT", (172, 50), "right")
    s.part("D3", 144, 62, {1: "FC_M1", 2: "FC_M2", 3: "GND", 4: "FC_M3", 5: "FC_M4", 6: "FC_M4", 7: "FC_M3", 8: "GND", 9: "FC_M2", 10: "FC_M1"})
    s.part("D4", 144, 36, {1: "CUR_AVG", 2: "FC_TLM", 3: "GND", 4: None, 5: None, 6: None, 7: None, 8: "GND", 9: "FC_TLM", 10: "CUR_AVG"})
    s.part("RN1", 96, 62, {**{k: f"DSHOT{k}" for k in range(1, 5)}, **{9 - k: f"FC_M{k}" for k in range(1, 5)}}, rot=270, text=(0, 7))
    s.part("RN4", 96, 44, {**{k: f"TLM{k}" for k in range(1, 5)}, **{9 - k: "FC_TLM" for k in range(1, 5)}}, rot=270, text=(0, -9))
    s.wire("RN1.8", "D3.1")
    s.wire("RN1.7", "D3.2")
    s.wire("RN1.6", (124, 62), (124, 64), "D3.4")
    s.wire("RN1.5", (120, 64), (120, 66), "D3.5")
    s.wire("D3.10", "J1.5")
    s.wire("D3.9", "J1.6")
    s.wire("D3.7", (164, 64), (164, 62), "J1.7")
    s.wire("D3.6", (168, 66), (168, 64), "J1.8")
    for k in range(4):
        s.net(f"FC_M{k + 1}", (106, 58 + 2 * k), "right")
        s.net(f"FC_M{k + 1}", (176, 58 + 2 * k), "right")
    for m in range(5, 9):
        s.wire(f"RN4.{m}", (104, s.at(f"RN4.{m}")[1]))
    s.wire((104, 40), (104, 46))
    s.wire((104, 40), (116, 40), (116, 34), "D4.2")
    s.net("FC_TLM", (118, 34), "right")
    s.part("C151", 126, 23, {1: "CUR_AVG", 2: "GND"})
    s.wire("D4.1", (110, 32))
    s.net("CUR_AVG", (110, 32), "left")
    s.wire("C151.1", (134, 20), (134, 32))
    s.to_gnd("C151.2")
    s.wire("D4.10", (188, 32), (188, 54), "J1.3")
    s.wire("D4.9", (184, 34), (184, 56), "J1.4")
    for at in ((160, 32), (134, 20), (188, 42)):
        s.net("CUR_AVG", at, "right")
    s.net("FC_TLM", (172, 34), "right")
    s.text("Four telemetry pins share one wire: the flight controller asks one motor at a time.", 60, 90)

    s.box("CAN", 8, 104, 240, 184, "Pin 1 stays open: we neither take nor give bus power.\nClose JP1 across all three pads only when this board is at the end of the cable.")
    s.part("J2", 200, 154, {1: None, 2: "CANH", 3: "CANL", 4: "GND", 5: "GND", 6: "GND"}, text=(0, 7))
    s.part("D2", 164, 154, {1: "CANH", 2: "CANL", 3: "GND"}, lib_id="Power_Protection:NUP2105L", text=(-9, -1))
    s.wire("J2.2", (200, 140), (64, 140))
    s.wire("J2.3", (202, 128), (64, 128))
    s.wire((162, 140), "D2.1")
    s.wire((166, 128), "D2.2")
    s.net("CANH", (64, 140), "left")
    s.net("CANL", (64, 128), "left")
    for x in (112, 184):
        s.net("CANH", (x, 140), "up")
        s.net("CANL", (x, 128), "up")
    s.part("R129", 92, 150, {1: "CANH", 2: "TERM_H"})
    s.part("R130", 140, 150, {1: "TERM_L", 2: "CANL"}, rot=180, text=(8, -1))
    s.part("JP1", 116, 160, {1: "TERM_H", 2: "TERM_MID", 3: "TERM_L"}, lib_id="Jumper:SolderJumper_3_Open", value="CAN end resistor",
           footprint="Jumper:SolderJumper-3_P1.3mm_Open_Pad1.0x1.5mm", bom=False, text=(0, -7))
    s.part("C103", 116, 172, {1: "TERM_MID", 2: "GND"})
    s.wire((92, 140), "R129.1")
    s.wire("R129.2", (92, 160), "JP1.1")
    s.wire("R130.2", (140, 128))
    s.wire("R130.1", (140, 160), "JP1.3")
    s.wire("JP1.2", "C103.1")
    s.net("TERM_H", (96, 160), "right")
    s.net("TERM_L", (126, 160), "right")
    s.net("TERM_MID", (116, 167), "right")
    s.to_gnd("C103.2")

    s.box("Debug, on the snap-off section", 248, 8, 459, 184, "Only J3, D17 and D18 sit beyond the break line. Pin 1 tells the ST-Link the voltage level.\nIt must not be used to power the board.")
    dbg = ["DBG_VREF"] + [f"DBG_{k}{m}" for m in range(1, 5) for k in ("DIO", "CLK")] + ["GND", "GND", "GND"]
    s.part("J3", 428, 72, dict(enumerate(dbg, 1)))
    s.part("R128", 420, 40, {1: "+3V3", 2: "DBG_VREF"})
    s.wire("R128.2", (420, 63), "J3.1")
    s.net("DBG_VREF", (420, 58), "left")
    for rn, d, y, (a, b) in (("RN2", "D17", 52, (1, 2)), ("RN3", "D18", 92, (3, 4))):
        s.part(rn, 300, y, {1: f"SWDIO{a}", 2: f"SWCLK{a}", 3: f"SWDIO{b}", 4: f"SWCLK{b}", 5: f"DBG_CLK{b}", 6: f"DBG_DIO{b}", 7: f"DBG_CLK{a}", 8: f"DBG_DIO{a}"}, rot=270, text=(0, -10))
        w = [f"DBG_DIO{a}", f"DBG_CLK{a}", "GND", f"DBG_DIO{b}", f"DBG_CLK{b}"]
        s.part(d, 352, y, dict(enumerate(w + w[::-1], 1)))
        s.wire(f"{rn}.8", f"{d}.1")
        s.wire(f"{rn}.7", f"{d}.2")
        s.wire(f"{rn}.6", (322, y), (322, y + 2), f"{d}.4")
        s.wire(f"{rn}.5", (318, y + 2), (318, y + 4), f"{d}.5")
        for k, name in enumerate((w[0], w[1], w[3], w[4])):
            row = y + (-4, -2, 2, 4)[k]
            s.net(name, (326, row), "right")
            s.net(name, (368, row), "right")
    # flow-through protectors to the connector
    for pin, y0, bend, to in (("D17.10", 48, 406, 2), ("D17.9", 50, 402, 3), ("D17.7", 54, 398, 4), ("D17.6", 56, 394, 5),
                              ("D18.10", 88, 394, 6), ("D18.9", 90, 398, 7), ("D18.7", 94, 402, 8), ("D18.6", 96, 406, 9)):
        s.wire(pin, (bend, y0), (bend, s.at(f"J3.{to}")[1]), f"J3.{to}")
    s.part("TP13", 300, 150, {1: "+3V3"}, value="3.3 V", **tp)
    s.part("TP14", 330, 150, {1: "GND"}, value="GND", **tp)
    s.box("Mechanical", 8, 190, 240, 232)
    for k in range(4):
        s.part(f"H{k + 1}", 24 + 24 * k, 212, {}, lib_id="Mechanical:MountingHole", value="M3", footprint="MountingHole:MountingHole_3.2mm_M3", bom=False)
    for k in range(6):                                # three on each side of the board: both sides carry fine-pitch parts
        s.part(f"FID{k + 1}", 124 + 20 * k, 212, {}, lib_id="Mechanical:Fiducial", value="Fiducial", footprint="Fiducial:Fiducial_1mm_Mask2mm", bom=False)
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
