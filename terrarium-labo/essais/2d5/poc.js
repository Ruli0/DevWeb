// Preuve de concept : personnages 2D DÉCOUPÉS (fond retiré) posés comme des « cartons » dans un décor 3D, caméra qui bouge.
(function () {
  const Q = new URLSearchParams(location.search), W = +(Q.get('w') || 540), H = +(Q.get('h') || 960), DEC = Q.get('decor') || 'bureau';
  const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true }); renderer.setPixelRatio(1); renderer.setSize(W, H);
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; document.body.appendChild(renderer.domElement);
  const dec = (DEC === 'tapis' ? RENDU.decorTapisRouge : RENDU.decorBureau).construire(renderer, { reflet: false });
  if (dec.A) dec.A.group.visible = false; if (dec.B) dec.B.group.visible = false;
  const post = new RENDU.Post(renderer, W, H, Object.assign({}, RENDU.PRESETS.apercu));
  const cam = new THREE.PerspectiveCamera(35, W / H, 0.1, 400);
  const META = JSON.parse(Q.get('meta')), tl = new THREE.TextureLoader(), persos = [];
  const X = { michael: -0.95, onyx: 0.0, lewis: 0.95 }, HAUT = 1.15, Z = 0.2;
  let restant = 3;
  for (const n of ['michael', 'onyx', 'lewis']) {
    tl.load('decoupe/' + n + '_crop.png', (tex) => {
      tex.encoding = THREE.sRGBEncoding; tex.anisotropy = 8; const m = META[n], w = HAUT * m.w / m.h;
      const mat = new THREE.MeshBasicMaterial({ map: tex, transparent: true, alphaTest: 0.35, side: THREE.DoubleSide });
      const p = new THREE.Mesh(new THREE.PlaneGeometry(w, HAUT), mat); p.position.set(X[n], 0.78 + HAUT / 2 - 0.02, Z); p.castShadow = false; dec.scene.add(p); persos.push(p);
      if (--restant === 0) window.pret = true;
    });
  }
  // bureau (plateau clair) devant les cartons, qui masque le bord bas des découpes
  const bureau = new THREE.Mesh(new THREE.BoxGeometry(3.4, 0.06, 0.9), new THREE.MeshStandardMaterial({ color: 0xe6e3dc, roughness: 0.3 })); bureau.position.set(0, 0.76, Z + 0.45); dec.scene.add(bureau);
  const pied = new THREE.Mesh(new THREE.BoxGeometry(3.3, 0.74, 0.8), new THREE.MeshStandardMaterial({ color: 0x20242b, roughness: 0.6 })); pied.position.set(0, 0.37, Z + 0.45); dec.scene.add(pied);
  window.dessiner = function (t, plan) {
    const p = RENDU.Cine.sequence([plan]).at(t); RENDU.Cine.appliquer(cam, p); dec.update(t, {}, p); post.render(dec.scene, cam, t, p.dof); return p;
  };
  window.PLANS = {
    travelling: { d: 4, de: { pos: [-1.6, 1.45, 4.4], cible: [0, 1.25, 0.2], fov: 34 }, vers: { pos: [1.6, 1.5, 3.9], cible: [0, 1.25, 0.2], fov: 34 }, ease: 'inOut', handheld: 0.5 },
    plongee: { d: 4, de: { pos: [0, 3.1, 3.3], cible: [0, 1.05, 0.2], fov: 36 }, vers: { pos: [1.0, 2.9, 2.8], cible: [0, 1.1, 0.2], fov: 36 }, ease: 'inOut', handheld: 0.3 },
    contre: { d: 4, de: { pos: [-0.8, 0.55, 3.4], cible: [0, 1.45, 0.2], fov: 38 }, vers: { pos: [0.8, 0.5, 3.0], cible: [0, 1.5, 0.2], fov: 38 }, ease: 'inOut', handheld: 0.3 }
  };
})();
