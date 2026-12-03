#!/usr/bin/env node
// Runner « hybride » (chromium logiciel swiftshader via Playwright). Images PNG à la résolution interne (540x960 par défaut), agrandies par ffmpeg à l'assemblage.
//   node rendre.js image --t 6.4 --out f.png [--ov '{"who":"M","yaw":12,"d":1.0,"fov":24}']      une image (--ov : caméra de test sur un personnage)
//   node rendre.js planche --ts 1,5,9 --out p.png [--zoom 1]                                    planche horizontale
//   node rendre.js seg --dir /tmp/hy/fr --a 0 --b 300                                            images a..b-1 (reprend là où ça s'est arrêté)
//   node rendre.js tout --dir /tmp/hy/fr --procs 2 --cpus 0,1
// Options de look : --opts '{"W":540,"H":960,"tex":432,"bilin":0,"relief":1,"relight":0.8,"steps":8,"levels":[40,44,40],"dither":0.8,"grid":1,"thick":0.05}'
const fs = require('fs'), path = require('path'), http = require('http'), { spawn, execFileSync } = require('child_process');
const RACINE = path.resolve(__dirname, '../..');
const { chromium } = require(['/opt/node-tools/node_modules/playwright', 'playwright'].find((p) => { try { require.resolve(p); return true; } catch (e) { return false; } }));
const A = (() => { const r = { _: [] }, v = process.argv.slice(2); for (let i = 0; i < v.length; i++) { if (v[i].startsWith('--')) r[v[i].slice(2)] = (v[i + 1] === undefined || v[i + 1].startsWith('--')) ? true : v[++i]; else r._.push(v[i]); } return r; })();
const ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--allow-file-access-from-files'];
const MIME = { '.js': 'text/javascript', '.html': 'text/html', '.json': 'application/json', '.png': 'image/png' };
const OPTS = A.opts ? JSON.parse(A.opts) : {}, Wv = OPTS.W || 540, Hv = OPTS.H || 960, FPS = 30, TOTAL = 40.2, N = Math.round(TOTAL * FPS);
const fich = (dir, n) => path.join(dir, 'f' + String(n).padStart(5, '0') + '.png');
const serveur = () => new Promise((ok) => { const s = http.createServer((q, r) => { const f = path.join(RACINE, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(RACINE)) { r.writeHead(403); return r.end(); }
  fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': MIME[path.extname(f)] || 'application/octet-stream' }); r.end(d); }); }).listen(0, '127.0.0.1', () => ok(s)); });
async function ouvrir(b, s) {
  const pg = await b.newPage({ viewport: { width: Wv, height: Hv } }); pg.on('console', (m) => { if (['error', 'warning'].includes(m.type()) && !/GL Driver|GPU stall|swiftshader|404/i.test(m.text())) console.log('[page]', m.text().slice(0, 300)); }); pg.on('pageerror', (e) => console.log('[erreur]', e.message));
  await pg.addInitScript('window.OPTS=' + JSON.stringify(OPTS));
  await pg.goto(`http://127.0.0.1:${s.address().port}/essais/hybride/page.html`); await pg.evaluate(() => window.init({})); return pg;
}
const cap = async (pg) => Buffer.from((await pg.evaluate(() => window.capture())).split(',')[1], 'base64');
const OV = A.ov ? JSON.parse(A.ov) : null;
(async () => {
  const cmd = A._[0] || 'image';
  if (cmd === 'tout') {
    const dir = A.dir, P = +(A.procs || 2), cpus = String(A.cpus || '0,1').split(','), BL = +(A.bloc || 30); fs.mkdirSync(dir, { recursive: true }); const t0 = Date.now(); const f = [];
    for (let p = 0; p < P; p++) f.push(new Promise((ok) => { const a = ['-c', cpus[p % cpus.length], 'node', __filename, 'seg', '--dir', dir, '--proc', String(p), '--procs', String(P), '--bloc', String(BL), ...(A.opts ? ['--opts', A.opts] : [])]; spawn('taskset', a, { stdio: 'inherit' }).on('close', ok); }));
    await Promise.all(f); console.log(`tout : ${N} images en ${((Date.now() - t0) / 60000).toFixed(1)} min`); return;
  }
  const s = await serveur(), b = await chromium.launch({ args: ARGS }); const pg = await ouvrir(b, s);
  try {
    console.log('triangles :', JSON.stringify(await pg.evaluate(() => ({ persos: window.TRIS_CHARS, decor: window.TRIS_DECOR }))));
    if (cmd === 'image') { const ms = await pg.evaluate(([t, o]) => window.frame(t, o), [+A.t || 0, OV]); console.log('image en', ms.toFixed(0), 'ms'); fs.writeFileSync(A.out || 'image.png', await cap(pg)); }
    else if (cmd === 'planche') { const ts = String(A.ts).split(',').map(Number), tmp = fs.mkdtempSync('/tmp/hy-pl-'), fl = [];
      for (let i = 0; i < ts.length; i++) { await pg.evaluate(([t, o]) => window.frame(t, o), [ts[i], OV]); const f = path.join(tmp, i + '.png'); fs.writeFileSync(f, await cap(pg)); fl.push(f); }
      if (fl.length === 1) fs.copyFileSync(fl[0], A.out || 'planche.png'); else execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...fl.flatMap((f) => ['-i', f]), '-filter_complex', fl.map((_, k) => `[${k}:v]scale=iw*${A.zoom || 1}:ih*${A.zoom || 1}:flags=neighbor[s${k}]`).join(';') + ';' + fl.map((_, k) => `[s${k}]`).join('') + `hstack=inputs=${fl.length}`, A.out || 'planche.png']); }
    else if (cmd === 'seg') {
      const dir = A.dir; fs.mkdirSync(dir, { recursive: true }); let liste = [];
      if (A.a != null) for (let i = +A.a; i < Math.min(+A.b, N); i++) liste.push(i); else { const P = +A.procs, BL = +A.bloc, p = +A.proc; for (let i = 0; i < N; i++) if (Math.floor(i / BL) % P === p) liste.push(i); }
      liste = liste.filter((i) => !fs.existsSync(fich(dir, i))); const t0 = Date.now(); let k = 0;
      for (const i of liste) { await pg.evaluate((t) => window.frame(t), i / 30); const buf = await cap(pg); fs.writeFileSync(fich(dir, i) + '.tmp', buf); fs.renameSync(fich(dir, i) + '.tmp', fich(dir, i)); k++; if (k % 100 === 0) console.log(`[proc ${A.proc || 0}] ${k}/${liste.length} ${((Date.now() - t0) / k / 1000).toFixed(2)} s/image`); }
      console.log(`[proc ${A.proc || 0}] fini : ${k} images en ${((Date.now() - t0) / 60000).toFixed(1)} min`);
    }
  } finally { await b.close(); s.close(); }
})().catch((e) => { console.error(e); process.exit(1); });
