#!/usr/bin/env node
// Construit plan.json (lignes, plans de caméra, poses, canaux de bouche) et coupes.json (pour sound-design.py) à partir de anim.json.
//   node plan.js            -> plan.json + coupes.json
const fs = require('fs'), path = require('path');
const RACINE = path.resolve(__dirname, '../..');
const DIAL = process.env.DIALOGUE || 'amis-legumes-hb';
const anim = JSON.parse(fs.readFileSync(path.join(RACINE, 'videos/dialogues', DIAL, 'anim.json'), 'utf8'));
const spec = JSON.parse(fs.readFileSync(path.join(RACINE, 'videos/dialogues', DIAL + '.json'), 'utf8'));

// --- chorégraphie : une pose (ou deux) par réplique, selon le texte. [fraction de la réplique, pose] ---
// poses disponibles : rest joined explain explain2 chin shrug crossed lean point chest proud
const CHOREO = {
  1:  { poses: [[0, 'joined']],                         cam: { d: 3.55, yaw: -4, cy: 0.52, push: 0.06 } },   // « Onyx, I was wondering something. »
  2:  { poses: [[0, 'crossed']],                        cam: { d: 3.45, yaw: 3, cy: 0.50, push: 0.05 } },    // « Hm. Go on. »
  3:  { poses: [[0.15, 'explain']],                     cam: { d: 3.5, yaw: -3, cy: 0.52, push: 0.06 } },    // « Where do you buy your vegetables? »
  4:  { poses: [[0.35, 'shrug']],                       cam: { d: 3.4, yaw: 5, cy: 0.50, push: 0.06 } },     // « At the supermarket. Where else? »
  5:  { poses: [[0.4, 'point']],                        cam: { d: 3.4, yaw: -5, cy: 0.52, push: 0.07 } },    // « Exactly. We should warn the farmers. »
  6:  { poses: [[0.0, 'chin']],                         cam: { d: 3.5, yaw: 2, cy: 0.50, push: 0.05 } },     // « Warn them? About what, exactly? »
  7:  { poses: [[0.0, 'lean'], [0.5, 'explain2'], [0.9, 'drink']],     cam: { d: 3.6, yaw: -4, cy: 0.52, push: 0.10 } },    // la longue réplique : se penche, puis ouvre les mains
  8:  { poses: [[0.0, 'chest']],                        cam: { d: 3.35, yaw: 4, cy: 0.50, push: 0.07 } },    // « Wow. And nobody ever told them? »
  9:  { poses: [[0.0, 'rest']],                         cam: { d: 3.15, yaw: -2, cy: 0.54, push: 0.04 } },   // « I'm a farmer. » (punch : plan plus serré + impact)
  10: { poses: [[0.0, 'proud']],                        cam: { d: 3.5, yaw: -4, cy: 0.52, push: 0.06 } },    // « Perfect. Then you can tell them. »
  11: { poses: [[0.0, 'point']],                        cam: { d: 3.5, yaw: 4, cy: 0.50, push: 0.06 } },     // « Tell them it's aisle seven. »
};
const CUT_AVANCE = 0.13;           // la coupe tombe un peu avant la voix
const FIN_VOIX = anim.lignes[anim.lignes.length - 1].t0 + anim.lignes[anim.lignes.length - 1].d;
const TRIO_T0 = +(FIN_VOIX + 0.04).toFixed(2), FREEZE = +(TRIO_T0 + 2.9).toFixed(2), TOTAL = +(TRIO_T0 + 3.5).toFixed(2);

const lignes = anim.lignes.map((l, i) => ({ i: i + 1, qui: l.qui, t0: l.t0, d: l.d, texte: l.texte, emotion: spec.lignes[i].emotion || l.emotion || 'neutre', poses: CHOREO[i + 1].poses }));
const plans = []; const entrees = {};
lignes.forEach((l, k) => {
  const t0 = k === 0 ? 0 : +(l.t0 - CUT_AVANCE).toFixed(2), t1 = k < lignes.length - 1 ? +(lignes[k + 1].t0 - CUT_AVANCE).toFixed(2) : TRIO_T0;
  const cam = { ...CHOREO[l.i].cam }; cam.d = +(cam.d * 1.07).toFixed(2);
  plans.push({ t0, t1, qui: l.qui, ligne: l.i, ...cam });
  if (!(l.qui in entrees)) entrees[l.qui] = k === 0 ? 0 : t0;
});
plans.push({ t0: TRIO_T0, t1: TOTAL, qui: 'trio', ligne: 0, d: 5.25, yaw: 0, cy: 0.62, push: 0.09 });

// canaux de bouche (une valeur par image 30 i/s)
const canaux = {};
for (const q of Object.keys(anim.personnages)) { const c = anim.personnages[q].canaux, t = anim.personnages[q].tete; canaux[q] = {}; for (const k of ['jawOpen', 'mouthClose', 'mouthFunnel', 'mouthSmile', 'browInnerUp', 'browDown', 'eyeBlink', 'eyeWide']) canaux[q][k] = c[k].map(v => +v.toFixed(3)); canaux[q].tete = ['rx', 'ry', 'rz'].map(a => t[a].map(v => +v.toFixed(2))); }
const plan = { id: DIAL, fps: 30, total: TOTAL, freeze: FREEZE, trio: TRIO_T0, entrees, lignes, plans, canaux, impact: lignes.find(l => l.qui === 'L').t0 };
fs.writeFileSync(path.join(__dirname, 'plan.json'), JSON.stringify(plan));

// coupes.json (même format que essais/2d5/coupes.json)
const coupes = [];
plans.forEach((p, k) => coupes.push({ t0: p.t0, t1: p.t1, type: p.qui === 'trio' ? 'aura' : (p.ligne === 9 ? 'punch' : 'plan'), qui: p.qui, cut: k > 0, ...(p.qui === 'trio' ? { freeze_t0: FREEZE, note: 'sourire des trois, poussée lente jusqu\'à freeze_t0 puis image figée' } : {}) }));
for (const q of ['M', 'O', 'L']) { const t = entrees[q]; coupes.push({ t0: t, t1: +(t + 0.6).toFixed(2), type: 'entree', qui: q, cut: false, note: 'le personnage monte derrière le comptoir' }); }
coupes.push({ t0: +(plan.impact + 0.0).toFixed(2), t1: +(plan.impact + 0.5).toFixed(2), type: 'impact', qui: 'L', cut: false, force: 0.5 });
coupes.sort((a, b) => a.t0 - b.t0 || (a.type === 'impact') - (b.type === 'impact'));
fs.writeFileSync(path.join(__dirname, 'coupes.json'), JSON.stringify(coupes, null, 1));
console.log('plan.json', TOTAL + ' s,', plans.length + ' plans ; entrées', JSON.stringify(entrees), '; freeze', FREEZE);
