"""Draw the W-Bus module schematic for LTspice, with real wires.

Writes ltspice/wbus-module.asc (whole circuit, for reading; the ATtiny1624
and L9637D blocks have no SPICE model) plus the custom .asy symbols, and
ltspice/intrare-comutator.asc (switch input stage, can be simulated).

Every wire end and flag is checked against the intended netlist before
writing, using LTspice's connection rule: points connect when they are
wire ends, pins or flags lying on the same spot or on a wire segment.
"""
import os
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ltspice")

# Built-in LTspice symbols: pin offsets at rotation R0
BUILTIN = {
    "res": {"A": (16, 16), "B": (16, 96)},
    "cap": {"A": (16, 0), "B": (16, 64)},
    "polcap": {"+": (16, 0), "-": (16, 64)},
    "diode": {"A": (16, 0), "K": (16, 64)},
    "schottky": {"A": (16, 0), "K": (16, 64)},
    "zener": {"A": (16, 0), "K": (16, 64)},
    "LED": {"A": (16, 0), "K": (16, 64)},
    "npn": {"C": (64, 0), "B": (0, 48), "E": (64, 96)},
    "voltage": {"+": (0, 16), "-": (0, 96)},
}

# Custom block symbols: name -> (box x0, y0, x1, y1, [(pin, x, y, side, spice order)])
CUSTOM = {
    "ATtiny1624": ((-96, -128, 96, 128), [
        ("PB2", -96, -80, "LEFT"), ("PB3", -96, -48, "LEFT"), ("PA6", -96, -16, "LEFT"),
        ("PA4", -96, 16, "LEFT"), ("PA7", -96, 48, "LEFT"), ("PB0", -96, 80, "LEFT"),
        ("PB1", -96, 112, "LEFT"),
        ("PA1", 96, -80, "RIGHT"), ("PA2", 96, -48, "RIGHT"), ("PA3", 96, -16, "RIGHT"),
        ("PA5", 96, 16, "RIGHT"), ("PA0/UPDI", 96, 48, "RIGHT"),
        ("VCC", 0, -128, "TOP"), ("GND", 0, 128, "BOTTOM")]),
    "L9637D": ((-64, -64, 64, 64), [
        ("K", -64, -16, "LEFT"), ("LI", -64, 16, "LEFT"),
        ("RX", 64, -48, "RIGHT"), ("TX", 64, -16, "RIGHT"), ("VCC", 64, 16, "RIGHT"),
        ("LO", 64, 48, "RIGHT"),
        ("VS", 0, -64, "TOP"), ("GND", 0, 64, "BOTTOM")]),
    "LM2936": ((-48, -32, 48, 32), [
        ("IN", -48, 0, "LEFT"), ("OUT", 48, 0, "RIGHT"), ("GND", 0, 32, "BOTTOM")]),
    "CONN4": ((-64, -16, 0, 112), [
        ("1", 0, 0, "RIGHT"), ("2", 0, 32, "RIGHT"), ("3", 0, 64, "RIGHT"), ("4", 0, 96, "RIGHT")]),
    "CONN6": ((0, -16, 64, 176), [
        ("1", 0, 0, "LEFT"), ("2", 0, 32, "LEFT"), ("3", 0, 64, "LEFT"), ("4", 0, 96, "LEFT"),
        ("5", 0, 128, "LEFT"), ("6", 0, 160, "LEFT")]),
    "CONN3": ((0, -16, 64, 80), [
        ("1", 0, 0, "LEFT"), ("2", 0, 32, "LEFT"), ("3", 0, 64, "LEFT")]),
}


def rot(p, r):
    x, y = p
    return {"R0": (x, y), "R90": (-y, x), "R180": (-x, -y), "R270": (y, -x)}[r]


def pins_of(sym):
    if sym in BUILTIN:
        return BUILTIN[sym]
    return {name: (x, y) for name, x, y, _ in CUSTOM[sym][1]}


class Sheet:
    def __init__(self):
        self.parts, self.wires, self.flags, self.texts, self.expect = [], [], [], [], {}

    def part(self, sym, name, value, x, y, r="R0", nets=None):
        self.parts.append((sym, name, value, x, y, r))
        for pin, net in (nets or {}).items():
            self.expect[(name, pin)] = net

    def pin(self, name, pin):
        for sym, n, _v, x, y, r in self.parts:
            if n == name:
                dx, dy = rot(pins_of(sym)[pin], r)
                return (x + dx, y + dy)
        raise KeyError(name)

    def wire(self, *pts):
        for a, b in zip(pts, pts[1:]):
            assert a[0] == b[0] or a[1] == b[1], (a, b)
            self.wires.append((a, b))

    def flag(self, p, net):
        self.flags.append((p, net))

    def text(self, x, y, t):
        self.texts.append((x, y, t))

    # ---- connectivity check -------------------------------------------
    def check(self):
        pts = {}
        def node(p):
            pts.setdefault(p, p)
            return p
        parent = {}
        def find(a):
            parent.setdefault(a, a)
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        def union(a, b):
            parent[find(a)] = find(b)

        pinpos = {}
        for sym, name, _v, x, y, r in self.parts:
            for pin in pins_of(sym):
                pinpos[(name, pin)] = self.pin(name, pin)
        points = set(pinpos.values()) | {p for w in self.wires for p in w} | {p for p, _ in self.flags}
        for a, b in self.wires:
            union(("pt", a), ("pt", b))
            for p in points:
                if on_segment(p, a, b):
                    union(("pt", p), ("pt", a))
        for p, net in self.flags:
            union(("pt", p), ("net", net))
        got = {k: find(("pt", p)) for k, p in pinpos.items()}
        errors = []
        groups = {}
        for k, net in self.expect.items():
            groups.setdefault(net, set()).add(got[k])
        for net, g in groups.items():
            if len(g) != 1:
                errors.append(f"net {net} is split: {[k for k in self.expect if self.expect[k] == net]}")
        rev = {}
        for net, g in groups.items():
            for root in g:
                rev.setdefault(root, set()).add(net)
        for root, nets in rev.items():
            if len(nets) > 1:
                errors.append(f"nets shorted together: {sorted(nets)}")
        for k, p in pinpos.items():
            if k not in self.expect and any(find(("pt", p)) == find(("pt", q)) for q in points if q != p):
                errors.append(f"unused pin {k} is connected")
        # every wire end must land on a pin, a flag or another wire
        for w in self.wires:
            for p in w:
                others = [x for x in self.wires if x is not w and (on_segment(p, *x))]
                if p not in pinpos.values() and p not in [f[0] for f in self.flags] and not others:
                    errors.append(f"dangling wire end at {p}")
        return errors

    # ---- output --------------------------------------------------------
    def asc(self, path, directives=()):
        out = ["Version 4", "SHEET 1 1280 760"]
        out += [f"WIRE {a[0]} {a[1]} {b[0]} {b[1]}" for a, b in self.wires]
        out += [f"FLAG {p[0]} {p[1]} {'0' if n == 'GND' else n}" for p, n in self.flags]
        for sym, name, value, x, y, r in self.parts:
            out.append(f"SYMBOL {sym} {x} {y} {r}")
            out.append(f"SYMATTR InstName {name}")
            out.append(f"SYMATTR Value {value}")
        out += [f"TEXT {x} {y} Left 2 ;{t}" for x, y, t in self.texts]
        out += [f"TEXT {x} {y} Left 2 !{d}" for x, y, d in directives]
        with open(path, "w", encoding="latin-1") as f:
            f.write("\n".join(out) + "\n")

    def preview(self, path, scale=1.0):
        W, H, ox, oy = 1300, 780, 20, 20
        img = Image.new("RGB", (W, H), "white")
        d = ImageDraw.Draw(img)
        P = lambda p: (p[0] + ox, p[1] + oy)
        for sym, name, value, x, y, r in self.parts:
            if sym in CUSTOM:
                x0, y0, x1, y1 = CUSTOM[sym][0]
                d.rectangle([P((x + x0, y + y0)), P((x + x1, y + y1))], outline="#8a1c1c", width=2)
                for pn, px, py, side in CUSTOM[sym][1]:
                    q = (x + px, y + py)
                    tx = {"LEFT": (6, -7), "RIGHT": (-6 - 7 * len(pn), -7), "TOP": (-10, 4), "BOTTOM": (-12, -18)}[side]
                    d.text(P((q[0] + tx[0], q[1] + tx[1])), pn, fill="#555")
                d.text(P((x + x0, y + y0 - 16)), f"{name} {value}", fill="#000")
            else:
                pp = [self.pin(name, k) for k in pins_of(sym)]
                if len(pp) == 2:
                    a, b = pp
                    d.line([P(a), P(b)], fill="#8a1c1c", width=6)
                    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                    d.text(P((mx + 10, my - 14)), name, fill="#000")
                    d.text(P((mx + 10, my)), value, fill="#555")
                else:
                    for q in pp:
                        d.line([P(q), P((x + 32, y + 48))], fill="#8a1c1c", width=3)
                    d.ellipse([P((x + 12, y + 28)), P((x + 52, y + 68))], outline="#8a1c1c", width=2)
                    d.text(P((x + 66, y + 30)), f"{name} {value}", fill="#000")
        for a, b in self.wires:
            d.line([P(a), P(b)], fill="#1f5fbf", width=2)
        for p, n in self.flags:
            d.ellipse([P((p[0] - 3, p[1] - 3)), P((p[0] + 3, p[1] + 3))], fill="#2b9348")
            d.text(P((p[0] + 4, p[1] + 2)), n, fill="#2b9348")
        for x, y, t in self.texts:
            d.text(P((x, y)), t, fill="#000")
        img.save(path)


def on_segment(p, a, b):
    (x, y), (x1, y1), (x2, y2) = p, a, b
    if x1 == x2 == x:
        return min(y1, y2) <= y <= max(y1, y2)
    if y1 == y2 == y:
        return min(x1, x2) <= x <= max(x1, x2)
    return False


def write_symbols():
    for sym, ((x0, y0, x1, y1), pins) in CUSTOM.items():
        lines = ["Version 4", "SymbolType BLOCK", f"RECTANGLE Normal {x0} {y0} {x1} {y1}",
                 f"WINDOW 0 {x0} {y0 - 16} Left 2", f"WINDOW 3 {x0} {y1 + 16} Left 2",
                 "SYMATTR Prefix X", f"SYMATTR Value {sym}"]
        for i, (name, px, py, side) in enumerate(pins, 1):
            lines += [f"PIN {px} {py} {side} 8", f"PINATTR PinName {name}", f"PINATTR SpiceOrder {i}"]
        with open(os.path.join(OUT, sym + ".asy"), "w", encoding="latin-1") as f:
            f.write("\n".join(lines) + "\n")


def main_sheet():
    s = Sheet()
    # Supply: J1 -> F1 -> D1 -> VBAT -> U2 -> +3V3
    s.part("CONN4", "J1", "+12V/GND/IN/WBUS", 64, 64, nets={"1": "VIN", "2": "GND", "3": "IN_SW", "4": "WBUS"})
    s.part("res", "F1", "PTC_1.5A", 224, 48, "R90", {"B": "VIN", "A": "VIN_F"})
    s.part("zener", "D2", "SMBJ24A", 256, 128, "R180", {"K": "VIN_F", "A": "GND"})
    s.part("schottky", "D1", "SS34", 288, 80, "R270", {"A": "VIN_F", "K": "VBAT"})
    s.part("cap", "C1", "100n", 400, 64, nets={"A": "VBAT", "B": "GND"})
    s.part("LM2936", "U2", "LM2936-3.3", 528, 64, nets={"IN": "VBAT", "OUT": "+3V3", "GND": "GND"})
    s.part("polcap", "C4", "47u", 624, 64, nets={"+": "+3V3", "-": "GND"})
    s.part("cap", "C2", "100n", 688, 64, nets={"A": "+3V3", "B": "GND"})
    s.wire(s.pin("J1", "1"), s.pin("F1", "B"))
    s.wire(s.pin("F1", "A"), s.pin("D2", "K"), s.pin("D1", "A"))
    s.wire(s.pin("D1", "K"), s.pin("C1", "A"), s.pin("U2", "IN"))
    s.wire(s.pin("U2", "OUT"), s.pin("C4", "+"), s.pin("C2", "A"))
    s.flag(s.pin("J1", "2"), "GND")
    for p in (("D2", "A"), ("C1", "B"), ("U2", "GND"), ("C4", "-"), ("C2", "B")):
        s.flag(s.pin(*p), "GND")
    s.flag(s.pin("D1", "K"), "VBAT")
    s.flag(s.pin("C2", "A"), "+3V3")

    # W-Bus transceiver
    s.part("L9637D", "U3", "L9637D", 320, 320,
           nets={"K": "WBUS", "LI": "GND", "VS": "VBAT", "GND": "GND",
                 "RX": "K_RX", "TX": "K_TX", "VCC": "KVCC"})
    s.part("zener", "D3", "ESD1LIN24", 208, 368, "R180", {"K": "WBUS", "A": "GND"})
    s.part("cap", "C3", "100n", 224, 224, nets={"A": "VBAT", "B": "GND"})
    s.part("cap", "C5", "100n", 432, 336, nets={"A": "KVCC", "B": "GND"})
    j4 = s.pin("J1", "4")
    s.wire(j4, (160, j4[1]), (160, 304), s.pin("D3", "K"), s.pin("U3", "K"))
    for p in (("D3", "A"), ("U3", "LI"), ("U3", "GND"), ("C3", "B"), ("C5", "B")):
        s.flag(s.pin(*p), "GND")
    s.flag(s.pin("U3", "VS"), "VBAT")
    s.flag(s.pin("C3", "A"), "VBAT")

    # MCU
    s.part("ATtiny1624", "U1", "ATtiny1624", 720, 320,
           nets={"VCC": "+3V3", "GND": "GND", "PB2": "K_TX", "PB3": "K_RX", "PA6": "KVCC",
                 "PA4": "IN_MCU", "PA1": "EXT_TX_MCU", "PA2": "EXT_RX_MCU", "PA3": "EXT_WAKE_MCU",
                 "PA0/UPDI": "UPDI", "PA5": "LED_MCU"})
    s.flag(s.pin("U1", "VCC"), "+3V3")
    s.flag(s.pin("U1", "GND"), "GND")
    s.wire(s.pin("U3", "RX"), s.pin("U1", "PB3"))
    tx = s.pin("U3", "TX")
    s.wire(tx, (496, tx[1]), (496, 240), s.pin("U1", "PB2"))
    s.wire(s.pin("U3", "VCC"), s.pin("C5", "A"), (544, 336), (544, 304), s.pin("U1", "PA6"))

    # Switch input: NPN level shifter
    s.part("npn", "Q1", "BC847B", 480, 512, nets={"C": "IN_MCU", "B": "Q_B", "E": "GND"})
    s.part("res", "R3", "100k", 528, 416, nets={"A": "+3V3", "B": "IN_MCU"})
    s.part("cap", "C6", "100n", 592, 512, nets={"A": "IN_MCU", "B": "GND"})
    s.part("res", "R1", "47k", 400, 544, "R90", {"B": "IN_SW", "A": "Q_B"})
    s.part("res", "R2", "100k", 416, 544, nets={"A": "Q_B", "B": "GND"})
    j3 = s.pin("J1", "3")
    s.wire(j3, (112, j3[1]), (112, 560), s.pin("R1", "B"))
    s.wire(s.pin("R1", "A"), s.pin("R2", "A"), s.pin("Q1", "B"))
    s.wire(s.pin("Q1", "C"), s.pin("C6", "A"), (608, 336), s.pin("U1", "PA4"))
    s.wire(s.pin("R3", "B"), s.pin("Q1", "C"))
    s.flag(s.pin("R3", "A"), "+3V3")
    for p in (("Q1", "E"), ("C6", "B"), ("R2", "B")):
        s.flag(s.pin(*p), "GND")

    # LED, extension port, UPDI
    s.part("res", "R4", "1k", 928, 320, "R90", {"B": "LED_MCU", "A": "LED_A"})
    s.part("LED", "D4", "red", 944, 336, nets={"A": "LED_A", "K": "GND"})
    s.wire(s.pin("U1", "PA5"), s.pin("R4", "B"))
    s.wire(s.pin("R4", "A"), s.pin("D4", "A"))
    s.flag(s.pin("D4", "K"), "GND")
    # J2 pin 2 is the polarising key: no contact, blocked in the socket.
    s.part("CONN6", "J2", "EXT", 1024, 144,
           nets={"1": "VBAT", "3": "GND", "4": "EXT_TX", "5": "EXT_RX", "6": "EXT_WAKE"})
    for i, (r, mcu, ext, pin) in enumerate((("R5", "PA1", "EXT_TX", "4"), ("R6", "PA2", "EXT_RX", "5"),
                                             ("R7", "PA3", "EXT_WAKE", "6"))):
        s.part("res", r, "1k", 928, 224 + 32 * i, "R90", {"B": ext + "_MCU", "A": ext})
        s.wire(s.pin("U1", mcu), s.pin(r, "B"))
        s.wire(s.pin(r, "A"), s.pin("J2", pin))
    s.flag(s.pin("J2", "1"), "VBAT")
    s.flag(s.pin("J2", "3"), "GND")
    j2k = s.pin("J2", "2")
    s.text(j2k[0] + 80, j2k[1] + 8, "2 = cheie")
    s.part("CONN3", "J3", "UPDI", 1024, 400, nets={"1": "GND", "2": "UPDI", "3": "+3V3"})
    up = s.pin("U1", "PA0/UPDI")
    s.wire(up, (848, up[1]), (848, 432), s.pin("J3", "2"))
    s.flag(s.pin("J3", "1"), "GND")
    s.flag(s.pin("J3", "3"), "+3V3")

    s.text(16, -16, "Modul W-Bus WB-1 rev A - schema de citit (U1 si U3 nu au model SPICE)")
    s.text(16, 704, "Simularea intrarii comutatorului: intrare-comutator.asc")
    return s


def input_sheet():
    s = Sheet()
    s.part("voltage", "V1", "PULSE(0 {VIN} 10m 1m 1m 40m 100m)", 64, 64, nets={"+": "IN_SW", "-": "GND"})
    s.part("res", "R1", "47k", 240, 64, "R90", {"B": "IN_SW", "A": "Q_B"})
    s.part("res", "R2", "100k", 256, 64, nets={"A": "Q_B", "B": "GND"})
    s.part("npn", "Q1", "2N3904", 320, 32, nets={"C": "IN_MCU", "B": "Q_B", "E": "GND"})
    s.part("res", "R3", "100k", 368, -96, nets={"A": "VCC", "B": "IN_MCU"})
    s.part("cap", "C6", "100n", 448, 32, nets={"A": "IN_MCU", "B": "GND"})
    s.part("voltage", "V2", "3.3", 560, -96, nets={"+": "VCC", "-": "GND"})
    s.wire(s.pin("V1", "+"), s.pin("R1", "B"))
    s.wire(s.pin("R1", "A"), s.pin("R2", "A"), s.pin("Q1", "B"))
    s.wire(s.pin("R3", "B"), s.pin("Q1", "C"), s.pin("C6", "A"))
    s.wire(s.pin("R3", "A"), s.pin("V2", "+"))
    s.flag(s.pin("Q1", "C"), "IN_MCU")
    s.flag(s.pin("V1", "+"), "IN_SW")
    for p in (("V1", "-"), ("R2", "B"), ("Q1", "E"), ("C6", "B"), ("V2", "-")):
        s.flag(s.pin(*p), "GND")
    s.text(16, 240, "IN_MCU trebuie sa fie sub 0,9 V cu comutatorul pornit si ~3,3 V cu el oprit, la orice VIN")
    return s


def main():
    os.makedirs(OUT, exist_ok=True)
    write_symbols()
    ok = True
    for name, sheet, directives in (
            ("wbus-module", main_sheet(), ()),
            ("intrare-comutator", input_sheet(), ((16, 272, ".tran 100m"), (16, 304, ".step param VIN list 4 9 12 30")))):
        errors = sheet.check()
        print(name, "OK" if not errors else "\n  ".join(["ERRORS:"] + errors))
        ok &= not errors
        sheet.asc(os.path.join(OUT, name + ".asc"), directives)
        sheet.preview(os.path.join(OUT, name + "-preview.png"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
