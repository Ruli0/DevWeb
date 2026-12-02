// RENDU.decorTapisRouge.construire(renderer, opts) : tapis rouge au crépuscule, façade dorée, palmiers, cordons dorés,
// paparazzis (silhouettes à flashs déterministes), ciel de coucher de soleil, brume chaude. Héros A au centre, B à côté.
// Repère : la caméra regarde vers -z ; façade à z = -28 ; foule de part et d'autre du tapis (|x| de 3 à 5).
(function (g) {
  const R = g.RENDU = g.RENDU || {}; const T = THREE; const { cv, rng, lerp, sm, clamp } = R;
  const hash = (a, b) => { let h = (a * 374761393 + b * 668265263) >>> 0; h = ((h ^ (h >>> 13)) * 1274126177) >>> 0; return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };

  const tapisTex = () => cv(512, 512, (c, w, h) => { const r = rng(4); c.fillStyle = '#52060f'; c.fillRect(0, 0, w, h);
    for (let i = 0; i < 26000; i++) { c.fillStyle = `rgba(${r() > .5 ? '200,60,60' : '30,0,0'},${r() * .06})`; c.fillRect(r() * w, r() * h, 1 + r() * 2, 1 + r() * 2); }
    c.strokeStyle = 'rgba(0,0,0,.08)'; for (let y = 0; y < h; y += 4) { c.beginPath(); c.moveTo(0, y); c.lineTo(w, y); c.stroke(); } });
  const dalleTex = () => cv(512, 512, (c, w, h) => { const r = rng(8); c.fillStyle = '#3d332f'; c.fillRect(0, 0, w, h);
    for (let i = 0; i < 12000; i++) { c.fillStyle = `rgba(${r() > .5 ? '255,220,190' : '0,0,0'},${r() * .06})`; c.fillRect(r() * w, r() * h, 1 + r() * 3, 1 + r() * 3); }
    c.strokeStyle = 'rgba(0,0,0,.5)'; c.lineWidth = 2; for (let k = 0; k <= 4; k++) { c.beginPath(); c.moveTo(k * 128, 0); c.lineTo(k * 128, h); c.moveTo(0, k * 128); c.lineTo(w, k * 128); c.stroke(); } });
  function facadeTex() {
    const cols = 12, rows = 4;
    const mk = (emis) => cv(1024, 512, (c, w, h) => { const r = rng(3);
      c.fillStyle = emis ? '#000' : '#a8803c'; c.fillRect(0, 0, w, h);
      if (!emis) { for (let i = 0; i < 8000; i++) { c.fillStyle = `rgba(${r() > .5 ? '255,230,160' : '60,30,0'},${r() * .08})`; c.fillRect(r() * w, r() * h, 2, 2); } }
      for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) { const x = (i + 0.2) * w / cols, y = (j + 0.15) * h / rows, ww = w / cols * 0.6, hh = h / rows * 0.7;
        if (emis) { const on = r() > 0.25; c.fillStyle = on ? (r() > .5 ? '#ffb45a' : '#ffd98f') : '#1a1006'; c.beginPath(); c.moveTo(x, y + hh); c.lineTo(x, y + hh * .3); c.arc(x + ww / 2, y + hh * .3, ww / 2, Math.PI, 0); c.lineTo(x + ww, y + hh); c.closePath(); c.fill(); }
        else { c.fillStyle = '#2a1c0a'; c.beginPath(); c.moveTo(x - 3, y + hh + 3); c.lineTo(x - 3, y + hh * .3); c.arc(x + ww / 2, y + hh * .3, ww / 2 + 3, Math.PI, 0); c.lineTo(x + ww + 3, y + hh + 3); c.closePath(); c.fill(); } } }, !emis);
    return [mk(false), mk(true)];
  }
  const frondeTex = () => cv(128, 256, (c, w, h) => { c.clearRect(0, 0, w, h); c.strokeStyle = '#fff'; c.lineWidth = 2.2; c.beginPath(); c.moveTo(w / 2, 0); c.lineTo(w / 2, h); c.stroke();
    for (let y = 4; y < h; y += 5) { const L = (w / 2 - 3) * (0.85 + 0.15 * Math.sin(y * 0.08)); for (const m of [-1, 1]) { c.beginPath(); c.moveTo(w / 2, y); c.lineTo(w / 2 + m * L, y + 9 + y * 0.03); c.stroke(); } } }, false);
  const etoileTex = () => cv(128, 128, (c, w, h) => { const g = c.createRadialGradient(64, 64, 0, 64, 64, 64); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(.12, 'rgba(255,250,235,.9)'); g.addColorStop(.4, 'rgba(255,230,190,.25)'); g.addColorStop(1, 'rgba(255,220,170,0)'); c.fillStyle = g; c.fillRect(0, 0, w, h);
    c.fillStyle = 'rgba(255,255,255,.85)'; c.fillRect(8, 62, 112, 4); c.fillRect(62, 8, 4, 112); }, false);

  function frondeGeo(L, W) {
    const N = 10, pos = [], uv = [], idx = [];
    for (let i = 0; i <= N; i++) { const s = i / N, y = L * (0.55 * s - 0.9 * s * s) , z = L * s, w = W * Math.sin(Math.PI * Math.pow(s, 0.75)) * 0.5 + 0.02;
      for (const m of [-1, 1]) { pos.push(m * w, y - w * 0.55, z); uv.push(m < 0 ? 0 : 1, s); } }
    for (let i = 0; i < N; i++) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
    const geo = new T.BufferGeometry(); geo.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); geo.setAttribute('uv', new T.Float32BufferAttribute(uv, 2)); geo.setIndex(idx); geo.computeVertexNormals(); return geo;
  }

  R.decorTapisRouge = {
    construire(renderer, opts) {
      const o = Object.assign({ ombres: 2048, reflet: true, paparazzis: 16 }, opts || {});
      const scene = new T.Scene(); scene.background = new T.Color(0xf0a070); scene.fog = new T.FogExp2(0xe8946a, 0.016);
      // ciel : coucher de soleil, soleil bas derrière la façade à gauche
      const SOL = [-0.45, 0.1, -1];
      const stops = 'mix(mix(vec3(1.0,0.5,0.22), vec3(0.78,0.32,0.45), smoothstep(0.0, 0.25, h)), vec3(0.1,0.16,0.4), smoothstep(0.2, 0.8, h))*(h>0.0?1.0:0.0) + vec3(0.35,0.2,0.15)*(h<=0.0?1.0:0.0)';
      const ciel = R.ciel(stops, SOL); ciel.material.fog = false; scene.add(ciel);
      const envScene = new T.Scene(); envScene.add(R.ciel(stops, SOL)); scene.environment = R.environnement(renderer, envScene);
      const std = (c, r, m, x) => new T.MeshStandardMaterial(Object.assign({ color: c, roughness: r == null ? 0.7 : r, metalness: m || 0, envMapIntensity: 0.8 }, x || {}));
      const or = std(0xe0a83c, 0.28, 0.95, { envMapIntensity: 1.5 });
      const add = (m, c, rcv) => { m.castShadow = c !== false; m.receiveShadow = rcv !== false; scene.add(m); return m; };

      // sol : dalles + tapis
      const dt = dalleTex(); dt.wrapS = dt.wrapT = T.RepeatWrapping; dt.repeat.set(14, 14);
      const sol = new T.Mesh(new T.PlaneGeometry(90, 90), std(0xffffff, 0.35, 0.05, { map: dt, envMapIntensity: 0.25 })); sol.rotation.x = -Math.PI / 2; sol.receiveShadow = true; sol.position.z = -20; scene.add(sol);
      const tt = tapisTex(); tt.wrapS = tt.wrapT = T.RepeatWrapping; tt.repeat.set(2, 24);
      const tapis = new T.Mesh(new T.PlaneGeometry(3.2, 44), std(0xffffff, 0.7, 0.0, { map: tt, envMapIntensity: 0.12, emissive: 0x200204, emissiveIntensity: 0.5 })); tapis.rotation.x = -Math.PI / 2; tapis.position.set(0, 0.012, -12); tapis.receiveShadow = true; scene.add(tapis);
      for (const m of [-1, 1]) { const b = new T.Mesh(new T.BoxGeometry(0.05, 0.015, 44), or); b.position.set(m * 1.62, 0.014, -12); scene.add(b); }

      // façade dorée : mur, colonnes, fronton, escalier, entrée lumineuse
      const [fm, fe] = facadeTex(); fm.wrapS = fm.wrapT = fe.wrapS = fe.wrapT = T.ClampToEdgeWrapping;
      const mur = add(new T.Mesh(new T.BoxGeometry(60, 15, 1.2), std(0xffffff, 0.5, 0.4, { map: fm, emissiveMap: fe, emissive: 0xffffff, emissiveIntensity: 0.55, envMapIntensity: 0.6 })), true, true); mur.position.set(0, 7.5, -30);
      for (let i = -9; i <= 9; i++) { const c = new T.Mesh(new T.CylinderGeometry(0.42, 0.46, 12.5, 20), or); c.position.set(i * 3.0, 6.5, -28.4); add(c); const ch = new T.Mesh(new T.BoxGeometry(1.2, 0.5, 1.2), or); ch.position.set(i * 3.0, 12.8, -28.4); add(ch); const ba = new T.Mesh(new T.BoxGeometry(1.3, 0.5, 1.3), or); ba.position.set(i * 3.0, 0.25, -28.4); add(ba); }
      const corn = add(new T.Mesh(new T.BoxGeometry(62, 1.0, 2.6), or)); corn.position.set(0, 13.4, -28.8);
      const fron = add(new T.Mesh(new T.CylinderGeometry(9, 9, 2.2, 3, 1), or)); fron.rotation.set(Math.PI / 2, 0, Math.PI / 2 * 0); fron.scale.set(1, 1, 0.22); fron.position.set(0, 15.2, -28.8); fron.rotation.z = 0;
      for (let i = 0; i < 6; i++) { const m = add(new T.Mesh(new T.BoxGeometry(34 - i * 1, 0.25, 2.2), std(0x8a6c3a, 0.5, 0.4))); m.position.set(0, i * 0.2 + 0.1, -25.8 + i * 0.7 * -1 * -1 + 0); }
      const porte = new T.Mesh(new T.PlaneGeometry(6, 8.5), new T.MeshBasicMaterial({ color: new T.Color(1.0, 0.72, 0.38).multiplyScalar(1.5), fog: false })); porte.position.set(0, 4.5, -27.9); scene.add(porte);
      for (const x of [-13, -8.5, 8.5, 13]) { const l = new T.Mesh(new T.SphereGeometry(0.3, 12, 8), new T.MeshBasicMaterial({ color: new T.Color(1, 0.8, 0.5).multiplyScalar(2.5) })); l.position.set(x, 4, -27); scene.add(l); }

      // palmiers
      const ft = frondeTex(), frondeMat = new T.MeshStandardMaterial({ map: null, alphaMap: ft, alphaTest: 0.45, side: T.DoubleSide, color: 0x2e5a23, roughness: 0.6, emissive: 0x0a1a06, envMapIntensity: 0.8 });
      const fgeo = frondeGeo(2.7, 0.95), troncMat = std(0x3a281a, 0.9, 0, { envMapIntensity: 0.15 });
      const palmiers = []; const rp = rng(17);
      const pos = [[-4.6, 3], [4.8, 1.5], [-4.8, -3], [4.7, -3.5], [-5.0, -9], [5.0, -9.5], [-5.2, -15], [5.3, -15.5], [-5.6, 8], [5.8, 7], [3.9, -6.5], [-3.9, -6]];
      pos.forEach(([x, z], k) => { const hgt = 5.2 + rp() * 2.2, inc = (rp() - 0.5) * 0.5, gp = new T.Group(); gp.position.set(x, 0, z); scene.add(gp);
        const seg = 9; for (let i = 0; i < seg; i++) { const y0 = hgt * i / seg, r0 = lerp(0.2, 0.12, i / seg); const c = new T.Mesh(new T.CylinderGeometry(lerp(0.2, 0.12, (i + 1) / seg), r0, hgt / seg * 1.05, 10), troncMat); c.position.set(inc * (i / seg) * (i / seg) * 3, y0 + hgt / seg / 2, 0); c.rotation.z = -inc * 0.55 * (i / seg); c.castShadow = true; gp.add(c); }
        const crown = new T.Group(); crown.position.set(inc * 3, hgt, 0); gp.add(crown);
        const n = 15; for (let i = 0; i < n; i++) { const f = new T.Mesh(fgeo, frondeMat); const a = i / n * Math.PI * 2 + rp() * 0.3; f.rotation.set(0, a, 0); const pitch = (rp() - 0.5) * 0.35; const wrap = new T.Group(); wrap.rotation.y = a; f.rotation.y = 0; f.rotation.x = -0.3 + pitch; f.scale.setScalar(0.85 + rp() * 0.45); wrap.add(f); crown.add(wrap); }
        palmiers.push(gp); });

      // poteaux et cordons dorés
      const cordes = [];
      for (const m of [-1, 1]) { const x = m * 1.95; const zs = []; for (let z = 7; z >= -21; z -= 2.2) zs.push(z);
        zs.forEach((z, i) => { const p = new T.Group(); p.position.set(x, 0, z); scene.add(p);
          const b = new T.Mesh(new T.CylinderGeometry(0.16, 0.19, 0.04, 20), or); b.position.y = 0.02; p.add(b); const t = new T.Mesh(new T.CylinderGeometry(0.035, 0.04, 0.88, 14), or); t.position.y = 0.46; p.add(t);
          const s = new T.Mesh(new T.SphereGeometry(0.075, 16, 12), or); s.position.y = 0.94; p.add(s); [b, t, s].forEach(q => { q.castShadow = true; q.receiveShadow = true; });
          if (i > 0) { const z0 = zs[i - 1], pts = []; for (let k = 0; k <= 12; k++) { const u = k / 12; pts.push(new T.Vector3(x, 0.9 - 0.16 * Math.sin(u * Math.PI), lerp(z0, z, u))); }
            const cd = new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3(pts), 24, 0.022, 8), std(0x8a0c1c, 0.6, 0.0, { envMapIntensity: 0.15 })); cd.castShadow = true; scene.add(cd); cordes.push(cd);
            const cord2 = new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3(pts.map(p => p.clone().setY(p.y - 0.001))), 24, 0.0225, 8), or); cord2.visible = false; } }); }

      // guirlandes lumineuses entre les palmiers (bokeh)
      const ampoule = new T.MeshBasicMaterial({ color: new T.Color(1, 0.78, 0.45).multiplyScalar(3.2), fog: false });
      for (const m of [-1, 1]) for (let z = 4; z > -18; z -= 0.5) { const l = new T.Mesh(new T.SphereGeometry(0.035, 8, 6), ampoule); l.position.set(m * 4.2 + m * 0.3 * Math.sin(z), 3.6 + 0.35 * Math.sin(z * 1.9), z); scene.add(l); }

      // personnages
      const A = R.mannequin({ costume: 'noir', cravate: '#caa23a', chemise: '#f2f2f4', carrure: 1.16, cheveux: 0x020202, peau: '#c98e6a', barbe: true });
      A.group.position.set(0.0, 0, 0); A.group.rotation.y = 0.08; scene.add(A.group);
      const B = R.mannequin({ costume: 'blanc', cravate: '#7b1520', chemise: '#f4f4f6', carrure: 1.05, cheveux: 0x2a190c, peau: '#e0b08c', barbe: false, taille: 0.98 });
      B.group.position.set(1.05, 0, -0.9); B.group.rotation.y = -0.3; scene.add(B.group);

      // paparazzis
      const papas = []; const rq = rng(99);
      for (let i = 0; i < o.paparazzis; i++) { const side = i % 3 ? 1 : -1, row = (i >> 1) % 2, x = side * (2.5 + row * 0.8 + rq() * 0.4), z = 0.8 - (i >> 1) * 1.15 + rq() * 0.5;
        const p = R.mannequin({ costume: i % 3 ? 'noir' : 'bleu', chemise: '#2a2a2e', cravate: null, carrure: 1.0 + rq() * 0.12, cheveux: 0x0a0806, peau: '#7a5a48', barbe: false, detail: 0, taille: 0.92 + rq() * 0.14 });
        p.group.position.set(x, row * 0.0, z); p.group.rotation.y = Math.atan2(-x, -z) + (rq() - 0.5) * 0.3; scene.add(p.group);
        const cam = new T.Mesh(new T.BoxGeometry(0.16, 0.11, 0.12), std(0x0a0a0a, 0.4, 0.6)); cam.position.set(0, 1.6 * p.group.children[0].scale.y, 0.36 * p.group.children[0].scale.y); p.group.add(cam);
        const sp = new T.Sprite(new T.SpriteMaterial({ map: etoileTex(), blending: T.AdditiveBlending, depthWrite: false, transparent: true, color: new T.Color(1, 0.95, 0.85).multiplyScalar(2.2), fog: false })); sp.scale.setScalar(0.1); sp.position.set(0, 1.62 * p.group.children[0].scale.y, 0.5 * p.group.children[0].scale.y); p.group.add(sp);
        papas.push({ p, sp, side, i, ph: rq() * 7, cad: 2.5 + rq() * 3.5, flash: 0 }); }

      // éclairage : soleil rasant (clé chaude), contre-jour rose / bleu, ambiance crépusculaire, flashs
      scene.add(new T.HemisphereLight(0x6a6fb8, 0x5a3022, 0.32));
      const cle = new T.DirectionalLight(0xff9a50, 1.55); cle.position.set(-6, 3.0, 8); cle.target.position.set(0, 1.0, 0); scene.add(cle, cle.target);
      cle.castShadow = true; cle.shadow.mapSize.set(o.ombres, o.ombres); Object.assign(cle.shadow.camera, { left: -7, right: 7, top: 5, bottom: -5, near: 1, far: 30 }); cle.shadow.bias = -0.0004; cle.shadow.normalBias = 0.03; cle.shadow.camera.updateProjectionMatrix();
      const roseR = new T.DirectionalLight(0xff5a8a, 1.3); roseR.position.set(4.5, 2.8, -9); roseR.target.position.set(0, 1.3, 0); scene.add(roseR, roseR.target);
      const bleuR = new T.DirectionalLight(0x4a7dff, 2.0); bleuR.position.set(-5, 3.2, -8); bleuR.target.position.set(0, 1.3, 0); scene.add(bleuR, bleuR.target);
      const debouch = new T.DirectionalLight(0xffd8b0, 0.5); debouch.position.set(4, 2.5, 7); scene.add(debouch, debouch.target);
      const fl = [0, 1, 2].map(() => { const l = new T.PointLight(0xfff0e0, 0, 9, 1.6); scene.add(l); return l; });

      let reflet = null; if (o.reflet) reflet = new R.Reflet(scene, { largeur: 40, profondeur: 60, y: 0, intensite: 0.2, flou: 3, centre: [0, -15], masque: [] });

      const dec = { scene, A, B, reflet, papas, palmiers, fond: ciel, cle, noms: ['A', 'B'] };
      dec.update = function (t, etat) { etat = etat || {};
        A.pose(t, Object.assign({ bras: 'repos', regard: { yaw: -0.1, pitch: 0.02 }, parle: 0 }, etat.A || {}));
        B.pose(t, Object.assign({ bras: 'repos', regard: { yaw: 0.3, pitch: 0.0 }, parle: 0 }, etat.B || {}));
        palmiers.forEach((gp, k) => gp.children[gp.children.length - 1].children.forEach((w, i) => { w.children[0].rotation.x = -0.3 + 0.04 * Math.sin(t * 0.8 + i + k) + (w.userData.p = w.userData.p == null ? w.children[0].rotation.x + 0.3 : w.userData.p); }));
        const act = [null, null, null]; let nb = 0;
        for (const q of papas) {
          const u = t * q.cad + q.ph, cell = Math.floor(u), phase = (u - cell) / q.cad;      // phase en secondes depuis le début de la case
          const on = hash(q.i * 7 + 3, cell) < 0.5; const e = on ? Math.exp(-phase * 28) * (phase < 0.25 ? 1 : 0) : 0;
          q.p.pose(t, { bras: 'photo', regard: { yaw: 0, pitch: 0.05 } });
          q.sp.material.opacity = Math.min(1, e * 1.2); q.sp.scale.setScalar(0.1 + e * 0.55); q.sp.visible = e > 0.02; q.flash = e;
          const gi = q.i % 3; if (!act[gi] || e > act[gi].flash) act[gi] = q; }
        act.forEach((q, gi) => { if (q) { q.sp.getWorldPosition(fl[gi].position); fl[gi].position.z += 0.4; fl[gi].intensity = q.flash * 3.5; } else fl[gi].intensity = 0; });
      };
      const C = R.Cine, h = [0, 1.5, 0.05];
      dec.plans = {
        portrait: C.travelling([-1.5, 1.62, 1.9], [-1.25, 1.64, 1.55], [0, 1.62, 0], 3, { handheld: 0.25, focusSur: [0, 1.62, 0], ouverture: 1.9 }),
        travelling: C.travelling([-3.0, 1.45, 5.2], [-1.9, 1.5, 3.3], h, 4, { handheld: 0.3, focusSur: h, ouverture: 1.6 }),
        contrePlongee: C.contrePlongee([-1.2, 0.45, 2.6], [0, 1.6, 0], 3, { handheld: 0.3, focusSur: [0, 1.6, 0], ouverture: 1.4 }),
        plongee: C.plongee([-1.6, 3.0, 3.0], [0, 0.9, 0], 3, { handheld: 0.3, focusSur: [0, 0.9, 0], ouverture: 1.3 }),
        rack: { d: 4, de: { pos: [-1.4, 1.5, 2.6], cible: [0.1, 1.5, 0], fov: 34 }, vers: { pos: [-1.3, 1.5, 2.55], cible: [0.1, 1.5, 0], fov: 34 }, ease: 'lin', handheld: 0.4, ouverture: 2.6, rack: { de: [2.5, 1.5, 0.0], vers: [0, 1.55, 0], t0: 0.25, t1: 0.6 } },
        orbite: { d: 5, orbite: { centre: [0, 0, 0], rayon: 3.0, a0: -0.7, a1: 0.5, hauteur: 1.5, visee: [0, 1.45, 0] }, de: { fov: 34 }, handheld: 0.2, focusSur: [0, 1.5, 0], ouverture: 1.6, ease: 'doux' },
      };
      return dec;
    },
  };
})(window);
