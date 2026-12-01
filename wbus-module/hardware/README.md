# Modul W-Bus WB-1 – proiect KiCad

Proiect KiCad 7 pentru modulul W-Bus (Thermo Top V, TT Evo, TT Vevo).
Placa: 45 × 34 mm, 2 straturi, 1,6 mm.

## Stare

- **Schema**: completă. Netlist-ul exportat din KiCad corespunde cu `design.py` (72 de conexiuni).
- **Placa**: rutată complet cu Freerouting, plan de masă pe ambele fețe.
  DRC (`kicad/drc-report.txt`): 0 conexiuni lipsă, 0 erori de distanță sau scurtcircuite.
  Rămân doar avertismente de serigrafie (texte care se ating sau trec peste pad-uri),
  pe care fabricantul le taie automat.
- Trasee: 0,3 mm pentru semnale, 0,8 mm pentru alimentare (VIN, VIN_F, VBAT),
  pentru că J2 poate alimenta un modem GSM cu vârfuri de ~2 A.

## Fișiere pentru fabricație (`fab/`)

| Fișier | Ce este |
|---|---|
| `wbus-module-gerber.zip` | Gerber RS-274X + găuri Excellon, pentru fabricarea plăcii |
| `wbus-module-bom.csv` | Lista de componente (format PCBWay: producător, cod, capsulă, SMD/THT) |
| `wbus-module-centroid.csv` | Pozițiile componentelor pentru montaj (Designator, Mid X, Mid Y, Layer, Rotation) |
| `schema.pdf` | Schema electrică |
| `pcb-top.pdf` | Vederea de sus a plăcii |

## Comandă la PCBWay

1. Pe pcbway.com: *PCB Instant Quote* → *Quick-order PCB* → încarci `wbus-module-gerber.zip`.
   Setările: 2 straturi, FR-4, 1,6 mm, cupru 1 oz, dimensiunea se citește din fișier (45 × 34 mm).
2. Pentru montaj: *PCB Assembly*, încarci `wbus-module-bom.csv` și `wbus-module-centroid.csv`.
   J1 (clemă cu șurub) și J2 (mufă mamă 1×6, pas 2,54 mm) sunt THT; J3 (UPDI) și găurile H1/H2 nu se populează.
   Cheia de la J2 e în BOM ca reperul K1 (montaj manual), cu instrucțiunile în coloana *Notes*:
   nu e nevoie de observații separate la comandă.
3. Verifică în oferta lor disponibilitatea pentru L9637D, LM2936MP-3.3, ATtiny1624-SSU și ESD1LIN24.
   La C4 (47 µF / 16 V, 5 × 5,4 mm) e acceptat orice producător.
4. Rotațiile din fișierul de poziții pot avea alte convenții la unele capsule; PCBWay le verifică
   la revizia tehnică, dar merită să te uiți la previzualizare.

## Fișiere sursă

| Fișier | Ce este |
|---|---|
| `kicad/wbus-module.kicad_sch` | Schema electrică |
| `kicad/wbus-module.kicad_pcb` | Placa |
| `ltspice/wbus-module.asc` | Schema în LTspice, cu fire (de citit; U1 și U3 nu au model SPICE) |
| `ltspice/intrare-comutator.asc` | Simularea intrării comutatorului în LTspice |

## Regenerare

Toate fișierele se generează din `design.py` (componente, conexiuni, poziții):

```
python3 gen_sch.py                              # schema KiCad
/usr/bin/python3 gen_pcb.py freerouting.jar     # placa + rutare (pcbnew din KiCad 7, Java, xvfb-run)
python3 gen_fab.py                              # Gerber, BOM, poziții, PDF-uri
python3 gen_ltspice.py                          # schemele LTspice (+ simbolurile .asy)
```

Fără argumentul `freerouting.jar`, placa se generează nerutată.

## Portul de extensie J2

Mufă mamă 1×6, pas 2,54 mm (Sullins PPTC061LFBN-RC). Plăcile de extensie au pini tată și se înfig direct.
Poziția 2 e **cheie**: în mufă se introduce un pin tată scurt (tăiat dintr-o baretă) și se fixează cu adeziv,
iar pe placa de extensie pinul 2 lipsește. Placa de extensie nu poate fi înfiptă invers sau decalată.
Pinul 1 e marcat cu pad pătrat.

| Pin | Semnal |
|---|---|
| 1 | VBAT (12 V protejat, până la ~2 A) |
| 2 | cheie (fără contact) |
| 3 | GND |
| 4 | TX (modul → extensie, 3,3 V, prin 1 kΩ) |
| 5 | RX (extensie → modul, 3,3 V, prin 1 kΩ) |
| 6 | WAKE (3,3 V, prin 1 kΩ) |

## Alocarea pinilor ATtiny1624

| Pin | Funcție |
|---|---|
| PB2 / PB3 | USART0 TX / RX → L9637D (W-Bus, 2400 8E1) |
| PA1 / PA2 | USART1 TX / RX → J2 (extensie) |
| PA3 | WAKE → J2 |
| PA4 | Intrarea comutatorului (activă pe LOW, prin Q1) |
| PA5 | LED |
| PA6 | Alimentarea logicii L9637D (se taie în standby) |
| PA0 | UPDI (programare) |

Când PA6 e oprit, PB2 (TX spre L9637D) trebuie ținut LOW sau ca intrare: pinul TX al L9637 nu are voie să depășească VCC-ul lui.
