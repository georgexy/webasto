# Modul W-Bus WB-1 – proiect KiCad

Proiect KiCad 7 pentru modulul W-Bus (Thermo Top V, TT Evo, TT Vevo).
Placa: 45 × 32 mm, 2 straturi, 1,6 mm.

## Stare

- **Schema**: completă. Netlist-ul exportat din KiCad corespunde cu `design.py` (72 de conexiuni verificate).
- **Placa**: componentele sunt așezate, fără suprapuneri, cu plan de masă pe ambele fețe.
  **Traseele nu sunt încă rutate** (34 de conexiuni lipsă în `kicad/drc-report.txt`).
  Fișierele Gerber din `fab/` servesc doar la **cotația de preț**, nu la comandă.

## Fișiere

| Fișier | Ce este |
|---|---|
| `kicad/wbus-module.kicad_sch` | Schema electrică |
| `kicad/wbus-module.kicad_pcb` | Placa |
| `fab/schema.pdf` | Schema, de citit fără KiCad |
| `fab/pcb-top.pdf` | Vederea de sus a plăcii |
| `fab/wbus-module-gerber-NERUTAT-doar-cotatie.zip` | Gerber + găuri, pentru cotația JLCPCB |
| `fab/wbus-module-bom.csv` | Lista de componente în formatul JLCPCB |
| `fab/wbus-module-cpl.csv` | Pozițiile componentelor în formatul JLCPCB |
| `ltspice/wbus-module.asc` | Schema în LTspice, cu fire (de citit; U1 și U3 nu au model SPICE) |
| `ltspice/intrare-comutator.asc` | Simularea intrării comutatorului în LTspice |

## Cotație la JLCPCB

1. Pe jlcpcb.com, la *Order now*, încarci `wbus-module-gerber-NERUTAT-doar-cotatie.zip`.
   Dimensiunea (45 × 32 mm) și numărul de straturi (2) se detectează singure.
2. Pentru montaj, activezi *PCB Assembly* și încarci `wbus-module-bom.csv` și `wbus-module-cpl.csv`.
   Coloana *LCSC Part #* e goală: JLCPCB propune piesele după codul din coloana *Comment*.
   Verifică în pasul acela dacă L9637D, LM2936MP-3.3 și ATtiny1624 sunt în stoc.
3. Rotațiile din CPL pot diferi de convenția JLCPCB pentru unele capsule; se corectează în previzualizarea lor.

## Regenerare

Toate fișierele se generează din `design.py` (componente, conexiuni, poziții):

```
python3 gen_sch.py           # schema
/usr/bin/python3 gen_pcb.py  # placa (are nevoie de modulul pcbnew din KiCad 7)
python3 gen_fab.py           # Gerber, BOM, CPL, PDF-uri
python3 gen_ltspice.py       # schemele LTspice (+ simbolurile .asy)
```

`gen_pcb.py` poate rula și rutarea automată cu Freerouting: `/usr/bin/python3 gen_pcb.py freerouting.jar`.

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
