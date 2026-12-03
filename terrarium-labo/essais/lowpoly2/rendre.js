#!/usr/bin/env node
// Runner PS1 / low poly (chromium logiciel swiftshader via Playwright). Images 540x960 PNG (agrandies x2 par ffmpeg à l'assemblage).
//   node rendre.js image --t 6.4 --out f.png          une image
//   node rendre.js planche --ts 1,5,9 --out p.png     planche (agrandie x2)
//   node rendre.js seg --dir /tmp/lp/fr --a 0 --b 300  images a..b-1 (reprend là où ça s'est arrêté)
//   node rendre.js tout --dir /tmp/lp/fr --procs 2 --cpus 0,1
// Options : --opts '{"levels":[20,24,20],"dither":1,"gags":0,"grid":0.5,"aff":0.8}'
const fs = require('fs'), path = require('path'), { spawn, execFileSync } = require('child_process');
const { chromium } = require(['/opt/node-tools/node_modules/playwright', 'playwright'].find((p) => { try { require.resolve(p); return true; } catch (e) { return false; } }));
const A = (() => { const r = { _: [] }, v = process.argv.slice(2); for (let i = 0; i < v.length; i++) { if (v[i].startsWith('--')) r[v[i].slice(2)] = (v[i + 1] === undefined || v[i + 1].startsWith('--')) ? true : v[++i]; else r._.push(v[i]); } return r; })();
const ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--allow-file-access-from-files'];
const PLAN = JSON.parse(fs.readFileSync(path.join(__dirname, 'plan.json'), 'utf8')), N = Math.round(PLAN.total * 30);
const fich = (dir, n) => path.join(dir, 'f' + String(n).padStart(5, '0') + '.png');
async function ouvrir(b) {
  const pg = await b.newPage({ viewport: { width: 540, height: 960 } }); pg.on('console', (m) => { if (['error', 'warning'].includes(m.type()) && !/GL Driver|GPU stall|swiftshader/i.test(m.text())) console.log('[page]', m.text().slice(0, 300)); }); pg.on('pageerror', (e) => console.log('[erreur]', e.message));
  { const oo = A.opts ? JSON.parse(A.opts) : {}; if (A.variante) oo.variante = +A.variante; if (Object.keys(oo).length) await pg.addInitScript('window.OPTS=' + JSON.stringify(oo)); }
  await pg.goto('file://' + path.join(__dirname, 'page.html')); await pg.evaluate((p) => window.init(p), PLAN);
  return pg;
}
const cap = async (pg) => Buffer.from((await pg.evaluate(() => window.capture())).split(',')[1], 'base64');
(async () => {
  const cmd = A._[0] || 'image';
  if (cmd === 'tout') {
    const dir = A.dir, P = +(A.procs || 2), cpus = String(A.cpus || '0,1').split(','), BL = +(A.bloc || 30); fs.mkdirSync(dir, { recursive: true }); const t0 = Date.now(); const f = [];
    for (let p = 0; p < P; p++) f.push(new Promise((ok) => { const a = ['-c', cpus[p % cpus.length], 'node', __filename, 'seg', '--dir', dir, '--proc', String(p), '--procs', String(P), '--bloc', String(BL), ...(A.opts ? ['--opts', A.opts] : []), ...(A.variante ? ['--variante', String(A.variante)] : [])]; spawn('taskset', a, { stdio: 'inherit' }).on('close', ok); }));
    await Promise.all(f); console.log(`tout : ${N} images en ${((Date.now() - t0) / 60000).toFixed(1)} min`); return;
  }
  const b = await chromium.launch({ args: ARGS }); const pg = await ouvrir(b);
  try {
    console.log('triangles :', JSON.stringify(await pg.evaluate(() => ({ persos: window.TRIS_CHARS, decor: window.TRIS_DECOR }))));
    if (cmd === 'image') { await pg.evaluate(([t, o]) => window.frame(t, o), [+A.t || 0, A.ov ? JSON.parse(A.ov) : undefined]); fs.writeFileSync(A.out || 'image.png', await cap(pg)); }
    else if (cmd === 'planche') { const ts = String(A.ts).split(',').map(Number), tmp = fs.mkdtempSync('/tmp/lp-pl-'), fl = [];
      for (let i = 0; i < ts.length; i++) { await pg.evaluate((t) => window.frame(t), ts[i]); const f = path.join(tmp, i + '.png'); fs.writeFileSync(f, await cap(pg)); fl.push(f); }
      const per = +(A.per || 4), rows = []; for (let i = 0; i < fl.length; i += per) { const part = fl.slice(i, i + per); execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...part.flatMap((f) => ['-i', f]), '-filter_complex', part.map((_, k) => `[${k}:v]scale=iw*${A.zoom || 1}:ih*${A.zoom || 1}:flags=neighbor[s${k}]`).join(';') + ';' + part.map((_, k) => `[s${k}]`).join('') + `hstack=inputs=${part.length}`, path.join(tmp, 'row' + rows.length + '.png')]); rows.push(path.join(tmp, 'row' + rows.length + '.png')); }
      if (rows.length === 1) fs.copyFileSync(rows[0], A.out || 'planche.png'); else execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...rows.flatMap((f) => ['-i', f]), '-filter_complex', rows.map((_, k) => `[${k}:v]`).join('') + `vstack=inputs=${rows.length}`, A.out || 'planche.png']); }
    else if (cmd === 'seg') {
      const dir = A.dir; fs.mkdirSync(dir, { recursive: true }); let liste = [];
      if (A.a != null) for (let i = +A.a; i < Math.min(+A.b, N); i++) liste.push(i); else { const P = +A.procs, BL = +A.bloc, p = +A.proc; for (let i = 0; i < N; i++) if (Math.floor(i / BL) % P === p) liste.push(i); }
      liste = liste.filter((i) => !fs.existsSync(fich(dir, i))); const t0 = Date.now(); let k = 0;
      for (const i of liste) { await pg.evaluate((t) => window.frame(t), i / 30); const buf = await cap(pg); fs.writeFileSync(fich(dir, i) + '.tmp', buf); fs.renameSync(fich(dir, i) + '.tmp', fich(dir, i)); k++; if (k % 100 === 0) console.log(`[proc ${A.proc || 0}] ${k}/${liste.length} ${((Date.now() - t0) / k / 1000).toFixed(2)} s/image`); }
      console.log(`[proc ${A.proc || 0}] fini : ${k} images en ${((Date.now() - t0) / 60000).toFixed(1)} min`);
    }
  } finally { await b.close(); }
})().catch((e) => { console.error(e); process.exit(1); });
