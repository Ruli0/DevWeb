// plans.js : réalisation v2 du dialogue amis-legumes-hb (champ / contre-champ + plans de réaction, plans courts sur les répliques rapides,
// pause en gros plan, punch-in + coup de caméra sur la chute). Temps ABSOLUS (s) sur la timeline globale ; la fin d'un plan = début du suivant.
// Positions en mètres ; cartons sur z = 0 : M x=-0,80  O x=0  L x=+0,80 ; visage vers y≈1,43. Règles : écart latéral <= ~0,34 x distance (<= 19°), plongée <= 15°.
// Source unique : lue par page.js (rendu) et par coupes.js (-> coupes.json).
(function (g) {
  const X = { M: -0.8, O: 0, L: 0.8 };
  const P = (who, de, vers, o) => Object.assign({ de: { pos: de, cible: [X[who], (o && o.ty) || 1.3, 0], fov: (o && o.fov) || 36 }, vers: { pos: vers, cible: [X[who] + ((o && o.tx1) || 0), (o && o.ty1) || (o && o.ty) || 1.3, 0], fov: (o && o.fov1) || (o && o.fov) || 36 }, ease: 'inout', handheld: 0.1, focusSur: [X[who], 1.43, 0], ouverture: 1.0 }, o || {});
  const W = (de, vers, cible, o) => Object.assign({ de: { pos: de, cible, fov: (o && o.fov) || 40 }, vers: { pos: vers, cible, fov: (o && o.fov) || 40 }, ease: 'inout', handheld: 0.35, focusSur: [0, 1.2, 0], ouverture: 0.8 }, o || {});
  const S = (t0, type, qui, plan, extra) => Object.assign({ t0, type, qui, plan }, extra || {});

  g.PLANS_DIALOGUE = {
    // plans : t0 (début), type, qui, plan caméra. cut=true : coupe franche à t0 (tous, sauf indication)
    shots: [
      // V3 : rythme lent, on reste sur le locuteur pendant sa réplique, coupes aux changements de locuteur, poussées de 3 % environ, handheld minimal
      S(0.00, 'plan', 'M', P('M', [-0.8, 1.32, 3.0], [-0.8, 1.33, 2.9], { ty: 1.22, fov: 38 })),                                    // Michael seul, plan moyen frontal
      S(2.85, 'plan', 'O', P('O', [0.0, 1.32, 3.0], [0.0, 1.33, 2.9], { ty: 1.22, fov: 38 })),                                      // Onyx entre (fondu + glissement 0,9 s), « Hm. Go on. »
      S(5.50, 'plan', 'M', P('M', [-0.85, 1.35, 2.6], [-0.8, 1.36, 2.5], { ty: 1.28, fov: 36 })),                                   // Michael « Where do you buy… »
      S(8.20, 'plan', 'O', P('O', [0.1, 1.32, 2.8], [0.05, 1.33, 2.7], { ty: 1.27, fov: 36 })),                                     // Onyx « At the supermarket »
      S(11.40, 'plan', 'M', P('M', [-0.7, 1.3, 3.1], [-0.75, 1.31, 3.0], { ty: 1.22, fov: 38 })),                                   // Michael « Exactly. We should warn… »
      S(15.00, 'plan', 'O', P('O', [-0.1, 1.34, 2.5], [-0.05, 1.35, 2.4], { ty: 1.3, fov: 35 })),                                   // Onyx « Warn them? »
      S(18.60, 'plan', 'M', P('M', [-0.9, 1.35, 2.5], [-0.85, 1.36, 2.4], { ty: 1.3, fov: 35 })),                                   // Michael, longue réplique (début)
      S(21.60, 'reaction', 'O', P('O', [0.05, 1.4, 1.9], [0.02, 1.41, 1.8], { ty: 1.4, fov: 30, handheld: 0.08 })),                  // réaction d'Onyx (sourcil, haussement) pendant la fin de la réplique de Michael
      S(24.50, 'plan', 'O', P('O', [0.1, 1.3, 2.9], [0.05, 1.31, 2.8], { ty: 1.22, fov: 38 })),                                     // Onyx surpris « Wow. And nobody ever told them? »
      S(27.40, 'pause', 'O', P('O', [0.0, 1.44, 1.5], [0.0, 1.44, 1.5], { ty: 1.45, fov: 26, handheld: 0.03, ouverture: 1.3 })),     // pause tenue : gros plan fixe d'Onyx avant la chute
      S(28.85, 'punch', 'L', P('L', [0.8, 1.4, 2.2], [0.8, 1.42, 2.05], { ty: 1.36, fov: 32, handheld: 0.08, zoom: { k: 1.08, dur: 0.6 } }), { impact: 0.5, impactT: 28.97 }),   // Lewis entre, « I'm a farmer. » : un seul zoom doux + léger coup
      S(31.30, 'plan', 'M', P('M', [-0.8, 1.32, 2.9], [-0.8, 1.33, 2.8], { ty: 1.22, fov: 38 })),                                   // Michael « Perfect. Then you can tell them. »
      S(34.60, 'plan', 'O', P('O', [0.0, 1.36, 2.3], [0.0, 1.37, 2.2], { ty: 1.32, fov: 34 })),                                     // Onyx « Tell them it's aisle seven. »
      // AURA FARMING : les trois serrés épaule contre épaule (cartons rapprochés à la coupe), frontal, poussée très lente, sourire assuré, freeze final
      S(36.70, 'aura', 'trio', P('O', [0.0, 1.46, 3.4], [0.0, 1.46, 3.15], { ty: 1.38, fov: 46, handheld: 0.05, ease: 'doux', ouverture: 0.7, focusSur: [0, 1.43, 0] }), { aura: true }),
    ],
    fin: 40.2, freeze: 39.6, auraX: 0.52, entreeDur: 0.9,
    // entrées en scène : chaque personnage n'apparaît qu'à sa première réplique (fondu + montée depuis le comptoir + pop de contre-jour)
    entrees: [{ k: 'M', t0: 0.0, present: true }, { k: 'O', t0: 2.85 }, { k: 'L', t0: 28.85 }],
    // réactions du visage (écouteur) : enveloppe lisse sur [t0,t1] ; smile/brow/browDown 0..1, roll/pitch en degrés, gaze = regard (-1 gauche écran .. +1 droite)
    reactions: [
      { k: 'O', t0: 21.50, t1: 24.60, browDown: 0.3, gaze: -0.5, roll: -2.5, pitch: 1.5, lean: 0.2 },
      { k: 'O', t0: 27.40, t1: 28.85, browDown: 0.25, lean: 0.4 },
      // aura : sourire assuré / moqueur, sourcil levé, léger plissement, regard caméra (gaze 0) ; monte lentement puis tient
      { k: 'M', t0: 36.75, t1: 41.0, smile: 1.0, jaw: 0.18, upLip: 0.3, cheek: 1, asym: 0.35, browA: 0.8, squint: 0.12, gaze: -0.0, roll: 1.5, pitch: -1.5, lean: 0.15, aura: 1 },
      { k: 'O', t0: 36.95, t1: 41.0, smile: 1.1, jaw: 0.2, upLip: 0.3, cheek: 1, asym: 0.4, browA: 0.9, squint: 0.12, gaze: 0.0, pitch: -2, lean: 0.3, aura: 1 },
      { k: 'L', t0: 37.15, t1: 41.0, smile: 1.3, jaw: 0.22, upLip: 0.3, cheek: 1.2, asym: 0.0, browA: 0.6, squint: 0.15, gaze: 0.0, roll: -1.5, pitch: -1.5, lean: 0.15, aura: 1 },
    ],
    // haussements / sursauts de corps ponctuels : { k, t, d, shrug, lean } (bosse lisse de durée d)
    gestes: [
      { k: 'O', t: 23.0, d: 1.0, shrug: 0.5 }, { k: 'L', t: 28.97, d: 0.9, lean: 0.5 },
    ],
  };
})(typeof window !== 'undefined' ? window : globalThis);
