// decor-voiture.js : intérieur de voiture vu de profil (siège beige, vitre latérale avec colline verte et ciel qui défilent, volant bois, tableau de bord).
// Repère : le conducteur est à l'origine, regarde +x (rig.groupe.rotation.y = PI/2), caméra côté +z (passager). Paysage derrière la vitre lointaine (z < 0).
//   const d = DecorVoiture.construire(P) -> { scene, update(t), rigOpts, placer(rig) }
(function (g) {
  const T = THREE, { cv, rng, grainer } = LookPS3;
  const phong = (c, o) => new T.MeshPhongMaterial(Object.assign({ color: c, specular: 0x000000, shininess: 0 }, o || {}));
  // paysage défilant (bouclable en x) : ciel dégradé, sprites de nuages, colline olive, rangée d'arbres, champ
  function paysage() {
    const t = cv(1024, 256, (c, w, h) => {
      const r = rng(7), sk = c.createLinearGradient(0, 0, 0, h * 0.56); sk.addColorStop(0, '#3f86d6'); sk.addColorStop(0.6, '#8fc0ee'); sk.addColorStop(1, '#c9e2f4'); c.fillStyle = sk; c.fillRect(0, 0, w, h);
      for (let i = 0; i < 9; i++) { const x = (i / 9) * w + r() * 60, y = 20 + r() * 60; for (let k = 0; k < 7; k++) { const rg = c.createRadialGradient(x + k * 14 - 40, y + (r() - 0.5) * 8, 2, x + k * 14 - 40, y, 26 + r() * 14); rg.addColorStop(0, 'rgba(255,255,255,.95)'); rg.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = rg; c.fillRect(x - 100, y - 50, 260, 100); } }
      // colline : bord haut ondulé (périodique)
      const hy = (x) => h * 0.50 - 18 * Math.sin(x / w * Math.PI * 2 * 1) - 9 * Math.sin(x / w * Math.PI * 2 * 3 + 1);
      const hg = c.createLinearGradient(0, h * 0.4, 0, h * 0.8); hg.addColorStop(0, '#a3a04a'); hg.addColorStop(1, '#6f7432'); c.fillStyle = hg; c.beginPath(); c.moveTo(0, h);
      for (let x = 0; x <= w; x += 8) c.lineTo(x, hy(x)); c.lineTo(w, h); c.fill();
      for (let i = 0; i < 260; i++) { const x = r() * w, y = hy(x) + 10 + r() * 12; c.fillStyle = `rgba(${150 + r() * 70 | 0},${170 + r() * 60 | 0},${110 + r() * 50 | 0},.9)`; c.beginPath(); c.arc(x, y, 3 + r() * 6, 0, 7); c.fill(); c.fillStyle = 'rgba(40,70,30,.6)'; c.fillRect(x - 1, y + 2, 2, 8); }
      const fg = c.createLinearGradient(0, h * 0.62, 0, h); fg.addColorStop(0, '#70772f'); fg.addColorStop(1, '#4e5a24'); c.fillStyle = fg; c.fillRect(0, h * 0.64, w, h);
      for (let i = 0; i < 700; i++) { c.fillStyle = `rgba(${r() > .5 ? '200,200,120' : '30,50,20'},${r() * 0.18})`; c.fillRect(r() * w, h * 0.64 + r() * h * 0.36, 8 + r() * 40, 1 + r() * 2); }
      c.fillStyle = '#585d5f'; c.fillRect(0, h * 0.60, w, 5); c.fillStyle = '#9aa0a0'; c.fillRect(0, h * 0.60, w, 1.5); // glissière
    }, { repeat: true });
    return t;
  }
  function boisTex() { return cv(128, 128, (c, w, h) => { const r = rng(4); const gr = c.createLinearGradient(0, 0, w, 0); gr.addColorStop(0, '#5a2a14'); gr.addColorStop(0.5, '#8a4a22'); gr.addColorStop(1, '#4e2410'); c.fillStyle = gr; c.fillRect(0, 0, w, h); for (let i = 0; i < 60; i++) { c.strokeStyle = `rgba(30,10,0,${r() * 0.4})`; c.beginPath(); const y = r() * h; c.moveTo(0, y); c.lineTo(w, y + (r() - 0.5) * 10); c.stroke(); } }); }
  function cuirTex() { return cv(128, 128, (c, w, h) => { c.fillStyle = '#d6bd96'; c.fillRect(0, 0, w, h); const gr = c.createLinearGradient(0, 0, w, h); gr.addColorStop(0, 'rgba(255,240,210,.35)'); gr.addColorStop(1, 'rgba(90,60,30,.35)'); c.fillStyle = gr; c.fillRect(0, 0, w, h); grainer(c, w, h, 900, 0.1, 5); c.strokeStyle = 'rgba(120,90,55,.5)'; c.lineWidth = 2; c.strokeRect(6, 6, w - 12, h - 12); }); }

  g.DecorVoiture = { construire(P) {
    const scene = new T.Scene(); scene.background = new T.Color(0x7fb2e6);
    const add = (m, x, y, z, rx, ry, rz) => { m.position.set(x, y, z); if (rx) m.rotation.x = rx; if (ry) m.rotation.y = ry; if (rz) m.rotation.z = rz; scene.add(m); return m; };
    const box = (w, h, d, mat, x, y, z, rx, ry, rz) => add(new T.Mesh(new T.BoxGeometry(w, h, d), mat), x, y, z, rx, ry, rz);
    // paysage derrière la vitre lointaine
    const pay = paysage(); pay.repeat.set(0.6, 1);
    const ciel = add(new T.Mesh(new T.PlaneGeometry(26, 6.5), new T.MeshBasicMaterial({ map: pay, color: 0xffffff })), 2, 2.1, -8); 
    // portière lointaine : bas de porte, accoudoir, bois
    const gris = phong(0x3a3b3e), bois = phong(0xffffff, { map: boisTex() }), beige = phong(0xffffff, { map: cuirTex() }), sombre = phong(0x1d1e21);
    box(3.0, 0.5, 0.12, gris, 0.5, 0.72, -0.78);                                // bas de porte (y 0.47..0.97)
    box(2.6, 0.04, 0.1, bois, 0.4, 0.95, -0.73); box(0.45, 0.07, 0.12, phong(0x8d3b25), 0.15, 0.82, -0.7); // listel bois, panneau
    box(2.9, 0.06, 0.1, phong(0x25272a), 0.5, 1.0, -0.78);                         // base de vitre
    box(3.2, 0.2, 0.2, phong(0xb8ac98), 0.5, 1.72, -0.55);                         // ciel de toit beige
    box(3.2, 0.1, 0.9, phong(0x6e6a62), 0.5, 1.82, -0.1);
    box(0.09, 0.78, 0.1, sombre, 1.18, 1.38, -0.78, 0, 0, -0.28);                   // montant A (incliné vers l'avant)
    box(0.12, 0.8, 0.12, sombre, -0.78, 1.38, -0.78);                               // montant B
    box(2.2, 0.06, 0.08, sombre, 0.15, 1.69, -0.78);                                // haut de vitre
    // pare-brise : sombre, on ne voit que le coin droit
    box(0.06, 1.1, 1.8, phong(0x15222f), 1.85, 1.3, 0.1, 0, 0, -0.35);
    // tableau de bord : haut gris foncé, façade, console
    box(0.9, 0.12, 1.7, phong(0x2a2b2e), 1.25, 1.02, 0.0);
    box(0.7, 0.42, 1.7, phong(0x303134), 1.45, 0.77, 0.0);
    box(0.5, 0.03, 0.5, phong(0xc9bca3), 1.0, 0.74, 0.35);                          // console beige
    // volant : jante bois (tore) + moyeu + colonne, incliné ; le conducteur est à x=0, il tient le volant à x~0.62
    const vol = new T.Mesh(new T.TorusGeometry(0.19, 0.024, 6, 14), phong(0xffffff, { map: boisTex() })); add(vol, 0.62, 0.95, 0.0, 0, Math.PI / 2 - 0.42, 0);
    box(0.06, 0.09, 0.09, sombre, 0.67, 0.93, 0.0, 0, 0, -0.35);
    box(0.5, 0.05, 0.05, sombre, 0.88, 0.85, 0, 0, 0, -0.35);
    // siège conducteur : assise, dossier incliné, appui-tête (beige, coutures peintes)
    box(0.55, 0.14, 0.52, beige, 0.04, 0.4, 0.0); box(0.14, 0.78, 0.5, beige, -0.26, 0.82, 0.0, 0, 0, 0.14); box(0.16, 0.28, 0.32, beige, -0.34, 1.46, 0.0, 0, 0, 0.12);
    box(0.1, 0.62, 0.5, phong(0xbfa982), -0.24, 0.8, 0.0, 0, 0, 0.14);
    // plancher + siège passager au premier plan (flou d'avant-plan) : tapis sombre
    box(3.4, 0.04, 1.9, phong(0x4b4136), 0.5, 0.02, 0.0);
    // intérieur proche : on laisse la portière proche absente (caméra dans l'habitacle)
    // lumière « jour » : hémisphérique ciel/sol + soleil dur de face
    LookPS3.eclairage(scene, Object.assign({}, P.lumiere, { ciel: 0xf4f6ff, sol: 0x8d7a5c, hemi: 1.05, cle: 0.75, clePos: [-1.5, 3, 3], cleCoul: 0xfff0d8, cible: [0, 1, 0] }));
    return { scene, rigOpts: { bassinY: 0.5, tableY: -1, mains: { G: [0.075, 0.66, 0.52], D: [-0.11, 0.69, 0.5] }, poleBase: { G: [0.9, -0.3, -0.4], D: [-0.5, -0.5, -0.5] } },
      placer(rig) { rig.groupe.position.set(0.04, 0.0, 0.0); rig.groupe.rotation.y = Math.PI / 2; rig.groupe.position.y = 0.0; },
      update(t) { pay.offset.x = -(t * 0.18) % 1; } };
  } };
})(window);
