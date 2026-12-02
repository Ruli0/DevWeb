// decor-bureau-ps3.js : bureau vitré, skyline pixélisée floue (texture canvas 64x128 agrandie), bureau blanc au premier plan, plantes sprite.
// Repère : personnage à l'origine, assis derrière le bureau, regarde +z (caméra). La baie vitrée est derrière (z = -2.6).
(function (g) {
  const T = THREE, { cv, rng, grainer } = LookPS3;
  const phong = (c, o) => new T.MeshPhongMaterial(Object.assign({ color: c, specular: 0x000000, shininess: 0 }, o || {}));
  function skyline() { return cv(64, 128, (c, w, h) => { const r = rng(14), sg = c.createLinearGradient(0, 0, 0, h); sg.addColorStop(0, '#a7c4e6'); sg.addColorStop(0.5, '#cfdff2'); sg.addColorStop(1, '#e7edf6'); c.fillStyle = sg; c.fillRect(0, 0, w, h);
    const cols = [['#c0cfe6', 20, 52], ['#a3b4d4', 28, 62], ['#8a9ac0', 32, 70], ['#7686ad', 40, 70]];
    cols.forEach(([col, hmin, hmax], k) => { for (let x = -4; x < w;) { const bw = 6 + (r() * 12 | 0), bh = hmin + (r() * (hmax - hmin)) | 0, y0 = h - bh - k * 4; c.fillStyle = col; c.fillRect(x, y0, bw, h); c.fillStyle = 'rgba(255,255,255,.22)'; c.fillRect(x, y0, 2, h);
      c.fillStyle = 'rgba(60,70,110,.28)'; for (let y = y0 + 3; y < h; y += 3) c.fillRect(x + 1, y, bw - 2, 1); if (r() > 0.6) { c.fillStyle = col; c.fillRect(x + bw / 2, y0 - 6, 1, 6); } x += bw + (r() * 2 | 0); } }); }); }
  function solTex() { return cv(128, 128, (c, w, h) => { c.fillStyle = '#8f9498'; c.fillRect(0, 0, w, h); c.strokeStyle = 'rgba(40,45,50,.45)'; c.lineWidth = 2; c.strokeRect(0, 0, w, h); grainer(c, w, h, 700, 0.09, 6); }, { repeat: true }); }
  function plante() { return cv(128, 256, (c, w, h) => { const r = rng(5); c.clearRect(0, 0, w, h); c.fillStyle = '#4a3322'; c.fillRect(w * 0.47, h * 0.45, 8, h * 0.55);
    for (let i = 0; i < 90; i++) { const x = w * 0.5 + (r() - 0.5) * 100, y = h * 0.1 + r() * h * 0.5; c.fillStyle = `rgb(${30 + r() * 40 | 0},${90 + r() * 70 | 0},${30 + r() * 30 | 0})`; c.beginPath(); c.ellipse(x, y, 10 + r() * 6, 5 + r() * 3, r() * 3, 0, 7); c.fill(); } c.fillStyle = '#6a6e78'; c.fillRect(w * 0.3, h * 0.9, w * 0.4, h * 0.1); }); }

  g.DecorBureauPS3 = { construire(P) {
    const scene = new T.Scene(); scene.background = new T.Color(0xbcd0e8);
    const add = (m, x, y, z) => { m.position.set(x, y, z); scene.add(m); return m; };
    const box = (w, h, d, mat, x, y, z) => add(new T.Mesh(new T.BoxGeometry(w, h, d), mat), x, y, z);
    const sk = skyline(); const vil = add(new T.Mesh(new T.PlaneGeometry(7.2, 4.4), new T.MeshBasicMaterial({ map: sk })), 0, 2.2, -3.0);
    const alu = phong(0x4d5258), ST = solTex(); ST.repeat.set(7, 6);
    const sol = add(new T.Mesh(new T.PlaneGeometry(10, 8), phong(0xffffff, { map: ST })), 0, 0, -0.5); sol.rotation.x = -Math.PI / 2;
    box(10, 0.2, 8, phong(0xe6e8ea), 0, 3.0, -0.5);
    for (const x of [-3.2, -1.55, 1.55, 3.2]) box(0.2, 3.6, 0.2, alu, x, 1.8, -2.6);                 // montants
    box(10, 0.18, 0.2, alu, 0, 3.1, -2.6); box(10, 0.18, 0.2, alu, 0, 0.1, -2.6);
    box(0.4, 3.6, 5.0, phong(0xd8dadd), -3.9, 1.8, 0.0); box(0.4, 3.6, 5.0, phong(0xd8dadd), 3.9, 1.8, 0.0);
    // bureau blanc au premier plan
    box(5.0, 0.06, 1.0, phong(0xf2f1ee), 0, 0.74, 0.8); box(5.0, 0.72, 0.05, phong(0xd4d3cf), 0, 0.37, 1.28);
    const pt = plante(); for (const [x, s] of [[-1.85, 2.0], [2.15, 1.7]]) { const m = new T.Sprite(new T.SpriteMaterial({ map: pt })); m.center.set(0.5, 0); m.scale.set(s * 0.5, s, 1); m.position.set(x, 0, -1.6); scene.add(m); }
    // fauteuil derrière le personnage : dossier sombre
    box(0.7, 0.9, 0.12, phong(0x2a2b30), 0, 1.0, -0.38);
    LookPS3.eclairage(scene, Object.assign({}, P.lumiere, { ciel: 0xe8f0ff, sol: 0x8a8f98, hemi: 1.1, cle: 0.7, clePos: [1.2, 2.6, 3.0], cleCoul: 0xfff6ea, cible: [0, 1.2, 0] }));
    return { scene, rigOpts: { bassinY: 0.5, tableY: 0.76 }, placer(rig) { rig.groupe.position.set(0, 0, 0); rig.groupe.rotation.y = 0; }, update() {} };
  } };
})(window);
