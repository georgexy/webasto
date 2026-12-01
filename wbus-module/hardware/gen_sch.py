"""Build the KiCad 7 schematic from design.py.

Every pin gets a net label at its connection point (no wires), unused pins
get a no-connect flag. Symbols are copied from the KiCad 7 libraries and
embedded, so the file opens without extra library setup.
"""
import os
import re
import uuid
from design import PARTS, L9637_PINS, PROJECT, TITLE, REV

SYM_DIR = "/usr/share/kicad/symbols"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kicad")
ROOT = str(uuid.uuid4())


def uid():
    return str(uuid.uuid4())


def block(text, start):
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "(":
            depth += 1
        elif text[i] == ")":
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
    raise ValueError("unbalanced")


def lib_symbol(lib_id):
    lib, name = lib_id.split(":")
    text = open(os.path.join(SYM_DIR, lib + ".kicad_sym")).read()
    i = text.find(f'(symbol "{name}"')
    sym = block(text, i)
    m = re.search(r'\(extends "([^"]+)"\)', sym)
    if m:
        base = m.group(1)
        body = block(text, text.find(f'(symbol "{base}"'))
        body = body.replace(f'"{base}_', f'"{name}_')
        body = body.replace(f'(symbol "{base}"', f'(symbol "{name}"', 1)
        body = re.sub(r'\(property "Value" "[^"]*"', f'(property "Value" "{name}"', body, count=1)
        sym = body
    return sym.replace(f'(symbol "{name}"', f'(symbol "{lib_id}"', 1)


def l9637_symbol():
    pins = []
    left = [p for p in L9637_PINS if p[3] == "left"]
    right = [p for p in L9637_PINS if p[3] == "right"]
    for side, plist in ((0, left), (180, right)):
        x = -12.7 if side == 0 else 12.7
        for k, (num, name, kind, _) in enumerate(plist):
            y = 3.81 - k * 2.54
            pins.append(
                f'(pin {kind} line (at {x} {y} {side}) (length 2.54) '
                f'(name "{name}" (effects (font (size 1.27 1.27)))) '
                f'(number "{num}" (effects (font (size 1.27 1.27)))))')
    return (
        '(symbol "wbus:L9637D" (in_bom yes) (on_board yes)\n'
        '  (property "Reference" "U" (at -10.16 7.62 0) (effects (font (size 1.27 1.27)) (justify left)))\n'
        '  (property "Value" "L9637D" (at 2.54 7.62 0) (effects (font (size 1.27 1.27)) (justify left)))\n'
        '  (property "Footprint" "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
        '  (property "Datasheet" "https://www.st.com/resource/en/datasheet/l9637.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
        '  (symbol "L9637D_0_1" (rectangle (start -10.16 6.35) (end 10.16 -6.35) (stroke (width 0.254) (type default)) (fill (type background))))\n'
        '  (symbol "L9637D_1_1"\n    ' + "\n    ".join(pins) + '))')


def pins_of(sym):
    out = {}
    for m in re.finditer(r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) (\d+)\).*?\(number "([^"]*)"', sym, re.S):
        out.setdefault(m.group(4), (float(m.group(1)), float(m.group(2)), int(m.group(3))))
    return out


def fmt(v):
    return f"{round(v, 4):g}"


def main():
    lib_syms, items = {}, []
    for ref, lib_id, value, footprint, mpn, nets, (x, y), _pcb in PARTS:
        if lib_id not in lib_syms:
            lib_syms[lib_id] = l9637_symbol() if lib_id == "wbus:L9637D" else lib_symbol(lib_id)
        pins = pins_of(lib_syms[lib_id])
        pin_uuids = "".join(f' (pin "{n}" (uuid {uid()}))' for n in pins)
        bom = "no" if mpn == "DNP" else "yes"
        horizontal = all(p[2] in (0, 180) for p in pins.values()) and len(pins) == 2
        if ref[0] in "UJH":
            rx, ry, vx, vy, rj = x, y - 8.89, x, y + 8.89, ""
        elif horizontal:
            rx, ry, vx, vy, rj = x, y - 3.81, x, y + 3.81, ""
        else:
            rx, ry, vx, vy, rj = x + 3.81, y - 1.27, x + 3.81, y + 1.27, " (justify left)"
        items.append(
            f'(symbol (lib_id "{lib_id}") (at {fmt(x)} {fmt(y)} 0) (unit 1) (in_bom {bom}) (on_board yes) (dnp no) (uuid {uid()})\n'
            f'  (property "Reference" "{ref}" (at {fmt(rx)} {fmt(ry)} 0) (effects (font (size 1.27 1.27)){rj}))\n'
            f'  (property "Value" "{value}" (at {fmt(vx)} {fmt(vy)} 0) (effects (font (size 1.27 1.27)){rj}))\n'
            f'  (property "Footprint" "{footprint}" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'  (property "Datasheet" "~" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'  (property "MPN" "{mpn}" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.27 1.27)) hide)){pin_uuids}\n'
            f'  (instances (project "{PROJECT}" (path "/{ROOT}" (reference "{ref}") (unit 1)))))')
        for num, (px, py, rot) in pins.items():
            cx, cy = x + px, y - py
            net = nets.get(num)
            if net is None:
                items.append(f'(no_connect (at {fmt(cx)} {fmt(cy)}) (uuid {uid()}))')
                continue
            angle = {0: 180, 180: 0, 90: 270, 270: 90}[rot]
            just = "left" if angle in (0, 90) else "right"
            items.append(
                f'(label "{net}" (at {fmt(cx)} {fmt(cy)} {angle}) (fields_autoplaced) '
                f'(effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid {uid()}))')

    sch = (
        f'(kicad_sch (version 20230121) (generator eeschema)\n'
        f'(uuid {ROOT})\n(paper "A4")\n'
        f'(title_block (title "{TITLE}") (rev "{REV}") (comment 1 "Thermo Top V / TT Evo / TT Vevo - W-Bus starter"))\n'
        f'(lib_symbols\n' + "\n".join(lib_syms.values()) + ')\n'
        + "\n".join(items) +
        f'\n(sheet_instances (path "/" (page "1")))\n)\n')
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, PROJECT + ".kicad_sch"), "w") as f:
        f.write(sch)


if __name__ == "__main__":
    main()
