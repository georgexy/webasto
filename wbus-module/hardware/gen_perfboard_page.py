"""Render perfboard/layout.json as a standalone HTML page (component side,
solder side seen from below, and the wiring list)."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "perfboard", "layout.json")
OUT = os.path.join(HERE, "perfboard", "placa-cu-gauri.html")

PIN_NAMES = {
    "U1": {"1": "VCC", "2": "PA4", "3": "PA5", "4": "PA6", "5": "PA7", "6": "PB3", "7": "PB2",
           "8": "PB1", "9": "PB0", "10": "UPDI", "11": "PA1", "12": "PA2", "13": "PA3", "14": "GND"},
    "U3": {"1": "RX", "2": "LO", "3": "VCC", "4": "TX", "5": "GND", "6": "K", "7": "VS", "8": "LI"},
    "U2": {"1": "IN", "2": "GND", "3": "OUT"},
    "Q1": {"1": "B", "2": "E", "3": "C"},
    "J1": {"1": "+12V", "2": "GND", "3": "IN", "4": "W-BUS"},
    "J2": {"1": "12V", "2": "CHEIE", "3": "GND", "4": "TX", "5": "RX", "6": "WAKE"},
    "J3": {"1": "GND", "2": "UPDI", "3": "3V3"},
}

PAGE = r"""<title>Placa cu găuri W-Bus</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Barlow+Semi+Condensed:wght@600;700&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
/* VOICE work: bench build sheet for soldering
   IDEA the perfboard itself, drawn twice: parts side and solder side, every hole addressed as row letter + column number
   PICTURE two large drawings of the 30 x 24 hole board; wires coloured by function
   COLOUR white ground, near-black ink, perfboard tan with copper pads, wire colours by net
   TYPE Barlow Semi Condensed + Inter
   LAYOUT title + 4 facts; component side full width; solder side full width; then jumpers, pins and wires tables */
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#101412);--ink:light-dark(#15191a,#e7ece9);--muted:light-dark(#4b5552,#a9b3af);--rule:light-dark(#dfe3e1,#2a3230);--soft:light-dark(#f3f6f4,#161d1a);--accent:light-dark(#9a5b13,#e0a458)}
:root[data-theme=light]{color-scheme:light}
:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif;overflow-x:clip;margin:0}
.band{padding-block:clamp(22px,3.2vw,44px);padding-left:max(5vw,16px,env(safe-area-inset-left,0px));padding-right:max(5vw,16px,env(safe-area-inset-right,0px))}
.wrap{max-width:1240px;margin:0 auto}
h1,h2{font-family:"Barlow Semi Condensed",Inter,sans-serif;letter-spacing:-.02em;line-height:1.05;margin:0}
h1{font-size:clamp(34px,4.6vw,48px)}
h2{font-size:clamp(23px,2.8vw,30px);margin-bottom:8px}
.lede{color:var(--muted);max-width:70ch;margin:8px 0 0}
.top{display:grid;gap:20px;align-items:end}
.figs{display:grid;grid-template-columns:repeat(auto-fit,minmax(8.5em,1fr));gap:10px}
.figs div{border-top:3px solid var(--accent);padding-top:6px}
.figs b{display:block;font:700 26px/1.1 "Barlow Semi Condensed",sans-serif;white-space:nowrap}
.figs span{font-size:13px;color:var(--muted)}
.scroll{overflow-x:auto}
.board svg{display:block;min-width:900px;width:100%;height:auto}
.key{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:13px;color:var(--muted);margin:10px 0 0}
.key i{display:inline-block;width:22px;height:5px;border-radius:3px;margin-right:6px;vertical-align:middle}
.alt{background:var(--soft)}
.grid2{display:grid;gap:28px}
table{border-collapse:collapse;width:100%;font-size:15px}
th,td{text-align:left;padding:7px 10px 7px 0;border-bottom:1px solid var(--rule);vertical-align:top}
th{font-size:13px;font-weight:600;color:var(--muted)}
td.n{white-space:nowrap;font-weight:600}
.h{font-family:ui-monospace,Menlo,monospace;font-size:.95em;white-space:nowrap}
.note{font-size:13px;color:var(--muted);margin-top:10px}
@media(min-width:900px){.top{grid-template-columns:1.3fr 1fr}.grid2{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:600px){table{font-size:13px}th,td{padding:6px 4px}}
</style>

<section class="band"><div class="wrap">
  <div class="top">
    <div>
      <h1>Modulul W-Bus pe placă cu găuri</h1>
      <p class="lede">Placă de test cu pad-uri separate, pas 2,54 mm. Fiecare gaură are o adresă: rândul (literă A–X, de sus în jos) și coloana (1–30, de la stânga, privind dinspre componente). Legăturile sunt calculate din aceeași schemă ca placa PCB și verificate automat: niciun fir nu atinge o conexiune străină.</p>
    </div>
    <div class="figs">
      <div><b>__WMM__</b><span>30 × 24 găuri</span></div>
      <div><b>__NWIRES__ fire</b><span>neizolate, pe spate</span></div>
      <div><b>__NJUMP__ punți</b><span>fir izolat, pe spate</span></div>
      <div><b>__NPARTS__ piese</b><span>toate cu terminale</span></div>
    </div>
  </div>
</div></section>

<section class="band" style="padding-top:0"><div class="wrap">
  <h2>1. Fața: unde intră fiecare piesă</h2>
  <p class="lede" style="margin:0 0 12px">Privești placa dinspre componente. Firele de pe spate apar aici doar ca umbră, ca orientare.</p>
  <div class="scroll board" id="front" role="img" aria-label="Fața plăcii cu componentele"></div>
</div></section>

<section class="band alt"><div class="wrap">
  <h2>2. Spatele: firele de lipit</h2>
  <p class="lede" style="margin:0 0 12px">Placa întoarsă, cum o ții când lipești: stânga și dreapta sunt inversate față de desenul de mai sus, de aceea coloanele se numără de la dreapta. Fiecare linie colorată continuă e un fir neizolat (sau un traseu de fludor), lipit pe pad-urile prin care trece. Liniile întrerupte sunt punțile: fir izolat, lipit direct pe cele două pad-uri de la capete; poate trece peste celelalte fire.</p>
  <div class="scroll board" id="back" role="img" aria-label="Spatele plăcii cu firele"></div>
  <div class="key" id="key"></div>
</div></section>

<section class="band"><div class="wrap grid2">
  <div>
    <h2>Punțile (fir izolat, pe spate)</h2>
    <table><thead><tr><th>#</th><th>De la</th><th>La</th><th>Semnal</th></tr></thead><tbody id="jumpers"></tbody></table>
    <h2 style="margin-top:26px">Ordinea de lucru</h2>
    <ol style="margin:0;padding-left:20px">
      <li>Pui piesele joase întâi (rezistențe, diode), apoi condensatoarele, tranzistorul, regulatorul, adaptoarele, borne și barete.</li>
      <li>Lipești pinii, apoi tragi firele de pe spate, după desenul 2. Unde un fir trece peste un pad, îl lipești și acolo.</li>
      <li>Pui punțile: fir izolat, lipit direct pe pad-urile de la capete, peste celelalte fire.</li>
      <li>Înainte de alimentare: cu multimetrul pe continuitate, verifici că între +12 V, 3,3 V și GND nu e scurtcircuit.</li>
      <li>Prima alimentare fără adaptoarele U1 și U3 montate (dacă le pui pe barete mamă) și cu limită de curent de 100 mA: trebuie să ai 3,3 V pe C2.</li>
    </ol>
  </div>
  <div>
    <h2>Unde intră fiecare pin</h2>
    <div class="scroll"><table><thead><tr><th>Piesă</th><th>Pin → gaură</th></tr></thead><tbody id="pins"></tbody></table></div>
  </div>
</div></section>

<section class="band alt"><div class="wrap">
  <h2>Toate firele de pe spate</h2>
  <p class="lede" style="margin:0 0 12px">Fiecare fir, ca listă de găuri prin care trece (colțurile). Adresele sunt cele de pe fața plăcii.</p>
  <div class="scroll"><table><thead><tr><th>#</th><th>Semnal</th><th>Traseu</th></tr></thead><tbody id="wires"></tbody></table></div>
</div></section>

<script>
{
const D=__DATA__;
const NAMES=__NAMES__;
const ROWS='ABCDEFGHIJKLMNOPQRSTUVWX';
const A=([x,y])=>ROWS[y]+(x+1);
const COL={VIN:'#d62828',VIN_F:'#d62828',VBAT:'#d62828','+3V3':'#f08c00',GND:'#1f5fbf',KVCC:'#e0b100',WBUS:'#2b9348',K_RX:'#2b9348',K_TX:'#7b2cbf',IN_SW:'#c2255c',Q_B:'#c2255c',IN_MCU:'#c2255c',UPDI:'#495057',LED_MCU:'#868e96',LED_A:'#868e96'};
const col=n=>COL[n]||'#0b7285';
const NICE={VIN:'+12 V intrare',VIN_F:'+12 V după siguranță',VBAT:'+12 V protejat',GND:'masă','+3V3':'3,3 V',KVCC:'alimentare L9637',WBUS:'linia W-Bus',K_RX:'RX W-Bus',K_TX:'TX W-Bus',IN_SW:'intrare comutator',Q_B:'baza Q1',IN_MCU:'intrare MCU',UPDI:'programare',LED_MCU:'LED',LED_A:'LED',EXT_TX_MCU:'TX extensie',EXT_RX_MCU:'RX extensie',EXT_WAKE_MCU:'WAKE extensie',EXT_TX:'TX extensie',EXT_RX:'RX extensie',EXT_WAKE:'WAKE extensie'};
const S=30,M=44,W=D.W,H=D.H;
const T=(x,y,t,o={})=>`<text x="${x}" y="${y}" font-size="${o.s||11}" fill="${o.f||'#1b1b1b'}" text-anchor="${o.a||'middle'}" font-weight="${o.w||500}" font-family="Inter,sans-serif"${o.h?' paint-order="stroke" stroke="'+o.h+'" stroke-width="3"':''}>${t}</text>`;

function board(mirror){
  const X=x=>M+(mirror?W-1-x:x)*S, Y=y=>M+y*S;
  let s=`<svg viewBox="0 0 ${M*2+(W-1)*S} ${M*2+(H-1)*S}" xmlns="http://www.w3.org/2000/svg">`;
  s+=`<rect x="${M-22}" y="${M-22}" width="${(W-1)*S+44}" height="${(H-1)*S+44}" rx="8" fill="${mirror?'#c9a46a':'#d8b98a'}" stroke="#a5824f"/>`;
  for(let x=0;x<W;x++)s+=T(X(x),M-28,x+1,{s:10,f:'#6b5532'})+T(X(x),M+(H-1)*S+36,x+1,{s:10,f:'#6b5532'});
  for(let y=0;y<H;y++)s+=T(M-32,Y(y)+4,ROWS[y],{s:10,f:'#6b5532'})+T(M+(W-1)*S+32,Y(y)+4,ROWS[y],{s:10,f:'#6b5532'});
  for(let x=0;x<W;x++)for(let y=0;y<H;y++)s+=mirror?`<circle cx="${X(x)}" cy="${Y(y)}" r="8" fill="#c8823c" opacity=".85"/><circle cx="${X(x)}" cy="${Y(y)}" r="3" fill="#5a3d1c"/>`:`<circle cx="${X(x)}" cy="${Y(y)}" r="3.2" fill="#8a6a3a"/>`;
  const line=(pts,c,w,dash,op)=>`<polyline points="${pts.map(p=>X(p[0])+','+Y(p[1])).join(' ')}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"${dash?` stroke-dasharray="${dash}"`:''}${op?` opacity="${op}"`:''}/>`;
  for(const w of D.wires)s+=mirror?line(w.pts,col(w.net),7):line(w.pts,col(w.net),3,'',.28);
  const arc=(j,c,w,dash,op)=>{const x1=X(j.a[0]),y1=Y(j.a[1]),x2=X(j.b[0]),y2=Y(j.b[1]);const L=Math.hypot(x2-x1,y2-y1)||1;const k=Math.min(60,18+L*.18);const cx=(x1+x2)/2+(y1-y2)/L*k,cy=(y1+y2)/2+(x2-x1)/L*k;return `<path d="M${x1} ${y1} Q${cx} ${cy} ${x2} ${y2}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round"${dash?` stroke-dasharray="${dash}"`:''}${op?` opacity="${op}"`:''}/>`};
  const jl=j=>arc(j,col(j.net),mirror?6:3,mirror?'10 7':'6 5',mirror?'':.35);
  if(mirror){
    for(const p of D.parts)for(const q of p.pins){s+=`<circle cx="${X(q.x)}" cy="${Y(q.y)}" r="6" fill="#e8e1d4" stroke="#555" stroke-width="1.5"/>`;}
    for(const j of D.jumpers)s+=`<g>${arc(j,'#fff',10)}${jl(j)}<circle cx="${X(j.a[0])}" cy="${Y(j.a[1])}" r="7" fill="none" stroke="${col(j.net)}" stroke-width="3"/><circle cx="${X(j.b[0])}" cy="${Y(j.b[1])}" r="7" fill="none" stroke="${col(j.net)}" stroke-width="3"/></g>`;
    for(const p of D.parts)for(const q of p.pins){const n=NAMES[p.ref]?(['U1','U3'].includes(p.ref)?NAMES[p.ref][q.pin]:p.ref+' '+NAMES[p.ref][q.pin]):p.ref;s+=T(X(q.x),Y(q.y)-11,n,{s:8.5,w:600,h:'#c9a46a'})}
  }
  else{
    for(const j of D.jumpers)s+=jl(j);
    for(const p of D.parts)s+=part(p,X,Y);
  }
  return s+'</svg>';
}

function part(p,X,Y){
  const P=p.pins.map(q=>[X(q.x),Y(q.y)]);
  const xs=P.map(v=>v[0]),ys=P.map(v=>v[1]);
  const x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys);
  const cx=(x0+x1)/2,cy=(y0+y1)/2,hz=(x1-x0)>=(y1-y0);
  const dots=P.map(([x,y])=>`<circle cx="${x}" cy="${y}" r="4.5" fill="#b0b0b0" stroke="#555"/>`).join('');
  const lead=`<line x1="${P[0][0]}" y1="${P[0][1]}" x2="${P[P.length-1][0]}" y2="${P[P.length-1][1]}" stroke="#9aa0a6" stroke-width="2"/>`;
  const lab=(t,dx,dy,o={})=>T(cx+dx,cy+dy,t,Object.assign({s:11,w:700,h:'#d8b98a'},o));
  const val=(t,dx,dy)=>T(cx+dx,cy+dy,t,{s:9.5,f:'#3d3d3d',h:'#d8b98a'});
  const rot=hz?0:90, L=Math.hypot(x1-x0,y1-y0);
  const body=(w,h,f,extra='')=>`<g transform="translate(${cx} ${cy}) rotate(${rot})"><rect x="${-w/2}" y="${-h/2}" width="${w}" height="${h}" rx="${Math.min(h/2,6)}" fill="${f}" stroke="#0004"/>${extra}</g>`;
  const off=hz?[0,-16]:[18,-4], voff=hz?[0,24]:[18,10];
  let g='';
  switch(p.kind){
    case 'res': g=lead+body(L*0.55,12,'#e2c896',`<rect x="-8" y="-6" width="4" height="12" fill="#7a3e12"/><rect x="0" y="-6" width="4" height="12" fill="#222"/>`)+dots+lab(p.ref,...off)+val(p.value,...voff);break;
    case 'cap': g=lead+body(16,12,'#e8a33d')+dots+lab(p.ref,...off)+val(p.value,...voff);break;
    case 'ptc': g=lead+body(26,16,'#f2c94c')+dots+lab(p.ref,...off)+val(p.value,...voff);break;
    case 'ecap':{const pl=P[p.pins.findIndex(q=>q.pin==='1')];g=lead+`<circle cx="${cx}" cy="${cy}" r="17" fill="#2c5aa0" stroke="#0005"/>`+dots+T(pl[0]+(hz?0:-12),pl[1]+(hz?-12:4),'+',{s:14,w:700,f:'#fff',h:'#2c5aa0'})+lab(p.ref,26,-4,{a:'start'})+val(p.value,26,10);break}
    case 'diode':{const k=P[p.pins.findIndex(q=>q.pin==='1')];const bidi=p.ref==='D3';const sgn=hz?Math.sign(k[0]-cx):Math.sign(k[1]-cy);g=lead+body(L*0.6,14,'#2b2b2b',bidi?'':`<rect x="${sgn*L*0.3-sgn*8-3}" y="-7" width="6" height="14" fill="#ddd"/>`)+dots+lab(p.ref,...off)+val(p.value,...voff);break}
    case 'led': g=`<circle cx="${cx}" cy="${cy}" r="15" fill="#ff4d4f" stroke="#a00"/>`+dots+T(P[p.pins.findIndex(q=>q.pin==='1')][0],cy+30,'K',{s:9,f:'#a00',w:700})+lab(p.ref,0,-22)+val('roșu 3 mm',0,44);break;
    case 'to92': g=`<path d="M${x0-12} ${cy+9} L${x1+12} ${cy+9} L${x1+12} ${cy-4} Q${cx} ${cy-32} ${x0-12} ${cy-4} Z" fill="#222"/>`+dots+p.pins.map((q,i)=>T(P[i][0],cy+24,NAMES[p.ref][q.pin],{s:9,w:700,h:'#d8b98a'})).join('')+lab(p.ref,0,-36)+val(p.value,0,52);break;
    case 'dip':{const pin1=P[p.pins.findIndex(q=>q.pin==='1')];g=`<rect x="${x0-14}" y="${y0-14}" width="${x1-x0+28}" height="${y1-y0+28}" rx="4" fill="#1f6b3a"/><rect x="${x0-4}" y="${y0+12}" width="${x1-x0+8}" height="${y1-y0-24}" rx="3" fill="#1d2022"/>`+dots+`<circle cx="${pin1[0]}" cy="${pin1[1]+(pin1[1]<cy?18:-18)}" r="3.5" fill="#fff"/>`+p.pins.map((q,i)=>T(P[i][0],P[i][1]+(P[i][1]<cy?-18:24),NAMES[p.ref][q.pin],{s:8.5,w:700,f:'#14331f',h:'#d8b98a'})).join('')+T(cx,cy+4,p.ref+' '+p.value,{s:11,w:700,f:'#9fe2b8'});break}
    case 'term': g=`<rect x="${x0-24}" y="${y0-14}" width="36" height="${y1-y0+28}" rx="4" fill="#2f6db5"/>`+P.map(([x,y])=>`<circle cx="${x-8}" cy="${y}" r="9" fill="#c9ccd0" stroke="#777"/>`).join('')+dots+p.pins.map((q,i)=>T(P[i][0]+26,P[i][1]+4,NAMES[p.ref][q.pin],{s:9.5,w:700,a:'start',h:'#d8b98a'})).join('')+T(x0-6,y0-22,p.ref,{s:11,w:700,h:'#d8b98a'});break;
    case 'hdr':{const vert=!hz;g=`<rect x="${x0-11}" y="${y0-11}" width="${x1-x0+22}" height="${y1-y0+22}" rx="3" fill="#222"/>`+p.pins.map((q,i)=>{const key=p.ref==='J2'&&q.pin==='2';return (key?`<rect x="${P[i][0]-6}" y="${P[i][1]-6}" width="12" height="12" fill="#e03131"/>`:`<circle cx="${P[i][0]}" cy="${P[i][1]}" r="4.5" fill="#b0b0b0" stroke="#555"/>`)+T(P[i][0]+(vert?-20:0),P[i][1]+(vert?4:22),NAMES[p.ref][q.pin],{s:9,w:700,a:vert?'end':'middle',f:key?'#c92a2a':'#1b1b1b',h:'#d8b98a'})}).join('')+T(cx+(vert?0:0),y0-20,p.ref+' '+p.value,{s:10.5,w:700,h:'#d8b98a'});break}
  }
  return g;
}
document.getElementById('front').innerHTML=board(false);
document.getElementById('back').innerHTML=board(true);
const used=[...new Set(D.wires.map(w=>w.net))];
const groups={};used.forEach(n=>{const c=col(n);(groups[c]=groups[c]||[]).push(NICE[n]||n)});
document.getElementById('key').innerHTML=Object.entries(groups).map(([c,ns])=>`<span><i style="background:${c}"></i>${[...new Set(ns)].join(', ')}</span>`).join('');
document.getElementById('jumpers').innerHTML=D.jumpers.map((j,i)=>`<tr><td class="n">${i+1}</td><td class="h">${A(j.a)}</td><td class="h">${A(j.b)}</td><td>${NICE[j.net]||j.net}</td></tr>`).join('');
document.getElementById('pins').innerHTML=D.parts.map(p=>`<tr><td class="n">${p.ref} <span style="font-weight:400;color:var(--muted)">${p.value}</span></td><td>${p.pins.map(q=>`${NAMES[p.ref]?NAMES[p.ref][q.pin]:(p.ref==='C4'?(q.pin==='1'?'+':'−'):(p.kind==='diode'&&p.ref!=='D3'?(q.pin==='1'?'K':'A'):(p.kind==='led'?(q.pin==='1'?'K':'A'):'pin '+q.pin)))} <span class="h">${A([q.x,q.y])}</span>`).join(' · ')}</td></tr>`).join('');
document.getElementById('wires').innerHTML=D.wires.map((w,i)=>`<tr><td class="n">${i+1}</td><td><span style="display:inline-block;width:10px;height:10px;border-radius:2px;background:${col(w.net)};margin-right:6px"></span>${NICE[w.net]||w.net}</td><td class="h" style="white-space:normal">${w.pts.map(A).join(' → ')}</td></tr>`).join('');
}
</script>
"""


def main():
    d = json.load(open(SRC))
    nparts = len(d["parts"])
    html = (PAGE.replace("__DATA__", json.dumps(d, ensure_ascii=False))
            .replace("__NAMES__", json.dumps(PIN_NAMES, ensure_ascii=False))
            .replace("__WMM__", f"{d['W'] * 2.54 / 10:.1f} × {d['H'] * 2.54 / 10:.1f} cm".replace(".", ","))
            .replace("__NWIRES__", str(len(d["wires"])))
            .replace("__NJUMP__", str(len(d["jumpers"])))
            .replace("__NPARTS__", str(nparts)))
    open(OUT, "w").write(html)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
