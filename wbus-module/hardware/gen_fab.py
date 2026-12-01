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
                    "Description/Value", "Package", "Type"])
        for i, ((mpn, value, fp), refs) in enumerate(groups.items(), 1):
            w.writerow([i, len(refs), ",".join(refs), MAKERS.get(mpn, "any"), mpn,
                        value, fp, "THT" if refs[0] in THT else "SMD"])


THT = {"J1", "J2"}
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
