// RENDU.outils : textures procédurales, mannequin en costume (personnage de substitution), reflet de sol planaire.
// (THREE global r149.) Tout est déterministe : aucune dépendance à Math.random.
(function (g) {
  const R = g.RENDU = g.RENDU || {};
  const T = THREE;
  const rng = R.rng = (s) => () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
  const lerp = R.lerp = (a, b, k) => a + (b - a) * k;
  const clamp = R.clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const sm = R.sm = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  const cv = R.cv = (w, h, f, enc) => { const c = document.createElement('canvas'); c.width = w; c.height = h; f(c.getContext('2d'), w, h); const t = new T.CanvasTexture(c); if (enc !== false) t.encoding = T.sRGBEncoding; t.anisotropy = 8; return t; };

  // ---------- matériaux de costume ----------
  function rayure(base, trait, pas, bruit) {
    return cv(256, 256, (c, w, h) => {
      c.fillStyle = base; c.fillRect(0, 0, w, h); const r = rng(5);
      for (let i = 0; i < 6000; i++) { c.fillStyle = `rgba(${r() > .5 ? '255,255,255' : '0,0,0'},${r() * (bruit || .05)})`; c.fillRect(r() * w, r() * h, 1 + r() * 2, 1 + r() * 2); }
      if (trait) { c.fillStyle = trait; for (let x = pas / 2; x < w; x += pas) c.fillRect(x, 0, 1.6, h); }
    });
  }
  R.tissu = function (type) {
    const t = type === 'rayé' ? rayure('#2a2c36', 'rgba(215,220,235,.34)', 16) : type === 'bleu' ? rayure('#1b2a45', 'rgba(190,205,235,.12)', 16) : type === 'blanc' ? rayure('#e6e1d6', null, 8, .04) : rayure('#17181d', null, 8, .05);
    t.wrapS = t.wrapT = T.RepeatWrapping; return t;
  };

  // ---------- peau / visage ----------
  function peauTex(base) {
    return cv(512, 512, (c, w, h) => { const r = rng(11); c.fillStyle = base; c.fillRect(0, 0, w, h);
      for (let i = 0; i < 9000; i++) { c.fillStyle = `rgba(${r() > .5 ? '255,235,215' : '110,60,45'},${r() * .05})`; c.fillRect(r() * w, r() * h, 1 + r() * 2, 1 + r() * 2); } });
  }
  function barbeTex(col) {
    return cv(256, 256, (c, w, h) => { c.clearRect(0, 0, w, h); const r = rng(3); for (let i = 0; i < 9000; i++) { c.fillStyle = `rgba(${col},${.25 + r() * .5})`; c.fillRect(r() * w, r() * h, 1.4, 1.4); } });
  }

  // ---------- profil de torse (y, demi-largeur x, demi-épaisseur z) ----------
  function torseGeo(carrure) {
    const prof = [[0.86, 0.19, 0.115], [0.98, 0.185, 0.115], [1.12, 0.20, 0.12], [1.28, 0.25, 0.135], [1.39, 0.29, 0.14], [1.465, 0.27, 0.125], [1.52, 0.12, 0.09], [1.55, 0.07, 0.07]];
    const A = 40, pos = [], uv = [], idx = [];
    prof.forEach(([y, rx, rz], i) => { for (let a = 0; a <= A; a++) { const th = a / A * Math.PI * 2, s = Math.sin(th), c = Math.cos(th);
      pos.push(s * rx * (i > 0 && i < 6 ? carrure : 1), y, c * rz); uv.push(a / A * 3, y * 1.2); } });
    for (let i = 0; i < prof.length - 1; i++) for (let a = 0; a < A; a++) { const i0 = i * (A + 1) + a, i1 = i0 + 1, i2 = i0 + A + 1, i3 = i2 + 1; idx.push(i0, i1, i2, i1, i3, i2); }
    const geo = new T.BufferGeometry(); geo.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); geo.setAttribute('uv', new T.Float32BufferAttribute(uv, 2)); geo.setIndex(idx); geo.computeVertexNormals(); return geo;
  }
  // moitié avant seulement (plaquée sur le torse, pour dessiner chemise / cravate / revers)
  function avantGeo(base) {
    const p = base.attributes.position, A = 40, rings = p.count / (A + 1), pos = [], uv = [], idx = [], n = [];
    for (let i = 0; i < rings; i++) for (let a = 0; a <= A; a++) { const k = i * (A + 1) + a; const th = a / A * Math.PI * 2; const f = Math.abs(th - 0) < Math.PI / 2 || Math.abs(th - Math.PI * 2) < Math.PI / 2;
      pos.push(p.getX(k) * 1.004, p.getY(k), p.getZ(k) * 1.004 + 0.002); uv.push(0.5 + p.getX(k) / 0.62, (p.getY(k) - 0.86) / 0.69); }
    for (let i = 0; i < rings - 1; i++) for (let a = 0; a < A; a++) { const th = (a + 0.5) / A * Math.PI * 2; if (Math.cos(th) < 0.12) continue; const i0 = i * (A + 1) + a, i1 = i0 + 1, i2 = i0 + A + 1, i3 = i2 + 1; idx.push(i0, i1, i2, i1, i3, i2); }
    const geo = new T.BufferGeometry(); geo.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); geo.setAttribute('uv', new T.Float32BufferAttribute(uv, 2)); geo.setIndex(idx); geo.computeVertexNormals(); return geo;
  }
  function facadeTex(o) {
    return cv(512, 512, (c, w, h) => {
      c.clearRect(0, 0, w, h);
      const X = (x) => (0.5 + x / 0.62) * w, Y = (y) => (1 - (y - 0.86) / 0.69) * h; // même mapping que l'UV
      const col = o.chemise || '#eef0f4', cravate = o.cravate || '#7d1620', rev = o.costume === 'blanc' ? '#d9d4c8' : '#22232b';
      // chemise (V)
      c.fillStyle = col; c.beginPath(); c.moveTo(X(-0.075), Y(1.50)); c.lineTo(X(0.075), Y(1.50)); c.lineTo(X(0.03), Y(1.13)); c.lineTo(X(-0.03), Y(1.13)); c.closePath(); c.fill();
      const sh = c.createLinearGradient(X(-.1), 0, X(.1), 0); sh.addColorStop(0, 'rgba(0,0,0,.18)'); sh.addColorStop(.5, 'rgba(0,0,0,0)'); sh.addColorStop(1, 'rgba(0,0,0,.22)'); c.fillStyle = sh; c.fill();
      // cravate
      if (cravate) { c.fillStyle = cravate; c.beginPath(); c.moveTo(X(-.018), Y(1.5)); c.lineTo(X(.018), Y(1.5)); c.lineTo(X(.022), Y(1.46)); c.lineTo(X(.04), Y(1.16)); c.lineTo(X(0), Y(1.10)); c.lineTo(X(-.04), Y(1.16)); c.lineTo(X(-.022), Y(1.46)); c.closePath(); c.fill();
        c.fillStyle = 'rgba(255,255,255,.12)'; c.fillRect(X(-.012), Y(1.46), X(.012) - X(-.012), Y(1.18) - Y(1.46)); }
      // revers
      for (const m of [-1, 1]) { c.fillStyle = rev; c.beginPath(); c.moveTo(X(m * .085), Y(1.52)); c.lineTo(X(m * .19), Y(1.40)); c.lineTo(X(m * .13), Y(1.33)); c.lineTo(X(m * .095), Y(1.22)); c.lineTo(X(m * .02), Y(1.07)); c.lineTo(X(m * .025), Y(1.2)); c.lineTo(X(m * .045), Y(1.36)); c.closePath(); c.fill();
        c.strokeStyle = 'rgba(255,255,255,.18)'; c.lineWidth = 2; c.stroke(); }
      // boutons
      c.fillStyle = '#0b0b0e'; c.beginPath(); c.arc(X(0.0), Y(1.05), 5, 0, 7); c.fill(); c.beginPath(); c.arc(X(0.0), Y(0.97), 5, 0, 7); c.fill();
      // pochette
      c.fillStyle = '#f2f2f6'; c.beginPath(); c.moveTo(X(-.2), Y(1.27)); c.lineTo(X(-.14), Y(1.27)); c.lineTo(X(-.15), Y(1.31)); c.lineTo(X(-.19), Y(1.31)); c.closePath(); c.fill();
    });
  }

  // ---------- mannequin ----------
  // opts : { costume:'rayé'|'noir'|'bleu'|'blanc', chemise, cravate, peau, cheveux, barbe, carrure (1 = normal, 1.12 = musclé), taille, detail (0|1), lunettes, lacet }
  R.mannequin = function (opts) {
    const o = Object.assign({ costume: 'rayé', peau: '#d9a07c', cheveux: 0x1b1410, barbe: true, carrure: 1.12, taille: 1, detail: 1 }, opts || {});
    const group = new T.Group(), body = new T.Group(); group.add(body); body.scale.setScalar(o.taille);
    const cast = (m) => { m.castShadow = true; m.receiveShadow = true; return m; };
    const suitTex = R.tissu(o.costume);
    const suit = new T.MeshStandardMaterial({ map: suitTex, roughness: 0.72, metalness: 0.0 });
    const pants = new T.MeshStandardMaterial({ map: suitTex, roughness: 0.78 });
    const skinT = peauTex(o.peau), skin = new T.MeshStandardMaterial({ map: skinT, roughness: 0.52, emissive: 0x3a1a10, emissiveIntensity: 0.35 });
    const shoe = new T.MeshStandardMaterial({ color: 0x0c0a0a, roughness: 0.28, metalness: 0.15 });
    const shirt = new T.MeshStandardMaterial({ color: o.chemise ? new T.Color(o.chemise) : 0xeef0f4, roughness: 0.6 });
    // jambes
    const jambe = (m) => { const l = new T.Mesh(new T.CylinderGeometry(0.072, 0.05, 0.92, 20), pants); l.position.set(m * 0.1, 0.46, 0); body.add(cast(l));
      const s = new T.Mesh(new T.SphereGeometry(0.5, 20, 14), shoe); s.scale.set(0.115, 0.07, 0.28); s.position.set(m * 0.105, 0.05, 0.07); body.add(cast(s)); return l; };
    jambe(-1); jambe(1);
    const bassin = new T.Mesh(new T.CylinderGeometry(0.19, 0.185, 0.2, 28), pants); bassin.scale.z = 0.62; bassin.position.y = 0.92; body.add(cast(bassin));
    // torse
    const tg = torseGeo(o.carrure), torse = cast(new T.Mesh(tg, suit)); body.add(torse);
    const front = new T.Mesh(avantGeo(tg), new T.MeshStandardMaterial({ map: facadeTex(o), transparent: true, roughness: 0.65, alphaTest: 0.02, polygonOffset: true, polygonOffsetFactor: -2 })); front.receiveShadow = true; body.add(front);
    // cou
    const cou = new T.Mesh(new T.CylinderGeometry(0.058, 0.066, 0.14, 20), skin); cou.position.set(0, 1.56, 0.005); body.add(cast(cou));
    const col = new T.Mesh(new T.TorusGeometry(0.066, 0.016, 8, 24), shirt); col.rotation.x = Math.PI / 2; col.position.set(0, 1.5, 0.005); body.add(col);
    // bras (IK à deux segments)
    const L1 = 0.31, L2 = 0.29; const bras = [];
    const cyl = (rt, rb, mt) => { const m = new T.Mesh(new T.CylinderGeometry(rt, rb, 1, 18), mt); body.add(cast(m)); return m; };
    for (const m of [-1, 1]) {
      const b = { m, haut: cyl(0.067 * o.carrure, 0.056, suit), avant: cyl(0.055, 0.042, suit), poignet: cyl(0.044, 0.044, shirt),
        epaule: new T.Mesh(new T.SphereGeometry(0.074 * o.carrure, 20, 14), suit), coude: new T.Mesh(new T.SphereGeometry(0.056, 14, 10), suit), main: new T.Mesh(new T.SphereGeometry(0.5, 16, 12), skin) };
      b.main.scale.set(0.085, 0.045, 0.11); [b.epaule, b.coude, b.main].forEach(x => body.add(cast(x))); bras.push(b);
    }
    const _y = new T.Vector3(0, 1, 0);
    const seg = (mesh, A, B, ext) => { const d = new T.Vector3().subVectors(B, A), len = d.length(); mesh.position.copy(A).addScaledVector(d, 0.5); mesh.scale.set(1, len + (ext || 0), 1); mesh.quaternion.setFromUnitVectors(_y, d.normalize()); };
    // tête
    const tete = new T.Group(); tete.position.set(0, 1.63, 0.012); body.add(tete);
    const crane = new T.Mesh(new T.SphereGeometry(1, 40, 30), skin); crane.scale.set(0.097, 0.124, 0.109); crane.position.y = 0.095; tete.add(cast(crane));
    const machoire = new T.Mesh(new T.SphereGeometry(1, 32, 22), skin); machoire.scale.set(0.09, 0.088, 0.096); machoire.position.set(0, 0.0, 0.012); tete.add(cast(machoire));
    const menton = new T.Mesh(new T.SphereGeometry(1, 20, 14), skin); menton.scale.set(0.04, 0.026, 0.03); menton.position.set(0, -0.06, 0.07); tete.add(cast(menton));
    const hair = new T.MeshStandardMaterial({ color: o.cheveux, roughness: 0.9, envMapIntensity: 0.15 });
    const cheveux = new T.Mesh(new T.SphereGeometry(1, 36, 24, 0, Math.PI * 2, 0, Math.PI * 0.47), hair); cheveux.scale.set(0.104, 0.134, 0.119); cheveux.position.set(0, 0.098, -0.008); cheveux.rotation.x = 0.12; tete.add(cast(cheveux));
    // la face
    let bouche = null, paupieres = [], yeux = [];
    if (o.detail) {
      const nez = new T.Mesh(new T.SphereGeometry(1, 16, 12), skin); nez.scale.set(0.015, 0.032, 0.026); nez.position.set(0, 0.058, 0.112); nez.rotation.x = 0.35; tete.add(nez);
      const bout = new T.Mesh(new T.SphereGeometry(1, 14, 10), skin); bout.scale.set(0.022, 0.017, 0.02); bout.position.set(0, 0.032, 0.123); tete.add(bout);
      for (const m of [-1, 1]) {
        const ail = new T.Mesh(new T.SphereGeometry(1, 10, 8), skin); ail.scale.set(0.011, 0.014, 0.014); ail.position.set(m * 0.017, 0.036, 0.108); tete.add(ail);
        const orb = new T.Mesh(new T.SphereGeometry(1, 20, 14), new T.MeshStandardMaterial({ color: 0xb98a78, map: skinT, roughness: 0.7 })); orb.scale.set(0.03, 0.02, 0.018); orb.position.set(m * 0.038, 0.088, 0.093); if (false) tete.add(orb);
        const oeil = new T.Group(); oeil.position.set(m * 0.038, 0.088, 0.098);
        const sc = new T.Mesh(new T.SphereGeometry(0.0125, 18, 14), new T.MeshStandardMaterial({ color: 0xf1ede8, roughness: 0.25 })); oeil.add(sc);
        const ir = new T.Mesh(new T.SphereGeometry(0.0078, 14, 10), new T.MeshStandardMaterial({ color: 0x35271c, roughness: 0.2, metalness: 0.2 })); ir.position.z = 0.0085; oeil.add(ir);
        const pu = new T.Mesh(new T.SphereGeometry(0.0038, 10, 8), new T.MeshBasicMaterial({ color: 0x000000 })); pu.position.z = 0.0145; oeil.add(pu); tete.add(oeil); yeux.push(oeil);
        const pau = new T.Mesh(new T.SphereGeometry(0.0138, 18, 12, 0, Math.PI * 2, 0, Math.PI * 0.5), skin); pau.position.set(m * 0.038, 0.088, 0.098); pau.rotation.x = 0.0; tete.add(pau); paupieres.push(pau);
        const sourcil = new T.Mesh(new T.BoxGeometry(0.052, 0.011, 0.02), hair); sourcil.position.set(m * 0.04, 0.118, 0.104); sourcil.rotation.z = -m * 0.12; sourcil.rotation.y = m * 0.4; tete.add(sourcil);
        const oreille = new T.Mesh(new T.SphereGeometry(1, 12, 10), skin); oreille.scale.set(0.01, 0.026, 0.017); oreille.position.set(m * 0.088, 0.065, -0.006); tete.add(oreille);
        const pomm = new T.Mesh(new T.SphereGeometry(1, 14, 10), skin); pomm.scale.set(0.034, 0.02, 0.012); pomm.position.set(m * 0.052, 0.04, 0.09); 
      }
      const bg = new T.Group(); bg.position.set(0, -0.003, 0.1); tete.add(bg);
      const bi = new T.Mesh(new T.SphereGeometry(1, 20, 12), new T.MeshStandardMaterial({ color: 0x8c4c42, roughness: 0.5 })); bi.scale.set(0.03, 0.0055, 0.011); bi.position.set(0, -0.006, 0); bg.add(bi);
      const bs = new T.Mesh(new T.SphereGeometry(1, 20, 12), new T.MeshStandardMaterial({ color: 0x9a554a, roughness: 0.5 })); bs.scale.set(0.032, 0.0062, 0.011); bs.position.set(0, 0.0035, 0); bg.add(bs);
      const cav = new T.Mesh(new T.SphereGeometry(1, 16, 10), new T.MeshBasicMaterial({ color: 0x1c0806 })); cav.scale.set(0.024, 0.001, 0.006); cav.position.set(0, -0.0005, -0.001); bg.add(cav);
      bouche = { bg, bi, cav };
      if (o.barbe) { const bm = new T.Mesh(new T.SphereGeometry(1, 36, 20, Math.PI / 2 - 1.3, 2.6, Math.PI * 0.46, Math.PI * 0.4), new T.MeshStandardMaterial({ map: barbeTex('18,12,9'), transparent: true, roughness: 0.9, depthWrite: false })); bm.scale.set(0.0925, 0.09, 0.0985); bm.position.set(0, 0.0, 0.012); tete.add(bm); }
    }
    // pose
    const S = [new T.Vector3(-0.262 * o.carrure, 1.405, -0.005), new T.Vector3(0.262 * o.carrure, 1.405, -0.005)];
    const PRES = {
      repos: (m, t) => [new T.Vector3(m * 0.275, 0.88, 0.09), new T.Vector3(m * 0.5, -0.4, -0.7)],
      poche: (m) => [new T.Vector3(m * 0.19, 0.95, 0.12), new T.Vector3(m * 1.0, 0.0, -0.9)],
      croises: (m) => [new T.Vector3(-m * 0.17, 1.2 - (m > 0 ? 0.0 : 0.04), 0.2 + (m > 0 ? 0.03 : 0)), new T.Vector3(m * 0.15, -1.0, 0.2)],
      geste: (m, t) => m > 0 ? [new T.Vector3(0.25 + 0.04 * Math.sin(t * 2.7), 1.27 + 0.06 * Math.sin(t * 3.9), 0.32 + 0.05 * Math.sin(t * 2.1)), new T.Vector3(0.5, -0.7, -0.5)] : [new T.Vector3(-0.275, 0.88, 0.09), new T.Vector3(-0.5, -0.4, -0.7)],
      photo: (m, t) => [new T.Vector3(m * 0.055 + 0.01 * Math.sin(t * 5 + m), 1.6, 0.27), new T.Vector3(m * 1.0, -0.6, 0.0)],
      boutonne: (m, t) => m > 0 ? [new T.Vector3(0.06, 1.12, 0.17), new T.Vector3(0.8, -0.3, -0.4)] : [new T.Vector3(-0.275, 0.88, 0.09), new T.Vector3(-0.5, -0.4, -0.7)],
    };
    const E = new T.Vector3(), tmp = new T.Vector3(), tmp2 = new T.Vector3();
    function ik(S0, H, pole) {
      const d = tmp.subVectors(H, S0), D = clamp(d.length(), 0.08, L1 + L2 - 0.004), dir = d.clone().normalize();
      const a = (L1 * L1 - L2 * L2 + D * D) / (2 * D), h = Math.sqrt(Math.max(0, L1 * L1 - a * a));
      const p = pole.clone().sub(dir.clone().multiplyScalar(pole.dot(dir))).normalize();
      return S0.clone().addScaledVector(dir, a).addScaledVector(p, h);
    }
    const api = {
      group, tete, hauteur: 1.85 * o.taille,
      // réglages : bras (nom ou {de, vers, k}), regard {yaw, pitch}, parle 0..1, souffle, clignement automatique
      pose(t, p) {
        p = p || {}; const br = p.bras || 'repos', k = p.k == null ? 1 : p.k, souffle = Math.sin(t * 1.7) * 0.5 + 0.5;
        torse.scale.set(1 + 0.006 * souffle, 1, 1 + 0.01 * souffle); front.scale.copy(torse.scale);
        const shift = Math.sin(t * 0.45) * 0.01; body.position.x = shift; body.rotation.z = -shift * 0.12;
        for (const b of bras) {
          const idx = b.m < 0 ? 0 : 1; const nm = typeof br === 'string' ? br : br.vers;
          let [H, pole] = PRES[nm] ? PRES[nm](b.m, t) : PRES.repos(b.m, t);
          if (typeof br === 'object' && br.de && PRES[br.de]) { const [H0, p0] = PRES[br.de](b.m, t); H = H0.lerp(H, br.k); pole = p0.lerp(pole, br.k); }
          H.y += 0.004 * Math.sin(t * 1.7 + b.m);
          const Sx = S[idx], Eb = ik(Sx, H, pole);
          seg(b.haut, Sx, Eb); seg(b.avant, Eb, H); b.epaule.position.copy(Sx); b.coude.position.copy(Eb);
          const fd = tmp2.subVectors(H, Eb).normalize(); b.main.position.copy(H).addScaledVector(fd, 0.04); b.main.quaternion.setFromUnitVectors(new T.Vector3(0, 0, 1), fd);
          seg(b.poignet, H.clone().addScaledVector(fd, -0.09), H.clone().addScaledVector(fd, -0.03));
        }
        // tête : regard + micro-mouvements
        const rg = p.regard || { yaw: 0, pitch: 0 }, parle = p.parle || 0;
        tete.rotation.y = rg.yaw + Math.sin(t * 0.7) * 0.03 + parle * Math.sin(t * 2.3) * 0.03;
        tete.rotation.x = rg.pitch + Math.sin(t * 0.9 + 1) * 0.015 + parle * Math.sin(t * 3.1) * 0.02;
        tete.rotation.z = Math.sin(t * 0.55) * 0.012;
        if (bouche) {
          const ouv = parle * (0.5 + 0.5 * Math.abs(Math.sin(t * 11))); bouche.bi.position.y = -0.006 - ouv * 0.012; bouche.cav.scale.y = 0.001 + ouv * 0.011; bouche.cav.position.y = -0.0005 - ouv * 0.005;
          const bl = (t % 3.7) < 0.12 ? 1 - Math.abs(((t % 3.7) / 0.12) * 2 - 1) : 0;
          paupieres.forEach(pa => { pa.rotation.x = -0.55 * (1 - bl) + (p.paupiere || 0.1) - bl * 0.0; pa.scale.y = 1; });
          // les paupières : demi-sphère haute, qu'on abaisse en clignant
          paupieres.forEach(pa => { pa.rotation.x = lerp(-1.25, 0.1, bl * 0.98 + (p.paupiere || 0.0)); });
          const gx = (p.regardOeil ? p.regardOeil.x : rg.yaw * 0.6), gy = p.regardOeil ? p.regardOeil.y : rg.pitch * 0.6;
          yeux.forEach(y => { y.rotation.y = gx * 0.5; y.rotation.x = -gy * 0.5; });
        }
      },
      materiaux: { suit, skin, shirt },
    };
    api.pose(0, {});
    return api;
  };

  // ---------- reflet planaire du sol (Reflector minimal + flou + Fresnel) ----------
  // new RENDU.Reflet(scene, { largeur, profondeur, y, intensite, flou, teinte, masque }) ; .render(renderer, camera) avant le rendu principal.
  R.Reflet = class {
    constructor(scene, o) {
      this.o = Object.assign({ largeur: 30, profondeur: 30, y: 0, intensite: 0.55, flou: 3.0, echelle: 0.5, centre: [0, 0], ordre: 1 }, o || {});
      const op = this.o; this.scene = scene; this.rt = new T.WebGLRenderTarget(512, 512, { type: T.HalfFloatType, minFilter: T.LinearFilter, magFilter: T.LinearFilter, depthBuffer: true });
      this.vcam = new T.PerspectiveCamera(); this.tm = new T.Matrix4(); this.size = new T.Vector2();
      const geo = new T.PlaneGeometry(op.largeur, op.profondeur); geo.rotateX(-Math.PI / 2);
      this.mat = new T.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
        uniforms: { tR: { value: this.rt.texture }, tm: { value: this.tm }, inten: { value: op.intensite }, flou: { value: op.flou }, texel: { value: new T.Vector2(1 / 512, 1 / 512) }, teinte: { value: new T.Color(op.teinte || 0xffffff) }, cam: { value: new T.Vector3() }, fade: { value: op.fade || 8 } },
        vertexShader: 'varying vec4 vP; varying vec3 vW; uniform mat4 tm; void main(){ vec4 w = modelMatrix*vec4(position,1.0); vW = w.xyz; vP = tm*w; gl_Position = projectionMatrix*viewMatrix*w; }',
        fragmentShader: `varying vec4 vP; varying vec3 vW; uniform sampler2D tR; uniform float inten, flou, fade; uniform vec2 texel; uniform vec3 teinte, cam;
          void main(){ vec2 uv = vP.xy/vP.w; vec3 c = vec3(0.0); float s = 0.0;
            vec3 V = normalize(cam - vW); float fr = 0.25 + 0.75*pow(1.0 - clamp(V.y, 0.0, 1.0), 3.0);
            float dist = length(cam - vW); vec2 pr = texel*flou*(0.4 + dist*0.05);
            for (int i = -2; i <= 2; i++) for (int j = -2; j <= 2; j++){ float w = 1.0/(1.0+float(i*i+j*j)); c += texture2D(tR, uv + vec2(float(i),float(j))*pr).rgb*w; s += w; }
            c /= s; gl_FragColor = vec4(c*teinte, clamp(inten*fr, 0.0, 1.0)); }` });
      this.mesh = new T.Mesh(geo, this.mat); this.mesh.position.set(op.centre[0], op.y + 0.002, op.centre[1]); this.mesh.renderOrder = 1; scene.add(this.mesh);
    }
    resize(W, H) { const s = this.o.echelle; this.rt.setSize(Math.round(W * s), Math.round(H * s)); this.mat.uniforms.texel.value.set(1 / this.rt.width, 1 / this.rt.height); }
    render(renderer, camera) {
      const y = this.o.y, v = this.vcam; camera.updateMatrixWorld();
      const p = new T.Vector3().setFromMatrixPosition(camera.matrixWorld), fwd = new T.Vector3(0, 0, -1).transformDirection(camera.matrixWorld), up = new T.Vector3(0, 1, 0).transformDirection(camera.matrixWorld);
      const rp = p.clone(); rp.y = 2 * y - rp.y; const look = p.clone().add(fwd); look.y = 2 * y - look.y; const ru = up.clone(); ru.y *= -1;
      v.position.copy(rp); v.up.copy(ru); v.lookAt(look); v.fov = camera.fov; v.aspect = camera.aspect; v.near = camera.near; v.far = camera.far; v.updateProjectionMatrix(); v.updateMatrixWorld(); v.matrixWorldInverse.copy(v.matrixWorld).invert();
      this.tm.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1); this.tm.multiply(v.projectionMatrix).multiply(v.matrixWorldInverse);
      this.mat.uniforms.cam.value.copy(p);
      this.mesh.visible = false; const hid = this.cache = this.cache || []; hid.length = 0;
      for (const c of this.o.masque || []) { hid.push([c, c.visible]); c.visible = false; }
      const rt0 = renderer.getRenderTarget(); renderer.setRenderTarget(this.rt); renderer.clear(); renderer.render(this.scene, v); renderer.setRenderTarget(rt0);
      for (const [c, vis] of hid) c.visible = vis; this.mesh.visible = true;
    }
  };

  // ---------- ciel dégradé (dôme) + environnement PMREM ----------
  R.ciel = function (stops, soleil) {
    const m = new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, fog: false,
      uniforms: { sol: { value: new T.Vector3(...(soleil || [0, 0.1, -1])).normalize() } },
      vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }',
      fragmentShader: `varying vec3 vD; uniform vec3 sol; void main(){ float h = vD.y; vec3 c = ${stops};
        float s = max(dot(normalize(vD), sol), 0.0); c += vec3(1.0,0.62,0.3)*pow(s, 12.0)*0.55 + vec3(1.0,0.85,0.6)*pow(s, 250.0)*6.0; gl_FragColor = vec4(c, 1.0); }` });
    return new T.Mesh(new T.SphereGeometry(150, 32, 16), m);
  };
  R.environnement = function (renderer, sceneCiel) { const pm = new T.PMREMGenerator(renderer); const e = pm.fromScene(sceneCiel, 0.04).texture; pm.dispose(); return e; };
})(window);
