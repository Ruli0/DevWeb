#!/usr/bin/env node
// Dialogue « haut / bas » : moitié haute = trois bustes côte à côte en super-résolution (le locuteur s'éclaire), moitié basse = décor 3D de supermarché (three.js). Aucun texte.
//   node scripts/dialogue-haut-bas.js videos/dialogues/<id>.json            → videos/dialogues/<id>/<id>.mp4
//   node scripts/dialogue-haut-bas.js videos/dialogues/<id>.json --apercu   → planche videos/dialogues/<id>/apercu.png (+ zone TikTok)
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


const ordre = Object.keys(spec.personnages), N = ordre.length, SW = 1080 / N;
const vis = {}; for (const k of ordre) { const d = path.resolve(spec.personnages[k].dossier || `videos/dialogues/images/${k}`), hd = path.join(d, 'portrait4x.png'); if (!fs.existsSync(hd)) { console.error('Portrait HD manquant : ' + hd + ' (python3 scripts/portrait-hd.py …/base.png)'); process.exit(1); } vis[k] = 'file://' + hd; }
const SC = 960 / 930, BWD = 360 * SC * (1080 / N / 360);   // la zone du portrait (x 360→720, y 300→1230) remplit un panneau 360 × 960 ; si N != 3, mise à l'échelle proportionnelle
const html = `<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:#000;overflow:hidden}#s{position:absolute;left:0;top:0;width:1080px;height:1920px;overflow:hidden;background:#000}
.b{position:absolute;top:0;width:${SW}px;height:960px;overflow:hidden}
.b .im{position:absolute;left:0;top:0;width:${SW}px;height:960px;background-repeat:no-repeat;background-size:${BWD}px 960px;background-position:${-(BWD - SW) / 2}px 0;transform-origin:50% 50%}
.b .v{position:absolute;left:0;top:0;width:${SW}px;height:960px;background:#000}
.sep{position:absolute;top:0;width:4px;height:960px;background:#000;z-index:3}
#gl{position:absolute;left:0;top:960px;width:1080px;height:960px}
</style></head><body><div id="s">
${ordre.map((k, i) => `<div class="b" style="left:${i * SW}px"><div class="im" id="im-${k}" style="background-image:url('${vis[k]}')"></div><div class="v" id="v-${k}"></div></div>`).join('')}
${ordre.slice(1).map((_, i) => `<div class="sep" style="left:${(i + 1) * SW - 2}px"></div>`).join('')}
<div id="gl"></div></div>
<script>window.SPEC=${JSON.stringify(lignes.map(l => ({ qui: l.qui, t0: l.t0, d: l.d })))}; window.ORD=${JSON.stringify(ordre)}; window.COUL=${JSON.stringify(Object.fromEntries(ordre.map(k => [k, spec.personnages[k].couleur || '#ffffff'])))}; window.SOMBRE=${spec.sombre != null ? spec.sombre : 0.25};</script>
<script src="${path.resolve(__dirname, '../node_modules/three/build/three.min.js')}"></script>
<script src="${path.resolve(__dirname, 'dialogue-haut-bas-page.js')}"></script></body></html>`;
fs.writeFileSync(path.join(DIR, 'scene-haut-bas.html'), html);

(async () => {
  const b = await chromium.launch({ args: ['--no-sandbox', '--allow-file-access-from-files', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); const pg = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  pg.on('pageerror', e => console.log('[erreur]', e.message)); await pg.goto('file://' + path.resolve(DIR, 'scene-haut-bas.html'));
  if (APERCU) {
    const out = [];
    for (let i = 0; i < lignes.length; i++) { const f = path.join(DIR, `ap${i}.png`); await pg.evaluate(t => maj(t), lignes[i].t0 + lignes[i].d * 0.45); await pg.screenshot({ path: f }); out.push(f); }
    await pg.evaluate(() => { const z = document.createElement('div'); z.style.cssText = 'position:absolute;left:0;top:0;width:1080px;height:1920px;pointer-events:none;background:linear-gradient(#000a,#000a) 0 0/1080px 290px no-repeat,linear-gradient(#000a,#000a) 0 1480px/1080px 440px no-repeat,linear-gradient(#000a,#000a) 0 290px/80px 1190px no-repeat,linear-gradient(#000a,#000a) 900px 290px/180px 1190px no-repeat'; document.getElementById('s').appendChild(z); });
    await pg.evaluate(t => maj(t), lignes[1].t0 + lignes[1].d * 0.45); await pg.screenshot({ path: path.join(DIR, 'zone-tiktok.png') });
    await b.close();
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...out.flatMap(f => ['-i', f]), '-filter_complex', `${out.map((_, i) => `[${i}:v]scale=270:-1[v${i}]`).join(';')};${out.map((_, i) => `[v${i}]`).join('')}xstack=inputs=${out.length}:layout=${out.map((_, i) => `${(i % 5) * 270}_${Math.floor(i / 5) * 480}`).join('|')}`, path.join(DIR, 'apercu.png')]);
    out.forEach(f => fs.unlinkSync(f)); console.log('planche :', path.join(DIR, 'apercu.png'), '— zone TikTok :', path.join(DIR, 'zone-tiktok.png')); return;
  }
  const sortie = path.join(DIR, `${ID}-haut-bas.mp4`), N = Math.round(TOTAL * FPS);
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
