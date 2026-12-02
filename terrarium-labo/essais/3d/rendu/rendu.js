#!/usr/bin/env node
// Runner de démonstration / mesure.
//   node rendu.js controle            -> PNG 540x960 de contrôle dans ./controle/
//   node rendu.js bench               -> temps par image (1080x1920 et 720x1280, final / aperçu)
//   node rendu.js image decor t plan preset w h sortie.png
//   node rendu.js video decor sortie.mp4 [preset] [secondes] [w] [h]
// À lancer avec « taskset -c 0,1 » pour limiter à 2 coeurs.
const fs = require('fs'), path = require('path'), { spawn, execFileSync } = require('child_process');
const { chromium } = require(path.resolve(__dirname, '../../../node_modules/playwright'));
const ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--allow-file-access-from-files'];
const URL = (o) => 'file://' + path.join(__dirname, 'demo.html') + '?' + new URLSearchParams(o).toString();
async function ouvrir(b, o) {
  const pg = await b.newPage({ viewport: { width: +o.w, height: +o.h } }); pg.on('console', m => console.log('[page]', m.text())); pg.on('pageerror', e => console.log('[erreur]', e.message));
  await pg.goto(URL(o)); await pg.waitForFunction(() => window.pret === true, null, { timeout: 120000 }); return pg;
}
async function png(pg, f) { const d = await pg.evaluate(() => document.querySelector('canvas').toDataURL('image/png')); fs.writeFileSync(f, Buffer.from(d.split(',')[1], 'base64')); }
const lancer = () => chromium.launch({ args: ARGS });

(async () => {
  const cmd = process.argv[2] || 'controle';
  if (cmd === 'controle') {
    const out = path.join(__dirname, 'controle'); fs.mkdirSync(out, { recursive: true });
    const b = await lancer();
    const lots = require('./controle.json');
    for (const [decor, items] of Object.entries(lots)) {
      const pg = await open(decor);
      async function open(d) { return ouvrir(b, { decor: d, preset: 'final', w: 540, h: 960 }); }
      for (const it of items) { const r = await pg.evaluate(([t, p, e]) => window.rendre(t, p, e), [it.t, it.plan, it.etat || null]); await png(pg, path.join(out, `${decor}-${it.nom}.png`)); console.log(decor, it.nom, r.ms.toFixed(0) + ' ms'); }
      await pg.close();
    }
    await b.close();
  } else if (cmd === 'bench') {
    const b = await lancer(), res = [];
    for (const decor of ['bureau', 'tapis']) for (const [w, h] of [[720, 1280], [1080, 1920]]) for (const preset of ['minimal', 'apercu', 'final']) {
      const pg = await ouvrir(b, { decor, preset, w, h }); const ts = [];
      await pg.evaluate(() => window.rendre(0.5)); // échauffement (compilation des shaders)
      for (let i = 0; i < 4; i++) { const r = await pg.evaluate((t) => window.rendre(t), 1 + i * 0.4); ts.push(r.ms); }
      const med = ts.sort((a, b) => a - b)[Math.floor(ts.length / 2)]; res.push({ decor, w, h, preset, ms: Math.round(med) }); console.log(decor, w + 'x' + h, preset, Math.round(med) + ' ms'); await pg.close();
    }
    fs.writeFileSync(path.join(__dirname, 'bench.json'), JSON.stringify(res, null, 1)); await b.close();
  } else if (cmd === 'image') {
    const [decor, t, plan, preset, w, h, sortie] = process.argv.slice(3); const b = await lancer(); const pg = await ouvrir(b, { decor, preset, w, h });
    const r = await pg.evaluate(([t, p]) => window.rendre(t, p === '-' ? null : p), [+t, plan]); await png(pg, sortie); console.log(r.ms.toFixed(0) + ' ms', sortie); await b.close();
  } else if (cmd === 'video') {
    const [decor, sortie, preset = 'apercu', sec = '4', w = '540', h = '960'] = process.argv.slice(3); const b = await lancer(); const pg = await ouvrir(b, { decor, preset, w, h });
    const N = Math.round(+sec * 30), ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', '30', '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '17', sortie], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let n = 0; n < N; n++) { await pg.evaluate((t) => window.rendre(t, window.plansDemo.__seq || null), n / 30); const d = await pg.evaluate(() => document.querySelector('canvas').toDataURL('image/png')); if (!ff.stdin.write(Buffer.from(d.split(',')[1], 'base64'))) await new Promise(r => ff.stdin.once('drain', r)); }
    ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close();
  }
})();
