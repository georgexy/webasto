"""Build the KiCad 7 board from design.py: footprints, nets, outline, silkscreen,
autorouting with Freerouting, GND planes and a DRC report.

Run with the system Python that ships pcbnew:
    /usr/bin/python3 gen_pcb.py [path/to/freerouting.jar]
Without the jar the board is saved unrouted.
"""
import os
import re
import subprocess
import sys
import pcbnew
from design import PARTS, BOARD_X, BOARD_Y, BOARD_W, BOARD_H, PROJECT, TITLE, REV

FP_DIR = "/usr/share/kicad/footprints"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kicad")
mm = pcbnew.FromMM

# Supply path, also feeds the extension port (a GSM modem peaks near 2 A).
# GND is carried by the copper pours on both layers.
POWER_NETS = {"VIN", "VIN_F", "VBAT"}


def netclasses(board):
    ns = board.GetDesignSettings().m_NetSettings
    d = ns.m_DefaultNetClass
    d.SetTrackWidth(mm(0.3))
    d.SetClearance(mm(0.2))
    d.SetViaDiameter(mm(0.6))
    d.SetViaDrill(mm(0.3))
    p = pcbnew.NETCLASS("Power")
    p.SetTrackWidth(mm(0.8))
    p.SetClearance(mm(0.25))
    p.SetViaDiameter(mm(0.8))
    p.SetViaDrill(mm(0.4))
    ns.m_NetClasses["Power"] = p
    return p


def gnd_zone(board, gnd, layer):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNetCode(gnd.GetNetCode())
    z.SetLocalClearance(mm(0.3))
    z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    o = z.Outline()
    o.NewOutline()
    for x, y in ((BOARD_X, BOARD_Y), (BOARD_X + BOARD_W, BOARD_Y),
                 (BOARD_X + BOARD_W, BOARD_Y + BOARD_H), (BOARD_X, BOARD_Y + BOARD_H)):
        o.Append(mm(x), mm(y))
    board.Add(z)


def autoroute(board, jar):
    dsn = os.path.join(OUT, PROJECT + ".dsn")
    ses = os.path.join(OUT, PROJECT + ".ses")
    if not pcbnew.ExportSpecctraDSN(board, dsn):
        sys.exit("DSN export failed")
    # The exporter leaves the Power class empty; move the power nets into it.
    text = open(dsn).read()
    m = re.search(r"\(class kicad_default \"\"(.*?)\(circuit", text, re.S)
    rest = [n for n in m.group(1).split() if n not in POWER_NETS]
    text = text[:m.start(1)] + " " + " ".join(rest) + "\n      " + text[m.end(1):]
    text = text.replace("(class Power\n", "(class Power " + " ".join(sorted(POWER_NETS)) + "\n", 1)
    open(dsn, "w").write(text)
    # Freerouting 1.9 always opens a window; xvfb-run gives it a virtual display.
    subprocess.run(["xvfb-run", "-a", "java", "-jar", jar,
                    "-de", dsn, "-do", ses, "-mp", "40"],
                   check=True, timeout=900, cwd=OUT)
    # pcbnew.ImportSpecctraSES only works inside the KiCad GUI, so parse the
    # session file here and add its wires and vias to the board.
    added = import_ses(board, ses)
    print(f"imported {added[0]} track segments and {added[1]} vias")
    os.remove(dsn)
    os.remove(ses)


def sexpr(text):
    tokens = re.findall(r'\(|\)|"[^"]*"|[^\s()]+', text)
    stack = [[]]
    for t in tokens:
        if t == "(":
            stack.append([])
        elif t == ")":
            done = stack.pop()
            stack[-1].append(done)
        else:
            stack[-1].append(t.strip('"'))
    return stack[0][0]


def find(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


def import_ses(board, path):
    ses = sexpr(open(path).read())
    routes = find(ses, "routes")[0]
    unit = 1e-4  # "resolution um 10": 0.1 um per unit, in mm
    layers = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu}
    vias = {}
    for ps in find(find(routes, "library_out")[0], "padstack"):
        m = re.match(r"Via\[0-1\]_(\d+):(\d+)_um", ps[1])
        vias[ps[1]] = (int(m.group(1)) / 1000, int(m.group(2)) / 1000)
    pt = lambda x, y: pcbnew.VECTOR2I(mm(float(x) * unit), mm(-float(y) * unit))
    tracks = nvias = 0
    for net in find(find(routes, "network_out")[0], "net"):
        code = board.FindNet(net[1]).GetNetCode()
        for wire in find(net, "wire"):
            path_ = find(wire, "path")[0]
            layer, width, coords = path_[1], float(path_[2]) * unit, path_[3:]
            xy = list(zip(coords[0::2], coords[1::2]))
            for a, b in zip(xy, xy[1:]):
                t = pcbnew.PCB_TRACK(board)
                t.SetStart(pt(*a))
                t.SetEnd(pt(*b))
                t.SetWidth(mm(width))
                t.SetLayer(layers[layer])
                t.SetNetCode(code)
                board.Add(t)
                tracks += 1
        for v in find(net, "via"):
            dia, drill = vias[v[1]]
            via = pcbnew.PCB_VIA(board)
            via.SetPosition(pt(v[2], v[3]))
            via.SetWidth(mm(dia))
            via.SetDrill(mm(drill))
            via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            via.SetNetCode(code)
            board.Add(via)
            nvias += 1
    return tracks, nvias


def edge(board, x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
    s.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(mm(0.1))
    board.Add(s)


def text(board, x, y, t, size=1.0):
    tx = pcbnew.PCB_TEXT(board)
    tx.SetText(t)
    tx.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    tx.SetLayer(pcbnew.F_SilkS)
    tx.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    tx.SetTextThickness(mm(size * 0.15))
    board.Add(tx)


def main():
    board = pcbnew.BOARD()
    power = netclasses(board)
    nets = {}

    def net(name):
        if name not in nets:
            n = pcbnew.NETINFO_ITEM(board, name)
            if name in POWER_NETS:
                n.SetNetClass(power)
            board.Add(n)
            nets[name] = n
        return nets[name]

    fps = {}
    for ref, _lib, value, footprint, _mpn, pins, _sch, (x, y, rot) in PARTS:
        lib, name = footprint.split(":")
        fp = pcbnew.FootprintLoad(os.path.join(FP_DIR, lib + ".pretty"), name)
        if fp is None:
            sys.exit(f"footprint not found: {footprint}")
        fp.SetReference(ref)
        fp.SetValue(value)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        fp.SetOrientationDegrees(rot)
        if ref.startswith("H"):
            fp.Reference().SetVisible(False)
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
        fp.Reference().SetTextThickness(mm(0.15))
        board.Add(fp)
        for pad in fp.Pads():
            n = pins.get(pad.GetNumber())
            if n:
                pad.SetNet(net(n))
            # Connector ground pins carry the extension's return current:
            # tie them solidly to the GND pours instead of thermal spokes.
            if n == "GND" and ref in ("J1", "J2"):
                pad.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
        fps[ref] = fp

    x0, y0, x1, y1 = BOARD_X, BOARD_Y, BOARD_X + BOARD_W, BOARD_Y + BOARD_H
    edge(board, x0, y0, x1, y0)
    edge(board, x1, y0, x1, y1)
    edge(board, x1, y1, x0, y1)
    edge(board, x0, y1, x0, y0)
    text(board, 123.0, 130.6, f"WB-1 rev {REV}", 1.0)
    text(board, 144.25, 121.04, "K", 0.8)  # J2 position 2 = polarising key

    # Courtyard overlap / outline check
    problems = []
    boxes = {}
    for ref, fp in fps.items():
        fp.BuildCourtyardCaches()
        poly = fp.GetCourtyard(pcbnew.F_CrtYd)
        bb = poly.BBox() if poly.OutlineCount() else fp.GetBoundingBox(False, False)
        b = (pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY()),
             pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom()))
        boxes[ref] = b
    refs = sorted(boxes)
    for i, a in enumerate(refs):
        ax0, ay0, ax1, ay1 = boxes[a]
        if a != "J1" and (ax0 < x0 - 0.01 or ay0 < y0 - 0.01 or ax1 > x1 + 0.01 or ay1 > y1 + 0.01):
            problems.append(f"{a} outside board {tuple(round(v, 2) for v in boxes[a])}")
        for b in refs[i + 1:]:
            bx0, by0, bx1, by1 = boxes[b]
            if ax0 < bx1 and bx0 < ax1 and ay0 < by1 and by0 < ay1:
                problems.append(f"{a} overlaps {b}")
    for ref in refs:
        print(ref, tuple(round(v, 2) for v in boxes[ref]))
    print("\n".join(problems) or "no courtyard overlaps")

    if problems:
        return 1

    os.makedirs(OUT, exist_ok=True)
    board.GetTitleBlock().SetTitle(TITLE)
    board.GetTitleBlock().SetRevision(REV)
    if len(sys.argv) > 1:
        autoroute(board, sys.argv[1])
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        gnd_zone(board, nets["GND"], layer)

    # Filling a board built in memory crashes pcbnew 7; fill after reloading.
    path = os.path.join(OUT, PROJECT + ".kicad_pcb")
    pcbnew.SaveBoard(path, board)
    board = pcbnew.LoadBoard(path)
    board.BuildConnectivity()
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(path, board)
    report = os.path.join(OUT, "drc-report.txt")
    pcbnew.WriteDRCReport(board, report, pcbnew.EDA_UNITS_MILLIMETRES, True)
    print(open(report).read()[-1500:])
    return 0


if __name__ == "__main__":
    sys.exit(main())
