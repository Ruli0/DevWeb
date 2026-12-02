#!/usr/bin/env node
// Génère coupes.json (liste exacte des plans / coupes / impacts de la version v2) depuis plans.js.  node coupes.js
const fs = require('fs'), path = require('path'); global.window = global; require('./plans.js');
const PL = global.PLANS_DIALOGUE, r = (x) => +x.toFixed(2), out = [];
PL.shots.forEach((s, i) => {
  const t1 = i + 1 < PL.shots.length ? PL.shots[i + 1].t0 : PL.fin;
  out.push(Object.assign({ t0: r(s.t0), t1: r(t1), type: s.type, qui: s.qui, cut: i > 0 }, s.aura ? { freeze_t0: PL.freeze, note: 'sourire des trois, poussée lente jusqu\'à freeze_t0 puis image figée (le grain continue)' } : {}));
  if (s.impact) out.push({ t0: r(s.impactT != null ? s.impactT : s.t0), t1: r((s.impactT != null ? s.impactT : s.t0) + 0.5), type: 'impact', qui: s.qui, cut: false, force: s.impact });
});
for (const e of PL.entrees) out.push({ t0: r(e.t0), t1: r(e.t0 + (e.present ? 0 : PL.entreeDur)), type: 'entree', qui: e.k, cut: false, note: e.present ? 'présent dès la première image' : 'apparition : fondu + montée + pop de contre-jour' });
out.sort((a, b) => a.t0 - b.t0 || (a.type === 'impact') - (b.type === 'impact'));
fs.writeFileSync(path.join(__dirname, 'coupes.json'), JSON.stringify(out, null, 1)); console.log(out.length, 'entrées ->', 'coupes.json');
