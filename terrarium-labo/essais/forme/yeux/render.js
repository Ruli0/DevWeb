#!/usr/bin/env node
// render.js — runner Playwright (swiftshader, sans GPU) pour photohead.
//  node render.js stills  [--p michael] [--w 540] [--presets repos,aa,O,mm,blink1,blink2,yawP,yawM] [--out dossier] [--zoom bouche|yeux|tete]
//  node render.js clip    [--p michael|trio|michael,onyx,lewis] [--dur 4] [--w 540] [--anim test|chemin/anim.json] [--t0 0] [--out f.mp4] [--ids M,O,L]
// Limiter à 2 coeurs : on lance un seul chromium (WEBGL logiciel) ; ffmpeg -threads 2.
const fs = require('fs'), path = require('path'), { spawn, execFileSync } = require('child_process');
const { chromium } = require('playwright');
const ROOT = path.resolve(__dirname, '../../..'), arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const cmd = process.argv[2] || 'clip', who = arg('p', 'michael'), W = +arg('w', 540), OUT = arg('out', path.join(__dirname, 'rendus'));
const KEYS = who === 'trio' ? ['michael', 'onyx', 'lewis'] : who.split(','), trio = who === 'trio';
const ID = { michael: 'M', onyx: 'O', lewis: 'L' };
fs.mkdirSync(OUT, { recursive: true });
const YEUX = arg('yeux', '1') !== '0', DD = path.join(__dirname, 'data'), PRM = arg('params') ? JSON.parse(arg('params')) : {};
const DATA = {}; for (const k of KEYS) { const d = path.join(ROOT, 'videos/dialogues/images', k), lm = JSON.parse(fs.readFileSync(path.join(ROOT, 'essais/3d/landmarks', k + '.json'), 'utf8'));
  DATA[k] = { image: 'file://' + (YEUX ? DD + '/' + k + '-base.png' : d + '/base.png'), imageHD: 'file://' + (YEUX ? DD + '/' + k + '-hd.png' : d + '/portrait4x.png'), landmarks: lm, config: {} };
  if (YEUX) { const bj = JSON.parse(fs.readFileSync(DD + '/' + k + '-brows.json', 'utf8')), cal = fs.existsSync(DD + '/' + k + '-calib.json') ? JSON.parse(fs.readFileSync(DD + '/' + k + '-calib.json', 'utf8')) : {};
    DATA[k].yeux = Object.assign({ brows: { image: 'file://' + DD + '/' + k + '-brows.png', rect: bj.rect }, params: PRM }, cal, { params: Object.assign({}, cal.params || {}, PRM) });
    if (fs.existsSync(DD + '/' + k + '-spec.json')) { const sj = JSON.parse(fs.readFileSync(DD + '/' + k + '-spec.json', 'utf8')); DATA[k].yeux.spec = { image: 'file://' + DD + '/' + k + '-spec.png', rect: sj.rect }; } } }
const html = `<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:#000}canvas{display:block}</style></head><body>
<script>window.DATA=${JSON.stringify(DATA)};</script><script src="file://${ROOT}/node_modules/three/build/three.min.js"></script>
<script src="file://${__dirname}/yeux.js"></script><script src="file://${__dirname}/photohead.js"></script><script src="file://${__dirname}/animators.js"></script><script src="file://${__dirname}/page.js"></script></body></html>`;
const HTML = path.join('/tmp', 'photohead-page-' + process.pid + '.html'); fs.writeFileSync(HTML, html);
(async () => {
  const b = await chromium.launch({ args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--allow-file-access-from-files', '--num-raster-threads=2'] });
  const pg = await b.newPage({ viewport: { width: 400, height: 300 } }); pg.on('pageerror', e => console.log('[erreur page]', e.message)); pg.on('console', m => { if (m.type() === 'error') console.log('[console]', m.text()); });
  await pg.goto('file://' + HTML);
  const scale = W / 1080, cfgJ = { keys: KEYS, mode: trio ? 'trio' : 'single', scale, config: JSON.parse(arg('config', '{}')) };
  if (arg('view')) cfgJ.view = JSON.parse(arg('view'));
  const sz = await pg.evaluate(c => window.setup(c), cfgJ); console.log('canvas', sz.w + 'x' + sz.h);
  const mk = n => n; const animFile = arg('anim', 'test'); let ANIM = null; if (animFile !== 'test') ANIM = JSON.parse(fs.readFileSync(animFile, 'utf8'));
  const idsArg = arg('ids', null), ids = idsArg ? idsArg.split(',') : KEYS.map(k => ID[k]);
  const paramsAt = async t => pg.evaluate(([t, ANIM, ids, KEYS, GAIN]) => { const P = {}; KEYS.forEach((k, i) => P[k] = ANIM ? Anim.fromAnim(ANIM.personnages[ids[i]], t, ANIM.fps || 30, { poseGain: GAIN }) : Anim.testParams(t, i)); return P; }, [t, ANIM, ids, KEYS, +arg('gain', 1)]);
  if (cmd === 'stills') {
    const presets = arg('presets', 'repos,aa,O,mm,blink1,blink2,yawP,yawM').split(',');
    for (const pr of presets) { const P = {}; for (const k of KEYS) P[k] = await pg.evaluate(n => Object.assign({ breath: 0.5 }, Anim.PRESETS[n] || {}), pr);
      await pg.evaluate(([P]) => window.frame(1, P), [P]); const d = await pg.evaluate(() => window.grab('image/png')); const f = path.join(OUT, `${who}-${pr}.png`); fs.writeFileSync(f, Buffer.from(d.split(',')[1], 'base64')); }
    if (process.argv.includes('--dbg')) { const d = await pg.evaluate(() => { const h = window.heads()[0]; return { ov: h.ovC.toDataURL(), h: h.pp('inLo')[5][1] - h.pp('inUp')[5][1], up: h.pp('inUp').slice(0,6), R: h.R, amps: Array.from(h.amps), names: h.bumpNames }; }); fs.writeFileSync(path.join(OUT, 'dbg-overlay.png'), Buffer.from(d.ov.split(',')[1], 'base64')); console.log(JSON.stringify({ h: d.h, up: d.up, R: d.R })); }
    console.log('stills ->', OUT); console.log(JSON.stringify(await pg.evaluate(() => window.timings())));
  } else {
    const dur = +arg('dur', 4), fps = 30, t0 = +arg('t0', 0), N = Math.round(dur * fps), out = arg('mp4', path.join(OUT, `${who}-${ANIM ? 'anim' : 'test'}.mp4`));
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-threads', '2', '-f', 'image2pipe', '-framerate', String(fps), '-vcodec', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-threads', '2', out], { stdio: ['pipe', 'inherit', 'inherit'] });
    let tot = 0, wall = Date.now();
    for (let n = 0; n < N; n++) { const t = t0 + n / fps; const P = await paramsAt(t); tot += await pg.evaluate(([t, P]) => window.frame(t, P), [t, P]);
      const d = await pg.evaluate(() => window.grab('image/jpeg', 0.95)); if (!ff.stdin.write(Buffer.from(d.split(',')[1], 'base64'))) await new Promise(r => ff.stdin.once('drain', r)); }
    ff.stdin.end(); await new Promise(r => ff.on('close', r));
    console.log(`clip ${out} : ${N} images, scène (maj+rendu) ${(tot / N).toFixed(0)} ms/image, total ${((Date.now() - wall) / N).toFixed(0)} ms/image`); console.log(JSON.stringify(await pg.evaluate(() => window.timings())));
  }
  await b.close(); fs.unlinkSync(HTML);
})();
