// clip.js — mini-clips 540x960 : node clip.js <perso> <t0> <dur> <sortie.mp4> [old|new]
const H = require('./harness'), { spawn } = require('child_process'), path = require('path');
const [k, t0, dur, out, mode] = process.argv.slice(2), ID = { michael: 'M', onyx: 'O', lewis: 'L' }, yx = mode !== 'old';
(async () => {
  const h = await H.open({ keys: [k], canvas: { w: 540, h: 960 }, yeux: yx, anim: path.resolve(__dirname, '../../../videos/dialogues/amis-legumes-hb/anim.json'), vie: yx });
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-threads', '1', '-f', 'image2pipe', '-framerate', '30', '-vcodec', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-threads', '1', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const N = Math.round(+dur * 30); let tot = 0; const w0 = Date.now();
  for (let n = 0; n < N; n++) { const t = +t0 + n / 30, P = await h.paramsAt(t, { [k]: ID[k] }); tot += await h.pg.evaluate(([t, P]) => window.frame(t, P), [t, P]);
    const d = await h.pg.evaluate(() => window.grab('image/jpeg', 0.93)); if (!ff.stdin.write(Buffer.from(d.split(',')[1], 'base64'))) await new Promise(r => ff.stdin.once('drain', r)); }
  ff.stdin.end(); await new Promise(r => ff.on('close', r));
  const tm = await h.pg.evaluate(() => window.timings()); console.log(`${out}: ${N} i, rendu ${(tot / N) | 0} ms/i, total ${((Date.now() - w0) / N) | 0} ms/i, maj CPU ${tm[0].upd.toFixed(1)} ms + overlay ${tm[0].ov.toFixed(1)} ms`); await h.close();
})();
