# Modul W-Bus – lista de piese pentru prototip

Prototip pe breadboard, pentru validarea comunicației W-Bus cu încălzitorul real
(Thermo Top V, TT Evo, TT Vevo), înainte de proiectarea PCB-ului.

## A. Componentele circuitului

| Buc. | Componentă | Cod de comandă | Capsulă |
|---|---|---|---|
| 2 | Microcontroler | ATTINY1624-SSU | SOIC-14 |
| 2 | Transceiver W-Bus (K-line) | L9637D (sau E-L9637D) | SO-8 |
| 2 | Regulator 3,3 V | LM2936Z-3.3/NOPB | TO-92 |
| 2 | Diodă polaritate inversă | 1N5819 | DO-41 |
| 2 | TVS vârfuri de tensiune | P6KE24A | DO-15 |
| 2 | Tranzistor NPN pentru intrarea comutatorului | BC547B | TO-92 |
| 10 | Condensator ceramic | 100 nF / 50 V | THT |
| 4 | Condensator electrolitic | 47 µF / 50 V | THT |
| 1 | Kit rezistențe 1/4 W | conține 1 kΩ, 4,7 kΩ, 47 kΩ, 100 kΩ | THT |
| 2 | LED roșu | 3 mm | THT |
| 1 | Bornă cu șurub, 4 poli | pas 5 mm | THT |
| 1 | Comutator basculant | – | – |
| 1 | Suport siguranță auto + siguranțe 1 A | – | – |

## B. Adaptoare și montaj

| Buc. | Ce |
|---|---|
| 3 | Adaptor SOIC-14 → DIP |
| 3 | Adaptor SO-8 → DIP |
| 1 | Breadboard mare + fire de legătură |
| 1 | Barete de pini tată |

## C. Programare și măsurători

| Buc. | Ce |
|---|---|
| 2 | Adaptor USB-serial 3,3 V (CH340 sau CP2102) |
| 1 | Analizor logic USB, 8 canale, 24 MHz |
| 1 | Multimetru cu scală de µA |

## D. Banc de test

- Sursă 12 V de minimum 10 A (sau baterie auto + încărcător)
- Încălzitorul cu cablajul lui, rezervor de motorină, pompa dozatoare
- Circuit de lichid cu pompa de circulație (Thermo Top nu pornește fără lichid)
- Evacuare dusă afară, stingător

## De unde

- TME (tme.eu): A
- Optimus Digital (optimusdigital.ro): B, C
- AliExpress: adaptoarele SOIC/SO-8 și analizorul logic, mai ieftin dar mai lent

## Verificat în fișele tehnice

- **ATtiny1624-SSU** (Microchip): 2 USART hardware, programare UPDI, SOIC-14.
- **L9637** (ST, Doc ID 1765 Rev 8):
  - VCC 3–7 V, deci funcționează cu logică de 3,3 V. TX acceptă HIGH de la 2,5 V; RX dă HIGH la nivelul VCC.
  - Nu are limită de timp pe TX, deci impulsul de trezire W-Bus de 50 ms trece.
  - Consumă ~120 µA din baterie în repaus (ISOFF). Sub 1 µA dacă VCC e tăiat (ISSB), așa că VCC-ul lui se alimentează dintr-un pin al microcontrolerului.
  - Nu are rezistență de pull-up pe linia K. Pull-up-ul e în încălzitor.
- **LM2936Z-3.3/NOPB** (TI, SNOSC48O): în producție, TO-92. Consum în gol 15 µA tipic, maximum 20 µA. Cere cel puțin 22 µF la ieșire, cu ESR între 0,3 și 8 Ω; electroliticul de 47 µF se încadrează.
- **Intrarea comutatorului**: tranzistor NPN (BC547B la prototip, BC847B pe placă), cu 47 kΩ în bază și 100 kΩ bază–emitor, plus 100 kΩ pull-up la 3,3 V. Un simplu divizor nu putea acoperi tot intervalul 9–30 V: la 9 V nu atingea pragul HIGH al ATtiny la 3,3 V (0,7 × VDD), iar la tensiuni mari ar fi injectat curent în linia de 3,3 V prin diodele de limitare.
- **TJA1021 / transceivere LIN**: eliminate. Au limită de timp pe TX (la TLIN1021A de la TI: 20–50–80 ms), care poate tăia impulsul de trezire de 50 ms. Fișa NXP pentru TJA1021 nu s-a putut descărca.
