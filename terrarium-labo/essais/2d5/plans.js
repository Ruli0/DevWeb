// plans.js : réalisation du dialogue amis-legumes-hb (champ / contre-champ). Positions en mètres ; cartons sur z = 0 :
// M x=-0,80  O x=0  L x=+0,80 ; face du locuteur vers y≈1,43. Chaque entrée : [début (s), plan]. La fin = début suivant.
// Plan : pos/cible/fov (de -> vers), handheld, ouverture (flou de profondeur), focus sur le visage.
(function (g) {
  const X = { M: -0.8, O: 0, L: 0.8 };
  const P = (who, de, vers, o) => Object.assign({ de: { pos: de, cible: [X[who], (o && o.ty) || 1.3, 0], fov: (o && o.fov) || 36 }, vers: { pos: vers, cible: [X[who] + ((o && o.tx1) || 0), (o && o.ty1) || (o && o.ty) || 1.3, 0], fov: (o && o.fov1) || (o && o.fov) || 36 }, ease: 'inout', handheld: 0.3, focusSur: [X[who], 1.43, 0], ouverture: 1.0 }, o || {});
  const W = (de, vers, cible, o) => Object.assign({ de: { pos: de, cible, fov: (o && o.fov) || 40 }, vers: { pos: vers, cible, fov: (o && o.fov) || 40 }, ease: 'inout', handheld: 0.35, focusSur: [0, 1.2, 0], ouverture: 0.8 }, o || {});
  // les instants de début sont décalés de 0,15 s avant chaque réplique (coupes franches) ; ils sont recalés sur anim.json par la page
  g.PLANS_DIALOGUE = {
    // [ligne qui déclenche (0 = début), décalage s, plan]
    liste: [
      [0, 0, W([-0.6, 2.4, 6.7], [0.1, 2.15, 5.8], [0, 1.15, 0], { fov: 40 })],                                           // plan large du trio, poussée
      [2, -0.15, P('O', [-0.55, 1.0, 1.9], [-0.25, 1.05, 1.65], { ty: 1.33, fov: 34 })],                                   // Onyx, légère contre-plongée
      [3, -0.15, P('M', [-0.15, 1.35, 2.6], [-0.35, 1.35, 2.35], { ty: 1.2, fov: 38 })],                                   // Michael plan moyen
      [4, -0.15, P('O', [0.6, 1.2, 2.5], [0.2, 1.25, 2.3], { ty: 1.2, fov: 38 })],                                         // Onyx, travelling
      [5, -0.15, P('M', [-0.2, 1.1, 1.8], [-0.5, 1.15, 1.65], { ty: 1.33, fov: 34 })],                                     // Michael, plan rapproché contre-plongée
      [6, -0.15, P('O', [-0.35, 1.25, 1.5], [-0.1, 1.3, 1.25], { ty: 1.4, fov: 30 })],                                     // Onyx dubitatif, poussée serrée
      [7, -0.15, P('M', [-0.5, 1.4, 2.7], [-0.65, 1.4, 2.2], { ty: 1.2, fov: 38 })],                                       // Michael, longue réplique
      [7, 2.8, P('O', [0.3, 1.3, 1.6], [0.15, 1.32, 1.4], { ty: 1.4, fov: 30 })],                                          // réaction d'Onyx
      [7, 4.5, W([1.6, 1.7, 4.6], [0.6, 1.6, 4.3], [0, 1.1, 0], { fov: 40 })],                                             // travelling large : Lewis entre dans le cadre
      [8, -0.15, P('O', [-0.4, 0.95, 2.6], [0.3, 1.0, 2.4], { ty: 1.3, fov: 38 })],                                        // Onyx surpris, contre-plongée
      [9, -0.15, P('L', [1.3, 2.0, 2.0], [1.0, 1.8, 1.6], { ty: 1.3, fov: 36 })],                                          // chute : Lewis en plongée
      [10, -0.15, P('M', [-0.1, 1.35, 2.5], [-0.6, 1.3, 2.1], { ty: 1.2, fov: 38 })],                                      // Michael
      [11, -0.15, P('O', [-0.3, 1.1, 1.7], [-0.1, 1.15, 1.55], { ty: 1.35, fov: 34 })],                                    // Onyx : « aisle seven »
      [11, 1.5, W([0.2, 2.1, 4.6], [0.4, 2.4, 6.4], [0, 1.1, 0], { fov: 40 })],                                            // plan large final (recul)
    ],
  };
})(window);
