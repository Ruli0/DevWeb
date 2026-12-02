// RENDU.decorBureau.construire(renderer, opts) : bureau vitré, skyline pixelisée floue derrière la baie, deux personnages (mannequins).
// Repère : y haut, la caméra regarde vers -z ; la baie est à z = -3.4 ; héros A à gauche, interlocuteur B à droite, face à face.
// Retourne { scene, update(t), A, B, reflet, plans, noms }.
(function (g) {
  const R = g.RENDU = g.RENDU || {}; const T = THREE; const { cv, rng, lerp, sm } = R;

  function skylineTex(seed) {
    // 160x320 px dessinés net, agrandis en filtrage linéaire = « ville pixelisée floue » ; teinte crépuscule bleu-orangé
    const tex = cv(160, 320, (c, w, h) => {
      const r = rng(seed), sg = c.createLinearGradient(0, 0, 0, h);
      sg.addColorStop(0, '#2f5d8f'); sg.addColorStop(0.45, '#9fb7cf'); sg.addColorStop(0.62, '#f0c79a'); sg.addColorStop(0.72, '#f7b878'); sg.addColorStop(1, '#6f7f95');
      c.fillStyle = sg; c.fillRect(0, 0, w, h);
      const couches = [['#8fa3bd', 0.5, 0.62, 28, 70], ['#6c809d', 0.62, 0.74, 24, 90], ['#465a78', 0.78, 0.9, 18, 110], ['#2c3a55', 0.9, 1.0, 14, 120]];
      for (const [col, yb, ymax, lw, hmax] of couches) {
        for (let x = -6; x < w;) { const bw = 7 + (r() * lw) | 0, bh = 14 + (r() * hmax) | 0; const top = (h * yb + 16 - bh * (0.6 + yb * 0.5)) | 0;
          c.fillStyle = col; c.fillRect(x, Math.max(h * 0.3, top), bw, h); // bâtiment
          if (yb > 0.6) for (let y = Math.max(h * 0.3, top) + 3; y < h * yb + 40; y += 4) for (let xx = x + 1; xx < x + bw - 1; xx += 3) if (r() > 0.55) { c.fillStyle = r() > 0.4 ? '#ffd9a0' : '#fff3d6'; c.fillRect(xx, y, 1, 2); }
          x += bw + (r() * 3 | 0); }
      }
      const hz = c.createLinearGradient(0, h * 0.5, 0, h); hz.addColorStop(0, 'rgba(255,214,170,0)'); hz.addColorStop(1, 'rgba(255,210,160,.35)'); c.fillStyle = hz; c.fillRect(0, h * 0.5, w, h * 0.5);
    });
    tex.minFilter = tex.magFilter = T.LinearFilter; tex.generateMipmaps = false; return tex;
  }
  function boisTex() { return cv(512, 512, (c, w, h) => { const r = rng(21); c.fillStyle = '#3a2418'; c.fillRect(0, 0, w, h);
    for (let x = 0; x < w; x += 32) { c.fillStyle = `rgba(0,0,0,${0.25 + r() * 0.2})`; c.fillRect(x, 0, 3, h); c.fillStyle = `rgba(255,190,130,${0.04 + r() * 0.05})`; c.fillRect(x + 4, 0, 24, h); }
    for (let i = 0; i < 4000; i++) { c.fillStyle = `rgba(255,200,150,${r() * 0.05})`; c.fillRect(r() * w, r() * h, 1, 8 + r() * 30); } }); }
  function solTex() { return cv(512, 512, (c, w, h) => { const r = rng(9); c.fillStyle = '#2b2623'; c.fillRect(0, 0, w, h);
    for (let i = 0; i < 12000; i++) { c.fillStyle = `rgba(${r() > .5 ? '255,235,215' : '0,0,0'},${r() * 0.06})`; c.fillRect(r() * w, r() * h, 1 + r() * 3, 1 + r() * 3); }
    c.strokeStyle = 'rgba(0,0,0,.45)'; c.lineWidth = 2; for (let k = 0; k <= 4; k++) { c.beginPath(); c.moveTo(k * 128, 0); c.lineTo(k * 128, h); c.moveTo(0, k * 128); c.lineTo(w, k * 128); c.stroke(); } }); }

  R.decorBureau = {
    construire(renderer, opts) {
      const o = Object.assign({ ombres: 2048, reflet: true, interlocuteur: true }, opts || {});
      const scene = new T.Scene(); scene.background = new T.Color(0x0b0f18);
      // environnement de reflets (ciel crépusculaire)
      const sc = new T.Scene(); sc.add(R.ciel('mix(vec3(1.0,0.55,0.3), vec3(0.18,0.32,0.55), smoothstep(-0.1, 0.7, h))*0.9 + vec3(0.1,0.08,0.1)*step(h,0.0)', [-0.3, 0.1, -1]));
      scene.environment = R.environnement(renderer, sc);
      const std = (c, r, m, x) => new T.MeshStandardMaterial(Object.assign({ color: c, roughness: r == null ? 0.7 : r, metalness: m || 0, envMapIntensity: 0.6 }, x || {}));
      const add = (mesh, cast, recv) => { mesh.castShadow = cast !== false; mesh.receiveShadow = recv !== false; scene.add(mesh); return mesh; };
      const box = (w, h, d, mat, x, y, z) => { const m = new T.Mesh(new T.BoxGeometry(w, h, d), mat); m.position.set(x, y, z); return add(m); };

      // --- volume : sol, plafond, murs ---
      const stex = solTex(); stex.wrapS = stex.wrapT = T.RepeatWrapping; stex.repeat.set(5, 5);
      const sol = new T.Mesh(new T.PlaneGeometry(24, 24), std(0xffffff, 0.3, 0.1, { map: stex, envMapIntensity: 0.4 })); sol.rotation.x = -Math.PI / 2; sol.receiveShadow = true; scene.add(sol);
      box(24, 0.2, 14, std(0x1b1a1c, 0.9), 0, 3.6, 2);                                  // plafond
      const bois = boisTex(); bois.wrapS = bois.wrapT = T.RepeatWrapping; bois.repeat.set(2, 1);
      box(0.2, 3.6, 14, std(0xffffff, 0.65, 0, { map: bois }), -4.8, 1.8, 2);            // mur gauche : lames de bois
      box(0.2, 3.6, 14, std(0x2a2118, 0.7, 0, { map: bois }), 5.6, 1.8, 2);                  // mur droit : bois
      for (const z of [-1.5, 1.0, 3.5]) { box(0.05, 1.6, 0.06, new T.MeshBasicMaterial({ color: new T.Color(1, 0.75, 0.45).multiplyScalar(3.2) }), 5.46, 1.7, z); const pl = new T.PointLight(0xffb070, 0.5, 4, 2); pl.position.set(5.2, 1.7, z); scene.add(pl); }
      box(0.04, 1.3, 2.4, std(0x0d0e12, 0.5, 0.1, { envMapIntensity: 1.0 }), 5.47, 1.9, 1.2);   // grand tableau sombre
      box(24, 3.6, 0.2, std(0x1d1f25, 0.85), 0, 1.8, 9);                                // mur derrière la caméra
      // baie vitrée : montants fins + vitrage très léger
      const alu = std(0x14161a, 0.35, 0.8);
      for (let x = -4.6; x <= 5.4; x += 1.6) box(0.07, 3.6, 0.1, alu, x, 1.8, -3.4);
      box(24, 0.09, 0.12, alu, 0, 3.45, -3.4); box(24, 0.09, 0.12, alu, 0, 0.05, -3.4); box(24, 0.06, 0.1, alu, 0, 1.25, -3.4);
      const verre = new T.Mesh(new T.PlaneGeometry(24, 3.6), new T.MeshStandardMaterial({ color: 0x9fc4e0, roughness: 0.02, metalness: 0.0, transparent: true, opacity: 0.07, envMapIntensity: 1.6, depthWrite: false }));
      verre.position.set(0, 1.8, -3.38); scene.add(verre);
      // skyline (3 plans parallaxe, éclairés à plat, > 1 pour le bloom)
      const ville = [new T.Mesh(new T.PlaneGeometry(130, 65), new T.MeshBasicMaterial({ map: skylineTex(41), color: new T.Color(1.35, 1.3, 1.25), fog: false }))];
      ville[0].position.set(0, 8, -36); scene.add(ville[0]);

      // --- mobilier ---
      const bureauMat = std(0x241810, 0.28, 0.0, { envMapIntensity: 0.8 });
      box(2.6, 0.06, 1.0, bureauMat, -1.1, 0.78, -1.9); box(0.08, 0.78, 0.9, std(0x101014, 0.4, 0.6), -2.3, 0.39, -1.9); box(0.08, 0.78, 0.9, std(0x101014, 0.4, 0.6), 0.1, 0.39, -1.9);
      box(0.4, 0.015, 0.28, std(0x2a2c32, 0.4, 0.8), -0.7, 0.82, -1.95);                 // portable (dessus)
      const ecran = box(0.4, 0.26, 0.012, new T.MeshBasicMaterial({ color: new T.Color(0.55, 0.75, 1.0).multiplyScalar(1.9) }), -0.7, 0.96, -2.06); ecran.rotation.x = -0.12; ecran.castShadow = false;
      // fauteuil
      const cuir = std(0x1b1512, 0.38, 0.05, { envMapIntensity: 0.9 });
      box(0.7, 0.14, 0.7, cuir, -1.1, 0.5, -1.15); box(0.66, 0.9, 0.14, cuir, -1.1, 0.95, -0.82);
      // lampe + étagère
      const lampe = new T.Mesh(new T.CylinderGeometry(0.1, 0.16, 0.3, 20, 1, true), new T.MeshStandardMaterial({ color: 0xe9d3a6, side: T.DoubleSide, emissive: 0xffc070, emissiveIntensity: 0.8, roughness: 0.6 })); lampe.position.set(-2.1, 1.12, -2.2); add(lampe, false, false);
      box(0.03, 0.8, 0.03, std(0x111, 0.3, 0.9), -2.1, 0.8, -2.2);
      for (let i = 0; i < 3; i++) box(1.8, 0.04, 0.3, bureauMat, 3.8, 0.7 + i * 0.7, -2.8);
      const r = rng(5); for (let i = 0; i < 18; i++) box(0.05 + r() * 0.05, 0.22 + r() * 0.08, 0.2, std(new T.Color().setHSL(r(), 0.3, 0.3 + r() * 0.2), 0.6), 3.1 + i * 0.09, 0.84 + (i % 3) * 0.7, -2.8);
      // plante (feuilles planes)
      const pot = new T.Mesh(new T.CylinderGeometry(0.2, 0.15, 0.4, 20), std(0x1c1c20, 0.3, 0.2)); pot.position.set(4.7, 0.2, -2.2); add(pot);
      const feu = std(0x1e4a2a, 0.55, 0, { side: T.DoubleSide }); for (let i = 0; i < 16; i++) { const a = i * 2.4, f = new T.Mesh(new T.SphereGeometry(1, 12, 8), feu); f.scale.set(0.05, 0.35, 0.12); f.position.set(4.7 + Math.sin(a) * 0.14, 0.75 + (i % 4) * 0.12, -2.2 + Math.cos(a) * 0.14); f.rotation.set(Math.cos(a) * 0.5, a, Math.sin(a) * 0.5); add(f); }
      // plafonniers (bandes lumineuses : HDR pour bloom)
      const led = new T.MeshBasicMaterial({ color: new T.Color(1, 0.86, 0.66).multiplyScalar(3.0) });
      for (const x of [-3, -0.6, 1.8, 4.2]) { const l = new T.Mesh(new T.BoxGeometry(0.1, 0.03, 4.4), led); l.position.set(x, 3.48, 0.8); scene.add(l); }

      // --- personnages ---
      const A = R.mannequin({ costume: 'rayé', cravate: '#7b1520', chemise: '#e9ecf2', carrure: 1.16, cheveux: 0x020202, peau: '#c98e6a', barbe: true });
      A.group.position.set(-0.65, 0, 0.1); A.group.rotation.y = 0.55; scene.add(A.group);
      const B = R.mannequin({ costume: 'bleu', cravate: '#caa23a', chemise: '#dfe7f0', carrure: 1.04, cheveux: 0x1e1209, peau: '#e0b08c', barbe: false, taille: 0.97 });
      B.group.position.set(0.7, 0, 0.35); B.group.rotation.y = -0.95; scene.add(B.group);
      A.group.visible = true; B.group.visible = o.interlocuteur;

      // --- éclairage cinéma ---
      scene.add(new T.HemisphereLight(0x8fa8d0, 0x5a3a28, 0.55));                          // ambiance : ciel froid / sol chaud
      const cle = new T.SpotLight(0xffd2a0, 2.6, 18, 0.62, 0.9, 1.0); cle.position.set(-2.8, 3.1, 3.2); cle.target.position.set(-0.4, 1.3, 0); scene.add(cle, cle.target);
      cle.castShadow = true; cle.shadow.mapSize.set(o.ombres, o.ombres); cle.shadow.bias = -0.00025; cle.shadow.normalBias = 0.02; cle.shadow.camera.near = 1; cle.shadow.camera.far = 14;
      const bourrage = new T.DirectionalLight(0xffe2c4, 0.45); bourrage.position.set(3, 2.5, 4); scene.add(bourrage, bourrage.target);          // déboucheur chaud doux
      const contreR = new T.DirectionalLight(0xff6fa8, 2.0); contreR.position.set(-3.5, 2.6, -4); contreR.target.position.set(-0.4, 1.4, 0); scene.add(contreR, contreR.target); // contre-jour rose
      const contreB = new T.DirectionalLight(0x4f8cff, 2.4); contreB.position.set(3.5, 2.8, -4); contreB.target.position.set(0.3, 1.4, 0); scene.add(contreB, contreB.target); // contre-jour bleu
      const lampeL = new T.PointLight(0xffb060, 1.4, 5, 1.8); lampeL.position.set(-2.1, 1.2, -2.0); scene.add(lampeL);
      const tapis = new T.PointLight(0xffc890, 0.5, 6, 2); tapis.position.set(0, 0.3, 2.5); scene.add(tapis);

      let reflet = null;
      if (o.reflet) { reflet = new R.Reflet(scene, { largeur: 14, profondeur: 12, y: 0, intensite: 0.55, flou: 2.2, centre: [0, 0], masque: [verre, ecran] }); }

      const dec = { scene, A, B, reflet, ville, cle, noms: ['A', 'B'] };
      dec.update = function (t, etat) { etat = etat || {};
        A.pose(t, Object.assign({ bras: 'poche', regard: { yaw: -0.35, pitch: 0.02 }, parle: 0 }, etat.A || {}));
        B.pose(t, Object.assign({ bras: 'repos', regard: { yaw: 0.55, pitch: 0.0 }, parle: 0 }, etat.B || {}));
        lampeL.intensity = 1.4 + 0.03 * Math.sin(t * 3); };
      // plans de démonstration (unités : mètres)
      const C = R.Cine, heroPoitrine = [-0.62, 1.52, 0.1];
      dec.plans = {
        champContrechamp: C.champContrechamp([-0.65, 0, 0.1], [0.7, 0, 0.35], { dist: 2.0, haut: 1.6, ecart: 0.5, d: 2.2 }),
        portrait: C.travelling([-0.35, 1.68, 1.55], [-0.4, 1.68, 1.35], [-0.65, 1.66, 0.1], 3, { handheld: 0.2, focusSur: [-0.65, 1.66, 0.1], ouverture: 1.6 }),
        travelling: C.travelling([-0.2, 1.5, 4.2], [-0.45, 1.52, 2.7], heroPoitrine, 4, { handheld: 0.25, focusSur: heroPoitrine, ouverture: 1.5 }),
        contrePlongee: C.contrePlongee([-0.1, 0.55, 2.7], [-0.62, 1.55, 0.1], 3, { handheld: 0.3, focusSur: [-0.62, 1.6, 0.1], ouverture: 1.4 }),
        plongee: C.plongee([0.5, 2.5, 2.8], [-0.4, 1.0, 0.2], 3, { handheld: 0.3, focusSur: [-0.4, 1.0, 0.2], ouverture: 1.4 }),
        rack: { d: 4, de: { pos: [0.2, 1.5, 5.0], cible: [0.0, 1.5, 0.2], fov: 36 }, vers: { pos: [0.1, 1.5, 4.8], cible: [0.0, 1.5, 0.2], fov: 36 }, ease: 'lin', handheld: 0.4, ouverture: 2.2, rack: { de: [-0.7, 0.95, -2.0], vers: [-0.65, 1.58, 0.1], t0: 0.3, t1: 0.65 } },
      };
      return dec;
    },
  };
})(window);
