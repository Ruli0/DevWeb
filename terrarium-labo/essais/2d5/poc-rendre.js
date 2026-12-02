const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
(async () => {
  const meta = fs.readFileSync(path.join(__dirname, 'decoupe/meta.json'), 'utf8'), decor = process.argv[2] || 'bureau';
  const b = await chromium.launch({ args: ['--no-sandbox', '--allow-file-access-from-files', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 540, height: 960 } }); p.on('pageerror', e => console.log('ERR', e.message)); p.on('console', m => { if (/rror/.test(m.text())) console.log(m.text()); });
  await p.goto('file://' + path.join(__dirname, 'poc.html') + '?decor=' + decor + '&meta=' + encodeURIComponent(meta)); await p.waitForFunction(() => window.pret === true, null, { timeout: 120000 });
  for (const [nom, t] of [['travelling', 0.2], ['travelling', 3.6], ['plongee', 0.2], ['plongee', 3.6], ['contre', 0.2], ['contre', 3.6]]) { await p.evaluate(([n, t]) => window.dessiner(t, window.PLANS[n]), [nom, t]); await p.screenshot({ path: `/tmp/t/poc_${decor}_${nom}_${t}.png` }); }
  await b.close();
})();
