"""Single source of truth for the W-Bus module: parts, nets and placement.

Used by gen_sch.py (schematic) and gen_pcb.py (board). Positions on the
board are in mm, board origin at (100, 100).
"""

PROJECT = "wbus-module"
TITLE = "Modul W-Bus WB-1"
REV = "A"

BOARD_X, BOARD_Y = 100.0, 100.0
BOARD_W, BOARD_H = 45.0, 34.0

# ref, lib_id, value, footprint, mpn, {pin: net}, schematic (x, y), pcb (x, y, rot)
PARTS = [
    # Connectors
    ("J1", "Connector:Screw_Terminal_01x04", "+12V/GND/IN/WBUS",
     "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-4-5.08_1x04_P5.08mm_Horizontal",
     "1935187", {"1": "VIN", "2": "GND", "3": "IN_SW", "4": "WBUS"},
     (30.48, 63.5), (105.5, 104.5, 270)),
    # Extension port: female 1x6, position 2 is a polarising key (blocked, no contact)
    ("J2", "Connector_Generic:Conn_01x06", "EXT (2=cheie/key)",
     "Connector_PinSocket_2.54mm:PinSocket_1x06_P2.54mm_Vertical",
     "PPTC061LFBN-RC", {"1": "VBAT", "3": "GND", "4": "EXT_TX", "5": "EXT_RX", "6": "EXT_WAKE"},
     (279.4, 101.6), (141.5, 118.5, 0)),
    ("J3", "Connector_Generic:Conn_01x03", "UPDI",
     "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
     "DNP", {"1": "GND", "2": "UPDI", "3": "+3V3"},
     (279.4, 139.7), (128.0, 128.5, 90)),
    # Input protection and supply
    ("F1", "Device:Polyfuse", "1.5A hold",
     "Fuse:Fuse_1812_4532Metric", "MF-MSMF150-2",
     {"1": "VIN", "2": "VIN_F"}, (55.88, 45.72), (114.9, 103.6, 0)),
    ("D2", "Device:D_TVS", "SMBJ24A",
     "Diode_SMD:D_SMB", "SMBJ24A",
     {"1": "VIN_F", "2": "GND"}, (71.12, 58.42), (115.2, 108.6, 0)),
    ("D1", "Device:D_Schottky", "SS34",
     "Diode_SMD:D_SMA", "SS34",
     {"1": "VBAT", "2": "VIN_F"}, (86.36, 45.72), (121.5, 103.6, 0)),
    ("C1", "Device:C", "100n 50V",
     "Capacitor_SMD:C_0805_2012Metric", "CL21B104KBCNNNC",
     {"1": "VBAT", "2": "GND"}, (101.6, 58.42), (121.0, 107.0, 0)),
    ("U2", "Regulator_Linear:LM2936-3.3", "LM2936MP-3.3",
     "Package_TO_SOT_SMD:SOT-223-3_TabPin2", "LM2936MP-3.3/NOPB",
     {"1": "VBAT", "2": "GND", "3": "+3V3"}, (127.0, 45.72), (130.0, 106.0, 0)),
    ("C4", "Device:C_Polarized", "47u 16V",
     "Capacitor_SMD:CP_Elec_5x5.4", "47uF 16V 5x5.4mm",
     {"1": "+3V3", "2": "GND"}, (152.4, 58.42), (138.6, 112.5, 90)),
    ("C2", "Device:C", "100n 50V",
     "Capacitor_SMD:C_0805_2012Metric", "CL21B104KBCNNNC",
     {"1": "+3V3", "2": "GND"}, (165.1, 58.42), (125.5, 112.0, 0)),
    # MCU
    ("U1", "MCU_Microchip_ATtiny:ATtiny1624-SS", "ATtiny1624-SSU",
     "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", "ATTINY1624-SSU",
     {"1": "+3V3", "14": "GND", "10": "UPDI",
      "11": "EXT_TX_MCU", "12": "EXT_RX_MCU", "13": "EXT_WAKE_MCU",
      "2": "IN_MCU", "3": "LED_MCU", "4": "KVCC",
      "6": "K_RX", "7": "K_TX"},
     (203.2, 101.6), (126.0, 119.0, 0)),
    # W-Bus transceiver
    ("U3", "wbus:L9637D", "L9637D",
     "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "L9637D013TR",
     {"1": "K_RX", "3": "KVCC", "4": "K_TX", "5": "GND",
      "6": "WBUS", "7": "VBAT", "8": "GND"},
     (127.0, 101.6), (116.0, 120.0, 0)),
    ("C3", "Device:C", "100n 50V",
     "Capacitor_SMD:C_0805_2012Metric", "CL21B104KBCNNNC",
     {"1": "VBAT", "2": "GND"}, (101.6, 96.52), (116.0, 115.2, 0)),
    ("C5", "Device:C", "100n 50V",
     "Capacitor_SMD:C_0805_2012Metric", "CL21B104KBCNNNC",
     {"1": "KVCC", "2": "GND"}, (152.4, 106.68), (116.0, 124.8, 0)),
    ("D3", "Device:D_TVS", "ESD1LIN24",
     "Diode_SMD:D_SOD-323", "ESD1LIN24DYFRQ1",
     {"1": "WBUS", "2": "GND"}, (86.36, 121.92), (111.0, 128.6, 0)),
    # Switch input: NPN level shifter (works from ~4 V to 30 V on IN)
    ("R1", "Device:R", "47k",
     "Resistor_SMD:R_0805_2012Metric", "0805W8F4702T5E",
     {"1": "IN_SW", "2": "Q_B"}, (55.88, 154.94), (115.5, 128.6, 0)),
    ("R2", "Device:R", "100k",
     "Resistor_SMD:R_0805_2012Metric", "0805W8F1003T5E",
     {"1": "Q_B", "2": "GND"}, (71.12, 167.64), (119.5, 128.6, 0)),
    ("Q1", "Device:Q_NPN_BEC", "BC847B",
     "Package_TO_SOT_SMD:SOT-23", "BC847B",
     {"1": "Q_B", "2": "GND", "3": "IN_MCU"}, (86.36, 154.94), (123.5, 126.0, 0)),
    ("R3", "Device:R", "100k",
     "Resistor_SMD:R_0805_2012Metric", "0805W8F1003T5E",
     {"1": "+3V3", "2": "IN_MCU"}, (101.6, 142.24), (120.0, 112.0, 0)),
    ("C6", "Device:C", "100n 50V",
     "Capacitor_SMD:C_0805_2012Metric", "CL21B104KBCNNNC",
     {"1": "IN_MCU", "2": "GND"}, (114.3, 167.64), (120.0, 114.2, 0)),
    # Status LED
    ("R4", "Device:R", "1k",
     "Resistor_SMD:R_0805_2012Metric", "0805W8F1001T5E",
     {"1": "LED_MCU", "2": "LED_A"}, (215.9, 152.4), (131.5, 113.0, 90)),
    ("D4", "Device:LED", "red",
     "LED_SMD:LED_0805_2012Metric", "KT-0805R",
     {"1": "GND", "2": "LED_A"}, (231.14, 165.1), (134.0, 113.0, 90)),
    # Extension port series resistors
    ("R5", "Device:R", "1k",
     "Resistor_SMD:R_0805_2012Metric", "0805W8F1001T5E",
     {"1": "EXT_TX_MCU", "2": "EXT_TX"}, (228.6, 88.9), (133.0, 120.5, 90)),
    ("R6", "Device:R", "1k",
     "Resistor_SMD:R_0805_2012Metric", "0805W8F1001T5E",
     {"1": "EXT_RX_MCU", "2": "EXT_RX"}, (241.3, 88.9), (135.2, 120.5, 90)),
    ("R7", "Device:R", "1k",
     "Resistor_SMD:R_0805_2012Metric", "0805W8F1001T5E",
     {"1": "EXT_WAKE_MCU", "2": "EXT_WAKE"}, (254.0, 88.9), (137.4, 120.5, 90)),
    # Mechanical
    ("H1", "Mechanical:MountingHole", "M3",
     "MountingHole:MountingHole_3.2mm_M3", "DNP", {}, (254.0, 63.5), (141.0, 104.0, 0)),
    ("H2", "Mechanical:MountingHole", "M3",
     "MountingHole:MountingHole_3.2mm_M3", "DNP", {}, (264.16, 63.5), (104.0, 128.0, 0)),
]

NOT_POPULATED = {"J3", "H1", "H2"}

# Custom symbol for the ST L9637D (not in the KiCad 7 library).
# Pinout from ST datasheet Doc ID 1765 Rev 8, table 2.
L9637_PINS = [
    ("1", "RX", "output", "left"),
    ("2", "LO", "output", "left"),
    ("3", "VCC", "power_in", "left"),
    ("4", "TX", "input", "left"),
    ("5", "GND", "power_in", "right"),
    ("6", "K", "bidirectional", "right"),
    ("7", "VS", "power_in", "right"),
    ("8", "LI", "input", "right"),
]
