// lowpoly2 : décor « plage au coucher du soleil » plus riche (ciel peint, mer à reflets, sable, comptoir en bois planches + vernis, palmiers sculptés,
// parasols, guirlandes, tiki, bouteilles, accessoires). Textures 256-1024 px bilinéaires, éclairage par sommet.
(function () {
  const { Q, clamp, rng, canvas, tex, rgb, mix, mat, mesh, plane } = LP;
  const sky = {};
  const grad = (g, x0, y0, x1, y1, stops) => { const r = g.createLinearGradient(x0, y0, x1, y1); stops.forEach(([o, c]) => r.addColorStop(o, c)); return r; };
  const SUNX = 12;   // décalage latéral du soleil (m, plan à 300 m)
  function skyTex() {   // plan 300 m x 100 m, horizon en bas ; 5,12 px/m
    const c = canvas(1536, 512), g = c.getContext('2d'), r = rng(7), pm = 5.12;
    g.fillStyle = grad(g, 0, 512, 0, 0, [[0, '#ffe6a0'], [0.08, '#ffc070'], [0.22, '#ff8a58'], [0.40, '#f0587a'], [0.62, '#b0408c'], [0.82, '#5e2a86'], [1, '#2a1660']]); g.fillRect(0, 0, 1536, 512);
    g.filter = 'blur(4px)'; for (let i = 0; i < 34; i++) { const t = 0.12 + r() * 0.7, y = 512 - t * 512, x = r() * 1536, w = 60 + r() * 260, h = 3 + r() * 11; g.fillStyle = `rgba(${70 + t * 60 | 0},${24 + t * 20 | 0},${96 + t * 30 | 0},0.55)`; g.beginPath(); g.ellipse(x, y, w, h, 0, 0, 7); g.fill(); g.fillStyle = `rgba(255,${160 + (1 - t) * 70 | 0},${110 + (1 - t) * 50 | 0},0.6)`; g.beginPath(); g.ellipse(x + 10, y + h * 0.85, w * 0.88, h * 0.3, 0, 0, 7); g.fill(); }
    g.filter = 'none'; const sx = 768 + SUNX * pm, sy = 512 - 14 * pm;
    const gl = g.createRadialGradient(sx, sy, 8, sx, sy, 330); gl.addColorStop(0, 'rgba(255,250,215,1)'); gl.addColorStop(0.12, 'rgba(255,238,170,0.9)'); gl.addColorStop(0.3, 'rgba(255,190,110,0.5)'); gl.addColorStop(1, 'rgba(255,140,90,0)'); g.fillStyle = gl; g.fillRect(0, 0, 1536, 512);
    g.fillStyle = '#fffbe6'; g.beginPath(); g.arc(sx, sy, 44, 0, 7); g.fill(); g.fillStyle = 'rgba(255,228,150,0.9)'; g.beginPath(); g.arc(sx, sy, 58, 0, 7); g.arc(sx, sy, 44, 0, 7, true); g.fill();
    return tex(c);
  }
  function seaTex() {   // plan vertical 300 m x 70 m, horizon en haut ; chemin de soleil
    const c = canvas(1024, 512), g = c.getContext('2d'), r = rng(11);
    g.fillStyle = grad(g, 0, 0, 0, 512, [[0, '#ffbe7a'], [0.06, '#f4846e'], [0.22, '#b4508a'], [0.5, '#6a3486'], [1, '#2c1a62']]); g.fillRect(0, 0, 1024, 512);
    const sx = 512 + SUNX / 300 * 1024; for (let y = 0; y < 512; y += 2) { const t = y / 512, w = 8 + t * 260 * (0.3 + t); const n = 3 + (t * 14) | 0; for (let i = 0; i < n; i++) { const x = sx + (r() - 0.5) * w * 2, l = 4 + r() * (10 + t * 60); g.fillStyle = r() < 0.6 ? `rgba(255,236,170,${0.5 + r() * 0.5})` : `rgba(255,170,100,${0.5})`; g.fillRect(x, y, l, 1 + t * 2.2); } }
    return tex(c, { mip: true });
  }
  function rippleTex(seed, light) { const c = canvas(512, 256), g = c.getContext('2d'), r = rng(seed); g.clearRect(0, 0, 512, 256); for (let i = 0; i < 260; i++) { const t = Math.pow(r(), 0.7), y = t * 256, w = 6 + r() * (14 + 50 * t), a = 0.35 + r() * 0.5; g.fillStyle = light ? `rgba(255,205,150,${a})` : `rgba(40,16,80,${a})`; g.fillRect(r() * 512, y, w, 1 + t * 2.4); } return tex(c, { repeat: true }); }
  function sandTex() { const c = canvas(512, 512), g = c.getContext('2d'), r = rng(12); g.fillStyle = grad(g, 0, 0, 0, 512, [[0, '#d99a78'], [1, '#f0b88a']]); g.fillRect(0, 0, 512, 512); for (let i = 0; i < 5000; i++) { g.fillStyle = r() < 0.5 ? 'rgba(255,214,160,0.5)' : 'rgba(150,90,80,0.4)'; g.fillRect(r() * 512, r() * 512, 1 + r() * 2, 1); } return tex(c, { repeat: true, mip: true }); }
  function woodTop() {   // plateau : planches (axe x), nœuds, vernis avec reflet du soleil
    const c = canvas(1024, 256), g = c.getContext('2d'), r = rng(4); const cols = [[120, 70, 44], [104, 60, 38], [132, 78, 48], [96, 54, 36]]; const nP = 5, ph = 256 / nP;
    for (let p = 0; p < nP; p++) { const col = cols[p % 4]; g.fillStyle = rgb(col); g.fillRect(0, p * ph, 1024, ph); for (let i = 0; i < 70; i++) { g.fillStyle = rgb(col, -22 + r() * 40, 0.35); g.fillRect(r() * 1024, p * ph + 2 + r() * (ph - 4), 40 + r() * 200, 1 + r() * 1.6); }
      for (let k = 0; k < 2; k++) { const kx = r() * 1024, ky = p * ph + ph * (0.3 + 0.4 * r()); g.strokeStyle = rgb(col, -40, 0.6); g.lineWidth = 1.4; for (let q = 1; q < 4; q++) { g.beginPath(); g.ellipse(kx, ky, 4 * q, 2 * q, 0, 0, 7); g.stroke(); } }
      g.fillStyle = 'rgba(20,8,6,0.8)'; g.fillRect(0, p * ph, 1024, 2); g.fillStyle = 'rgba(255,190,130,0.18)'; g.fillRect(0, p * ph + 2, 1024, 2); for (let j = 0; j < 3; j++) { g.fillStyle = 'rgba(20,8,6,0.7)'; g.fillRect(((r() * 5) | 0) * 200 + 60 * p % 200, p * ph, 2, ph); } }
    const gl = g.createLinearGradient(0, 0, 0, 256); gl.addColorStop(0, 'rgba(255,200,140,0.0)'); gl.addColorStop(0.55, 'rgba(255,170,110,0.30)'); gl.addColorStop(1, 'rgba(255,120,80,0.0)'); g.fillStyle = gl; g.fillRect(0, 0, 1024, 256);
    const sunx = 600, rg = g.createRadialGradient(sunx, 140, 4, sunx, 140, 220); rg.addColorStop(0, 'rgba(255,230,170,0.55)'); rg.addColorStop(1, 'rgba(255,170,110,0)'); g.fillStyle = rg; g.fillRect(0, 0, 1024, 256);
    return tex(c, { mip: true });
  }
  function woodFront() { const c = canvas(512, 256), g = c.getContext('2d'), r = rng(8); const cols = [[84, 48, 34], [70, 40, 30], [92, 54, 38], [62, 36, 28]];
    for (let x = 0, k = 0; x < 512; x += 32, k++) { const col = cols[k % 4]; g.fillStyle = rgb(col); g.fillRect(x, 0, 32, 256); for (let i = 0; i < 26; i++) { g.fillStyle = rgb(col, -16 + r() * 32, 0.4); g.fillRect(x + 2 + r() * 28, r() * 250, 1, 20 + r() * 90); } g.fillStyle = 'rgba(10,4,4,0.85)'; g.fillRect(x, 0, 2, 256); g.fillStyle = 'rgba(255,170,110,0.15)'; g.fillRect(x + 2, 0, 2, 256); }
    g.fillStyle = grad(g, 0, 0, 0, 256, [[0, 'rgba(255,150,90,0.30)'], [0.3, 'rgba(0,0,0,0)'], [1, 'rgba(10,4,20,0.55)']]); g.fillRect(0, 0, 512, 256);
    g.strokeStyle = 'rgba(210,170,110,0.8)'; g.lineWidth = 3; g.beginPath(); for (let x = 0; x <= 512; x += 8) g.lineTo(x, 70 + Math.sin(x * 0.05) * 3); g.stroke(); g.strokeStyle = 'rgba(120,80,50,0.9)'; g.lineWidth = 2; g.beginPath(); for (let x = 0; x <= 512; x += 8) g.lineTo(x, 74 + Math.sin(x * 0.05 + 1) * 3); g.stroke();   // corde
    return tex(c, { mip: true }); }
  function trunkTex() { const c = canvas(64, 256), g = c.getContext('2d'), r = rng(3); g.fillStyle = grad(g, 0, 0, 64, 0, [[0, '#3a2420'], [0.5, '#6a4636'], [1, '#2e1c1c']]); g.fillRect(0, 0, 64, 256); for (let y = 0; y < 256; y += 9) { g.fillStyle = 'rgba(20,10,10,0.6)'; g.fillRect(0, y, 64, 2); g.fillStyle = 'rgba(190,130,90,0.25)'; g.fillRect(0, y + 2, 64, 2); } for (let i = 0; i < 80; i++) { g.fillStyle = 'rgba(20,10,10,0.3)'; g.fillRect(r() * 64, r() * 256, 1, 8 + r() * 12); } return tex(c, { repeat: true, mip: true }); }
  function frondTex(seed) { const c = canvas(256, 48), g = c.getContext('2d'), r = rng(seed); g.clearRect(0, 0, 256, 48); g.strokeStyle = '#2c6050'; g.lineWidth = 3; g.beginPath(); g.moveTo(0, 24); g.lineTo(256, 24); g.stroke();
    for (let x = 6; x < 250; x += 5) { const len = 22 * (1 - x / 300) + 3; for (const s of [-1, 1]) { g.fillStyle = r() < 0.5 ? '#2a6a58' : '#357a62'; g.beginPath(); g.moveTo(x, 24); g.lineTo(x + 12, 24 + s * len); g.lineTo(x + 6, 24 + s * len * 0.85); g.lineTo(x - 3, 24); g.fill(); } }
    return tex(c, { mip: true }); }
  function bulbTex() { const c = canvas(32, 32), g = c.getContext('2d'); const rg = g.createRadialGradient(16, 16, 1, 16, 16, 15); rg.addColorStop(0, '#fffbe6'); rg.addColorStop(0.35, '#ffe08a'); rg.addColorStop(0.55, '#ffb050'); rg.addColorStop(0.62, 'rgba(255,150,60,0)'); g.fillStyle = rg; g.fillRect(0, 0, 32, 32); return tex(c); }
  function starTex() { const c = canvas(64, 64), g = c.getContext('2d'); g.fillStyle = '#fff'; g.beginPath(); for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4, rr = i % 2 ? 6 : 30; g.lineTo(32 + Math.cos(a) * rr, 32 + Math.sin(a) * rr); } g.closePath(); g.fill(); g.fillStyle = '#ffeeb0'; g.beginPath(); g.arc(32, 32, 7, 0, 7); g.fill(); return tex(c); }
  function parasolTex(c1, c2) { const cv = canvas(128, 16), g = cv.getContext('2d'); for (let i = 0; i < 8; i++) { g.fillStyle = rgb(i % 2 ? c1 : c2); g.fillRect(i * 16, 0, 16, 16); } g.fillStyle = grad(g, 0, 0, 0, 16, [[0, 'rgba(255,255,255,0.0)'], [1, 'rgba(0,0,0,0.25)']]); g.fillRect(0, 0, 128, 16); return tex(cv, { repeat: true }); }
  function glassTex() { const c = canvas(16, 16), g = c.getContext('2d'); g.fillStyle = '#ffd7c0'; g.fillRect(0, 0, 16, 16); return tex(c); }

  function build(scene) {
    const D = new THREE.Group(); scene.add(D); LP.TRIS = LP.TRIS;
    // ciel (300 x 100 m, horizon à la hauteur de caméra) + mer verticale + bande de sable
    const HZ = 0.62; plane(D, 300, 100, mat(skyTex(), null, { lit: 0 }), 0, HZ + 50, -300); sky.sun = { x: SUNX, y: HZ + 14, z: -300 };
    plane(D, 300, 70, mat(seaTex(), null, { lit: 0 }), 0, HZ - 35, -299.5);
    sky.rip = [rippleTex(21, false), rippleTex(22, true)].map((t, i) => { t.repeat.set(2 + i, 1); const m = mat(t, null, { lit: 0, alpha: 0.4 }); plane(D, 300, 38, m, 0, HZ - 19.5, -299.2 + i * 0.1); return m; });
    const sd = sandTex(); sd.repeat.set(8, 3); plane(D, 60, 7, mat(sd, null, { lit: 0.7 }), 0, -1.2, -5.5, -Math.PI / 2);
    plane(D, 60, 1.2, mat(null, [150, 92, 100], { lit: 0 }), 0, -1.19, -9.4, -Math.PI / 2);
    sky.foam = plane(D, 60, 0.32, mat(null, [255, 232, 224], { lit: 0 }), 0, -1.18, -10.1, -Math.PI / 2);
    plane(D, 60, 4, mat(null, [96, 52, 110], { lit: 0 }), 0, -1.185, -12.2, -Math.PI / 2);
    // palmiers sculptés
    sky.palms = [];
    const fm = [frondTex(1), frondTex(2), frondTex(3)].map(t => mat(t, null, { double: true, lit: 1, rim: 1.4, alpha: 0.4 })), trm = mat(trunkTex(), null, { lit: 1, rim: 1.2 });
    function palm(x, z, h, lean, seed, flip) {
      const G = new THREE.Group(); G.position.set(x, 0, z); if (flip) G.scale.x = -1; D.add(G); const r = rng(seed);
      const pts = []; const n = 9; for (let i = 0; i <= n; i++) { const u = i / n; pts.push([lean * u * u, -1.2 + (h + 1.2) * u]); }
      const pos = [], uv = [], idx = []; const nr = 8; for (let i = 0; i <= n; i++) { const rad = 0.16 - 0.07 * (i / n); for (let j = 0; j <= nr; j++) { const a = j / nr * Math.PI * 2; pos.push(pts[i][0] + Math.cos(a) * rad, pts[i][1], Math.sin(a) * rad); uv.push(j / nr, i / n * 3); } }
      for (let i = 0; i < n; i++) for (let j = 0; j < nr; j++) { const a = i * (nr + 1) + j, b = a + 1, c = a + nr + 1, d = c + 1; idx.push(a, b, c, b, d, c); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals(); mesh(G, g, trm, 0, 0, 0, 0, 0, 0, false);
      const crown = new THREE.Group(); crown.position.set(pts[n][0], pts[n][1], 0); G.add(crown);
      for (let k = 0; k < 12; k++) { const a = k / 12 * Math.PI * 2 + r() * 0.3, L = 1.1 + r() * 0.5, f = new THREE.Group(); f.rotation.y = a; crown.add(f); const segs = 5, pp = [], uu = [], ii = []; let ang = 0.55 + r() * 0.2, cx = 0, cy = 0; const wd = 0.22;
        for (let s = 0; s <= segs; s++) { const w = wd * (1 - s / segs * 0.6); pp.push(cx, cy, -w, cx, cy, w); uu.push(s / segs, 0, s / segs, 1); if (s < segs) { const sl = L / segs; cx += Math.cos(ang) * sl; cy += Math.sin(ang) * sl; ang -= 0.30 + r() * 0.12; } }
        for (let s = 0; s < segs; s++) { const a0 = s * 2; ii.push(a0, a0 + 1, a0 + 2, a0 + 1, a0 + 3, a0 + 2); }
        const gg = new THREE.BufferGeometry(); gg.setAttribute('position', new THREE.Float32BufferAttribute(pp, 3)); gg.setAttribute('uv', new THREE.Float32BufferAttribute(uu, 2)); gg.setIndex(ii); gg.computeVertexNormals(); mesh(f, gg, fm[k % 3], 0, 0, 0, 0, 0, 0, false); }
      sky.palms.push({ crown, seed });
    }
    palm(-1.45, -3.0, 3.6, 0.55, 1, false); palm(1.55, -4.2, 4.3, -0.6, 2, true); palm(-3.6, -6.0, 3.8, 0.7, 3, false); palm(4.0, -7.2, 4.0, -0.5, 4, true); palm(-6.5, -10, 4.5, 0.6, 5, false);
    // parasols
    function parasol(x, z, c1, c2, tilt) { const G = new THREE.Group(); G.position.set(x, 0, z); G.rotation.z = tilt || 0; D.add(G); mesh(G, new THREE.CylinderGeometry(0.03, 0.03, 2.6, 6), mat(null, [214, 200, 186], { spec: 0.4 }), 0, 0.1, 0, 0, 0, 0, false); mesh(G, new THREE.ConeGeometry(1.2, 0.5, 16, 1, true), mat(parasolTex(c1, c2), null, { double: true }), 0, 1.5, 0, 0, 0, 0, false); mesh(G, new THREE.SphereGeometry(0.07, 8, 6), mat(null, c1), 0, 1.78, 0, 0, 0, 0, false); }
    parasol(-3.0, -5.0, [255, 244, 230], [230, 70, 110], 0.08); parasol(3.1, -5.8, [255, 238, 150], [240, 120, 60], -0.1); parasol(-6.5, -9, [255, 244, 230], [240, 120, 60], 0.05);
    // poteaux + guirlandes
    sky.bulbs = []; const bm = mat(bulbTex(), null, { lit: 0 });
    for (const x of [-1.85, 1.85]) { mesh(D, new THREE.CylinderGeometry(0.07, 0.09, 4.2, 8), mat(trunkTex(), null, { lit: 1, rim: 1.2 }), x, 0.9, -1.1, 0, 0, 0, false); }
    function garland(z, y0, sag, span, n, seed) { const r = rng(seed); let prev = null; const wire = mat(null, [22, 14, 30], { lit: 0 }); for (let i = 0; i <= n; i++) { const u = i / n, x = -span + 2 * span * u, y = y0 - sag * Math.sin(Math.PI * u); if (prev) { const dx = x - prev[0], dy = y - prev[1], L = Math.hypot(dx, dy); mesh(D, new THREE.BoxGeometry(L, 0.012, 0.012), wire, (x + prev[0]) / 2, (y + prev[1]) / 2, z, 0, 0, Math.atan2(dy, dx), false); } prev = [x, y]; }
      for (let i = 0; i <= n * 2; i++) { const u = i / (n * 2), x = -span + 2 * span * u, y = y0 - sag * Math.sin(Math.PI * u) - 0.07; const b = plane(D, 0.22, 0.22, bm, x, y, z + 0.01); sky.bulbs.push({ b, ph: r() }); } }
    garland(-1.1, 2.6, 0.55, 1.85, 8, 1); garland(-2.4, 1.78, 0.34, 2.4, 9, 2); garland(-4.2, 2.35, 0.5, 4.2, 11, 3);
    // bar : étagère + bouteilles derrière, torches tiki, lanterne
    const shelfZ = -1.35, wood = mat(null, [74, 44, 34], { lit: 1 });
    for (const sx of [-1, 1]) { const sx0 = sx * 1.2; mesh(D, new THREE.BoxGeometry(0.9, 0.05, 0.3), wood, sx0, 0.78, shelfZ, 0, 0, 0, false); mesh(D, new THREE.BoxGeometry(0.9, 0.05, 0.3), wood, sx0, 1.28, shelfZ, 0, 0, 0, false);
      const cols = [[40, 150, 110], [250, 150, 60], [120, 60, 150], [220, 70, 90], [60, 140, 200]]; for (let i = 0; i < 5; i++) { const bx = sx0 - 0.34 + i * 0.17, hh = 0.2 + (i % 3) * 0.04; for (const yy of [0.805, 1.305]) { mesh(D, new THREE.CylinderGeometry(0.035, 0.04, hh, 8), mat(null, cols[(i + (yy > 1 ? 2 : 0)) % 5], { spec: 0.9 }), bx, yy + hh / 2, shelfZ, 0, 0, 0, false); mesh(D, new THREE.CylinderGeometry(0.014, 0.02, 0.1, 6), mat(null, cols[(i + (yy > 1 ? 2 : 0)) % 5], { spec: 0.9 }), bx, yy + hh + 0.04, shelfZ, 0, 0, 0, false); } } }
    // plateau du comptoir (bas, peu de surface plate)
    const wt = woodTop(), wf = woodFront(); sky.counterTop = mesh(D, new THREE.BoxGeometry(9, 3, 0.66), mat(wt, [150, 128, 118], { spec: 0.7, rim: 0.35 }), 0, -1.38, 0.48, 0, 0, 0, false);
    mesh(D, new THREE.BoxGeometry(9, 0.05, 0.08), mat(null, [60, 32, 22], { spec: 0.5 }), 0, 0.12, 0.84, 0, 0, 0, false); mesh(D, new THREE.BoxGeometry(9, 0.03, 0.04), mat(null, [190, 140, 90], { spec: 0.9 }), 0, 0.155, 0.84, 0, 0, 0, false);
    const front = plane(D, 9, 3.2, mat(wf, [175, 150, 140], { lit: 1, rim: 0.25 }), 0, -1.48, 0.82);
    // accessoires sur le comptoir
    const D0 = D; const PG = new THREE.Group(); PG.position.y = 0.12; D.add(PG);
    const cup = (x, z, col) => { mesh(PG, new THREE.CylinderGeometry(0.08, 0.055, 0.17, 12), mat(null, col, { spec: 0.8 }), x, 0.085, z, 0, 0, 0, false); mesh(PG, new THREE.SphereGeometry(0.075, 10, 6, 0, 6.28, 0, 0.9), mat(null, [255, 235, 200]), x, 0.17, z, 0, 0, 0, false); mesh(PG, new THREE.CylinderGeometry(0.004, 0.004, 0.28, 5), mat(null, [250, 250, 250]), x + 0.03, 0.27, z, 0, 0, -0.25, false); mesh(PG, new THREE.CylinderGeometry(0.0, 0.07, 0.04, 8, 1, true), mat(null, [255, 90, 130], { double: true }), x - 0.04, 0.34, z, 0.2, 0, 0.3, false); };
    cup(-0.95, 0.35, [250, 140, 90]); cup(0.98, 0.42, [240, 100, 150]); cup(-1.25, 0.2, [255, 220, 120]);
    mesh(PG, new THREE.SphereGeometry(0.1, 10, 8), mat(null, [86, 52, 36], { spec: 0.2 }), 1.25, 0.1, 0.3, 0, 0, 0, false);
    // lanterne (verre lumineux)
    mesh(PG, new THREE.CylinderGeometry(0.07, 0.08, 0.16, 6), mat(null, [255, 200, 120], { lit: 0 }), 0.75, 0.1, 0.5, 0, 0, 0, false); mesh(PG, new THREE.ConeGeometry(0.1, 0.07, 6), mat(null, [60, 36, 28]), 0.75, 0.22, 0.5, 0, 0, 0, false);
    sky.sparkTex = starTex(); sky.D = D; return sky;
  }
  window.LPDecor = { build, sky };
})();
