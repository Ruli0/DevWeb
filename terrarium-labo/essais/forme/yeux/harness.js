// harness.js — lance chromium (swiftshader) + page photohead, rend une liste d'images fixes avec vue/zoom libres.
// usage depuis un script : const H = await require('./harness').open({keys:['michael'], canvas:{w,h}, view:{x,y,w,h}, yeux:true});
//   await H.png(file, {michael:{...params}}, t)  ;  await H.close()
const fs = require('fs'), path = require('path'); const { chromium } = require('playwright');
const ROOT = path.resolve(__dirname, '../../..');
exports.open = async function (o) {
  const KEYS = o.keys, YEUX = o.yeux !== false, DD = path.join(__dirname, 'data'), PRM = o.params || {}, DATA = {};
  for (const k of KEYS) { const d = path.join(ROOT, 'videos/dialogues/images', k), lm = JSON.parse(fs.readFileSync(path.join(ROOT, 'essais/3d/landmarks', k + '.json'), 'utf8'));
    DATA[k] = { image: 'file://' + (YEUX ? DD + '/' + k + '-base.png' : d + '/base.png'), imageHD: 'file://' + (YEUX ? DD + '/' + k + '-hd.png' : d + '/portrait4x.png'), landmarks: lm, config: {} };
    if (YEUX) { const bj = JSON.parse(fs.readFileSync(DD + '/' + k + '-brows.json', 'utf8')), cal = fs.existsSync(DD + '/' + k + '-calib.json') ? JSON.parse(fs.readFileSync(DD + '/' + k + '-calib.json', 'utf8')) : {};
      DATA[k].yeux = Object.assign({ brows: { image: 'file://' + DD + '/' + k + '-brows.png', rect: bj.rect } }, cal, { params: Object.assign({}, cal.params || {}, PRM) });
      if (o.spec !== false && fs.existsSync(DD + '/' + k + '-spec.json')) { const sj = JSON.parse(fs.readFileSync(DD + '/' + k + '-spec.json', 'utf8')); DATA[k].yeux.spec = { image: 'file://' + DD + '/' + k + '-spec.png', rect: sj.rect }; } } }
  const html = `<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:#000}canvas{display:block}</style></head><body>
<script>window.DATA=${JSON.stringify(DATA)};</script><script src="file://${ROOT}/node_modules/three/build/three.min.js"></script>
<script src="file://${__dirname}/yeux.js"></script><script src="file://${__dirname}/photohead.js"></script><script src="file://${__dirname}/animators.js"></script><script src="file://${__dirname}/vie.js"></script><script src="file://${__dirname}/page.js"></script></body></html>`;
  const HTML = '/tmp/yeux-page-' + process.pid + '-' + Math.floor(Math.random() * 1e6) + '.html'; fs.writeFileSync(HTML, html);
  const b = await chromium.launch({ args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--allow-file-access-from-files', '--num-raster-threads=1'] });
  const pg = await b.newPage({ viewport: { width: 400, height: 300 } }); pg.on('pageerror', e => console.log('[erreur page]', e.message)); pg.on('console', m => { if (m.type() === 'error') console.log('[console]', m.text().slice(0, 300)); });
  await pg.goto('file://' + HTML);
  const cfg = { keys: KEYS, mode: o.mode || 'single', scale: o.scale || 1, config: o.config || {} }; if (o.canvas) cfg.canvas = o.canvas; if (o.view) cfg.view = o.view;
  const sz = await pg.evaluate(c => window.setup(c), cfg);
  const ANIMF = o.anim ? JSON.parse(fs.readFileSync(o.anim, 'utf8')) : null; if (ANIMF) await pg.evaluate(([A, vie]) => { window.ANIM = A; window.VIE = vie ? Vie.build(A, {seed: 1}) : null; }, [ANIMF, o.vie !== false]);
  return { pg, size: sz, anim: ANIMF,
    async paramsAt(t, ids, gain) { return pg.evaluate(([t, ids, g]) => { const P = {}; for (const k in ids) P[k] = window.VIE ? Vie.fromAnim(window.VIE, window.ANIM, ids[k], t, { poseGain: g }) : Anim.fromAnim(window.ANIM.personnages[ids[k]], t, 30, { poseGain: g }); return P; }, [t, ids, gain || 2.5]); },
    async png(file, P, t) { const ms = await pg.evaluate(([t, P]) => window.frame(t, P), [t || 1, P]); const d = await pg.evaluate(() => window.grab('image/png')); fs.writeFileSync(file, Buffer.from(d.split(',')[1], 'base64')); return ms; },
    async close() { await b.close(); fs.unlinkSync(HTML); } };
};
