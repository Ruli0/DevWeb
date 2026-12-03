// t2.js — planche avant/après : 3 persos, plein visage (spec) ; usage node t2.js
const H = require('./harness');
(async () => {
  for (const k of ['michael', 'onyx', 'lewis']) for (const yx of [false, true]) {
    const h = await H.open({ keys: [k], canvas: { w: 720, h: 900 }, view: { x: 395, y: 560, w: 290, h: 362 }, yeux: yx });
    await h.png(`work/face-${k}-${yx ? 'new' : 'old'}.png`, { [k]: { breath: 0.5 } }); await h.close();
  }
})();
