// Studio : bureau vitré (baie + skyline pixelisée floue) avec trois personnages Rocketbox assis, éclairage cinéma.
// Studio.construire(renderer, {persos:{M:rig,O:rig,L:rig}, layout:'hb'|'cine', ombres}) -> { scene, lumieres, regler(k, w, coul), place(layout) }
// Repère : y haut ; chaque personnage regarde +z ; la baie est derrière (z<0) ; la caméra est côté +z.
(function (g) {
  const R = g.RENDU, T = THREE, { cv, rng } = R;
  function skylineTex(seed) {
    const tex = cv(160, 320, (c, w, h) => {
      const r = rng(seed), sg = c.createLinearGradient(0, 0, 0, h);
      sg.addColorStop(0, '#2f5d8f'); sg.addColorStop(0.45, '#9fb7cf'); sg.addColorStop(0.62, '#f0c79a'); sg.addColorStop(0.72, '#f7b878'); sg.addColorStop(1, '#6f7f95');
      c.fillStyle = sg; c.fillRect(0, 0, w, h);
      const couches = [['#8fa3bd', 0.5, 0.62, 28, 70], ['#6c809d', 0.62, 0.74, 24, 90], ['#465a78', 0.78, 0.9, 18, 110], ['#2c3a55', 0.9, 1.0, 14, 120]];
      for (const [col, yb, ymax, lw, hmax] of couches) {
        for (let x = -6; x < w;) { const bw = 7 + (r() * lw) | 0, bh = 14 + (r() * hmax) | 0; const top = (h * yb + 16 - bh * (0.6 + yb * 0.5)) | 0;
          c.fillStyle = col; c.fillRect(x, Math.max(h * 0.3, top), bw, h);
          if (yb > 0.6) for (let y = Math.max(h * 0.3, top) + 3; y < h * yb + 40; y += 4) for (let xx = x + 1; xx < x + bw - 1; xx += 3) if (r() > 0.55) { c.fillStyle = r() > 0.4 ? '#ffd9a0' : '#fff3d6'; c.fillRect(xx, y, 1, 2); }
          x += bw + (r() * 3 | 0); }
      }
      const hz = c.createLinearGradient(0, h * 0.5, 0, h); hz.addColorStop(0, 'rgba(255,214,170,0)'); hz.addColorStop(1, 'rgba(255,210,160,.35)'); c.fillStyle = hz; c.fillRect(0, h * 0.5, w, h * 0.5);
    });
    tex.minFilter = tex.magFilter = T.LinearFilter; tex.generateMipmaps = false; return tex;
  }
  const boisTex = () => cv(512, 512, (c, w, h) => { const r = rng(21); c.fillStyle = '#3a2418'; c.fillRect(0, 0, w, h);
    for (let x = 0; x < w; x += 32) { c.fillStyle = `rgba(0,0,0,${0.25 + r() * 0.2})`; c.fillRect(x, 0, 3, h); c.fillStyle = `rgba(255,190,130,${0.04 + r() * 0.05})`; c.fillRect(x + 4, 0, 24, h); }
    for (let i = 0; i < 4000; i++) { c.fillStyle = `rgba(255,200,150,${r() * 0.05})`; c.fillRect(r() * w, r() * h, 1, 8 + r() * 30); } });
  const solTex = () => cv(512, 512, (c, w, h) => { const r = rng(9); c.fillStyle = '#2b2623'; c.fillRect(0, 0, w, h);
    for (let i = 0; i < 12000; i++) { c.fillStyle = `rgba(${r() > .5 ? '255,235,215' : '0,0,0'},${r() * 0.06})`; c.fillRect(r() * w, r() * h, 1 + r() * 3, 1 + r() * 3); }
    c.strokeStyle = 'rgba(0,0,0,.45)'; c.lineWidth = 2; for (let k = 0; k <= 4; k++) { c.beginPath(); c.moveTo(k * 128, 0); c.lineTo(k * 128, h); c.moveTo(0, k * 128); c.lineTo(w, k * 128); c.stroke(); } });

  g.Studio = { construire(renderer, o) {
    o = Object.assign({ ombres: 1024, layout: 'hb' }, o || {});
    const scene = new T.Scene(); scene.background = new T.Color(0x0b0f18);
    const sc = new T.Scene(); sc.add(R.ciel('mix(vec3(1.0,0.55,0.3), vec3(0.18,0.32,0.55), smoothstep(-0.1, 0.7, h))*0.9 + vec3(0.1,0.08,0.1)*step(h,0.0)', [-0.3, 0.1, -1]));
    scene.environment = R.environnement(renderer, sc);
    const std = (c, r, m, x) => new T.MeshStandardMaterial(Object.assign({ color: c, roughness: r == null ? 0.7 : r, metalness: m || 0, envMapIntensity: 0.6 }, x || {}));
    const add = (mesh, cast, recv) => { mesh.castShadow = !!cast; mesh.receiveShadow = recv !== false; scene.add(mesh); return mesh; };
    const box = (w, h, d, mat, x, y, z, cast) => { const m = new T.Mesh(new T.BoxGeometry(w, h, d), mat); m.position.set(x, y, z); return add(m, cast); };
    const ZB = -2.7;                                                       // plan de la baie
    // sol, plafond, murs
    const stex = solTex(); stex.wrapS = stex.wrapT = T.RepeatWrapping; stex.repeat.set(5, 5);
    const sol = new T.Mesh(new T.PlaneGeometry(24, 24), std(0xffffff, 0.35, 0.1, { map: stex, envMapIntensity: 0.4 })); sol.rotation.x = -Math.PI / 2; sol.receiveShadow = true; scene.add(sol);
    box(24, 0.2, 14, std(0x1b1a1c, 0.9), 0, 3.6, 2);
    const bois = boisTex(); bois.wrapS = bois.wrapT = T.RepeatWrapping; bois.repeat.set(2, 1);
    box(0.2, 3.6, 14, std(0xffffff, 0.65, 0, { map: bois }), -5.2, 1.8, 2);
    box(0.2, 3.6, 14, std(0x2a2118, 0.7, 0, { map: bois }), 5.6, 1.8, 2);
    for (const z of [-1.5, 1.0, 3.5]) box(0.05, 1.6, 0.06, new T.MeshBasicMaterial({ color: new T.Color(1, 0.75, 0.45).multiplyScalar(3.2) }), 5.46, 1.7, z);
    box(24, 3.6, 0.2, std(0x1d1f25, 0.85), 0, 1.8, 9);
    // baie vitrée : montants (entre les personnages), vitrage léger
    const alu = std(0x14161a, 0.35, 0.8);
    for (const x of [-3.4, -1.9, -0.58, 0.58, 1.9, 3.4, 4.9]) box(0.07, 3.6, 0.1, alu, x, 1.8, ZB);
    box(24, 0.09, 0.12, alu, 0, 3.45, ZB); box(24, 0.09, 0.12, alu, 0, 0.05, ZB); box(24, 0.06, 0.1, alu, 0, 2.15, ZB);
    const verre = new T.Mesh(new T.PlaneGeometry(24, 3.6), new T.MeshStandardMaterial({ color: 0x9fc4e0, roughness: 0.02, transparent: true, opacity: 0.07, envMapIntensity: 1.6, depthWrite: false }));
    verre.position.set(0, 1.8, ZB + 0.02); scene.add(verre);
    const ville = new T.Mesh(new T.PlaneGeometry(30, 60), new T.MeshBasicMaterial({ map: skylineTex(41), color: new T.Color(1.35, 1.3, 1.25), fog: false })); ville.position.set(0, 11.8, -12); scene.add(ville);
    // mobilier : étagère et plante à droite/gauche, lampe
    const bureauMat = std(0x241810, 0.28, 0, { envMapIntensity: 0.8 });
    const lampe = new T.Mesh(new T.CylinderGeometry(0.1, 0.16, 0.3, 20, 1, true), new T.MeshStandardMaterial({ color: 0xe9d3a6, side: T.DoubleSide, emissive: 0xffc070, emissiveIntensity: 0.8, roughness: 0.6 })); lampe.position.set(-2.4, 1.32, -1.6); add(lampe, false, false);
    box(0.03, 1.0, 0.03, std(0x111111, 0.3, 0.9), -2.4, 0.8, -1.6);
    for (let i = 0; i < 3; i++) box(1.8, 0.04, 0.3, bureauMat, 3.8, 0.7 + i * 0.7, -2.4);
    const r = rng(5); for (let i = 0; i < 18; i++) box(0.05 + r() * 0.05, 0.22 + r() * 0.08, 0.2, std(new T.Color().setHSL(r(), 0.3, 0.3 + r() * 0.2), 0.6), 3.1 + i * 0.09, 0.84 + (i % 3) * 0.7, -2.4);
    // bureaux : une dalle par personnage (dans le repère du personnage : bord à z = 0,12)
    const dalles = {};
    const hmap = { M: 0, O: 0.0006, L: 0.0012 };
    for (const k of ['M', 'O', 'L']) { const grp = new T.Group(); const d = new T.Mesh(new T.BoxGeometry(1.7, 0.05, 1.0), bureauMat); d.position.set(0, 0.725 + hmap[k], 0.62); d.receiveShadow = true; d.castShadow = false; grp.add(d);
      const f = new T.Mesh(new T.BoxGeometry(1.7, 0.72, 0.04), std(0x120d09, 0.5)); f.position.set(0, 0.36, 1.1); grp.add(f); grp.userData.dalle = d; dalles[k] = grp; scene.add(grp); }
    // chaise : dossier derrière chaque personnage
    const cuir = std(0x0e0b0a, 0.6, 0, { envMapIntensity: 0.15 });
    const chaises = {}; for (const k of ['M', 'O', 'L']) { const c = new T.Group(); const dos = new T.Mesh(new T.BoxGeometry(0.62, 0.8, 0.12), cuir); dos.position.set(0, 1.0, -0.26); dos.castShadow = true; c.add(dos); const as = new T.Mesh(new T.BoxGeometry(0.6, 0.1, 0.6), cuir); as.position.set(0, 0.44, 0.05); c.add(as); chaises[k] = c; scene.add(c); }
    // personnages
    const persos = o.persos; for (const k in persos) scene.add(persos[k].groupe);
    // éclairage
    const hemi = new T.HemisphereLight(0x8fa8d0, 0x5a3a28, 0.55); scene.add(hemi);
    const cle = new T.SpotLight(0xffd2a0, 2.6, 18, 0.5, 0.9, 1.0); cle.castShadow = true; cle.shadow.mapSize.set(o.ombres, o.ombres); cle.shadow.bias = -0.0003; cle.shadow.normalBias = 0.02; cle.shadow.camera.near = 1; cle.shadow.camera.far = 14; scene.add(cle, cle.target);
    const bourrage = new T.DirectionalLight(0xffe2c4, 0.45); bourrage.position.set(3, 2.5, 4); scene.add(bourrage);
    const contreR = new T.DirectionalLight(0xff6fa8, 2.0); scene.add(contreR, contreR.target);
    const contreB = new T.DirectionalLight(0x4f8cff, 2.4); scene.add(contreB, contreB.target);
    const L = { hemi, cle, bourrage, contreR, contreB };

    const st = { scene, L, persos, dalles, chaises, verre, ville };
    // mise en place : 'hb' = face caméra (légère inclinaison vers le voisin) ; 'cine' = arc de cercle autour d'une table
    const POS = { hb: { M: [-1.15, 0, 0, 0.0], O: [0, 0, 0, 0], L: [1.15, 0, 0, 0] }, cine: { M: [-1.25, 0, 0.35, 0.62], O: [0, 0, -0.2, 0.0], L: [1.25, 0, 0.35, -0.62] } };
    st.place = (layout) => { for (const k in persos) { const p = POS[layout][k]; persos[k].groupe.position.set(p[0], p[1], p[2]); persos[k].groupe.rotation.y = p[3]; dalles[k].position.set(p[0], p[1], p[2]); dalles[k].rotation.y = p[3]; chaises[k].position.set(p[0], p[1], p[2]); chaises[k].rotation.y = p[3]; } };
    st.place(o.layout);
    // éclairage pour un sujet (position monde du visage, force 0..1 de « locuteur », teinte du locuteur)
    st.eclairer = (cx, cz, force, coul, yaw) => {
      const f = 0.6 + 0.4 * force;
      cle.position.set(cx - 1.9, 2.9, cz + 3.0); cle.target.position.set(cx, 1.25, cz); cle.intensity = 2.9 * f; cle.updateMatrixWorld();
      contreR.position.set(cx - 3.0, 2.6, cz - 4); contreR.target.position.set(cx, 1.4, cz); contreB.position.set(cx + 3.0, 2.8, cz - 4); contreB.target.position.set(cx, 1.4, cz);
      contreR.intensity = 1.6 + 1.0 * force; contreB.intensity = 2.0 + 0.6 * force; hemi.intensity = 0.4 + 0.15 * force; bourrage.intensity = 0.3 + 0.2 * force;
      if (coul) { contreR.color.setRGB(1, 0.43, 0.66).lerp(coul, 0.45 * force); }
    };
    return st;
  } };
})(window);
