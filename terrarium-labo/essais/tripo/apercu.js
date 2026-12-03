const { chromium } = require('playwright'); const path = require('path');
(async () => { const f = process.argv[2] || 'michael-sample.glb';
 const b = await chromium.launch({ args: ['--no-sandbox','--allow-file-access-from-files','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
 const p = await b.newPage({ viewport: { width: 540, height: 960 } }); p.on('pageerror', e => console.log('ERR', e.message));
 await p.goto('file://' + path.join(__dirname, 'apercu.html') + '?f=' + encodeURIComponent(f)); await p.waitForFunction(() => window.pret || window.err, null, { timeout: 60000 });
 console.log(await p.evaluate(() => window.err || JSON.stringify(window.info)));
 for (const [n, yaw] of [['face',0],['34',35],['profil',90],['dos',180]]) { await p.evaluate(y => window.vue(y, 0.05, 1.5), yaw); await p.screenshot({ path: `/tmp/t/tripo_${n}.png` }); }
 await b.close(); })();
