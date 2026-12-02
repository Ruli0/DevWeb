#!/usr/bin/env node
// Runner Playwright du moteur d'animation (chromium logiciel swiftshader, sans GPU). À lancer avec « taskset -c 0,1 ».
//   node rendre.js image  --mode solo --perso M --t 3.2 [--w 540 --h 960] --out f.png
//   node rendre.js planche --mode solo --perso M --ts 0.5,1,1.5,2 --out planche.png        (n images côte à côte, via ffmpeg)
//   node rendre.js clip   --mode solo --perso M --ligne 3 [--w 540 --h 960] --out clip.mp4  (audio de la réplique mixé)
//   node rendre.js clip   --mode cote|cc --t0 0 --duree 8 --out trio.mp4                    (trois personnages)
//   node rendre.js bench  [--mode solo] [--w 1080 --h 1920]                                (temps par image)
// Options : --dialogue amis-legumes-hb  --fps 30  --audio tout|perso|non  --glbM chemin …  --gestes pas|oui (oui = défaut)
const fs = require('fs'), path = require('path'), http = require('http'), { spawn, execFileSync } = require('child_process');
const RACINE = path.resolve(__dirname, '../../..');
const { chromium } = require(['/opt/node-tools/node_modules/playwright', 'playwright'].find((p) => { try { require.resolve(p); return true; } catch (e) { return false; } }));
const A = (() => { const r = { _: [] }, v = process.argv.slice(2); for (let i = 0; i < v.length; i++) { if (v[i].startsWith('--')) { r[v[i].slice(2)] = (v[i + 1] === undefined || v[i + 1].startsWith('--')) ? true : v[++i]; } else r._.push(v[i]); } return r; })();
const W = +(A.w || 540), H = +(A.h || 960), FPS = +(A.fps || 30), DIAL = A.dialogue || 'amis-legumes-hb', MODE = A.mode || 'solo', PERSO = A.perso || 'M';
const ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--allow-file-access-from-files'];
const MIME = { '.js': 'text/javascript', '.html': 'text/html', '.json': 'application/json', '.glb': 'model/gltf-binary', '.png': 'image/png', '.wav': 'audio/wav' };

function serveur() {
  return new Promise((ok) => { const s = http.createServer((q, r) => { const f = path.join(RACINE, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(RACINE)) { r.writeHead(403); return r.end(); }
    fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': MIME[path.extname(f)] || 'application/octet-stream' }); r.end(d); }); }).listen(0, '127.0.0.1', () => ok(s)); });
}
async function ouvrir(b, s) {
  const q = new URLSearchParams({ mode: MODE, perso: PERSO, w: W, h: H, dialogue: DIAL }); for (const k of ['glbM', 'glbO', 'glbL', 'bande', 'camera']) if (A[k]) q.set(k, A[k]);
  const pg = await b.newPage({ viewport: { width: W, height: H } }); pg.on('console', (m) => { if (['error', 'warning'].includes(m.type()) && !/GL Driver|404/.test(m.text())) console.log('[page]', m.text()); }); pg.on('pageerror', (e) => console.log('[erreur]', e.message));
  await pg.goto(`http://127.0.0.1:${s.address().port}/essais/3d/animation/demo.html?${q}`);
  await pg.waitForFunction(() => window.pret === true || window.erreur, null, { timeout: 180000 }); if (await pg.evaluate(() => window.erreur)) throw new Error(await pg.evaluate(() => window.erreur));
  return pg;
}
const png = async (pg) => Buffer.from((await pg.evaluate(() => document.querySelector('canvas').toDataURL('image/png'))).split(',')[1], 'base64');
const lignes = () => JSON.parse(fs.readFileSync(path.join(RACINE, 'videos/dialogues', DIAL, 'anim.json'), 'utf8')).lignes;

(async () => {
  const cmd = A._[0] || 'image', s = await serveur(), b = await chromium.launch({ args: ARGS }); let pg;
  try {
    pg = await ouvrir(b, s);
    if (cmd === 'image') { const r = await pg.evaluate((t) => window.maj(t), +A.t || 0); fs.writeFileSync(A.out || 'image.png', await png(pg)); console.log(A.out || 'image.png', JSON.stringify(r)); }
    else if (cmd === 'geste') { // 4 étapes d'un geste : --geste nom [--miroir] [--dur s] [--fr 0.1,0.4,0.7,1]
      const T0 = 4.0, d = await pg.evaluate(([g, m, du]) => window.planGeste(g, 4.0, { miroir: m, dur: du || undefined }), [A.geste, !!A.miroir, +A.dur || 0]); const fr = String(A.fr || '0,0.3,0.6,0.95').split(',').map(Number), tmp = fs.mkdtempSync('/tmp/geste-'), fl = [];
      for (let i = 0; i < fr.length; i++) { await pg.evaluate((t) => window.maj(t), T0 + d * fr[i]); const f = path.join(tmp, i + '.png'); fs.writeFileSync(f, await png(pg)); fl.push(f); }
      execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...fl.flatMap((f) => ['-i', f]), '-filter_complex', fl.map((_, i) => `[${i}:v]`).join('') + `hstack=inputs=${fl.length}`, A.out || 'geste.png']); console.log('geste', A.geste, 'dur', d, A.out || 'geste.png');
    }
    else if (cmd === 'planche') {
      const ts = String(A.ts).split(',').map(Number), fs_ = []; const tmp = fs.mkdtempSync('/tmp/planche-');
      for (let i = 0; i < ts.length; i++) { await pg.evaluate((t) => window.maj(t), ts[i]); const f = path.join(tmp, i + '.png'); fs.writeFileSync(f, await png(pg)); fs_.push(f); }
      execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...fs_.flatMap((f) => ['-i', f]), '-filter_complex', fs_.map((_, i) => `[${i}:v]`).join('') + `hstack=inputs=${fs_.length}`, A.out || 'planche.png']); console.log('planche', A.out || 'planche.png');
    } else if (cmd === 'clip') {
      const L = lignes(); let t0, dur;
      if (A.ligne) { const l = L[+A.ligne - 1]; t0 = Math.max(0, l.t0 - 0.4); dur = l.d + 0.8; } else { t0 = +(A.t0 || 0); dur = +(A.duree || 6); }
      const sortie = A.out || 'clip.mp4', N = Math.round(dur * FPS);
      const dossier = path.join(RACINE, 'videos/dialogues', DIAL), voix = L.map((l, i) => ({ l, wav: path.join(dossier, `l${i + 1}.wav`) })).filter((x) => fs.existsSync(x.wav) && x.l.t0 + x.l.d > t0 && x.l.t0 < t0 + dur && (A.audio !== 'perso' || MODE !== 'solo' || x.l.qui === PERSO));
      const args = ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-']; if (A.audio !== 'non') voix.forEach((x) => args.push('-i', x.wav));
      if (voix.length && A.audio !== 'non') args.push('-filter_complex', voix.map((x, i) => `[${i + 1}:a]adelay=${Math.round(x.l.t0 * 1000)}|${Math.round(x.l.t0 * 1000)}[a${i}]`).join(';') + ';' + voix.map((_, i) => `[a${i}]`).join('') + `amix=inputs=${voix.length}:normalize=0,atrim=start=${t0}:end=${t0 + dur},asetpts=PTS-STARTPTS,aresample=44100[a]`, '-map', '0:v', '-map', '[a]', '-c:a', 'aac', '-b:a', '160k');
      args.push('-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-preset', 'medium', '-crf', '18', '-r', String(FPS), '-t', String(dur), '-movflags', '+faststart', sortie);
      const ff = spawn('ffmpeg', args, { stdio: ['pipe', 'inherit', 'inherit'] }); const ms = []; const dem = Date.now();
      for (let n = 0; n < N; n++) { const tt = Date.now(); const r = await pg.evaluate((t) => window.maj(t), t0 + n / FPS); const buf = await png(pg); ms.push([r.ms_anim, r.ms_rendu, Date.now() - tt]); if (!ff.stdin.write(buf)) await new Promise((o) => ff.stdin.once('drain', o)); }
      ff.stdin.end(); await new Promise((o) => ff.on('close', o));
      const moy = (i) => (ms.reduce((a, x) => a + x[i], 0) / ms.length).toFixed(0);
      console.log(`clip ${sortie} : ${dur.toFixed(2)} s, ${N} images ${W}x${H}, durée totale ${((Date.now() - dem) / 1000).toFixed(0)} s ; par image : anim ${moy(0)} ms, rendu ${moy(1)} ms, total avec PNG ${moy(2)} ms`);
    } else if (cmd === 'bench') {
      await pg.evaluate(() => window.maj(1)); const r = []; for (let i = 0; i < 12; i++) r.push(await pg.evaluate((t) => window.maj(t), 2 + i / 30)); const tt = Date.now(); for (let i = 0; i < 6; i++) await png(pg);
      const moy = (k) => (r.reduce((a, x) => a + x[k], 0) / r.length).toFixed(1); console.log(`${MODE} ${W}x${H} : anim ${moy('ms_anim')} ms, rendu ${moy('ms_rendu')} ms, capture PNG ${((Date.now() - tt) / 6).toFixed(0)} ms`);
    }
  } finally { await b.close(); s.close(); }
})().catch((e) => { console.error(e); process.exit(1); });
