// Build the printable Word document for the perfboard build from
// perfboard/layout.json and the two board images.
// Usage: node gen_perfboard_docx.js <front.png> <back.png>
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun,
  HeadingLevel, AlignmentType, WidthType, ShadingType, BorderStyle, LevelFormat,
  PageBreak, Footer, PageNumber,
} = require("docx");

const HERE = __dirname;
const D = JSON.parse(fs.readFileSync(path.join(HERE, "perfboard", "layout.json"), "utf8"));
const [front, back] = process.argv.slice(2);
const OUT = path.join(HERE, "perfboard", "montaj-placa-cu-gauri.docx");

const ROWS = "ABCDEFGHIJKLMNOPQRSTUVWX";
const A = ([x, y]) => ROWS[y] + (x + 1);
const NAMES = {
  U1: { 1: "VCC", 2: "PA4", 3: "PA5", 4: "PA6", 5: "PA7", 6: "PB3", 7: "PB2", 8: "PB1", 9: "PB0", 10: "UPDI", 11: "PA1", 12: "PA2", 13: "PA3", 14: "GND" },
  U3: { 1: "RX", 2: "LO", 3: "VCC", 4: "TX", 5: "GND", 6: "K", 7: "VS", 8: "LI" },
  U2: { 1: "IN", 2: "GND", 3: "OUT" },
  Q1: { 1: "B", 2: "E", 3: "C" },
  J1: { 1: "+12V", 2: "GND", 3: "IN", 4: "W-BUS" },
  J2: { 1: "12V", 2: "CHEIE", 3: "GND", 4: "TX", 5: "RX", 6: "WAKE" },
  J3: { 1: "GND", 2: "UPDI", 3: "3V3" },
};
const NICE = { VIN: "+12 V intrare", VIN_F: "+12 V după siguranță", VBAT: "+12 V protejat", GND: "masă", "+3V3": "3,3 V", KVCC: "alimentare L9637", WBUS: "linia W-Bus", K_RX: "RX W-Bus", K_TX: "TX W-Bus", IN_SW: "intrare comutator", Q_B: "baza Q1", IN_MCU: "intrare MCU", UPDI: "programare", LED_MCU: "LED", LED_A: "LED", EXT_TX_MCU: "TX extensie", EXT_RX_MCU: "RX extensie", EXT_WAKE_MCU: "WAKE extensie", EXT_TX: "TX extensie", EXT_RX: "RX extensie", EXT_WAKE: "WAKE extensie" };
const pinName = (p, q) => {
  if (NAMES[p.ref]) return NAMES[p.ref][q.pin];
  if (p.ref === "C4") return q.pin === "1" ? "+" : "−";
  if ((p.kind === "diode" && p.ref !== "D3") || p.kind === "led") return q.pin === "1" ? "K" : "A";
  return "pin " + q.pin;
};

// Perfboard parts list
const PARTS = [
  ["U1", "1", "ATtiny1624-SSU, lipit pe adaptor SOIC-14 → DIP-14", "Pinul 1 sus-dreapta (vezi desenul)"],
  ["U3", "1", "L9637D, lipit pe adaptor SO-8 → DIP-8", "Pinul 1 sus-dreapta (vezi desenul)"],
  ["U2", "1", "LM2936Z-3.3/NOPB, TO-92", "Fața plată spre rândul F: OUT – GND – IN"],
  ["Q1", "1", "BC547B, TO-92", "Fața plată spre rândul K: C – B – E"],
  ["F1", "1", "Siguranță resetabilă PTC 1,1 A, radială (ex. Littelfuse RXEF110)", ""],
  ["D1", "1", "1N5819 (Schottky 1 A, 40 V)", "Banda (catodul) spre coloana 13"],
  ["D2", "1", "P6KE24A (TVS unidirecțional)", "Banda (catodul) spre coloana 5"],
  ["D3", "1", "P6KE24CA (TVS bidirecțional)", "Fără polaritate"],
  ["D4", "1", "LED roșu 3 mm", "Piciorul scurt (catodul) în J28"],
  ["R1", "1", "Rezistență 47 kΩ, 1/4 W", ""],
  ["R2, R3", "2", "Rezistență 100 kΩ, 1/4 W", ""],
  ["R4, R5, R6, R7", "4", "Rezistență 1 kΩ, 1/4 W", ""],
  ["C1, C2, C3, C5, C6", "5", "Condensator ceramic 100 nF, 50 V, pas 5,08 mm", ""],
  ["C4", "1", "Condensator electrolitic 47 µF, minimum 16 V, pas 2,54 mm", "Plusul în E23"],
  ["J1", "1", "Bornă cu șurub 4 poli, pas 5,08 mm", "Intrările firelor spre marginea plăcii"],
  ["J2", "1", "Baretă mamă 1×6, pas 2,54 mm", "Poziția 2 blocată cu un pin tată tăiat (cheie)"],
  ["J3", "1", "Baretă tată 1×3, pas 2,54 mm", "Pentru programare"],
  ["—", "1", "Placă de test cu pad-uri separate, pas 2,54 mm, minimum 30 × 24 găuri (ex. 7 × 9 cm)", ""],
  ["—", "~1 m", "Sârmă cositorită neizolată 0,5–0,6 mm", "Pentru firele de pe spate"],
  ["—", "~0,5 m", "Fir izolat subțire (ex. 0,25 mm²)", "Pentru cele 5 punți"],
  ["—", "1", "Comutator basculant", "Între +12 V și borna IN"],
  ["—", "1", "Adaptor USB-serial 3,3 V (CH340 sau CP2102) + rezistență 4,7 kΩ", "Pentru programarea prin UPDI"],
];

const FONT = "Arial";
const PAGE_W = 11906, MARGIN = 1020, CONTENT = PAGE_W - 2 * MARGIN; // A4, 1,8 cm margins
const border = { style: BorderStyle.SINGLE, size: 4, color: "BFBFBF" };
const borders = { top: border, bottom: border, left: border, right: border };
const P = (text, o = {}) => new Paragraph({ spacing: { after: o.after ?? 120 }, alignment: o.align, keepNext: o.keepNext, children: [].concat(text).map(t => typeof t === "string" ? new TextRun({ text: t, size: o.size || 22 }) : t) });
const B = t => new TextRun({ text: t, bold: true, size: 22 });
const H1 = t => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const H2 = t => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const bullet = (t, ref = "bullets") => new Paragraph({ numbering: { reference: ref, level: 0 }, spacing: { after: 80 }, children: [].concat(t).map(x => typeof x === "string" ? new TextRun({ text: x, size: 22 }) : x) });

function table(widths, head, rows, size = 20) {
  const total = widths.reduce((a, b) => a + b, 0);
  const cell = (text, w, isHead) => new TableCell({
    borders, width: { size: w, type: WidthType.DXA },
    shading: isHead ? { fill: "E8EEF4", type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 50, bottom: 50, left: 90, right: 90 },
    children: [new Paragraph({ children: [new TextRun({ text: String(text), bold: isHead, size, font: FONT })] })],
  });
  return new Table({
    width: { size: total, type: WidthType.DXA }, columnWidths: widths,
    rows: [new TableRow({ tableHeader: true, children: head.map((h, i) => cell(h, widths[i], true)) }),
      ...rows.map(r => new TableRow({ cantSplit: true, children: r.map((t, i) => cell(t, widths[i], false)) }))],
  });
}

function image(file, caption) {
  const buf = fs.readFileSync(file);
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  const px = CONTENT / 15; // DXA -> px at 96 dpi
  return [new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 60 }, children: [new ImageRun({ type: "png", data: buf, transformation: { width: Math.round(px), height: Math.round(px * h / w) }, altText: { title: caption, description: caption, name: caption } })] }),
    P(new TextRun({ text: caption, italics: true, size: 18, color: "555555" }), { align: AlignmentType.CENTER, after: 200 })];
}

const pinRows = D.parts.map(p => [p.ref + " " + p.value, p.pins.map(q => `${pinName(p, q)} ${A([q.x, q.y])}`).join("  ·  ")]);
const jumperRows = D.jumpers.map((j, i) => [i + 1, A(j.a), A(j.b), NICE[j.net] || j.net]);
const wireRows = D.wires.map((w, i) => [i + 1, NICE[w.net] || w.net, w.pts.map(A).join(" → ")]);

const doc = new Document({
  creator: "Modul W-Bus",
  title: "Modul W-Bus pe placă cu găuri",
  styles: {
    default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: "Title", name: "Title", basedOn: "Normal", run: { font: FONT, size: 44, bold: true }, paragraph: { spacing: { before: 0, after: 120 }, keepNext: true } },
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 32, bold: true, color: "1F3B57" }, paragraph: { spacing: { before: 280, after: 120 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 26, bold: true, color: "1F3B57" }, paragraph: { spacing: { before: 200, after: 100 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [
    { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] },
    { reference: "steps", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 360 } } } }] },
  ] },
  sections: [{
    properties: { page: { size: { width: PAGE_W, height: 16838 }, margin: { top: MARGIN, bottom: MARGIN, left: MARGIN, right: MARGIN } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Modul W-Bus WB-1 – placă cu găuri – pagina ", size: 16, color: "777777" }), new TextRun({ children: [PageNumber.CURRENT], size: 16, color: "777777" })] })] }) },
    children: [
      new Paragraph({ style: "Title", children: [new TextRun("Modulul W-Bus pe placă cu găuri")] }),
      P("Pentru Thermo Top V, TT Evo și TT Vevo. Același circuit ca placa PCB WB-1, montat cu piese cu terminale pe o placă de test cu pad-uri separate, la pas de 2,54 mm."),
      P([B("Cum citești adresele: "), "fiecare gaură are o literă pentru rând (A–X, de sus în jos) și un număr pentru coloană (1–30, de la stânga), privind placa dinspre componente. Exemplu: C13 = rândul C, coloana 13."]),
      P([B("Rezultatul verificat automat: "), `${D.wires.length} fire neizolate pe spate și ${D.jumpers.length} punți din fir izolat. Niciun fir nu atinge un pad al altei conexiuni, iar pinii nefolosiți nu sunt legați nicăieri.`]),

      H1("1. Lista de componente"),
      table([2000, 700, 4600, 2566], ["Ref.", "Buc.", "Componentă", "Observații"], PARTS),
      P(""),
      P([B("Atenție: "), "ATtiny1624 și L9637D se fabrică doar în capsule SMD. Le lipești întâi pe adaptoare SOIC → DIP, iar adaptoarele le lipești pe placă (sau le pui pe barete mamă, ca să le poți scoate)."]),

      H1("2. Fața plăcii: unde intră fiecare piesă"),
      P("Privești placa dinspre componente. Firele de pe spate apar doar ca umbră, pentru orientare."),
      ...image(front, "Desenul 1 – fața plăcii (componentele)"),

      new Paragraph({ children: [new PageBreak()] }),
      H1("3. Spatele plăcii: firele de lipit"),
      P("Placa întoarsă, cum o ții când lipești. Stânga și dreapta sunt inversate față de desenul 1, de aceea coloanele se numără de la dreapta. Liniile continue sunt fire neizolate, lipite pe toate pad-urile prin care trec. Arcurile întrerupte sunt punți din fir izolat, lipite doar la capete."),
      ...image(back, "Desenul 2 – spatele plăcii (firele)"),
      P([B("Culori: "), "roșu = +12 V, portocaliu = 3,3 V, albastru = masă, galben = alimentarea L9637, verde = W-Bus, mov = TX W-Bus, roz = intrarea comutatorului, celelalte = semnale."]),

      new Paragraph({ children: [new PageBreak()] }),
      H1("4. Ordinea de lucru"),
      ...[
        "Pui întâi piesele joase: rezistențele și diodele, apoi condensatoarele, tranzistorul, regulatorul, siguranța, adaptoarele, borna și baretele.",
        "Lipești toți pinii pe spate și tai terminalele lungi.",
        "Tragi firele neizolate după desenul 2 și tabelul de la capitolul 7. Unde un fir trece peste un pad, îl lipești și acolo.",
        "Pui cele 5 punți din fir izolat, lipite direct pe pad-urile de la capete.",
        "În poziția 2 a lui J2 (cheia) introduci un pin tată tăiat dintr-o baretă și îl fixezi cu o picătură de adeziv.",
        "Cu multimetrul pe continuitate verifici că între +12 V, 3,3 V și masă nu e scurtcircuit.",
        "Prima alimentare: 12 V cu limită de curent de 100 mA, fără adaptoarele U1 și U3 (dacă le-ai pus pe barete mamă). Pe C2 trebuie să măsori 3,3 V. Dacă măsori aproape 12 V, regulatorul U2 e montat invers.",
        "Montezi U1 și U3, programezi prin J3 (GND la GND, RX-ul adaptorului direct la UPDI, TX-ul prin 4,7 kΩ la UPDI), apoi legi încălzitorul: firul W-Bus la pinul 2, masă comună.",
      ].map(t => bullet(t, "steps")),
      P([B("Siguranță: "), "testele cu încălzitorul pornit se fac afară sau cu evacuarea dusă afară, cu stingător la îndemână. Încălzitorul pe apă nu se pornește fără lichid în circuit."]),

      H1("5. Punțile (fir izolat, pe spate)"),
      table([800, 2200, 2200, 4666], ["#", "De la", "La", "Semnal"], jumperRows),

      H1("6. Unde intră fiecare pin"),
      table([2600, 7266], ["Piesă", "Pin → gaură"], pinRows, 19),

      new Paragraph({ children: [new PageBreak()] }),
      H1("7. Toate firele de pe spate"),
      P("Fiecare fir, ca listă de găuri prin care trece (colțurile traseului). Adresele sunt cele de pe fața plăcii."),
      table([700, 2600, 6566], ["#", "Semnal", "Traseu"], wireRows, 19),
    ],
  }],
});

Packer.toBuffer(doc).then(buf => { fs.writeFileSync(OUT, buf); console.log("wrote", OUT); });
