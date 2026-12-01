"""Export fabrication files for JLCPCB from the KiCad project.

Writes into fab/: Gerbers + drill (zipped), JLC-style BOM and CPL,
schematic PDF and a top-view PDF of the board.
"""
import csv
import os
import subprocess
import zipfile
from collections import OrderedDict
from design import PARTS, PROJECT, NOT_POPULATED

HERE = os.path.dirname(os.path.abspath(__file__))
KICAD = os.path.join(HERE, "kicad")
FAB = os.path.join(HERE, "fab")
GERBER = os.path.join(FAB, "gerber")
PCB = os.path.join(KICAD, PROJECT + ".kicad_pcb")
SCH = os.path.join(KICAD, PROJECT + ".kicad_sch")
LAYERS = "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"


def cli(*args):
    subprocess.run(["kicad-cli", *args], check=True, capture_output=True)


def main():
    os.makedirs(GERBER, exist_ok=True)
    cli("pcb", "export", "gerbers", "-o", GERBER + "/", "--layers", LAYERS, "--subtract-soldermask", PCB)
    cli("pcb", "export", "drill", "-o", GERBER + "/", "--format", "excellon",
        "--drill-origin", "absolute", "--excellon-units", "mm", PCB)
    cli("pcb", "export", "pdf", "-o", os.path.join(FAB, "pcb-top.pdf"),
        "--layers", "F.Cu,F.Silkscreen,Edge.Cuts", PCB)
    cli("sch", "export", "pdf", "-o", os.path.join(FAB, "schema.pdf"), SCH)
    raw = os.path.join(FAB, "pos-raw.csv")
    cli("pcb", "export", "pos", "-o", raw, "--format", "csv", "--units", "mm", "--side", "both", PCB)

    with zipfile.ZipFile(os.path.join(FAB, PROJECT + "-gerber.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(os.listdir(GERBER)):
            z.write(os.path.join(GERBER, name), name)

    # Centroid / pick-and-place (accepted by PCBWay and JLCPCB):
    # Designator, Mid X, Mid Y, Layer, Rotation
    with open(raw) as f, open(os.path.join(FAB, PROJECT + "-centroid.csv"), "w", newline="") as out:
        w = csv.writer(out)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for row in csv.DictReader(f):
            if row["Ref"] in NOT_POPULATED:
                continue
            w.writerow([row["Ref"], f'{float(row["PosX"]):.3f}mm', f'{float(row["PosY"]):.3f}mm',
                        row["Side"].capitalize(), f'{float(row["Rot"]):.0f}'])
    os.remove(raw)

    # PCBWay assembly BOM: Item, Qty, Designator, Manufacturer, Mfg Part #,
    # Description/Value, Package, Type
    groups = OrderedDict()
    for ref, _lib, value, footprint, mpn, _nets, _sch, _pcb in PARTS:
        if ref in NOT_POPULATED:
            continue
        key = (mpn, value, footprint.split(":")[1])
        groups.setdefault(key, []).append(ref)
    with open(os.path.join(FAB, PROJECT + "-bom.csv"), "w", newline="") as out:
        w = csv.writer(out)
        w.writerow(["Item", "Qty", "Designator", "Manufacturer", "Mfg Part #",
                    "Description/Value", "Package", "Type", "Notes"])
        for i, ((mpn, value, fp), refs) in enumerate(groups.items(), 1):
            note = " ".join(NOTES[r] for r in refs if r in NOTES)
            w.writerow([i, len(refs), ",".join(refs), MAKERS.get(mpn, "any"), mpn,
                        value, fp, "THT" if refs[0] in THT else "SMD", note])
        for j, row in enumerate(EXTRA, len(groups) + 1):
            w.writerow([j, *row])


THT = {"J1", "J2"}

NOTES = {
    "J2": "Polarised connector: position 2 must be blocked with key K1 (see item K1 at the end of this BOM). "
          "Pad 2 has no connection.",
}

# Manual assembly items with no footprint of their own (not in the centroid file).
# Qty, Designator, Manufacturer, Mfg Part #, Description, Package, Type, Notes
EXTRA = [
    (1, "K1", "any", "Male pin header 1x1, 2.54 mm, gold",
     "Polarising key for J2", "Single male pin (cut from a 1x40 header)", "Manual",
     "After soldering J2, insert this pin fully into J2 position 2 (second hole from the "
     "square pad 1) and fix it with a drop of epoxy, so position 2 stays blocked. "
     "Do not solder it to the board."),
]
MAKERS = {
    "1935187": "Phoenix Contact",
    "PPTC061LFBN-RC": "Sullins",
    "MF-MSMF150-2": "Bourns",
    "SMBJ24A": "Littelfuse",
    "SS34": "onsemi",
    "CL21B104KBCNNNC": "Samsung Electro-Mechanics",
    "LM2936MP-3.3/NOPB": "Texas Instruments",
    "ATTINY1624-SSU": "Microchip",
    "L9637D013TR": "STMicroelectronics",
    "ESD1LIN24DYFRQ1": "Texas Instruments",
    "0805W8F4702T5E": "UNI-ROYAL",
    "0805W8F1003T5E": "UNI-ROYAL",
    "0805W8F1001T5E": "UNI-ROYAL",
    "BC847B": "Nexperia",
    "KT-0805R": "KENTO",
}


if __name__ == "__main__":
    main()
