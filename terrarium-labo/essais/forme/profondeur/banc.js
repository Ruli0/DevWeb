// node banc.js --mode relief|flat --out f.png --poses "0,0;10,0;-20,5" [--w 540 --h 960] [--who MOL --focus O] [--opts '{"depth":0.45}'] [--frame '{"dist":2.1}']
// Écrit une planche horizontale (une colonne par pose yaw,pitch) et affiche ms/image.
const http = require('http'), fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const RACINE = path.resolve(__dirname, '../../..');
const { chromium } = require(['/opt/node-tools/node_modules/playwright', 'playwright'].find((p) => { try { require.resolve(p); return true; } catch (e) { return false; } }));
const A = (() => { const r = {}, v = process.argv.slice(2); for (let i = 0; i < v.length; i += 2) r[v[i].slice(2)] = v[i + 1]; return r; })();
const MIME = { '.js': 'text/javascript', '.html': 'text/html', '.json': 'application/json', '.png': 'image/png' };
const ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'];
(async () => {
  const s = http.createServer((q, r) => { const f = path.join(RACINE, decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': MIME[path.extname(f)] || 'application/octet-stream' }); r.end(d); }); }).listen(0, '127.0.0.1');
  await new Promise((r) => s.on('listening', r));
  const W = +(A.w || 540), H = +(A.h || 960), b = await chromium.launch({ args: ARGS });
  const q = new URLSearchParams({ w: W, h: H, mode: A.mode || 'relief', who: A.who || 'MOL', focus: A.focus || 'O', preset: A.preset || 'rapide' }); if (A.opts) q.set('opts', A.opts);
  const pg = await b.newPage({ viewport: { width: W, height: H } }); pg.on('console', (m) => { if (['error', 'warning'].includes(m.type()) && !/GL Driver|GPU stall|swiftshader/i.test(m.text())) console.log('[page]', m.text().slice(0, 400)); }); pg.on('pageerror', (e) => console.log('[erreur]', e.message));
  await pg.goto(`http://127.0.0.1:${s.address().port}/essais/forme/profondeur/test.html?${q}`);
  await pg.waitForFunction(() => window.pret === true || window.erreur, null, { timeout: 300000 }); if (await pg.evaluate(() => window.erreur)) { console.log(await pg.evaluate(() => window.erreur)); process.exit(1); }
  const base = A.frame ? JSON.parse(A.frame) : {}, poses = (A.poses || '0,0').split(';').map((p) => p.split(',').map(Number)), tmp = fs.mkdtempSync('/tmp/bp-'), fl = [], tms = [];
  for (let i = 0; i < poses.length; i++) { await pg.evaluate((o) => window.frame(o), Object.assign({}, base, { yaw: poses[i][0], pitch: poses[i][1] })); const ms = await pg.evaluate((o) => window.frame(o), Object.assign({}, base, { yaw: poses[i][0], pitch: poses[i][1] })); tms.push(ms);
    const f = path.join(tmp, i + '.png'); fs.writeFileSync(f, Buffer.from((await pg.evaluate(() => window.capture('image/png'))).split(',')[1], 'base64')); fl.push(f); }
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...fl.flatMap((f) => ['-i', f]), '-filter_complex', fl.map((_, i) => `[${i}:v]`).join('') + `hstack=inputs=${fl.length}`, A.out || 'planche.png']);
  console.log(A.out, 'ms/image :', tms.map((x) => x.toFixed(0)).join(' '), JSON.stringify(await pg.evaluate(() => window.info())));
  await b.close(); s.close();
})().catch((e) => { console.error(e); process.exit(1); });
