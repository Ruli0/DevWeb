// plans.js : réalisation v2 du dialogue amis-legumes-hb (champ / contre-champ + plans de réaction, plans courts sur les répliques rapides,
// pause en gros plan, punch-in + coup de caméra sur la chute). Temps ABSOLUS (s) sur la timeline globale ; la fin d'un plan = début du suivant.
// Positions en mètres ; cartons sur z = 0 : M x=-0,80  O x=0  L x=+0,80 ; visage vers y≈1,43. Règles : écart latéral <= ~0,34 x distance (<= 19°), plongée <= 15°.
// Source unique : lue par page.js (rendu) et par coupes.js (-> coupes.json).
(function (g) {
  const X = { M: -0.8, O: 0, L: 0.8 };
  const P = (who, de, vers, o) => Object.assign({ de: { pos: de, cible: [X[who], (o && o.ty) || 1.3, 0], fov: (o && o.fov) || 36 }, vers: { pos: vers, cible: [X[who] + ((o && o.tx1) || 0), (o && o.ty1) || (o && o.ty) || 1.3, 0], fov: (o && o.fov1) || (o && o.fov) || 36 }, ease: 'inout', handheld: 0.3, focusSur: [X[who], 1.43, 0], ouverture: 1.0 }, o || {});
  const W = (de, vers, cible, o) => Object.assign({ de: { pos: de, cible, fov: (o && o.fov) || 40 }, vers: { pos: vers, cible, fov: (o && o.fov) || 40 }, ease: 'inout', handheld: 0.35, focusSur: [0, 1.2, 0], ouverture: 0.8 }, o || {});
  const S = (t0, type, qui, plan, extra) => Object.assign({ t0, type, qui, plan }, extra || {});

  g.PLANS_DIALOGUE = {
    // plans : t0 (début), type, qui, plan caméra. cut=true : coupe franche à t0 (tous, sauf indication)
    shots: [
      S(0.00, 'plan', 'M', P('M', [-0.8, 1.3, 2.9], [-0.8, 1.32, 2.6], { ty: 1.25, fov: 38 })),                                         // 1 Michael seul, plan moyen frontal (Onyx et Lewis pas encore là)
      S(1.45, 'plan', 'M', P('M', [-0.7, 1.4, 2.1], [-0.8, 1.4, 1.9], { ty: 1.33, fov: 34 })),                                        // 2 Michael plus serré, fin de la réplique 1
      S(2.95, 'plan', 'O', P('O', [-0.12, 1.25, 1.9], [-0.04, 1.28, 1.65], { ty: 1.35, fov: 34 })),                                   // 3 Onyx « Hm. Go on. »
      S(4.30, 'reaction', 'M', P('M', [-0.68, 1.4, 1.8], [-0.78, 1.42, 1.62], { ty: 1.4, fov: 30, handheld: 0.45 })),                 // 4 Michael écoute / attend (court)
      S(5.20, 'plan', 'M', P('M', [-0.95, 1.3, 1.8], [-0.83, 1.32, 1.6], { ty: 1.35, fov: 34 })),                                     // 5 Michael « Where do you buy… »
      S(6.85, 'reaction', 'O', P('O', [0.15, 1.38, 1.65], [0.06, 1.4, 1.5], { ty: 1.42, fov: 30, handheld: 0.45 })),                  // 6 Onyx sourcil, doute
      S(8.30, 'plan', 'O', P('O', [-0.2, 1.3, 2.6], [0.1, 1.32, 2.35], { ty: 1.32, fov: 38 })),                                       // 7 Onyx « At the supermarket »
      S(9.90, 'reaction', 'M', P('M', [-0.72, 1.42, 1.55], [-0.78, 1.43, 1.4], { ty: 1.43, fov: 28, handheld: 0.5 })),                // 8 Michael micro-sourire (serré)
      S(11.45, 'plan', 'M', P('M', [-0.95, 1.4, 2.7], [-0.78, 1.4, 2.2], { ty: 1.25, fov: 38 })),                                     // 9 Michael « Exactly. We should warn… »
      S(13.15, 'reaction', 'O', P('O', [0.05, 1.4, 1.9], [-0.03, 1.42, 1.7], { ty: 1.4, fov: 30, handheld: 0.4 })),                   // 10 Onyx écoute
      S(14.95, 'plan', 'O', P('O', [0.2, 1.35, 2.5], [0.05, 1.33, 2.3], { ty: 1.25, fov: 38 })),                                      // 11 Onyx « Warn them? »
      S(16.90, 'reaction', 'M', P('M', [-0.9, 1.3, 2.0], [-0.78, 1.38, 1.55], { ty: 1.33, fov: 34 })),                                // 12 Michael sourit puis longue réplique (poussée + légère montée)
      S(19.80, 'reaction', 'O', P('O', [0.12, 1.38, 1.6], [0.05, 1.4, 1.4], { ty: 1.42, fov: 30, handheld: 0.45 })),                  // 13 Onyx écoute, secoue la tête
      S(21.30, 'plan', 'M', P('M', [-0.9, 1.45, 1.5], [-0.82, 1.45, 1.35], { ty: 1.43, fov: 28 })),                                   // 14 Michael serré (fin de réplique 7)
      S(22.35, 'plan', 'M', P('M', [-0.9, 1.3, 2.8], [-0.8, 1.3, 2.5], { ty: 1.25, fov: 38 })),                                       // 15 Michael plan moyen : la chute de sa réplique 7
      S(23.90, 'reaction', 'O', P('O', [0.12, 1.38, 1.9], [0.02, 1.4, 1.5], { ty: 1.4, fov: 32, handheld: 0.4 })),                    // 16 Onyx digère puis répond « Wow. » (poussée)
      S(26.50, 'reaction', 'M', P('M', [-0.9, 1.35, 2.0], [-0.82, 1.37, 1.8], { ty: 1.38, fov: 32 })),                                // 18 Michael savoure (très court)
      S(27.30, 'pause', 'O', P('O', [0.05, 1.43, 1.35], [0.02, 1.44, 1.05], { ty: 1.47, fov: 24, handheld: 0.15, ouverture: 1.3 })),   // 19 gros plan Onyx : silence tendu avant la chute
      S(28.95, 'punch', 'L', P('L', [0.78, 1.45, 1.5], [0.8, 1.5, 1.3], { ty: 1.43, fov: 27, handheld: 0.5, zoom: { k: 1.14, dur: 0.22 } }), { impact: 1.0 }),   // 20 « I'm a farmer. » punch-in + coup (poussée frontale + montée <= 5°)
      S(30.30, 'reaction', 'O', P('O', [0.2, 1.38, 1.9], [0.1, 1.4, 1.75], { ty: 1.4, fov: 32, handheld: 0.4 })),                     // 21 Onyx sidéré
      S(31.45, 'punch', 'M', P('M', [-0.88, 1.42, 1.7], [-0.82, 1.45, 1.45], { ty: 1.4, fov: 30, handheld: 0.4, zoom: { k: 1.12, dur: 0.2 } }), { impact: 0.55 }),   // 22 « Perfect. Then you can tell them. »
      S(33.15, 'reaction', 'L', P('L', [0.68, 1.38, 1.8], [0.78, 1.4, 1.6], { ty: 1.4, fov: 32, handheld: 0.35 })),                   // 23 Lewis impassible
      S(34.90, 'punch', 'O', P('O', [0.08, 1.4, 1.6], [0.02, 1.43, 1.3], { ty: 1.42, fov: 28, handheld: 0.4, zoom: { k: 1.12, dur: 0.2 } }), { impact: 0.7 }),    // 24 « Tell them it's aisle seven. »
      // 25 AURA FARMING : les trois serrés épaule contre épaule (cartons rapprochés à la coupe), frontal, poussée très lente, sourire assuré, freeze final
      S(36.70, 'aura', 'trio', P('O', [0.0, 1.46, 3.4], [0.0, 1.46, 3.0], { ty: 1.38, fov: 46, handheld: 0.12, ease: 'doux', ouverture: 0.7, focusSur: [0, 1.43, 0] }), { aura: true }),
    ],
    fin: 40.2, freeze: 39.6, auraX: 0.52, entreeDur: 0.4,
    // entrées en scène : chaque personnage n'apparaît qu'à sa première réplique (fondu + montée depuis le comptoir + pop de contre-jour)
    entrees: [{ k: 'M', t0: 0.0, present: true }, { k: 'O', t0: 2.95 }, { k: 'L', t0: 28.95 }],
    // réactions du visage (écouteur) : enveloppe lisse sur [t0,t1] ; smile/brow/browDown 0..1, roll/pitch en degrés, gaze = regard (-1 gauche écran .. +1 droite)
    reactions: [
      { k: 'M', t0: 4.10, t1: 5.60, smile: 0.35, brow: 0.30, gaze: 0.6, roll: 1.5, lean: 0.4 },
      { k: 'O', t0: 6.70, t1: 8.50, browDown: 0.35, brow: 0.0, gaze: -0.6, roll: -3, pitch: 1.5, lean: 0.2 },
      { k: 'M', t0: 9.70, t1: 11.55, smile: 0.7, brow: 0.2, gaze: 0.6, roll: 2, lean: 0.35 },
      { k: 'O', t0: 13.00, t1: 14.95, brow: 0.55, gaze: -0.6, roll: -2, pitch: 1, lean: 0.2 },
      { k: 'M', t0: 16.60, t1: 18.80, smile: 0.55, brow: 0.3, gaze: 0.6, lean: 0.6 },
      { k: 'O', t0: 19.60, t1: 22.00, browDown: 0.5, gaze: -0.5, roll: -4, pitch: 2.5, lean: 0.0 },
      { k: 'O', t0: 23.70, t1: 25.40, brow: 0.5, gaze: -0.5, roll: -2, pitch: 1, lean: 0.3 },
      { k: 'M', t0: 26.30, t1: 27.40, smile: 0.8, brow: 0.2, gaze: 0.6, roll: 2, lean: 0.4 },
      { k: 'O', t0: 27.20, t1: 28.85, browDown: 0.4, brow: 0.2, gaze: 0.5, pitch: 2, lean: 0.5 },
      { k: 'O', t0: 29.20, t1: 31.60, brow: 0.9, browDown: 0.0, gaze: 0.6, pitch: -1.5, lean: 1.0 },
      { k: 'L', t0: 33.00, t1: 34.90, brow: 0.15, smile: 0.25, gaze: -0.8, roll: 3, lean: 0.2 },
      { k: 'M', t0: 35.00, t1: 36.80, smile: 0.75, gaze: 0.5, roll: 2, lean: 0.2 },
      // aura : sourire assuré / moqueur, sourcil levé, léger plissement, regard caméra (gaze 0) ; monte lentement puis tient
      { k: 'M', t0: 36.75, t1: 41.0, smile: 1.1, jaw: 0.2, upLip: 0.4, cheek: 1, asym: 0.35, browA: 0.8, squint: 0.12, gaze: -0.0, roll: 1.5, pitch: -1.5, lean: 0.15, aura: 1 },
      { k: 'O', t0: 36.95, t1: 41.0, smile: 1.2, jaw: 0.22, upLip: 0.45, cheek: 1, asym: 0.4, browA: 0.9, squint: 0.12, gaze: 0.0, pitch: -2, lean: 0.3, aura: 1 },
      { k: 'L', t0: 37.15, t1: 41.0, smile: 1.5, jaw: 0.26, upLip: 0.5, cheek: 1.2, asym: 0.0, browA: 0.6, squint: 0.15, gaze: 0.0, roll: -1.5, pitch: -1.5, lean: 0.15, aura: 1 },
    ],
    // haussements / sursauts de corps ponctuels : { k, t, d, shrug, lean } (bosse lisse de durée d)
    gestes: [
      { k: 'O', t: 14.20, d: 0.9, shrug: 1.0 }, { k: 'M', t: 12.5, d: 0.8, shrug: 0.5 }, { k: 'O', t: 21.1, d: 0.9, shrug: 0.7 },
      { k: 'L', t: 28.95, d: 0.9, lean: 1.0 }, { k: 'O', t: 29.05, d: 1.2, shrug: 0.8 }, { k: 'M', t: 31.45, d: 0.9, lean: 0.9 }, { k: 'O', t: 34.90, d: 0.9, lean: 0.9 },
    ],
  };
})(typeof window !== 'undefined' ? window : globalThis);
