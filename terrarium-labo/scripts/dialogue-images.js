#!/usr/bin/env node
// Scènes de dialogue avec des IMAGES de personnages (générées ailleurs) : bouche animée par échange d'images, clignement, zoom, sous-titres jaunes.
//   node scripts/dialogue-images.js videos/dialogues/<id>.json            → videos/dialogues/<id>/<id>.mp4
//   node scripts/dialogue-images.js videos/dialogues/<id>.json --apercu   → planche videos/dialogues/<id>/apercu.png (+ zone TikTok)
// Images : par personnage (clé de "personnages" dans le JSON) un dossier avec base.png (bouche fermée, obligatoire), m1.png (bouche mi-ouverte),
//   m2.png (bouche ouverte), yeux.png (yeux fermés) ; seule base.png est obligatoire (sans m1/m2 : seulement zoom et respiration).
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
  l.t0 = +t.toFixed(3); t += l.d + (l.pause != null ? l.pause : spec.pause != null ? spec.pause : 0.28);
});
const TOTAL = +(t + 0.6).toFixed(2);


const imgs = {};
for (const [k, p] of Object.entries(spec.personnages)) {
  const d = path.resolve(path.dirname(process.argv[2]), '..', '..', p.dossier || `videos/dialogues/images/${k}`);
  const dd = fs.existsSync(d) ? d : path.resolve(p.dossier);
  imgs[k] = {}; for (const n of ['base', 'm1', 'm2', 'yeux']) { const f = path.join(dd, n + '.png'); if (fs.existsSync(f)) imgs[k][n] = 'file://' + f; }
  if (!imgs[k].base) { console.error(`Image manquante : ${path.join(dd, 'base.png')}`); process.exit(1); }
}
const html = `<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:#000;overflow:hidden}#s{position:absolute;left:0;top:0;width:1080px;height:1920px;overflow:hidden;background:#000}
#cam{position:absolute;left:0;top:0;width:1080px;height:1920px;transform-origin:540px 800px}
.p{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover;visibility:hidden}
#sub{position:absolute;left:80px;top:1290px;width:820px;text-align:center;font:900 56px/1.12 'DejaVu Sans','Arial Black',sans-serif;color:#ffe94a;
 -webkit-text-stroke:11px #000;paint-order:stroke fill;text-shadow:0 5px 0 #000}
#ia{position:absolute;left:80px;top:300px;width:820px;text-align:center;font:700 26px sans-serif;color:#fff;opacity:.85;text-shadow:0 2px 6px #000}
</style></head><body><div id="s"><div id="cam">${Object.entries(imgs).map(([k, m]) => Object.entries(m).map(([n, u]) => `<img class="p" id="${k}-${n}" src="${u}">`).join('')).join('')}</div>
${Object.entries(spec.personnages).map(([k, v]) => v.bouche ? `<div class="bo" id="bo-${k}" style="position:absolute;left:${v.bouche.x - v.bouche.w / 2}px;top:${v.bouche.y}px;width:${v.bouche.w}px;height:4px;border-radius:50%;background:radial-gradient(#3a1210 60%,#6a3430);box-shadow:0 0 0 2px #8a4a40;visibility:hidden;overflow:hidden"><div style="position:absolute;left:14%;right:14%;top:0;height:26%;background:#e9e2d6;border-radius:0 0 40% 40%"></div></div>` : '').join('')}<div id="sub"></div>${spec.voixIA ? '<div id="ia">Contenu généré par IA</div>' : ''}</div>
<script>
const IM=${JSON.stringify(Object.fromEntries(Object.entries(imgs).map(([k, m]) => [k, Object.keys(m)])))};
const L=${JSON.stringify(lignes.map(l => ({ qui: l.qui, texte: l.texte, t0: l.t0, d: l.d })))}, BO=${JSON.stringify(Object.fromEntries(Object.entries(spec.personnages).filter(([, v]) => v.bouche).map(([k, v]) => [k, v.bouche])))};
function maj(t){
  let i=0; for(let k=0;k<L.length;k++) if(t>=L[k].t0) i=k;
  const l=L[i], tl=t-l.t0, parle=tl>=0&&tl<=l.d, p=Math.max(0,Math.min(1,tl/l.d));
  const mots=l.texte.split(' '), tot=l.texte.length; let acc=0, ouv=0;
  if(parle) for(const m of mots){ const a=acc/tot, b=(acc+m.length)/tot; acc+=m.length+1; if(p>=a&&p<b){ const q=(p-a)/(b-a); ouv=Math.pow(Math.abs(Math.sin(q*Math.PI*Math.max(1,Math.round(m.length/2.6)))),0.8)*Math.min(1,q*8)*Math.min(1,(1-q)*8+0.3); break; } }
  const blink=(t%3.4)<0.12;
  let n='base'; if(blink&&IM[l.qui].includes('yeux')&&ouv<0.2) n='yeux'; else if(ouv>0.62&&IM[l.qui].includes('m2')) n='m2'; else if(ouv>0.22&&IM[l.qui].includes('m1')) n='m1';
  document.querySelectorAll('.p').forEach(e=>e.style.visibility='hidden'); document.getElementById(l.qui+'-'+n).style.visibility='visible';
  document.querySelectorAll('.bo').forEach(e=>e.style.visibility='hidden'); const bo=document.getElementById('bo-'+l.qui);
  if(bo&&!IM[l.qui].includes('m1')&&ouv>0.08){ bo.style.visibility='visible'; bo.style.height=(3+ouv*BO[l.qui].h)+'px'; bo.style.top=(BO[l.qui].y-1)+'px'; }
  const z=1+0.05*Math.max(0,Math.min(1,tl/(l.d+0.3)));
  document.getElementById('cam').style.transform='translate(0,'+(Math.sin(t*1.9)*3)+'px) scale('+z+')';
  document.getElementById('sub').textContent=(tl>=-0.05&&tl<=l.d+0.25)?l.texte:'';
}
</script></body></html>`;
fs.writeFileSync(path.join(DIR, 'scene-images.html'), html);

(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await pg.goto('file://' + path.resolve(DIR, 'scene-images.html'));
  if (APERCU) {
    const out = [];
    for (let i = 0; i < lignes.length; i++) { const f = path.join(DIR, `ap${i}.png`); await pg.evaluate(t => maj(t), lignes[i].t0 + lignes[i].d * 0.45); await pg.screenshot({ path: f }); out.push(f); }
    await pg.evaluate(() => { const z = document.createElement('div'); z.style.cssText = 'position:absolute;left:0;top:0;width:1080px;height:1920px;pointer-events:none;background:linear-gradient(#000a,#000a) 0 0/1080px 290px no-repeat,linear-gradient(#000a,#000a) 0 1480px/1080px 440px no-repeat,linear-gradient(#000a,#000a) 0 290px/80px 1190px no-repeat,linear-gradient(#000a,#000a) 900px 290px/180px 1190px no-repeat'; document.getElementById('s').appendChild(z); });
    await pg.evaluate(t => maj(t), lignes[1].t0 + lignes[1].d * 0.45); await pg.screenshot({ path: path.join(DIR, 'zone-tiktok.png') });
    await b.close();
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...out.flatMap(f => ['-i', f]), '-filter_complex', `${out.map((_, i) => `[${i}:v]scale=270:-1[v${i}]`).join(';')};${out.map((_, i) => `[v${i}]`).join('')}xstack=inputs=${out.length}:layout=${out.map((_, i) => `${(i % 5) * 270}_${Math.floor(i / 5) * 480}`).join('|')}`, path.join(DIR, 'apercu.png')]);
    out.forEach(f => fs.unlinkSync(f)); console.log('planche :', path.join(DIR, 'apercu.png'), '— zone TikTok :', path.join(DIR, 'zone-tiktok.png')); return;
  }
  const sortie = path.join(DIR, `${ID}-images.mp4`), N = Math.round(TOTAL * FPS);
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
