#!/usr/bin/env node
// Scènes de dialogue en « photo 3D » : l'image du personnage est plaquée sur un relief (carte de profondeur peinte dans le JSON, clé "relief" de chaque personnage), la caméra 3D se déplace doucement (parallaxe). Bouche animée sur l'image.
//   node scripts/dialogue-relief.js videos/dialogues/<id>.json            → videos/dialogues/<id>/<id>.mp4
//   node scripts/dialogue-relief.js videos/dialogues/<id>.json --apercu   → planche videos/dialogues/<id>/apercu.png (+ zone TikTok)
// Image : par personnage un dossier avec base.png (bouche fermée).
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
  const f = path.resolve(p.dossier || `videos/dialogues/images/${k}`, 'base.png');
  if (!fs.existsSync(f)) { console.error('Image manquante : ' + f); process.exit(1); }
  imgs[k] = 'file://' + f;
}
const html = `<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:#000;overflow:hidden}#s{position:absolute;left:0;top:0;width:1080px;height:1920px;overflow:hidden;background:#000}#gl{position:absolute;left:0;top:0}
#sub{position:absolute;left:80px;top:1290px;width:820px;text-align:center;font:900 56px/1.12 'DejaVu Sans','Arial Black',sans-serif;color:#ffe94a;
 -webkit-text-stroke:11px #000;paint-order:stroke fill;text-shadow:0 5px 0 #000}
#ia{position:absolute;left:80px;top:300px;width:820px;text-align:center;font:700 26px sans-serif;color:#fff;opacity:.85;text-shadow:0 2px 6px #000}
</style></head><body><div id="s"><div id="gl"></div><div id="sub"></div>${spec.voixIA ? '<div id="ia">Contenu généré par IA</div>' : ''}</div>
<script>window.SPEC=${JSON.stringify(lignes.map(l => ({ qui: l.qui, texte: l.texte, t0: l.t0, d: l.d })))}; window.PERSOS=${JSON.stringify(spec.personnages)}; window.IMGS=${JSON.stringify(imgs)};</script>
<script src="${path.resolve(__dirname, '../node_modules/three/build/three.min.js')}"></script>
<script src="${path.resolve(__dirname, 'dialogue-relief-page.js')}"></script></body></html>`;
fs.writeFileSync(path.join(DIR, 'scene-relief.html'), html);

(async () => {
  const b = await chromium.launch({ args: ['--no-sandbox', '--allow-file-access-from-files', '--disable-web-security', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); const pg = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  pg.on('pageerror', e => console.log('[erreur]', e.message)); await pg.goto('file://' + path.resolve(DIR, 'scene-relief.html')); await pg.waitForFunction(() => window.pret && window.pret());
  if (APERCU) {
    const out = [];
    for (let i = 0; i < lignes.length; i++) { const f = path.join(DIR, `ap${i}.png`); await pg.evaluate(t => maj(t), lignes[i].t0 + lignes[i].d * 0.45); await pg.screenshot({ path: f }); out.push(f); }
    await pg.evaluate(() => { const z = document.createElement('div'); z.style.cssText = 'position:absolute;left:0;top:0;width:1080px;height:1920px;pointer-events:none;background:linear-gradient(#000a,#000a) 0 0/1080px 290px no-repeat,linear-gradient(#000a,#000a) 0 1480px/1080px 440px no-repeat,linear-gradient(#000a,#000a) 0 290px/80px 1190px no-repeat,linear-gradient(#000a,#000a) 900px 290px/180px 1190px no-repeat'; document.getElementById('s').appendChild(z); });
    await pg.evaluate(t => maj(t), lignes[1].t0 + lignes[1].d * 0.45); await pg.screenshot({ path: path.join(DIR, 'zone-tiktok.png') });
    await b.close();
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...out.flatMap(f => ['-i', f]), '-filter_complex', `${out.map((_, i) => `[${i}:v]scale=270:-1[v${i}]`).join(';')};${out.map((_, i) => `[v${i}]`).join('')}xstack=inputs=${out.length}:layout=${out.map((_, i) => `${(i % 5) * 270}_${Math.floor(i / 5) * 480}`).join('|')}`, path.join(DIR, 'apercu.png')]);
    out.forEach(f => fs.unlinkSync(f)); console.log('planche :', path.join(DIR, 'apercu.png'), '— zone TikTok :', path.join(DIR, 'zone-tiktok.png')); return;
  }
  const sortie = path.join(DIR, `${ID}-relief.mp4`), N = Math.round(TOTAL * FPS);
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
