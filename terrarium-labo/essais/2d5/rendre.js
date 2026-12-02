#!/usr/bin/env node
// Runner de la scène 3D (chromium logiciel swiftshader via Playwright, sans GPU).
//   node rendre.js image --decor hb|cine --t 6.4 --out f.png [--w 720 --h 1280 --preset rapide --q k=v ...]
//   node rendre.js planche --decor cine --ts 1,5,9 --out p.png
//   node rendre.js bench --decor hb [--n 6]
//   node rendre.js seg --decor hb --a 0 --b 300 --dir /tmp/fr-hb          (images a..b-1 en JPEG, reprend là où ça s'est arrêté)
//   node rendre.js tout --decor hb --dir /tmp/fr-hb --procs 3 --cpus 0,1,2 (3 processus taskset, entrelacés par blocs)
// Options de page passées telles quelles : --w --h --preset --ss --msaa --dof --ombres --ombresSM --expoSM --dy --dd --fov --ouv ...
const fs = require('fs'), path = require('path'), http = require('http'), { spawn, execFileSync } = require('child_process');
const RACINE = path.resolve(__dirname, '../..');
const { chromium } = require(['/opt/node-tools/node_modules/playwright', 'playwright'].find((p) => { try { require.resolve(p); return true; } catch (e) { return false; } }));
const A = (() => { const r = { _: [] }, v = process.argv.slice(2); for (let i = 0; i < v.length; i++) { if (v[i].startsWith('--')) { r[v[i].slice(2)] = (v[i + 1] === undefined || v[i + 1].startsWith('--')) ? true : v[++i]; } else r._.push(v[i]); } return r; })();
const LAYOUT = A.decor || 'bureau', FPS = 30, DIAL = A.dialogue || 'amis-legumes-hb';
const ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--allow-file-access-from-files'];
const MIME = { '.js': 'text/javascript', '.html': 'text/html', '.json': 'application/json', '.glb': 'model/gltf-binary', '.png': 'image/png', '.wav': 'audio/wav' };
const PAGE_OPTS = ['close', 'dbg', 'w', 'h', 'preset', 'gain', 'total', 'dialogue', 'decor'];
const anim = () => JSON.parse(fs.readFileSync(path.join(RACINE, 'videos/dialogues', DIAL, 'anim.json'), 'utf8'));
const dureeTotale = () => { if (A.total) return +A.total; global.window = global; try { require('./plans.js'); if (global.PLANS_DIALOGUE && global.PLANS_DIALOGUE.fin) return global.PLANS_DIALOGUE.fin; } catch (e) {} const L = anim().lignes, l = L[L.length - 1]; return +(l.t0 + l.d + 0.9).toFixed(2); };
const nbImages = () => Math.round(dureeTotale() * FPS);
function serveur() { return new Promise((ok) => { const s = http.createServer((q, r) => { const f = path.join(RACINE, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(RACINE)) { r.writeHead(403); return r.end(); }
  fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': MIME[path.extname(f)] || 'application/octet-stream' }); r.end(d); }); }).listen(0, '127.0.0.1', () => ok(s)); }); }
async function ouvrir(b, s) {
  const q = new URLSearchParams({ decor: LAYOUT, w: A.w || 720, h: A.h || 1280, dialogue: DIAL, total: dureeTotale() }); for (const k of PAGE_OPTS) if (A[k] != null && A[k] !== true) q.set(k, A[k]);
  const W = +(A.w || 720), H = +(A.h || 1280);
  const pg = await b.newPage({ viewport: { width: W, height: H } }); pg.on('console', (m) => { if (['error', 'warning'].includes(m.type()) && !/GL Driver|404|GPU stall|swiftshader/i.test(m.text())) console.log('[page]', m.text().slice(0, 300)); }); pg.on('pageerror', (e) => console.log('[erreur]', e.message));
  await pg.goto(`http://127.0.0.1:${s.address().port}/essais/2d5/index.html?${q}`);
  await pg.waitForFunction(() => window.pret === true || window.erreur, null, { timeout: 300000 }); if (await pg.evaluate(() => window.erreur)) throw new Error(await pg.evaluate(() => window.erreur));
  return pg;
}
const cap = async (pg, fmt, q) => Buffer.from((await pg.evaluate(([f, q]) => window.capture(f, q), [fmt, q])).split(',')[1], 'base64');
const fich = (dir, n) => path.join(dir, 'f' + String(n).padStart(5, '0') + '.jpg');

(async () => {
  const cmd = A._[0] || 'image';
  if (cmd === 'tout') { // orchestrateur : N processus, blocs entrelacés de 30 images
    const dir = A.dir || '/tmp/fr-' + LAYOUT, N = A.n ? +A.n : nbImages(), P = +(A.procs || 3), cpus = String(A.cpus || '0,1,2').split(','), BLOC = +(A.bloc || 30); fs.mkdirSync(dir, { recursive: true });
    const passthru = []; for (const k of [...PAGE_OPTS, 'dir']) if (A[k] != null) passthru.push('--' + k, String(A[k]));
    const t0 = Date.now(); const fils = [];
    for (let p = 0; p < P; p++) {
      const args = ['-c', cpus[p % cpus.length], 'node', __filename, 'seg', '--decor', LAYOUT, '--dir', dir, '--n', String(N), '--proc', String(p), '--procs', String(P), '--bloc', String(BLOC), ...passthru.filter((x, i, a) => !['--dir', '--decor'].includes(a[i - 1]) && !['--dir', '--decor'].includes(x))];
      fils.push(new Promise((ok) => { const c = spawn('taskset', args, { stdio: 'inherit' }); c.on('close', ok); }));
    }
    await Promise.all(fils); console.log(`tout ${LAYOUT} : ${N} images en ${((Date.now() - t0) / 60000).toFixed(1)} min`); return;
  }
  const s = await serveur(), b = await chromium.launch({ args: ARGS }); let pg;
  try {
    pg = await ouvrir(b, s);
    if (cmd === 'image') { const ms = await pg.evaluate((t) => window.frame(t), +A.t || 0); fs.writeFileSync(A.out || 'image.png', await cap(pg, 'image/png')); console.log(A.out || 'image.png', ms.toFixed(0) + ' ms'); }
    else if (cmd === 'planche') { const ts = String(A.ts).split(',').map(Number), tmp = fs.mkdtempSync('/tmp/pl-'), fl = [];
      for (let i = 0; i < ts.length; i++) { const ms = await pg.evaluate((t) => window.frame(t), ts[i]); const f = path.join(tmp, i + '.png'); fs.writeFileSync(f, await cap(pg, 'image/png')); fl.push(f); console.log('t', ts[i], ms.toFixed(0), 'ms'); }
      execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...fl.flatMap((f) => ['-i', f]), '-filter_complex', fl.map((_, i) => `[${i}:v]`).join('') + `hstack=inputs=${fl.length}`, A.out || 'planche.png']); }
    else if (cmd === 'bench') { await pg.evaluate(() => window.frame(1)); const r = []; const n = +(A.n || 6); for (let i = 0; i < n; i++) r.push(await pg.evaluate((t) => window.frame(t), 6 + i / 30)); const tt = Date.now(); for (let i = 0; i < 3; i++) await cap(pg, 'image/jpeg', 0.95);
      console.log(`${LAYOUT} ${A.w || 720}x${A.h || 1280} ${A.preset || 'rapide'} : rendu ${(r.reduce((a, x) => a + x, 0) / n).toFixed(0)} ms/image (min ${Math.min(...r).toFixed(0)}), capture ${((Date.now() - tt) / 3).toFixed(0)} ms`); }
    else if (cmd === 'seg') { // images de ce processus : blocs entrelacés, ou plage --a --b
      const dir = A.dir, N = +A.n || nbImages(); fs.mkdirSync(dir, { recursive: true }); let liste = [];
      if (A.a != null) for (let i = +A.a; i < Math.min(+A.b, N); i++) liste.push(i);
      else { const P = +A.procs, BL = +A.bloc, p = +A.proc; for (let i = 0; i < N; i++) if (Math.floor(i / BL) % P === p) liste.push(i); }
      liste = liste.filter((i) => !fs.existsSync(fich(dir, i))); const t0 = Date.now(); let k = 0;
      for (const i of liste) { await pg.evaluate((t) => window.frame(t), i / FPS); const buf = await cap(pg, 'image/jpeg', 0.95); fs.writeFileSync(fich(dir, i) + '.tmp', buf); fs.renameSync(fich(dir, i) + '.tmp', fich(dir, i)); k++;
        if (k % 20 === 0) console.log(`[proc ${A.proc || 0}] ${k}/${liste.length} ${((Date.now() - t0) / k / 1000).toFixed(2)} s/image`); }
      console.log(`[proc ${A.proc || 0}] fini : ${k} images en ${((Date.now() - t0) / 60000).toFixed(1)} min`);
    }
  } finally { await b.close(); s.close(); }
})().catch((e) => { console.error(e); process.exit(1); });
