// Page « haut / bas » : en haut (moitié haute de l'écran) trois bustes en super-résolution côte à côte, en bas un décor 3D de supermarché (caisse, tapis, légumes, portique laser) pour capter l'attention.
(function () {
  const W = 1080, HB = 960, cl = (x) => Math.max(0, Math.min(1, x)), sm = (a, b, x) => { const t = cl((x - a) / (b - a)); return t * t * (3 - 2 * t); };
  const rng = (s) => () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
  const cv = (w, h, f) => { const c = document.createElement('canvas'); c.width = w; c.height = h; f(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.encoding = THREE.sRGBEncoding; t.anisotropy = 8; return t; };
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); renderer.setSize(W, HB); renderer.setPixelRatio(1);
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; renderer.outputEncoding = THREE.sRGBEncoding; renderer.toneMapping = THREE.LinearToneMapping; renderer.toneMappingExposure = 0.9;
  document.getElementById('gl').appendChild(renderer.domElement);
  const scene = new THREE.Scene(); scene.background = new THREE.Color(0x0a1a22); scene.fog = new THREE.Fog(0x0a1a22, 16, 40);
  const cam = new THREE.PerspectiveCamera(40, W / HB, 0.1, 100);
  const M = (c, o) => new THREE.MeshStandardMaterial(Object.assign({ color: c, roughness: 0.45, metalness: 0.0 }, o || {}));
  // ---------- sol, tapis, caisse ----------
  const sol = new THREE.Mesh(new THREE.PlaneGeometry(60, 40), new THREE.MeshStandardMaterial({ map: cv(512, 512, (c, w, h) => { c.fillStyle = '#0d2128'; c.fillRect(0, 0, w, h); c.strokeStyle = '#ffffff22'; c.lineWidth = 4; for (let i = 0; i <= 4; i++) { c.beginPath(); c.moveTo(i * w / 4, 0); c.lineTo(i * w / 4, h); c.moveTo(0, i * h / 4); c.lineTo(w, i * h / 4); c.stroke(); } }), roughness: 0.7, metalness: 0.0 }));
  sol.material.map.wrapS = sol.material.map.wrapT = THREE.RepeatWrapping; sol.material.map.repeat.set(14, 10); sol.rotation.x = -Math.PI / 2; sol.receiveShadow = true; scene.add(sol);
  const beltTex = cv(256, 64, (c, w, h) => { c.fillStyle = '#20272c'; c.fillRect(0, 0, w, h); c.fillStyle = '#313b42'; for (let i = 0; i < 8; i++) c.fillRect(i * 32, 0, 14, h); }); beltTex.wrapS = beltTex.wrapT = THREE.RepeatWrapping; beltTex.repeat.set(14, 1);
  const belt = new THREE.Mesh(new THREE.BoxGeometry(18, 0.35, 3.0), [M(0x1c2226), M(0x1c2226), new THREE.MeshStandardMaterial({ map: beltTex, roughness: 0.6 }), M(0x1c2226), M(0x1c2226), M(0x1c2226)]); belt.position.set(0, 0.8, 0); belt.castShadow = belt.receiveShadow = true; scene.add(belt);
  for (const z of [-1.62, 1.62]) { const r = new THREE.Mesh(new THREE.BoxGeometry(18, 0.5, 0.18), M(0xb8c6cf, { metalness: 0.9, roughness: 0.25 })); r.position.set(0, 0.9, z); r.castShadow = true; scene.add(r); }
  const pied = new THREE.Mesh(new THREE.BoxGeometry(17.4, 0.7, 2.6), M(0x0f1519)); pied.position.set(0, 0.35, 0); scene.add(pied);
  // ---------- portique laser ----------
  const portique = new THREE.Group(); scene.add(portique);
  for (const z of [-1.9, 1.9]) { const p = new THREE.Mesh(new THREE.BoxGeometry(0.28, 2.8, 0.28), M(0x2b3a44, { metalness: 0.7, roughness: 0.3 })); p.position.set(0, 2.0, z); p.castShadow = true; portique.add(p); const l = new THREE.Mesh(new THREE.BoxGeometry(0.1, 2.6, 0.1), new THREE.MeshBasicMaterial({ color: 0x35c6ff })); l.position.set(0.17, 2.0, z); portique.add(l); }
  const barre = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.3, 4.1), M(0x2b3a44, { metalness: 0.7, roughness: 0.3 })); barre.position.set(0, 3.5, 0); portique.add(barre);
  const bandeau = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.14, 3.9), new THREE.MeshBasicMaterial({ color: 0x35c6ff })); bandeau.position.set(0.2, 3.5, 0); portique.add(bandeau);
  const laser = new THREE.Mesh(new THREE.PlaneGeometry(3.7, 0.07), new THREE.MeshBasicMaterial({ color: 0xff2a3a, side: THREE.DoubleSide, transparent: true, opacity: 0.95 })); laser.rotation.y = Math.PI / 2; portique.add(laser);
  const nappe = new THREE.Mesh(new THREE.PlaneGeometry(3.7, 3.0), new THREE.MeshBasicMaterial({ color: 0xff2a3a, side: THREE.DoubleSide, transparent: true, opacity: 0.10, depthWrite: false })); nappe.rotation.y = Math.PI / 2; portique.add(nappe);
  const anneau = new THREE.Mesh(new THREE.TorusGeometry(2.2, 0.06, 12, 64), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.6 })); anneau.rotation.x = Math.PI / 2; anneau.position.set(0, 0.62, 0); scene.add(anneau);
  // ---------- rayons de produits au fond (instanciés), néons ----------
  const R = rng(5); const NB = 3 * 5 * 16, boites = new THREE.InstancedMesh(new THREE.BoxGeometry(0.8, 0.9, 0.7), M(0xffffff, { roughness: 0.5 }), NB), tmp = new THREE.Object3D(), col = new THREE.Color(); let n = 0;
  for (let e = 0; e < 3; e++) for (let r = 0; r < 5; r++) for (let c = 0; c < 16; c++) { tmp.position.set(-12 + c * 1.6 + R() * 0.2, 1.1 + r * 1.35, -6.5 - e * 3.2); tmp.scale.set(1, 0.7 + R() * 0.5, 1); tmp.rotation.y = (R() - 0.5) * 0.2; tmp.updateMatrix(); boites.setMatrixAt(n, tmp.matrix); col.setHSL(R(), 0.7 + R() * 0.2, 0.38 + R() * 0.12); boites.setColorAt(n, col); n++; }
  boites.instanceColor.needsUpdate = true; scene.add(boites);
  for (let r = 0; r < 5; r++) { const pl = new THREE.Mesh(new THREE.BoxGeometry(30, 0.1, 1.0), M(0xcfd8dc, { metalness: 0.6, roughness: 0.3 })); pl.position.set(0, 0.62 + r * 1.35, -6.5); scene.add(pl); }
  const neons = []; for (let i = 0; i < 5; i++) { const nm = new THREE.Mesh(new THREE.BoxGeometry(5, 0.12, 0.3), new THREE.MeshBasicMaterial({ color: 0xe8fbff })); nm.position.set(-10 + i * 5, 8, -2 + (i % 2) * 2); scene.add(nm); neons.push(nm); }
  // ---------- légumes et produits ----------
  const vert = M(0x43a047), G = (m, x, y, z) => { m.position.set(x || 0, y || 0, z || 0); m.castShadow = true; return m; };
  const sph = (r, mat, sx, sy, sz) => { const m = new THREE.Mesh(new THREE.SphereGeometry(r, 28, 20), mat); m.scale.set(sx || 1, sy || 1, sz || 1); return m; };
  const FAB = {
    tomate: () => { const g = new THREE.Group(); g.add(G(sph(0.42, M(0xe53935, { roughness: 0.25 })), 0, 0.42, 0)); const c = new THREE.Mesh(new THREE.ConeGeometry(0.2, 0.12, 6), vert); g.add(G(c, 0, 0.84, 0)); return g; },
    carotte: () => { const g = new THREE.Group(); const c = new THREE.Mesh(new THREE.ConeGeometry(0.2, 1.2, 20), M(0xf28c28)); c.rotation.z = Math.PI / 2; g.add(G(c, 0, 0.3, 0)); for (let i = 0; i < 3; i++) { const f = new THREE.Mesh(new THREE.ConeGeometry(0.07, 0.4, 8), vert); f.rotation.z = -Math.PI / 2 + (i - 1) * 0.35; g.add(G(f, 0.75, 0.3 + (i - 1) * 0.05, (i - 1) * 0.08)); } return g; },
    brocoli: () => { const g = new THREE.Group(); g.add(G(new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.17, 0.5, 14), M(0x9ccc65)), 0, 0.25, 0)); for (const [x, y, z, r] of [[0, 0.75, 0, 0.3], [0.25, 0.6, 0.05, 0.24], [-0.25, 0.6, -0.05, 0.24], [0.05, 0.62, 0.25, 0.22], [-0.05, 0.62, -0.25, 0.22]]) g.add(G(sph(r, M(0x2e7d32, { roughness: 0.7 })), x, y, z)); return g; },
    aubergine: () => { const g = new THREE.Group(); g.add(G(sph(0.36, M(0x6a2c91, { roughness: 0.2 }), 1, 1, 2), 0, 0.4, 0)); g.add(G(new THREE.Mesh(new THREE.ConeGeometry(0.2, 0.2, 8), vert), 0, 0.4, 0.78)).rotation.x = Math.PI / 2; return g; },
    mais: () => { const g = new THREE.Group(); const c = new THREE.Mesh(new THREE.CapsuleGeometry(0.22, 0.8, 8, 16), M(0xfdd835, { roughness: 0.35 })); c.rotation.z = Math.PI / 2; g.add(G(c, 0, 0.3, 0)); for (const s of [-1, 1]) { const f = new THREE.Mesh(new THREE.ConeGeometry(0.2, 0.6, 8), vert); f.rotation.z = s * Math.PI / 2; g.add(G(f, s * 0.55, 0.3, 0)); } return g; },
    pomme: () => { const g = new THREE.Group(); g.add(G(sph(0.38, M(0xd32f2f, { roughness: 0.2 })), 0, 0.38, 0)); g.add(G(new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 0.16, 6), M(0x6d4c41)), 0, 0.8, 0)); return g; },
    salade: () => { const g = new THREE.Group(); g.add(G(sph(0.46, M(0x7cb342, { roughness: 0.6 }), 1, 0.9, 1), 0, 0.42, 0)); g.add(G(sph(0.34, M(0xc5e1a5, { roughness: 0.6 }), 1, 0.9, 1), 0, 0.5, 0)); return g; },
    poivron: () => { const g = new THREE.Group(); g.add(G(sph(0.4, M(0xfbc02d, { roughness: 0.2 }), 1, 1.05, 1), 0, 0.42, 0)); g.add(G(new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.07, 0.2, 8), vert), 0, 0.88, 0)); return g; },
    sac: () => { const g = new THREE.Group(); g.add(G(new THREE.Mesh(new THREE.BoxGeometry(0.8, 0.95, 0.5), M(0xd7b98a, { roughness: 0.8 })), 0, 0.48, 0)); const h = new THREE.Mesh(new THREE.TorusGeometry(0.22, 0.03, 8, 20, Math.PI), M(0xa9875a)); g.add(G(h, 0, 0.95, 0)); g.add(G(sph(0.2, M(0x4caf50)), -0.15, 1.0, 0)); g.add(G(sph(0.16, M(0xe53935)), 0.15, 0.98, 0)); return g; },
    lait: () => { const g = new THREE.Group(); g.add(G(new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.9, 0.5), M(0xf5f7fa, { roughness: 0.3 })), 0, 0.45, 0)); g.add(G(new THREE.Mesh(new THREE.BoxGeometry(0.52, 0.3, 0.52), M(0x29b6f6)), 0, 0.5, 0)); g.add(G(new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.1, 0.12, 12), M(0x1565c0)), 0, 0.96, 0)); return g; }
  };
  const TYPES = ['tomate', 'carotte', 'brocoli', 'aubergine', 'mais', 'pomme', 'salade', 'poivron', 'sac', 'lait'], items = [];
  const heros = ['tomate', 'carotte', 'brocoli', 'aubergine', 'pomme'].map((n, i) => { const g = FAB[n](); g.scale.setScalar(2.3); g.userData = { x: -6 + i * 3, ph: i * 1.3 }; scene.add(g); return g; });
  for (let i = 0; i < 18; i++) { const g = FAB[TYPES[i % TYPES.length]](); g.scale.setScalar(0.95 + (i % 3) * 0.12); scene.add(g); items.push(g); }
  // étincelles autour du portique
  const NP = 120, pg = new THREE.BufferGeometry(), pp = new Float32Array(NP * 3), RS = rng(9), seeds = []; for (let i = 0; i < NP; i++) seeds.push([RS(), RS(), RS(), RS()]);
  pg.setAttribute('position', new THREE.BufferAttribute(pp, 3)); const pts = new THREE.Points(pg, new THREE.PointsMaterial({ color: 0xfff2a8, size: 0.14, transparent: true, opacity: 0.9, depthWrite: false, blending: THREE.AdditiveBlending })); scene.add(pts);
  // lumières
  scene.add(new THREE.HemisphereLight(0x9fd0ff, 0x10181c, 0.35));
  const cle = new THREE.DirectionalLight(0xfff1de, 1.6); cle.position.set(-5, 11, 9); cle.castShadow = true; cle.shadow.mapSize.set(2048, 2048); Object.assign(cle.shadow.camera, { left: -12, right: 12, top: 8, bottom: -6, near: 1, far: 40 }); scene.add(cle);
  const accent = new THREE.PointLight(0xffffff, 2.5, 14); accent.position.set(0, 4.5, 2.4); scene.add(accent);
  const accent2 = new THREE.PointLight(0xffffff, 1.5, 12); accent2.position.set(-4, 3, -2); scene.add(accent2);

  const L = window.SPEC, COUL = window.COUL, ORD = window.ORD;
  window.maj = function (t) {
    // --- haut : lumière du locuteur ---
    let wmax = 0, coul = new THREE.Color(0xffffff), tot = 0;
    for (const k of ORD) { let w = 0; for (const l of L) if (l.qui === k) w = Math.max(w, cl((t - (l.t0 - 0.08)) / 0.15) * cl((l.t0 + l.d + 0.30 - t) / 0.25));
      document.getElementById('v-' + k).style.opacity = window.SOMBRE * (1 - w); document.getElementById('im-' + k).style.transform = 'scale(' + (1 + 0.012 * w) + ')';
      if (w > 0) { coul.lerp(new THREE.Color(COUL[k]), w / (tot + w)); tot += w; } wmax = Math.max(wmax, w); }
    // --- bas : 3D ---
    const v = 1.7, T = 18;
    items.forEach((g, i) => { const x = ((i * (T / items.length) + t * v) % T) - T / 2, z = [-0.75, 0, 0.75][i % 3], near = Math.exp(-x * x * 1.6);
      g.position.set(x, 0.98 + 0.04 * Math.sin(t * 3 + i), z); g.rotation.y = t * 0.9 + i * 1.3; g.rotation.z = 0.12 * Math.sin(t * 2 + i); g.scale.setScalar((0.95 + (i % 3) * 0.12) * (1 + 0.18 * near)); });
    heros.forEach((g, i) => { const u = g.userData; g.position.set(u.x + 0.25 * Math.sin(t * 0.8 + u.ph), 0.9 + 0.45 * Math.sin(t * 1.6 + u.ph), 6.5); g.rotation.y = t * 1.1 + u.ph; g.rotation.x = 0.25 * Math.sin(t * 0.9 + u.ph); });
    beltTex.offset.x = (t * v / 18 * 14) % 1;
    laser.position.set(0, 2.0 + 1.1 * Math.sin(t * 3.2), 0); nappe.position.set(0, 2.0, 0);
    anneau.scale.setScalar(1 + 0.08 * Math.sin(t * 4) + 0.25 * wmax); anneau.material.color.copy(coul); anneau.material.opacity = 0.25 + 0.5 * wmax;
    accent.color.copy(coul); accent.intensity = 2 + 7 * wmax; accent2.color.copy(coul).lerp(new THREE.Color(0x35c6ff), 0.5);
    neons.forEach((nm, i) => { nm.material.color.setScalar(0.85 + 0.15 * Math.sin(t * 3 + i * 1.7)); });
    for (let i = 0; i < NP; i++) { const [a, b, c, d] = seeds[i], ph = (t * (0.5 + d * 0.8) + a) % 1; pp[i * 3] = Math.sin(b * 6.28 + t * 0.6) * (0.4 + c * 1.4) * (0.6 + ph); pp[i * 3 + 1] = 1.1 + ph * 3.4; pp[i * 3 + 2] = Math.cos(b * 6.28 + t * 0.6) * (0.4 + c * 1.6) * (0.6 + ph); }
    pg.attributes.position.needsUpdate = true; pts.material.color.copy(coul).lerp(new THREE.Color(0xfff2a8), 0.5);
    // caméra : balancement lent, vue légèrement en hauteur ; le sujet (tapis, portique) se projette dans la moitié haute du bas de l'écran (y 960 → 1480)
    cam.position.set(3.4 * Math.sin(t * 0.33), 6.2 + 0.35 * Math.sin(t * 0.5), 19 + 0.4 * Math.sin(t * 0.27)); cam.lookAt(0, -1.6, 0);
    renderer.render(scene, cam);
  };
})();
