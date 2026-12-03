const H = require('./harness');
(async () => {
  const k = 'onyx';
  for (const [n, o] of [['old', { yeux: false }], ['nospec', { yeux: true, spec: false }], ['spec', { yeux: true }]]) {
    const h = await H.open(Object.assign({ keys: [k], canvas: { w: 1200, h: 520 }, view: { x: 420, y: 715, w: 250, h: 108 } }, o));
    await h.png(`work/t3-${n}.png`, { [k]: { breath: 0.5 } }); await h.close(); }
})();
