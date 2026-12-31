"""Build sisyphus.kicad_pcb from the schematic: every part, its nets, the outline and the places in tools/placement.json.

Run in KiCad's Python through `pcbp edit apply tools/place_board.py`. Coordinates in placement.json are millimetres
from the board centre, y down as in KiCad: {"U1": [x, y, degrees, "F" or "B"]}. Parts without a place wait beside the board.
"""
import json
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


def outline(board):
    h, r = SIDE / 2, CORNER

    def line(a, b):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(at(*a))
        s.SetEnd(at(*b))
        put(s)

    def put(s):
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(MM(0.1))
        board.Add(s)

    line((-h + r, -h), (h - r, -h))
    line((h, -h + r), (h, h - r))
    line((h - r, h), (-h + r, h))
    line((-h, h - r), (-h, -h + r))
    k = r * (1 - 2 ** -0.5)
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
        s.SetArcGeometry(at(sx * h, sy * (h - r)), at(sx * (h - k), sy * (h - k)), at(sx * (h - r), sy * h))
        put(s)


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
    outline(board)
    pcbnew.SaveBoard(str(PCB), board)
    print(f"{len(board.GetFootprints())} parts, {waiting} without a place")


main()
