// node rendre-test.js <nom> <geste> <t0> <t1> <n> <out.png|dossier> [w]   -> planche (n images) ou séquence
const fs = require('fs'), path = require('path'), http = require('http');
const RACINE = path.resolve(__dirname, '../../..');
const { chromium } = require('/opt/node-tools/node_modules/playwright');
const [nom, geste, t0, t1, n, out, w] = process.argv.slice(2);
const MIME = { '.js': 'text/javascript', '.html': 'text/html', '.json': 'application/json', '.png': 'image/png' };
const s = http.createServer((q, r) => { const f = path.join(RACINE, decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': MIME[path.extname(f)] || 'application/octet-stream' }); r.end(d); }); }).listen(0, '127.0.0.1', async () => {
  const b = await chromium.launch({ args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const pg = await b.newPage({ viewport: { width: +(w || 540), height: Math.round(+(w || 540) * 16 / 9) } }); pg.on('pageerror', (e) => console.log('[erreur]', e.message));
  await pg.goto(`http://127.0.0.1:${s.address().port}/essais/forme/mains/test.html?nom=${nom}&w=${w || 540}`);
  await pg.waitForFunction(() => window.pret || window.erreur, null, { timeout: 60000 }); const er = await pg.evaluate(() => window.erreur); if (er) throw new Error(er);
  await pg.evaluate(([g, t]) => { if (g !== 'rien') for (const x of g.split(',')) { const [a, b] = x.split('@'); window.G.play(a, +(b || t)); } }, [geste, 1]);
  fs.mkdirSync(out, { recursive: true }); const N = +n;
  for (let i = 0; i < N; i++) { const t = +t0 + (+t1 - +t0) * i / Math.max(1, N - 1); const d = await pg.evaluate((t) => window.frame(t), t); fs.writeFileSync(path.join(out, 'f' + String(i).padStart(3, '0') + '.png'), Buffer.from(d.split(',')[1], 'base64')); }
  await b.close(); s.close(); console.log('ok', N);
});
