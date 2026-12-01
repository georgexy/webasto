# Modul W-Bus – prototip pe breadboard

Aceeași schemă ca placa WB-1 (`hardware/`), cu piese cu terminale peste tot unde există.
Pentru montajul definitiv pe placă cu găuri (pad-uri separate) vezi
`hardware/perfboard/montaj-placa-cu-gauri.docx`: lista de componente, desenele fețelor și toate legăturile.
Desenul breadboard-ului, gaură cu gaură, și pașii de montaj sunt în pagina
„Breadboard modul W-Bus” (artifact) generată în aceeași sesiune.

## Lista de componente

| Ref. | Buc. | Componentă | Capsulă |
|---|---|---|---|
| U1 | 1 | ATtiny1624-SSU + adaptor SOIC-14 → DIP-14 | SOIC-14 (doar SMD) |
| U3 | 1 | L9637D + adaptor SO-8 → DIP-8 | SO-8 (doar SMD) |
| U2 | 1 | LM2936Z-3.3/NOPB | TO-92 |
| Q1 | 1 | BC547B | TO-92 |
| D1 | 1 | 1N5819 | DO-41 |
| D2 | 1 | P6KE24A (unidirecțional) | DO-15 |
| D3 | 1 | P6KE24CA (bidirecțional) | DO-15 |
| D4 | 1 | LED roșu 3 mm | THT |
| R1 | 1 | 47 kΩ, 1/4 W | THT |
| R2, R3 | 2 | 100 kΩ, 1/4 W | THT |
| R4–R7 | 4 | 1 kΩ, 1/4 W | THT |
| – | 1 | 4,7 kΩ, 1/4 W (programatorul UPDI) | THT |
| C1, C2, C3, C5, C6 | 5 | 100 nF ceramic, 50 V | THT |
| C4 | 1 | 47 µF electrolitic, 16 V sau mai mult | THT |
| J2 | 1 | Baretă mamă 1×6, 2,54 mm | THT |
| J3 | 1 | Baretă tată 1×3, 2,54 mm | THT |
| – | 1 | Comutator basculant | – |
| – | 1 | Suport siguranță auto pe fir + siguranță 1 A | – |
| – | 1 | Breadboard 830 găuri + fire de legătură | – |
| – | 1 | Adaptor USB-serial 3,3 V (CH340 sau CP2102) | – |

Față de placa WB-1: siguranța resetabilă F1 e înlocuită cu suportul de siguranță pe firul
sursei, iar ESD1LIN24 (doar SMD) cu P6KE24CA cu terminale.

## Ordinea de test

1. Doar alimentarea (D1, D2, C1, U2, C4), fără adaptoare. Sursă 12 V, limită 100 mA.
2. Măsori: șina de 12 V ≈ 11,7 V, șina de 3,3 V = 3,3 V. Dacă pe șina de 3,3 V sunt ~11 V,
   U2 e întors (cu fața plată spre tine, pinii sunt OUT – GND – IN de la stânga la dreapta).
3. Cu sursa oprită montezi U1, U3 și restul.
4. Programare prin J3 (UPDI): adaptorul USB-serial de 3,3 V cu GND la GND, RX direct la UPDI,
   TX prin 4,7 kΩ la UPDI.
5. Încălzitorul la final: W-Bus la pinul 2, masă comună, evacuarea dusă afară.

## Verificat în fișele tehnice

- **ATtiny1624-SSU** (Microchip): 2 USART hardware, programare UPDI, SOIC-14.
- **L9637** (ST, Doc ID 1765 Rev 8): VCC 3–7 V (merge la 3,3 V), TX acceptă HIGH de la 2,5 V,
  fără limită de timp pe TX (trece impulsul de trezire W-Bus de 50 ms). ~120 µA din baterie în
  repaus, sub 1 µA cu VCC tăiat: de aceea VCC-ul lui vine din pinul PA6 al microcontrolerului.
- **LM2936Z-3.3/NOPB** (TI, SNOSC48O): TO-92, 15–20 µA în gol; cere minimum 22 µF la ieșire,
  ESR 0,3–8 Ω (electroliticul de 47 µF se încadrează).
- **Intrarea comutatorului**: tranzistor NPN, 47 kΩ în bază, 100 kΩ bază–emitor, 100 kΩ pull-up.
  Simulat cu ngspice: ieșirea coboară la ~0,03 V de la 3 V la 30 V pe intrare.
- **Transceivere LIN (TJA1021, TLIN1021A)**: eliminate, taie transmisia după 20–80 ms.
