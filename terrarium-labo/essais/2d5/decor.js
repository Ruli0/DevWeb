// decor.js : décors 3D pour cartons (three.js r149). RENDU2D5.decor.bureau(renderer, o) / .tapis(renderer, o)
// Repère : y haut ; cartons sur le plan z = 0 (rangée x = -0,80 / 0 / +0,80), caméra côté z > 0 ; table dont le plateau est à y = 0,75.
(function (g) {
  const T = THREE, R = g.RENDU; const { cv, rng } = R;
  const D = g.RENDU2D5 = g.RENDU2D5 || {};
  const TABLE_Y = 0.75;

  function skylineTex(seed, chaud) {
    return cv(256, 384, (c, w, h) => {
      const r = rng(seed), sg = c.createLinearGradient(0, 0, 0, h);
      if (chaud) { sg.addColorStop(0, '#46689c'); sg.addColorStop(0.45, '#a9b4cc'); sg.addColorStop(0.62, '#efc59c'); sg.addColorStop(1, '#8a7f8c'); }
      else { sg.addColorStop(0, '#5f97d2'); sg.addColorStop(0.45, '#b9d3ec'); sg.addColorStop(0.62, '#f3dcc0'); sg.addColorStop(1, '#9aa7ba'); }
      c.fillStyle = sg; c.fillRect(0, 0, w, h);
      const couches = [['#b3c3d8', 0.50, 40, 100], ['#93a8c4', 0.60, 34, 120], ['#6f86a8', 0.74, 26, 130], ['#4f6384', 0.88, 20, 140]];
      for (const [col, yb, lw, hmax] of couches) for (let x = -6; x < w;) { const bw = 9 + (r() * lw) | 0, bh = 20 + (r() * hmax) | 0; const top = (h * yb + 16 - bh * (0.6 + yb * 0.5)) | 0;
        c.fillStyle = col; c.fillRect(x, Math.max(h * 0.28, top), bw, h);
        if (yb > 0.55) for (let y = Math.max(h * 0.28, top) + 3; y < h * yb + 50; y += 5) for (let xx = x + 1; xx < x + bw - 1; xx += 4) if (r() > 0.6) { c.fillStyle = r() > 0.4 ? '#ffe3b0' : '#fff6e0'; c.fillRect(xx, y, 2, 2); }
        x += bw + (r() * 3 | 0); }
      const hz = c.createLinearGradient(0, h * 0.5, 0, h); hz.addColorStop(0, 'rgba(255,225,190,0)'); hz.addColorStop(1, 'rgba(255,215,170,.4)'); c.fillStyle = hz; c.fillRect(0, h * 0.5, w, h * 0.5);
    });
  }
  const boisTex = () => cv(512, 512, (c, w, h) => { const r = rng(21); c.fillStyle = '#6b4a34'; c.fillRect(0, 0, w, h);
    for (let x = 0; x < w; x += 32) { c.fillStyle = `rgba(0,0,0,${0.18 + r() * 0.18})`; c.fillRect(x, 0, 3, h); c.fillStyle = `rgba(255,205,150,${0.05 + r() * 0.06})`; c.fillRect(x + 4, 0, 24, h); }
    for (let i = 0; i < 4000; i++) { c.fillStyle = `rgba(255,210,160,${r() * 0.05})`; c.fillRect(r() * w, r() * h, 1, 8 + r() * 30); } });
  const solTex = () => cv(512, 512, (c, w, h) => { const r = rng(9); c.fillStyle = '#4a4744'; c.fillRect(0, 0, w, h);
    for (let i = 0; i < 12000; i++) { c.fillStyle = `rgba(${r() > .5 ? '255,240,225' : '0,0,0'},${r() * 0.07})`; c.fillRect(r() * w, r() * h, 1 + r() * 3, 1 + r() * 3); }
    c.strokeStyle = 'rgba(0,0,0,.3)'; c.lineWidth = 2; for (let k = 0; k <= 4; k++) { c.beginPath(); c.moveTo(k * 128, 0); c.lineTo(k * 128, h); c.moveTo(0, k * 128); c.lineTo(w, k * 128); c.stroke(); } });
  // ombre de contact (dégradé doux), posée à plat sur la table sous chaque carton
  const ombreTex = () => cv(128, 128, (c, w, h) => { const gr = c.createRadialGradient(w / 2, h / 2, 4, w / 2, h / 2, w / 2); gr.addColorStop(0, 'rgba(0,0,0,0.85)'); gr.addColorStop(0.55, 'rgba(0,0,0,0.45)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); c.fillStyle = gr; c.fillRect(0, 0, w, h); }, false);

  // ombre de contact : bande étroite très sombre au pied du carton (profil vertical : noir près du carton, fondu vers l'avant), bords latéraux doux
  const contactTex = () => cv(256, 64, (c, w, h) => { const im = c.createImageData(w, h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const u = x / (w - 1), v = y / (h - 1), hx = Math.min(1, Math.min(u, 1 - u) / 0.14), hy = Math.pow(Math.max(0, 1 - v), 2.2); const a = hx * hx * (3 - 2 * hx) * hy; const i = 4 * (y * w + x); im.data[i] = im.data[i + 1] = im.data[i + 2] = 0; im.data[i + 3] = Math.round(255 * a); } c.putImageData(im, 0, 0); }, false);
  // ombre portée large : clé à gauche / devant -> s'étire vers la droite et l'arrière, très douce
  const portTex = () => cv(256, 128, (c, w, h) => { const gr = c.createRadialGradient(w * 0.42, h * 0.5, 4, w * 0.5, h * 0.5, w * 0.5); gr.addColorStop(0, 'rgba(0,0,0,0.7)'); gr.addColorStop(0.6, 'rgba(0,0,0,0.28)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); c.fillStyle = gr; c.fillRect(0, 0, w, h); }, false);
  function ombresPieds(scene, xs, tableY, k) {
    const ct = contactTex(), pt = portTex(); ct.encoding = pt.encoding = T.LinearEncoding;
    const mk = (tex, op) => new T.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, color: 0x000000, opacity: op, polygonOffset: true, polygonOffsetFactor: -2 });
    const mc = mk(ct, 0.8 * k), mp = mk(pt, 0.42 * k);
    const res = [];
    for (const x of xs) {
      const p = new T.Mesh(new T.PlaneGeometry(1.25, 0.62), mp); p.rotation.x = -Math.PI / 2; p.position.set(x + 0.16, tableY + 0.001, -0.02); scene.add(p);
      const q = new T.Mesh(new T.PlaneGeometry(0.80, 0.22), mc); q.rotation.x = -Math.PI / 2; q.position.set(x + 0.02, tableY + 0.002, 0.085); scene.add(q); res.push([p, q]);
    }
    return res;
  }
  D.TABLE_Y = TABLE_Y; D.ombresPieds = ombresPieds;
  D.bureau = function (renderer, o) {
    o = Object.assign({ cartonX: [-0.8, 0, 0.8] }, o || {});
    const scene = new T.Scene(); scene.background = new T.Color(0x0b0f18);
    const sc = new T.Scene(); sc.add(R.ciel('mix(vec3(1.0,0.75,0.5), vec3(0.45,0.62,0.9), smoothstep(-0.1, 0.7, h))*0.9 + vec3(0.1,0.08,0.1)*step(h,0.0)', [-0.3, 0.1, -1]));
    scene.environment = R.environnement(renderer, sc);
    const std = (c, r, m, x) => new T.MeshStandardMaterial(Object.assign({ color: c, roughness: r == null ? 0.7 : r, metalness: m || 0, envMapIntensity: 0.55 }, x || {}));
    const add = (m) => { scene.add(m); return m; };
    const box = (w, h, d, mat, x, y, z) => { const m = new T.Mesh(new T.BoxGeometry(w, h, d), mat); m.position.set(x, y, z); return add(m); };
    // volume
    const stex = solTex(); stex.wrapS = stex.wrapT = T.RepeatWrapping; stex.repeat.set(6, 6);
    const sol = new T.Mesh(new T.PlaneGeometry(30, 30), std(0xffffff, 0.35, 0.1, { map: stex, envMapIntensity: 0.4 })); sol.rotation.x = -Math.PI / 2; add(sol);
    box(30, 0.2, 16, std(0x3a3a3e, 0.9), 0, 3.7, 2);                         // plafond
    const bois = boisTex(); bois.wrapS = bois.wrapT = T.RepeatWrapping; bois.repeat.set(2, 1);
    box(0.2, 3.7, 16, std(0xffffff, 0.6, 0, { map: bois }), -5.2, 1.85, 2);   // mur gauche : lames de bois
    box(0.2, 3.7, 16, std(0x8a6a50, 0.7, 0, { map: bois }), 5.6, 1.85, 2);    // mur droit
    box(30, 3.7, 0.2, std(0x4a4a50, 0.85), 0, 1.85, 10);                      // derrière la caméra
    const led = new T.MeshBasicMaterial({ color: new T.Color(1, 0.88, 0.7).multiplyScalar(3.2) });
    for (const x of [-3, -1, 1, 3]) box(0.08, 0.03, 6, led, x, 3.58, 0.5);
    // baie vitrée : montants fins + vitrage léger
    const alu = std(0x1a1c20, 0.35, 0.8);
    for (let x = -5; x <= 5.4; x += 1.6) box(0.07, 3.7, 0.1, alu, x, 1.85, -3.6);
    box(30, 0.09, 0.12, alu, 0, 3.55, -3.6); box(30, 0.09, 0.12, alu, 0, 0.05, -3.6); box(30, 0.06, 0.1, alu, 0, 1.3, -3.6);
    const verre = new T.Mesh(new T.PlaneGeometry(30, 3.7), new T.MeshStandardMaterial({ color: 0xb4d0e6, roughness: 0.02, transparent: true, opacity: 0.06, envMapIntensity: 1.4, depthWrite: false })); verre.position.set(0, 1.85, -3.58); add(verre);
    const ville = new T.Mesh(new T.PlaneGeometry(150, 75), new T.MeshBasicMaterial({ map: skylineTex(41, o.chaud !== false), color: new T.Color(1.4, 1.34, 1.26), fog: false })); ville.position.set(0, 9, -40); add(ville);
    // table : plateau gris clair doux, tranche, panneau frontal sombre avec liseré lumineux
    const L = 4.6, plateau = std(0x6a6d73, 0.36, 0.02, { envMapIntensity: 0.35 });
    box(L, 0.05, 0.95, plateau, 0, TABLE_Y - 0.025, 0.28);
    box(L + 0.02, 0.045, 0.02, std(0x35373c, 0.5, 0.3), 0, TABLE_Y - 0.03, 0.76);
    box(L - 0.1, 0.72, 0.04, std(0x2b2d33, 0.5, 0.1, { envMapIntensity: 0.15 }), 0, TABLE_Y / 2 - 0.035, 0.66);
    box(L - 0.4, 0.012, 0.02, new T.MeshBasicMaterial({ color: new T.Color(1, 0.72, 0.42).multiplyScalar(3.0) }), 0, 0.2, 0.675);
    for (const x of [-2.2, 2.2]) box(0.06, 0.72, 1.2, std(0x1c1e22, 0.5, 0.4), x, TABLE_Y / 2 - 0.035, 0.3);
    const omb = ombresPieds(scene, o.cartonX, TABLE_Y, 1.0);
    // accessoires : lampes de bureau aux extrémités (abat-jour lumineux = bokeh), carafe/verre, papier
    for (const x of [-1.95, 1.95]) { box(0.02, 0.32, 0.02, std(0x111, 0.3, 0.9), x, TABLE_Y + 0.16, -0.25);
      const ab = new T.Mesh(new T.CylinderGeometry(0.09, 0.15, 0.2, 20, 1, true), new T.MeshBasicMaterial({ color: new T.Color(1, 0.82, 0.55).multiplyScalar(2.4), side: T.DoubleSide })); ab.position.set(x, TABLE_Y + 0.36, -0.25); add(ab); }
    // fond de salle : étagère, plante, lustres globes (bokeh)
    const bois2 = std(0x5a3f2c, 0.4);
    for (let i = 0; i < 3; i++) box(1.8, 0.04, 0.3, bois2, 3.6, 0.7 + i * 0.7, -3.1);
    const r = rng(5); for (let i = 0; i < 18; i++) box(0.05 + r() * 0.05, 0.22 + r() * 0.08, 0.2, std(new T.Color().setHSL(r(), 0.3, 0.3 + r() * 0.2), 0.6), 2.8 + i * 0.09, 0.84 + (i % 3) * 0.7, -3.1);
    const feu = std(0x3a7a4a, 0.55, 0, { side: T.DoubleSide }); const pot = new T.Mesh(new T.CylinderGeometry(0.22, 0.16, 0.5, 20), std(0x2c2c30, 0.3, 0.2)); pot.position.set(-3.3, 0.25, -3.0); add(pot);
    for (let i = 0; i < 18; i++) { const a = i * 2.4, f = new T.Mesh(new T.SphereGeometry(1, 12, 8), feu); f.scale.set(0.06, 0.45, 0.14); f.position.set(-3.3 + Math.sin(a) * 0.16, 0.85 + (i % 4) * 0.13, -3.0 + Math.cos(a) * 0.16); f.rotation.set(Math.cos(a) * 0.5, a, Math.sin(a) * 0.5); add(f); }
    const glob = new T.MeshBasicMaterial({ color: new T.Color(1, 0.8, 0.5).multiplyScalar(3.0) });
    [[-2.6, 2.3, -2.6], [-1.0, 2.6, -3.0], [0.7, 2.2, -2.4], [2.2, 2.7, -2.9], [3.8, 2.3, -2.5], [-4.0, 2.6, -2.2]].forEach(([x, y, z]) => { const s = new T.Mesh(new T.SphereGeometry(0.1, 12, 8), glob); s.position.set(x, y, z); add(s); box(0.01, 3.7 - y, 0.01, std(0x111, 0.5), x, (3.7 + y) / 2, z); });
    // éclairage
    scene.add(new T.HemisphereLight(0xdfe8f6, 0x7a6552, 0.5));
    const cle = new T.DirectionalLight(0xffd8a8, 0.85); cle.position.set(-3, 3.2, 4); cle.target.position.set(0, 0.8, 0); scene.add(cle, cle.target);
    const fill = new T.DirectionalLight(0xb7cdf0, 0.3); fill.position.set(4, 2, 3); scene.add(fill);
    const contre = new T.DirectionalLight(0xffb59a, 1.2); contre.position.set(-3, 2.6, -4); contre.target.position.set(0, 1, 0); scene.add(contre, contre.target);
    const dec = { scene, tableY: TABLE_Y, nom: 'bureau', ville, ombres: omb };
    dec.update = function () {};
    // grade des cartons propre au décor
    dec.carton = { key: [1.06, 0.97, 0.85], shade: [0.88, 0.92, 1.02], rimL: [1.0, 0.62, 0.45], rimR: [0.45, 0.65, 1.0], rimK: 0.16, rimW: 5, wrapL: [1.0, 0.9, 0.78], wrapR: [0.85, 0.95, 1.12], wrapK: 0.2, lift: [0.006, 0.006, 0.008], reflet: 0.5, reach: 0.42 };
    dec.post = { chaud: [1.03, 1.0, 0.93], ombres: [0.96, 1.0, 1.06], lumieres: [1.05, 1.0, 0.93], saturation: 1.04, contraste: 1.05, vignette: 0.34, bloom: 0.34, halation: 0.22 };
    return dec;
  };

  // ---- bonus : tapis rouge au crépuscule (décor de ../3d/rendu/decor-tapis-rouge.js, ciel et contre-jours rééquilibrés : moins de rose) ----
  D.tapis = function (renderer, o) {
    const d0 = R.decorTapisRouge.construire(renderer, { reflet: false, ombres: 1024, paparazzis: 8 }), scene = d0.scene;
    d0.A.group.visible = false; d0.B.group.visible = false;
    // ciel de remplacement : orange doré -> lavande -> bleu nuit (peu de magenta)
    d0.fond.visible = false;
    const stops = 'mix(mix(vec3(1.0,0.62,0.28), vec3(0.78,0.52,0.5), smoothstep(0.0, 0.25, h)), vec3(0.14,0.22,0.46), smoothstep(0.2, 0.8, h))*(h>0.0?1.0:0.0) + vec3(0.3,0.2,0.14)*(h<=0.0?1.0:0.0)';
    const ciel = R.ciel(stops, [-0.45, 0.1, -1]); ciel.material.fog = false; scene.add(ciel); scene.background = new T.Color(0xf0a368); if (scene.fog) scene.fog.color.set(0xd8956a);
    scene.traverse((l) => { if (l.isDirectionalLight && l.color.getHex() === 0xff5a8a) l.intensity = 0.25; if (l.isDirectionalLight && l.color.getHex() === 0x4a7dff) l.intensity = 0.8; if (l.isHemisphereLight) l.intensity = 0.42; });
    const std = (c, r, m, x) => new T.MeshStandardMaterial(Object.assign({ color: c, roughness: r == null ? 0.7 : r, metalness: m || 0, envMapIntensity: 0.4 }, x || {}));
    const box = (w, h, d, mat, x, y, z) => { const m = new T.Mesh(new T.BoxGeometry(w, h, d), mat); m.position.set(x, y, z); scene.add(m); return m; };
    const or = std(0xd9a53a, 0.3, 0.9, { envMapIntensity: 1.2 });
    // comptoir de velours bordeaux à liseré doré (cache le bas des cartons)
    box(3.6, 0.05, 0.95, std(0x2a0c12, 0.9, 0, { envMapIntensity: 0.05 }), 0, TABLE_Y - 0.025, 0.28);
    box(3.62, 0.03, 0.03, or, 0, TABLE_Y - 0.01, 0.76); box(3.5, 0.72, 0.04, std(0x1c070c, 0.9, 0, { envMapIntensity: 0.05 }), 0, TABLE_Y / 2 - 0.035, 0.66);
    box(3.5, 0.015, 0.02, new T.MeshBasicMaterial({ color: new T.Color(1, 0.72, 0.35).multiplyScalar(2.6) }), 0, 0.22, 0.69);
    for (const x of [-1.8, 1.8]) box(0.07, 0.75, 0.95, or, x, TABLE_Y / 2, 0.28);
    ombresPieds(scene, [-0.8, 0, 0.8], TABLE_Y, 1.0);
    const dec = { scene, tableY: TABLE_Y, nom: 'tapis' };
    dec.update = function (t) { d0.update(t, {}); };
    dec.carton = { key: [1.08, 0.95, 0.80], shade: [0.9, 0.9, 1.0], rimL: [1.0, 0.6, 0.35], rimR: [0.4, 0.65, 0.95], rimK: 0.16, rimW: 5, wrapL: [1.0, 0.8, 0.6], wrapR: [0.8, 0.85, 1.0], wrapK: 0.2, reflet: 0.12 };
    dec.post = { chaud: [1.04, 1.0, 0.92], ombres: [0.96, 1.0, 1.06], lumieres: [1.05, 1.0, 0.92], saturation: 1.0, contraste: 1.08, vignette: 0.38, bloom: 0.4, halation: 0.2, expo: 0.82 };
    return dec;
  };
})(window);
