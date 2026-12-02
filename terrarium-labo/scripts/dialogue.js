#!/usr/bin/env node
// Scènes de dialogue (champ / contre-champ) : deux personnages 2D qui discutent, sous-titres jaunes, vidéo 1080×1920.
//   node scripts/dialogue.js videos/dialogues/<id>.json            → videos/dialogues/<id>/<id>.mp4
//   node scripts/dialogue.js videos/dialogues/<id>.json --apercu   → planche videos/dialogues/<id>/apercu.png (+ zone TikTok)
// Voix (facultatif) : videos/dialogues/<id>/l1.wav … lN.wav (une par réplique) ; sinon durées estimées et vidéo muette.
// Rendu déterministe : l'image à l'instant t ne dépend que de t. Zone sûre TikTok : rien au-dessus de y 290 ni sous y 1480, x 80 → 900.
const fs = require('fs'), path = require('path'), { spawn, execFileSync } = require('child_process');
const { chromium } = require('playwright');
const spec = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), ID = spec.id;
const APERCU = process.argv.includes('--apercu'), FPS = 30;
const DIR = path.join(path.dirname(process.argv[2]), ID); fs.mkdirSync(DIR, { recursive: true });

// --- minutage ---
const lignes = spec.lignes; let t = 0.25;
lignes.forEach((l, i) => {
  const w = path.join(DIR, `l${i + 1}.wav`); l.wav = fs.existsSync(w) ? w : null;
  l.d = l.wav ? parseFloat(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', w]).toString())
                : Math.max(1.1, l.texte.length * 0.062 + 0.3);
  l.t0 = +t.toFixed(3); t += l.d + 0.28;
});
const TOTAL = +(t + 0.6).toFixed(2);

// --- personnages (SVG, repère 1080×1920, tête centrée en x 540) ---
const E = { // émotion → sourcils (y, angle intérieur), coin de bouche (−1 triste … +1 sourire), yeux (ouverture)
  neutre: { by: 0, ba: 0, bouche: 0.1, yeux: 1 }, sourire: { by: -6, ba: -4, bouche: 1, yeux: 0.9 },
  doute: { by: -14, ba: 12, bouche: -0.3, yeux: 0.8 }, gene: { by: -16, ba: -14, bouche: -0.6, yeux: 1 },
  surpris: { by: -26, ba: -6, bouche: 0.3, yeux: 1.25 } };
const TYPES = {
  recruteur: { peau: '#d9a47c', ombre: '#b9835d', cheveux: '#1d1a1d', veste: '#2a2b33', raie: '#3a3b45', chemise: '#8fa7cf', cravate: '#8e1b1f',
    cheveuxSvg: `<path d="M385 560 C380 400 470 360 560 362 C660 362 710 420 697 580 C680 500 640 470 590 478 C520 485 430 480 385 560 Z" fill="#1d1a1d"/>`, lunettes: false, capuche: false },
  candidat: { peau: '#e8b894', ombre: '#c9946f', cheveux: '#6b3b1f', veste: '#c9602b', raie: '#a84d20', chemise: '#c9602b', cravate: null,
    cheveuxSvg: `<path d="M375 590 C340 430 420 340 540 336 C670 330 745 430 705 590 C690 500 650 455 600 470 C570 430 500 440 470 480 C420 490 395 530 375 590 Z" fill="#6b3b1f"/><path d="M450 350 l-18 -42 l40 28 Z M600 340 l12 -46 l26 40 Z" fill="#6b3b1f"/>`, lunettes: true, capuche: true } };
function perso(type) {
  const P = TYPES[type];
  return `<g class="corps">
  ${P.capuche ? `<path d="M300 960 C300 860 390 820 540 820 C690 820 780 860 780 960 Z" fill="${P.raie}"/>` : ''}
  <path d="M40 1500 C60 1150 250 975 430 940 L650 940 C830 975 1020 1150 1040 1500 Z" fill="${P.veste}"/>
  ${P.cravate ? `<path d="M455 935 L625 935 L540 1180 Z" fill="${P.chemise}"/><path d="M515 945 L565 945 L580 1010 L540 1250 L500 1010 Z" fill="${P.cravate}"/><circle cx="540" cy="1030" r="5" fill="#00000030"/>
     <path d="M430 940 L540 1190 L440 1500 L300 1500 Z M650 940 L540 1190 L640 1500 L780 1500 Z" fill="${P.raie}" opacity=".55"/>`
     : `<path d="M440 940 C470 1010 610 1010 640 940 L640 960 C600 1030 480 1030 440 960 Z" fill="${P.raie}"/><path d="M500 1000 v110 M580 1000 v110" stroke="#f3e2c8" stroke-width="7" stroke-linecap="round"/><rect x="380" y="1190" width="320" height="170" rx="40" fill="${P.raie}" opacity=".6"/>`}
  <ellipse cx="540" cy="1390" rx="120" ry="52" fill="${P.peau}"/><path d="M450 1385 h180 M470 1410 h140" stroke="${P.ombre}" stroke-width="5" stroke-linecap="round"/>
  <rect x="470" y="780" width="140" height="190" rx="50" fill="${P.ombre}"/>
  <ellipse cx="385" cy="650" rx="26" ry="48" fill="${P.ombre}"/><ellipse cx="695" cy="650" rx="26" ry="48" fill="${P.ombre}"/>
  <path d="M390 640 C390 500 450 440 540 440 C630 440 690 500 690 640 C690 780 620 850 540 850 C460 850 390 780 390 640 Z" fill="${P.peau}"/>
  <path d="M410 740 C440 830 640 830 670 740 C650 800 600 845 540 845 C480 845 430 800 410 740 Z" fill="${P.ombre}" opacity=".35"/>
  ${P.cheveuxSvg}
  <g class="brs"><path class="bg" d="M440 600 L520 590" stroke="${P.cheveux}" stroke-width="15" stroke-linecap="round"/><path class="bd" d="M560 590 L640 600" stroke="${P.cheveux}" stroke-width="15" stroke-linecap="round"/></g>
  <g class="yeux"><ellipse cx="478" cy="640" rx="26" ry="19" fill="#fff"/><ellipse cx="602" cy="640" rx="26" ry="19" fill="#fff"/>
    <circle class="pu" cx="480" cy="642" r="11" fill="#2b3a4a"/><circle class="pu" cx="604" cy="642" r="11" fill="#2b3a4a"/></g>
  ${P.lunettes ? `<g fill="none" stroke="#222" stroke-width="7"><circle cx="478" cy="640" r="40"/><circle cx="602" cy="640" r="40"/><path d="M518 636 h44"/></g>` : ''}
  <path d="M540 640 C528 690 522 715 508 730 C525 742 555 742 572 730" fill="none" stroke="${P.ombre}" stroke-width="7" stroke-linecap="round"/>
  <g class="bouche"></g>
  ${type === 'candidat' ? `<path class="sueur" d="M690 560 C700 585 712 600 700 615 C688 602 684 585 690 560 Z" fill="#8ed1f0"/>` : ''}
</g>`; }
const decor = `
<defs><linearGradient id="ciel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9cc3e8"/><stop offset="1" stop-color="#dcebf7"/></linearGradient></defs>
<rect width="1080" height="1920" fill="#7e8794"/>
<rect x="0" y="300" width="1080" height="1100" fill="url(#ciel)"/>
<g class="ville" fill="#8da2bd" opacity=".9">${[[10,640,130],[160,520,110],[290,700,150],[470,560,120],[610,660,160],[790,500,120],[930,620,150]].map(([x,y,w]) => `<rect x="${x}" y="${y}" width="${w}" height="${1400-y}"/>${[0,1,2,3,4,5].map(k=>`<rect x="${x+14}" y="${y+24+k*46}" width="${w-28}" height="20" fill="#b9cbe0"/>`).join('')}`).join('')}</g>
<rect x="0" y="300" width="70" height="1100" fill="#3d4350"/><rect x="505" y="300" width="70" height="1100" fill="#3d4350"/><rect x="1010" y="300" width="70" height="1100" fill="#3d4350"/>
<rect x="0" y="1340" width="1080" height="90" fill="#aeb4be"/>
<ellipse cx="90" cy="1250" rx="70" ry="110" fill="#3e7d4a"/><rect x="75" y="1330" width="30" height="80" fill="#6a4a2e"/>`;
const bureau = `<rect x="0" y="1420" width="1080" height="500" fill="#f2f0ec"/><rect x="0" y="1420" width="1080" height="10" fill="#d6d2ca"/>`;

// --- page ---
const html = `<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:#000;overflow:hidden}#s{position:absolute;left:0;top:0;width:1080px;height:1920px;overflow:hidden;background:#000}
#cam{position:absolute;left:0;top:0;width:1080px;height:1920px;transform-origin:540px 900px}
svg{position:absolute;left:0;top:0}
#sub{position:absolute;left:80px;top:1290px;width:820px;text-align:center;font:900 56px/1.12 'DejaVu Sans','Arial Black',sans-serif;color:#ffe94a;
 -webkit-text-stroke:11px #000;paint-order:stroke fill;text-shadow:0 5px 0 #000}
#ia{position:absolute;left:80px;top:300px;width:820px;text-align:center;font:700 26px sans-serif;color:#fff;opacity:.85;text-shadow:0 2px 6px #000}
</style></head><body><div id="s"><div id="cam"><svg id="R" width="1080" height="1920">${decor}${perso('recruteur')}${bureau}</svg>
<svg id="C" width="1080" height="1920">${decor}${perso('candidat')}${bureau}</svg></div>
<div id="sub"></div>${spec.voixIA ? '<div id="ia">Contenu généré par IA</div>' : ''}</div>
<script>
const E=${JSON.stringify(E)}, L=${JSON.stringify(lignes.map(l => ({ qui: l.qui, texte: l.texte, emotion: l.emotion || 'neutre', t0: l.t0, d: l.d })))};
const lisse=(a,b,k)=>a+(b-a)*k;
function bouche(g,ouv,sou){ // ouv 0..1, sou −1..1
  const w=44+ouv*8, h=3+ouv*34, y=770, c=sou*16;
  g.innerHTML = ouv<0.06
   ? '<path d="M'+(540-w)+' '+y+' Q540 '+(y+8+c*1.6)+' '+(540+w)+' '+y+'" fill="none" stroke="#6b2b2b" stroke-width="9" stroke-linecap="round"/>'
   : '<path d="M'+(540-w)+' '+y+' Q540 '+(y-6+c)+' '+(540+w)+' '+y+' Q540 '+(y+h*2)+' '+(540-w)+' '+y+' Z" fill="#4a1414" stroke="#6b2b2b" stroke-width="7"/><path d="M'+(540-w*0.7)+' '+(y+2)+' h'+(w*1.4)+' v'+Math.min(10,h*0.5)+' h-'+(w*1.4)+' Z" fill="#f5f0e8"/>';
}
function maj(t){
  let i=-1; for(let k=0;k<L.length;k++) if(t>=L[k].t0) i=k; if(i<0) i=0;
  const l=L[i], tl=t-l.t0, parle=tl>=0&&tl<=l.d, p=Math.max(0,Math.min(1,tl/l.d));
  document.getElementById('R').style.display=l.qui==='R'?'block':'none'; document.getElementById('C').style.display=l.qui==='C'?'block':'none';
  const svg=document.getElementById(l.qui), e=E[l.emotion]||E.neutre;
  // bouche : syllabes ~7/s, silences entre les mots
  const mots=l.texte.split(' '), tot=l.texte.length; let acc=0, ouv=0;
  if(parle){ for(const m of mots){ const a=acc/tot, b=(acc+m.length)/tot; acc+=m.length+1;
    if(p>=a&&p<b){ const q=(p-a)/(b-a); ouv=Math.pow(Math.abs(Math.sin(q*Math.PI*Math.max(1,Math.round(m.length/2.6)))),0.8)*(0.55+0.45*Math.sin(t*9)**2)*Math.min(1,q*8)*Math.min(1,(1-q)*8+0.3); break; } } }
  bouche(svg.querySelector('.bouche'),ouv,e.bouche);
  // sourcils, clignement, respiration
  const bg=svg.querySelector('.bg'), bd=svg.querySelector('.bd'), by=600+e.by+(parle?-3*Math.sin(t*5):0);
  bg.setAttribute('d','M440 '+(by+6+e.ba*0.6)+' L520 '+(by-6-e.ba)); bd.setAttribute('d','M560 '+(by-6-e.ba)+' L640 '+(by+6+e.ba*0.6));
  const cl=(t%3.1)<0.12?0.1:e.yeux; svg.querySelectorAll('.yeux ellipse').forEach(x=>x.setAttribute('ry',19*cl)); svg.querySelectorAll('.pu').forEach(x=>x.setAttribute('r',11*Math.min(1,cl+0.1)));
  const s=svg.querySelector('.sueur'); if(s) s.setAttribute('transform','translate(0,'+(l.emotion==='gene'?(tl*30)%50:0)+')');
  const dy=Math.sin(t*2.1)*5+(parle?Math.sin(t*7)*2:0); svg.querySelector('.corps').setAttribute('transform','translate(0,'+dy+')');
  // caméra : léger zoom qui avance sur la réplique, coupe franche à chaque changement
  const z=1+0.045*Math.max(0,Math.min(1,tl/(l.d+0.3))); document.getElementById('cam').style.transform='scale('+z+')';
  const sub=document.getElementById('sub'); sub.textContent=(tl>=-0.05&&tl<=l.d+0.25)?l.texte:'';
}
</script></body></html>`;
fs.writeFileSync(path.join(DIR, 'scene.html'), html);

(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await pg.goto('file://' + path.resolve(DIR, 'scene.html'));
  if (APERCU) {
    const out = [];
    for (let i = 0; i < lignes.length; i++) { const f = path.join(DIR, `ap${i}.png`); await pg.evaluate(t => maj(t), lignes[i].t0 + lignes[i].d * 0.45); await pg.screenshot({ path: f }); out.push(f); }
    await pg.evaluate(() => { const z = document.createElement('div'); z.style.cssText = 'position:absolute;left:0;top:0;width:1080px;height:1920px;pointer-events:none;background:linear-gradient(#000a,#000a) 0 0/1080px 290px no-repeat,linear-gradient(#000a,#000a) 0 1480px/1080px 440px no-repeat,linear-gradient(#000a,#000a) 0 290px/80px 1190px no-repeat,linear-gradient(#000a,#000a) 900px 290px/180px 1190px no-repeat'; document.getElementById('s').appendChild(z); });
    await pg.evaluate(t => maj(t), lignes[1].t0 + lignes[1].d * 0.45); await pg.screenshot({ path: path.join(DIR, 'zone-tiktok.png') });
    await b.close();
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...out.flatMap(f => ['-i', f]), '-filter_complex', `${out.map((_, i) => `[${i}:v]scale=270:-1[v${i}]`).join(';')};${out.map((_, i) => `[v${i}]`).join('')}xstack=inputs=${out.length}:layout=${out.map((_, i) => `${(i % 5) * 270}_${Math.floor(i / 5) * 480}`).join('|')}`, path.join(DIR, 'apercu.png')]);
    out.forEach(f => fs.unlinkSync(f)); console.log('planche :', path.join(DIR, 'apercu.png'), '— zone TikTok :', path.join(DIR, 'zone-tiktok.png')); return;
  }
  const sortie = path.join(DIR, `${ID}.mp4`), N = Math.round(TOTAL * FPS);
  const voix = lignes.filter(l => l.wav);
  const args = ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-'];
  voix.forEach(l => args.push('-i', l.wav));
  if (voix.length) args.push('-filter_complex', voix.map((l, i) => `[${i + 1}:a]adelay=${Math.round(l.t0 * 1000)}|${Math.round(l.t0 * 1000)}[a${i}]`).join(';') + ';' + voix.map((_, i) => `[a${i}]`).join('') + `amix=inputs=${voix.length}:normalize=0[a]`, '-map', '0:v', '-map', '[a]');
  args.push('-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-t', String(TOTAL), sortie);
  const ff = spawn('ffmpeg', args, { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let n = 0; n < N; n++) { await pg.evaluate(t => maj(t), n / FPS); const png = await pg.screenshot({ type: 'png' }); if (!ff.stdin.write(png)) await new Promise(r => ff.stdin.once('drain', r)); }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close();
  console.log('Vidéo :', sortie, TOTAL + ' s', voix.length ? 'avec voix' : '(muette : pas de voix)');
})();
