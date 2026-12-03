const H = require('./harness');
(async () => {
  const yx = process.argv[2] !== 'old';
  const h = await H.open({ keys: [process.argv[3] || 'michael'], canvas: { w: 1200, h: 520 }, view: { x: 420, y: 715, w: 250, h: 108 }, yeux: yx });
  for (const [n, P] of [['repos', {}], ['regardG', { gazeX: -1 }], ['regardD', { gazeX: 1 }], ['bas', { gazeY: 1 }], ['blink', { blink: 0.5 }], ['sourcilsH', { browUp: 1 }], ['sourcilsB', { browDown: 1 }]]) { const ms = await h.png(`work/t1-${process.argv[3] || 'michael'}-${yx ? 'new' : 'old'}-${n}.png`, { [process.argv[3] || 'michael']: Object.assign({ breath: 0.5 }, P) }); console.log(n, ms | 0); }
  await h.close();
})();
