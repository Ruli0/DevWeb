// decor-tapis.js : tapis rouge au crépuscule : ciel rose/orangé, façade dorée à colonnes, palmiers sprites, cordons dorés, photographes avec flashs.
// Repère : le personnage est à l'origine, regarde +z (vers la caméra), la façade est derrière (z = -6).
//   const d = DecorTapis.construire(P) -> { scene, update(t), rigOpts, placer(rig) }
(function (g) {
  const T = THREE, { cv, rng, grainer } = LookPS3;
  const phong = (c, o) => new T.MeshPhongMaterial(Object.assign({ color: c, specular: 0x000000, shininess: 0, flatShading: true }, o || {}));
  const basic = (c, o) => new T.MeshBasicMaterial(Object.assign({ color: c }, o || {}));
  function cielTex() { return cv(256, 512, (c, w, h) => { const r = rng(2), gr = c.createLinearGradient(0, 0, 0, h);
    gr.addColorStop(0, '#c8728e'); gr.addColorStop(0.3, '#e68a92'); gr.addColorStop(0.55, '#f2a27a'); gr.addColorStop(0.75, '#f6bb7c'); gr.addColorStop(1, '#ffd592'); c.fillStyle = gr; c.fillRect(0, 0, w, h);
    for (let i = 0; i < 26; i++) { const y = h * (0.15 + r() * 0.5), x = r() * w, L = 60 + r() * 140; const rg = c.createLinearGradient(x, 0, x + L, 0); rg.addColorStop(0, 'rgba(255,200,170,0)'); rg.addColorStop(0.5, `rgba(255,${190 + r() * 40 | 0},${170 + r() * 40 | 0},.38)`); rg.addColorStop(1, 'rgba(255,200,170,0)'); c.fillStyle = rg; c.fillRect(x, y, L, 4 + r() * 9); }
    for (let i = 0; i < 6; i++) { const y = h * (0.1 + r() * 0.25), x = r() * w; c.fillStyle = 'rgba(190,90,140,.22)'; c.fillRect(x, y, 90 + r() * 100, 6 + r() * 12); } }); }
  function facadeTex() { return cv(1024, 384, (c, w, h) => { const r = rng(9);
    const wall = c.createLinearGradient(0, 0, w, 0); wall.addColorStop(0, '#d9b38c'); wall.addColorStop(0.5, '#e2b98a'); wall.addColorStop(1, '#cf9f78'); c.fillStyle = wall; c.fillRect(0, 0, w, h);
    const sh = c.createLinearGradient(0, 0, 0, h); sh.addColorStop(0, 'rgba(255,170,120,.25)'); sh.addColorStop(1, 'rgba(90,50,40,.3)'); c.fillStyle = sh; c.fillRect(0, 0, w, h);
    for (let y = 0; y < h; y += 20) { c.fillStyle = 'rgba(120,80,50,.13)'; c.fillRect(0, y, w, 1); }                           // joints de pierre
    // corniche dorée
    const gd = c.createLinearGradient(0, 120, 0, 175); gd.addColorStop(0, '#f6d374'); gd.addColorStop(0.5, '#c8942e'); gd.addColorStop(1, '#f0c45e'); c.fillStyle = gd; c.fillRect(0, 118, w, 56);
    for (let x = 0; x < w; x += 16) { c.fillStyle = 'rgba(110,70,10,.45)'; c.fillRect(x, 128, 6, 12); c.fillStyle = 'rgba(255,240,170,.5)'; c.fillRect(x + 7, 146, 6, 10); }
    // fenêtres éclairées (deux niveaux)
    for (const [y0, hh] of [[190, 120], [20, 80]]) for (let x = 70; x < w - 40; x += 150) { c.fillStyle = '#b88646'; c.fillRect(x - 6, y0 - 6, 62, hh + 12);
      const wg = c.createLinearGradient(0, y0, 0, y0 + hh); wg.addColorStop(0, '#ffdf8a'); wg.addColorStop(1, '#ffc050'); c.fillStyle = wg; c.fillRect(x, y0, 50, hh);
      c.fillStyle = '#8a5a26'; c.fillRect(x + 23, y0, 4, hh); c.fillRect(x, y0 + hh * 0.35, 50, 4); c.fillStyle = 'rgba(255,255,230,.35)'; c.fillRect(x + 4, y0 + 4, 16, hh * 0.3);
      c.fillStyle = '#d6a64e'; c.beginPath(); c.moveTo(x - 10, y0 - 8); c.lineTo(x + 25, y0 - 32 < 0 ? 0 : y0 - 28); c.lineTo(x + 60, y0 - 8); c.fill(); }
    grainer(c, w, h, 3500, 0.07, 12); }); }
  function palmeTex() { return cv(256, 384, (c, w, h) => { c.clearRect(0, 0, w, h); const r = rng(6);
    c.strokeStyle = '#5a3a22'; c.lineWidth = 12; c.beginPath(); c.moveTo(w * 0.5, h); c.quadraticCurveTo(w * 0.52, h * 0.55, w * 0.5, h * 0.3); c.stroke(); c.strokeStyle = '#3d2614'; c.lineWidth = 3; for (let y = h * 0.35; y < h; y += 14) { c.beginPath(); c.moveTo(w * 0.5 - 6, y); c.lineTo(w * 0.5 + 6, y + 3); c.stroke(); }
    for (let i = 0; i < 13; i++) { const a = -Math.PI + (i / 12) * Math.PI * 1.0 + (r() - 0.5) * 0.2, L = 85 + r() * 40; const x0 = w * 0.5, y0 = h * 0.3, xm = x0 + Math.cos(a) * L * 0.6, ym = y0 + Math.sin(a) * L * 0.6 - 24, x1 = x0 + Math.cos(a) * L, y1 = y0 + Math.sin(a) * L + 24 + (r() * 14);
      c.strokeStyle = '#1f4a1c'; c.lineWidth = 3; c.beginPath(); c.moveTo(x0, y0); c.quadraticCurveTo(xm, ym, x1, y1); c.stroke();
      for (let k = 0; k < 16; k++) { const u = k / 16, bx = (1 - u) * (1 - u) * x0 + 2 * (1 - u) * u * xm + u * u * x1, by = (1 - u) * (1 - u) * y0 + 2 * (1 - u) * u * ym + u * u * y1; c.fillStyle = k % 2 ? '#2f6a2a' : '#3f7e30'; c.beginPath(); c.moveTo(bx, by); c.lineTo(bx - 14 + r() * 4, by + 14 - 10 * u); c.lineTo(bx + 2, by + 3); c.fill(); c.beginPath(); c.moveTo(bx, by); c.lineTo(bx + 14, by + 14 - 10 * u); c.lineTo(bx - 2, by + 3); c.fill(); } } }); }
  function haieTex() { return cv(128, 64, (c, w, h) => { const r = rng(8); c.fillStyle = '#254f22'; c.fillRect(0, 0, w, h); for (let i = 0; i < 700; i++) { c.fillStyle = `rgba(${40 + r() * 60 | 0},${100 + r() * 80 | 0},${30 + r() * 40 | 0},.8)`; c.fillRect(r() * w, r() * h, 2 + r() * 4, 2 + r() * 3); } }); }
  function tapisTex() { return cv(64, 256, (c, w, h) => { const gr = c.createLinearGradient(0, 0, w, 0); gr.addColorStop(0, '#74101a'); gr.addColorStop(0.5, '#b01c28'); gr.addColorStop(1, '#74101a'); c.fillStyle = gr; c.fillRect(0, 0, w, h); c.fillStyle = '#d8a63a'; c.fillRect(2, 0, 3, h); c.fillRect(w - 5, 0, 3, h); grainer(c, w, h, 400, 0.12, 4); }, { repeat: true }); }

  g.DecorTapis = { construire(P) {
    const scene = new T.Scene(); scene.background = new T.Color(0xf0a07a);
    const add = (m, x, y, z) => { m.position.set(x, y, z); scene.add(m); return m; };
    // ciel (grand plan) + sol
    add(new T.Mesh(new T.PlaneGeometry(60, 30), basic(0xffffff, { map: cielTex() })), 0, 9, -20);
    const dalle = cv(128, 128, (c, w, h) => { c.fillStyle = '#c9a583'; c.fillRect(0, 0, w, h); c.strokeStyle = 'rgba(110,80,50,.35)'; c.strokeRect(0, 0, w, h); grainer(c, w, h, 500, 0.1, 2); }, { repeat: true }); dalle.repeat.set(14, 14);
    const sol = add(new T.Mesh(new T.PlaneGeometry(30, 30), phong(0xffffff, { map: dalle })), 0, 0, -6); sol.rotation.x = -Math.PI / 2;
    const tt = tapisTex(); tt.repeat.set(1, 4); const tap = add(new T.Mesh(new T.PlaneGeometry(2.8, 12), phong(0xffffff, { map: tt })), 0, 0.012, -2.5); tap.rotation.x = -Math.PI / 2;
    // façade dorée : mur peint + corniche + colonnes à facettes + pilastres
    add(new T.Mesh(new T.PlaneGeometry(22, 8.2), basic(0xffffff, { map: facadeTex() })), 0, 4.1, -7.2);
    const colMat = phong(0xe6c48a), or = phong(0xe0b455);
    for (let i = -3; i <= 3; i++) { const c = new T.Mesh(new T.CylinderGeometry(0.2, 0.22, 4.2, 8), colMat); add(c, i * 2.7 + 0.8, 2.1, -6.2); const ch = new T.Mesh(new T.BoxGeometry(0.6, 0.18, 0.6), or); add(ch, i * 2.7 + 0.8, 4.28, -6.2); const bs = new T.Mesh(new T.BoxGeometry(0.6, 0.15, 0.6), or); add(bs, i * 2.7 + 0.8, 0.08, -6.2); }
    add(new T.Mesh(new T.BoxGeometry(22, 0.35, 1.2), or), 0, 4.45, -6.4);
    add(new T.Mesh(new T.BoxGeometry(22, 0.9, 0.1), phong(0xd9b070)), 0, 4.95, -6.9);
    // escalier / terrasse
    for (let i = 0; i < 3; i++) add(new T.Mesh(new T.BoxGeometry(22, 0.16, 1.1), phong(0xd8b78e)), 0, 0.08 + i * 0.16, -5.6 - i * 0.5 + 1.0);
    // haies
    const hm = phong(0xffffff, { map: haieTex() }); for (const x of [-3.4, 3.8]) add(new T.Mesh(new T.BoxGeometry(2.6, 0.9, 0.9), hm), x, 0.45, -4.2);
    // palmiers (sprites)
    const pt = palmeTex(); const spr = (x, y, z, s) => { const m = new T.Sprite(new T.SpriteMaterial({ map: pt, color: 0xffffff, fog: false })); m.center.set(0.5, 0); m.scale.set(s * 0.66, s, 1); m.position.set(x, y, z); scene.add(m); return m; };
    spr(-2.7, 0, -3.8, 5.2); spr(3.0, 0, -5.0, 3.8); spr(-6.8, 0, -4.4, 4.6); spr(7.0, 0, -5.0, 4.4);
    // cordons : potelets dorés + corde rouge (catenaire)
    const potMat = phong(0xe3b445), corde = phong(0xa01420), pts = [];
    for (const sx of [-1.55, 1.55]) for (let k = 0; k < 4; k++) { const z = -0.2 - k * 1.6 + 1.5; const g0 = new T.Group(); g0.add(new T.Mesh(new T.CylinderGeometry(0.03, 0.05, 0.9, 8), potMat)); g0.children[0].position.y = 0.45; const b = new T.Mesh(new T.CylinderGeometry(0.12, 0.14, 0.05, 8), potMat); b.position.y = 0.03; const s = new T.Mesh(new T.IcosahedronGeometry(0.075, 1), potMat); s.position.y = 0.94; g0.add(b, s); g0.position.set(sx, 0, z); scene.add(g0); pts.push([sx, z]); }
    for (const sx of [-1.55, 1.55]) for (let k = 0; k < 3; k++) { const z0 = -0.2 - k * 1.6 + 1.5, z1 = z0 - 1.6; const crv = new T.QuadraticBezierCurve3(new T.Vector3(sx, 0.82, z0), new T.Vector3(sx, 0.5, (z0 + z1) / 2), new T.Vector3(sx, 0.82, z1)); scene.add(new T.Mesh(new T.TubeGeometry(crv, 8, 0.028, 5, false), corde)); }
    // photographes : costumes sombres, tête, bras levés tenant l'appareil, flash
    const flashes = [], skin = [0xb07a52, 0xc89268, 0x8f5d3c, 0xd2a07a];
    const photographe = (x, z, s, i) => { const gp = new T.Group(); const suit = phong(0x232831), tete = phong(skin[i % 4]);
      const body = new T.Mesh(new T.CylinderGeometry(0.2, 0.17, 0.75, 6), suit); body.position.y = 1.2; const jam = new T.Mesh(new T.BoxGeometry(0.3, 0.85, 0.2), suit); jam.position.y = 0.45;
      const sh = new T.Mesh(new T.BoxGeometry(0.5, 0.14, 0.24), suit); sh.position.y = 1.55; const head = new T.Mesh(new T.IcosahedronGeometry(0.12, 1), tete); head.position.y = 1.72; const hair = new T.Mesh(new T.SphereGeometry(0.125, 7, 5, 0, 6.3, 0, 1.3), phong(0x120c0a)); hair.position.y = 1.74;
      const tie = new T.Mesh(new T.BoxGeometry(0.05, 0.3, 0.02), phong(0x8a1c22)); tie.position.set(0, 1.36, 0.13);
      const chemise = new T.Mesh(new T.BoxGeometry(0.12, 0.3, 0.015), phong(0xa9b4d0)); chemise.position.set(0, 1.4, 0.125);
      gp.add(body, jam, sh, head, hair, chemise, tie);
      for (const sx of [-1, 1]) { const arm = new T.Mesh(new T.BoxGeometry(0.1, 0.4, 0.1), suit); arm.position.set(sx * 0.27, 1.55, 0.14); arm.rotation.x = -1.2; arm.rotation.z = sx * -0.1; gp.add(arm); const hd = new T.Mesh(new T.IcosahedronGeometry(0.05, 0), tete); hd.position.set(sx * 0.2, 1.68, 0.34); gp.add(hd); }
      const cam = new T.Mesh(new T.BoxGeometry(0.2, 0.14, 0.1), phong(0x111214)); cam.position.set(0, 1.7, 0.36); const lens = new T.Mesh(new T.CylinderGeometry(0.05, 0.05, 0.08, 8), phong(0x2a2c30)); lens.rotation.x = Math.PI / 2; lens.position.set(0, 1.7, 0.43);
      const fl = new T.Mesh(new T.BoxGeometry(0.12, 0.07, 0.05), new T.MeshBasicMaterial({ color: 0xffffff })); fl.position.set(0, 1.82, 0.36); gp.add(cam, lens, fl);
      const halo = new T.Sprite(new T.SpriteMaterial({ map: cv(64, 64, (c, w, h) => { const rg = c.createRadialGradient(32, 32, 1, 32, 32, 32); rg.addColorStop(0, 'rgba(255,255,255,1)'); rg.addColorStop(0.3, 'rgba(255,240,200,.6)'); rg.addColorStop(1, 'rgba(255,220,160,0)'); c.fillStyle = rg; c.fillRect(0, 0, w, h); }), blending: T.AdditiveBlending, depthWrite: false, transparent: true })); halo.position.set(0, 1.82, 0.4); halo.scale.set(0.9, 0.9, 1); gp.add(halo);
      gp.position.set(x, 0, z); gp.scale.setScalar(s); gp.rotation.y = Math.atan2(-x * 0.25, 4) ; scene.add(gp); flashes.push({ fl, halo, ph: i * 1.7 + 0.3, f: 0.9 + 0.35 * (i % 3) }); };
    [[-3.3, -1.4], [-2.55, -2.1], [2.3, -2.2], [3.1, -1.3], [3.9, -2.4], [-4.2, -2.6], [4.9, -1.8]].forEach(([x, z], i) => photographe(x, z, 1.0 + (i % 2) * 0.04, i));
    const lum = LookPS3.eclairage(scene, Object.assign({}, P.lumiere, { ciel: 0xffd9b8, sol: 0x9a6a50, hemi: 1.0, cle: 0.9, clePos: [-2.5, 2.2, 3], cleCoul: 0xffb27a, cible: [0, 1.2, 0] }));
    return { scene, rigOpts: { bassinY: 0.895, tableY: -1, mains: { G: [0.16, 1.2, 0.3], D: [-0.02, 1.13, 0.31] }, poleBase: { G: [0.9, -0.1, -0.5], D: [-0.8, -0.2, -0.3] } },
      placer(rig) { rig.groupe.position.set(0, 0, 0); rig.groupe.rotation.y = 0; },
      update(t) { flashes.forEach((f) => { const u = (t * f.f + f.ph) % 1.6, on = u < 0.07 ? 1 : u < 0.2 ? 0.35 * (1 - (u - 0.07) / 0.13) : 0; f.halo.material.opacity = on; f.halo.visible = on > 0; f.fl.material.color.setScalar(0.35 + 0.65 * on); });
        let s = 0; flashes.forEach((f) => { s += f.halo.visible ? f.halo.material.opacity : 0; }); lum.hemi.intensity = 1.0 + Math.min(0.12, s * 0.06); } };
  } };
})(window);
