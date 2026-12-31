"""Build sisyphus.kicad_pcb from the schematic: every part, its nets, the outline and the places in tools/placement.json.

Run in KiCad's Python through `pcbp edit apply tools/place_board.py`. Coordinates in placement.json are millimetres
from the board centre, y down as in KiCad: {"U1": [x, y, degrees, "F" or "B"]}. Parts without a place wait beside the board.
"""
import json
import math
import os
import re
import subprocess
import tempfile
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parents[1]
PCB = ROOT / "sisyphus.kicad_pcb"
CENTRE = (100.0, 100.0)
SIDE, CORNER = json.loads((ROOT / "tools/placement.json").read_text())["_side"], 1.5
MM = pcbnew.FromMM


def parse(text):
    stack, top = [], []
    for tok in re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', text):
        if tok == "(":
            stack.append(top)
            top = []
        elif tok == ")":
            done, top = top, stack.pop()
            top.append(done)
        else:
            top.append(json.loads(tok) if tok[0] == '"' else tok)
    return top[0]


def kid(node, name):
    return next((n for n in node if isinstance(n, list) and n[0] == name), [name, ""])


def kids(node, name):
    return [n for n in node if isinstance(n, list) and n[0] == name]


def at(x, y):
    return pcbnew.VECTOR2I(MM(CENTRE[0] + x), MM(CENTRE[1] + y))


def netlist():
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "n.net"
        subprocess.run([os.environ.get("KICAD_CLI", "kicad-cli"), "sch", "export", "netlist", "--format", "kicadsexpr", "-o", str(out), str(ROOT / "sisyphus.kicad_sch")],
                       check=True, capture_output=True)
        return parse(out.read_text())


def folder(lib):
    if lib == "sisyphus":
        return str(ROOT / "sisyphus.pretty")
    return str(Path(os.environ["KICAD10_FOOTPRINT_DIR"]) / f"{lib}.pretty")


# Snap-off debug section on the right edge (design/wired.md, section 6). Coordinates from the board centre, y down.
SLOT, TAB_W, TAB_H = 2.0, 9.4, 9.5             # routed slot, section depth, half its height
OUTER = [5.4 + 0.95 * k for k in range(5)]     # break holes of one outer bridge: 0.6 mm holes, 0.35 mm between
MIDDLE = [-3.7, -1.85, 0.0, 1.85, 3.7]         # wider webs: two debug tracks each on each outer layer, 0.4 mm from the holes
BRIDGES = ((-9.5, -5.1), (-4.0, 4.0), (5.1, 9.5))


def put(board, s):
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(MM(0.1))
    board.Add(s)


def line(board, a, b):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(at(*a))
    s.SetEnd(at(*b))
    put(board, s)


def outline(board):
    h, r = SIDE / 2, CORNER
    x1, x2 = h + SLOT, h + SLOT + TAB_W
    line(board, (-h + r, -h), (h - r, -h))
    line(board, (h - r, h), (-h + r, h))
    line(board, (-h, h - r), (-h, -h + r))
    for sy in (-1, 1):
        line(board, (h, sy * (h - r)), (h, sy * TAB_H))
        line(board, (h, sy * TAB_H), (x2, sy * TAB_H))
    line(board, (x2, -TAB_H), (x2, TAB_H))
    for (_, a), (b, _) in zip(BRIDGES, BRIDGES[1:]):      # closed slots between the bridges
        for p, q in (((h, a), (x1, a)), ((x1, a), (x1, b)), ((x1, b), (h, b)), ((h, b), (h, a))):
            line(board, p, q)
    k = r * (1 - 2 ** -0.5)
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
        s.SetArcGeometry(at(sx * h, sy * (h - r)), at(sx * (h - k), sy * (h - k)), at(sx * (h - r), sy * h))
        put(board, s)


def break_holes(board):
    """0.6 mm unplated holes just outside the edge, clear of the motor pads. Stubs of about 0.3 mm stay after the break: file them flat."""
    f = pcbnew.FOOTPRINT(board)
    f.SetFPID(pcbnew.LIB_ID("", "BreakHoles"))
    f.SetReference("MB1")
    f.SetValue("snap-off line")
    f.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    f.SetPosition(at(SIDE / 2 + 0.3, 0))
    f.Reference().SetVisible(False)
    f.Value().SetVisible(False)
    for y in [-v for v in OUTER] + MIDDLE + OUTER:
        p = pcbnew.PAD(f)
        p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
        p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        p.SetSize(pcbnew.VECTOR2I(MM(0.6), MM(0.6)))
        p.SetDrillSize(pcbnew.VECTOR2I(MM(0.6), MM(0.6)))
        p.SetLayerSet(pcbnew.PAD.UnplatedHoleMask())
        p.SetPosition(at(SIDE / 2 + 0.3, y))
        f.Add(p)
    board.Add(f)


def keepout(board, name, points, layers=None):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetZoneName(name)
    z.SetLayerSet(layers or pcbnew.LSET.AllCuMask(board.GetCopperLayerCount()))
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    o = z.Outline()
    o.NewOutline()
    for x, y in points:
        o.Append(at(x, y))
    board.Add(z)


def keepouts(board):
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):      # 6.5 mm circle for the screw and washer, outer layers only
        keepout(board, f"screw H{i + 1}", [(12.75 * sx + 3.25 * math.cos(a * math.pi / 24), 12.75 * sy + 3.25 * math.sin(a * math.pi / 24)) for a in range(48)], pcbnew.LSET.ExternalCuMask())
        keepout(board, f"hole H{i + 1}", [(12.75 * sx + 2.0 * math.cos(a * math.pi / 24), 12.75 * sy + 2.0 * math.sin(a * math.pi / 24)) for a in range(48)])
    h = SIDE / 2
    for name, (a, b) in (("break line top", BRIDGES[0]), ("break line bottom", BRIDGES[2])):
        keepout(board, name, [(h - 0.1, a), (h + SLOT, a), (h + SLOT, b), (h - 0.1, b)])


def text(board, words, x, y, layer, size=0.8, turn=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(words)
    t.SetPosition(at(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
    t.SetTextThickness(MM(0.15 if size >= 0.8 else 0.12))
    t.SetTextAngleDegrees(turn)
    t.SetMirrored(layer == pcbnew.B_SilkS)
    board.Add(t)
    return t


def labels(board):
    """Print the names a person needs while soldering or probing, each in the nearest free spot."""
    taken = {pcbnew.F_SilkS: [], pcbnew.B_SilkS: []}
    hidden = {pcbnew.F_SilkS: [], pcbnew.B_SilkS: []}
    for f in board.GetFootprints():
        side = pcbnew.B_SilkS if f.IsFlipped() else pcbnew.F_SilkS
        for p in f.Pads():
            for s in (taken if p.GetDrillSize().x else [side]):
                r = p.GetBoundingBox()
                r.Inflate(MM(0.1))
                taken[s].append(r)
        for d in f.GraphicalItems():
            if d.GetLayer() in taken and d.IsVisible() if isinstance(d, pcbnew.PCB_TEXT) else d.GetLayer() in taken:
                taken[d.GetLayer()].append(d.GetBoundingBox())
            if d.GetLayer() in (pcbnew.F_Fab, pcbnew.B_Fab) and not isinstance(d, pcbnew.PCB_TEXT):
                hidden[side].append(d.GetBoundingBox())
    names = {}
    for f in board.GetFootprints():
        ref, val = f.GetReference(), f.GetValue()
        if ref[:2] == "TP":
            names[ref] = val.replace("SWDIO", "D").replace("SWCLK", "C").replace("NRST", "R")
        elif val.startswith("Motor "):
            names[ref] = val[6] + val[8]
        elif ref in ("J16", "J17"):
            names[ref] = "+" if ref == "J16" else "-"
    h, missed = SIDE / 2 - 0.25, []
    for ref in sorted(names, key=lambda r: (r not in ("J16", "J17"), r[0] != "T", int(re.sub(r"\D", "", r)))):
        f = board.FindFootprintByReference(ref)
        layer = pcbnew.B_SilkS if f.IsFlipped() else pcbnew.F_SilkS
        c = f.Pads()[0].GetPosition()
        cx, cy = pcbnew.ToMM(c.x) - CENTRE[0], pcbnew.ToMM(c.y) - CENTRE[1]
        spots = sorted((math.hypot(x, y), x, y) for x in [i * 0.2 for i in range(-25, 26)] for y in [i * 0.2 for i in range(-25, 26)])
        done = False
        for ideal in (True, False):
            for d, dx, dy in spots:
                if d > (2.9 if ref[0] == "T" else 5):
                    break
                for turn in (0, 90):
                    t = text(board, names[ref], cx + dx, cy + dy, layer, 1.6 if ref in ("J16", "J17") else 0.8, turn)
                    r = t.GetBoundingBox()
                    inside = all(abs(v) < h for v in (pcbnew.ToMM(r.GetLeft()) - 100, pcbnew.ToMM(r.GetRight()) - 100, pcbnew.ToMM(r.GetTop()) - 100, pcbnew.ToMM(r.GetBottom()) - 100))
                    if inside and not any(r.Intersects(q) for q in taken[layer] + (hidden[layer] if ideal else [])):
                        taken[layer].append(r)
                        done = True
                        break
                    board.Delete(t)
                if done:
                    break
            if done:
                break
        if not done:
            missed.append(ref)
    print("labels:", len(names) - len(missed), "printed, no room for", missed)


def quiet_silk(f):
    """Too dense for printed names: they go to the assembly drawing (F.Fab, B.Fab). Pin 1 and polarity marks stay."""
    f.Reference().SetLayer(pcbnew.B_Fab if f.IsFlipped() else pcbnew.F_Fab)
    f.Reference().SetTextSize(pcbnew.VECTOR2I(MM(0.4), MM(0.4)))
    f.Reference().SetTextThickness(MM(0.06))
    f.Reference().SetPosition(f.GetPosition())
    f.Value().SetVisible(False)
    if f.GetReference()[:2] == "RS":
        for d in [d for d in f.GraphicalItems() if d.GetLayer() == pcbnew.F_SilkS]:
            f.Delete(d)


def main():
    tree = netlist()
    places = {k: v for k, v in json.loads((ROOT / "tools/placement.json").read_text()).items() if k[0] != "_"}
    board = pcbnew.LoadBoard(str(PCB))
    for item in [*board.GetFootprints(), *board.GetDrawings(), *board.Zones(), *board.GetTracks()]:
        board.Delete(item)
    nets, pads = {}, {}
    for n in kids(kid(tree, "nets"), "net"):
        name = kid(n, "name")[1]
        nets[name] = pcbnew.NETINFO_ITEM(board, name)
        board.Add(nets[name])
        for node in kids(n, "node"):
            pads[kid(node, "ref")[1], kid(node, "pin")[1]] = (nets[name], kid(node, "pinfunction")[1], kid(node, "pintype")[1])
    waiting = 0
    for c in kids(kid(tree, "components"), "comp"):
        ref, lib = kid(c, "ref")[1], kid(c, "footprint")[1]
        nick, name = lib.split(":")
        f = pcbnew.FootprintLoad(folder(nick), name)
        assert f, f"no footprint {lib} for {ref}"
        f.SetFPID(pcbnew.LIB_ID(nick, name))
        f.SetReference(ref)
        f.SetValue(kid(c, "value")[1])
        for x in kids(kid(c, "fields"), "field"):
            key, val = kid(x, "name")[1], x[2] if len(x) > 2 else ""
            if key not in ("Footprint",):
                f.SetField(key, val)
                f.GetField(key).SetVisible(False)
        sheet = kid(c, "sheetpath")
        f.SetPath(pcbnew.KIID_PATH(kid(sheet, "tstamps")[1] + kid(c, "tstamps")[1]))
        f.SetSheetname(kid(sheet, "names")[1])
        props = {kid(x, "name")[1] for x in kids(c, "property")}
        f.SetDNP("dnp" in props)
        f.SetExcludedFromBOM("exclude_from_bom" in props)
        f.SetExcludedFromPosFiles("exclude_from_pos_files" in props or f.IsExcludedFromPosFiles())
        for p in f.Pads():
            if (ref, p.GetNumber()) in pads:
                net, fn, kind = pads[ref, p.GetNumber()]
                p.SetNet(net)
                p.SetPinFunction(fn)
                p.SetPinType(kind)
        board.Add(f)
        x, y, turn, side = places.get(ref) or (30 + waiting % 20 * 9, -21 + waiting // 20 * 9, 0, "F")
        waiting += ref not in places
        f.SetPosition(at(x, y))
        if side == "B":
            f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetOrientationDegrees(turn + 180 * (side == "B"))   # KiCad's flip mirrors top to bottom; places are mirrored left to right
        quiet_silk(f)
    outline(board)
    break_holes(board)
    keepouts(board)
    if not os.environ.get("NOLAB"):
        labels(board)
    pcbnew.SaveBoard(str(PCB), board)
    print(f"{len(board.GetFootprints())} parts, {waiting} without a place")


main()
