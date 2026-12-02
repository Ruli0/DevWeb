#!/usr/bin/env node
// Dialogue en « bandes d'yeux » : un portrait par personnage réduit à la bande des yeux (empilées verticalement), clignements, et la bulle de dialogue du locuteur apparaît sous sa bande au moment où il parle.
//   node scripts/dialogue-bandes.js videos/dialogues/<id>.json            → videos/dialogues/<id>/<id>.mp4
//   node scripts/dialogue-bandes.js videos/dialogues/<id>.json --apercu   → planche videos/dialogues/<id>/apercu.png (+ zone TikTok)
// Images : par personnage (clé de "personnages") un dossier avec base.png ; champs : bande {x,y,w,h} (zone du portrait 1080×1920 montrée), yeux [[x,y],[x,y]], peau [couleur,couleur] (paupières), couleur (bulle), nom.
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


const ordre = Object.keys(spec.personnages);   // de haut en bas
const imgs = {}; for (const k of ordre) { const f = path.resolve(spec.personnages[k].dossier || `videos/dialogues/images/${k}`, 'base.png'); if (!fs.existsSync(f)) { console.error('Image manquante : ' + f); process.exit(1); } imgs[k] = 'file://' + f; }
const BW = 820, BH = 330, X0 = 80, TOP = 330, PAS = 360, S = BW / 320;   // trois bandes 820×330 dans la zone sûre (y 330 → 1380), pas de texte à l'écran : l'assombrissement désigne qui parle
const html = `<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:#000;overflow:hidden}#s{position:absolute;left:0;top:0;width:1080px;height:1920px;overflow:hidden;background:radial-gradient(ellipse at 50% 40%,#161a24,#07080c)}
.b{position:absolute;left:${X0}px;width:${BW}px;height:${BH}px;border-radius:26px;overflow:hidden;box-shadow:0 0 0 3px #ffffff18,0 14px 40px #000a}
.b .im{position:absolute;left:0;top:0;width:${BW}px;height:${BH}px;background-repeat:no-repeat}
.b .l{position:absolute;border-radius:50%}
.b .v{position:absolute;left:0;top:0;width:${BW}px;height:${BH}px;background:#000}
#ia{position:absolute;left:80px;top:294px;width:820px;text-align:center;font:700 22px sans-serif;color:#fff;opacity:.8;text-shadow:0 2px 6px #000}
</style></head><body><div id="s">${spec.ia_ecran ? '<div id="ia">Contenu généré par IA</div>' : ''}
${ordre.map((k, i) => { const p = spec.personnages[k], c = p.bande || { x: 380, y: 722, w: 320, h: 129 }, y = TOP + i * PAS, sx = BW / c.w;
  return `<div class="b" id="b-${k}" style="top:${y}px"><div class="im" style="background-image:url('${imgs[k]}');background-size:${1080 * sx}px ${1920 * sx}px;background-position:${-c.x * sx}px ${-c.y * sx}px"></div>${(p.yeux || []).map(([ex, ey], n) => `<div class="l" id="l-${k}-${n}" style="left:${(ex - 33 - c.x) * sx}px;top:${(ey - 6 - c.y) * sx}px;width:${66 * sx}px;height:${12 * sx}px;background:${(p.peau || [])[n] || '#c99'};opacity:0"></div>`).join('')}<div class="v" id="v-${k}"></div></div>`; }).join('')}
</div>
<script>
const ORD=${JSON.stringify(ordre)}, L=${JSON.stringify(lignes.map(l => ({ qui: l.qui, t0: l.t0, d: l.d })))}, EY=${JSON.stringify(Object.fromEntries(ordre.map(k => [k, spec.personnages[k].yeux || []])))}, S=${S}, SOMBRE=${spec.sombre != null ? spec.sombre : 0.72};
const cl=(x)=>Math.max(0,Math.min(1,x));
function maj(t){
  for(const k of ORD){
    // « lumière » du personnage : monte en 0,15 s quand il commence, redescend en 0,25 s un instant après la fin de sa réplique
    let w=0; for(const l of L) if(l.qui===k) w=Math.max(w, cl((t-(l.t0-0.08))/0.15)*cl((l.t0+l.d+0.30-t)/0.25));
    document.getElementById('v-'+k).style.opacity=SOMBRE*(1-w);
    const resp=1+0.005*Math.sin(t*1.9), z=1+0.022*w; document.getElementById('b-'+k).style.transform='scale('+(z*resp)+')';
    document.getElementById('b-'+k).style.zIndex=w>0.5?2:1;
    // clignement (rythme propre à chaque personnage)
    const ph=(t+(k.charCodeAt(0)%7)*0.37)%3.6, c=ph<0.16?1-Math.abs(ph/0.16*2-1):0;
    EY[k].forEach((_,n)=>{const e=document.getElementById('l-'+k+'-'+n); e.style.opacity=c>0.05?1:0; e.style.height=(2+13*c)*S+'px'; e.style.marginTop=(-(2+13*c)*S/2+6*S)+'px';});
  }
}
</script></body></html>`;
fs.writeFileSync(path.join(DIR, 'scene-bandes.html'), html);

(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await pg.goto('file://' + path.resolve(DIR, 'scene-bandes.html'));
  if (APERCU) {
    const out = [];
    for (let i = 0; i < lignes.length; i++) { const f = path.join(DIR, `ap${i}.png`); await pg.evaluate(t => maj(t), lignes[i].t0 + lignes[i].d * 0.45); await pg.screenshot({ path: f }); out.push(f); }
    await pg.evaluate(() => { const z = document.createElement('div'); z.style.cssText = 'position:absolute;left:0;top:0;width:1080px;height:1920px;pointer-events:none;background:linear-gradient(#000a,#000a) 0 0/1080px 290px no-repeat,linear-gradient(#000a,#000a) 0 1480px/1080px 440px no-repeat,linear-gradient(#000a,#000a) 0 290px/80px 1190px no-repeat,linear-gradient(#000a,#000a) 900px 290px/180px 1190px no-repeat'; document.getElementById('s').appendChild(z); });
    await pg.evaluate(t => maj(t), lignes[1].t0 + lignes[1].d * 0.45); await pg.screenshot({ path: path.join(DIR, 'zone-tiktok.png') });
    await b.close();
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...out.flatMap(f => ['-i', f]), '-filter_complex', `${out.map((_, i) => `[${i}:v]scale=270:-1[v${i}]`).join(';')};${out.map((_, i) => `[v${i}]`).join('')}xstack=inputs=${out.length}:layout=${out.map((_, i) => `${(i % 5) * 270}_${Math.floor(i / 5) * 480}`).join('|')}`, path.join(DIR, 'apercu.png')]);
    out.forEach(f => fs.unlinkSync(f)); console.log('planche :', path.join(DIR, 'apercu.png'), '— zone TikTok :', path.join(DIR, 'zone-tiktok.png')); return;
  }
  const sortie = path.join(DIR, `${ID}-bandes.mp4`), N = Math.round(TOTAL * FPS);
  const voix = lignes.filter(l => l.wav);
  const args = ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-'];
  voix.forEach(l => args.push('-i', l.wav));
  if (voix.length) args.push('-filter_complex', voix.map((l, i) => `[${i + 1}:a]adelay=${Math.round(l.t0 * 1000)}|${Math.round(l.t0 * 1000)}[a${i}]`).join(';') + ';' + voix.map((_, i) => `[a${i}]`).join('') + `amix=inputs=${voix.length}:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=44100[a]`, '-map', '0:v', '-map', '[a]');
  args.push('-c:v', 'libx264', '-profile:v', 'high', '-level', '4.2', '-pix_fmt', 'yuv420p', '-preset', 'medium', '-crf', '18', '-r', '30', '-c:a', 'aac', '-b:a', '192k', '-ac', '2', '-ar', '44100', '-movflags', '+faststart', '-t', String(TOTAL), sortie);   // TikTok : 1080×1920, 30 i/s, H.264 high, AAC stéréo 44,1 kHz, son à −14 LUFS, faststart
  const ff = spawn('ffmpeg', args, { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let n = 0; n < N; n++) { await pg.evaluate(t => maj(t), n / FPS); const png = await pg.screenshot({ type: 'png' }); if (!ff.stdin.write(png)) await new Promise(r => ff.stdin.once('drain', r)); }
  ff.stdin.end(); await new Promise(r => ff.on('close', r));
  await pg.evaluate(t => maj(t), lignes[0].t0 + 0.65); await pg.screenshot({ path: path.join(DIR, 'couverture.png') });   // couverture : le premier locuteur éclairé
  await b.close();
  fs.writeFileSync(path.join(DIR, 'publication.txt'), (spec.publication || spec.titre || ID) + '\n\nÀ la publication : activer « Contenu généré par IA » dans les réglages TikTok (voix de synthèse + personnages générés).\nCouverture : couverture.png. Format : 1080×1920, 30 i/s, durée ' + TOTAL + ' s.\n');
  console.log('Vidéo :', sortie, TOTAL + ' s', voix.length ? 'avec voix' : '(muette : pas de voix)');
})();
