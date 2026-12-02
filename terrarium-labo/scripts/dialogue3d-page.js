// Page 3D (three.js r149, global THREE) : deux personnages en buste, bureau, caméra champ / contre-champ.
// Déterministe : tout est fonction de maj(t). Appelé par scripts/dialogue3d.js (window.SPEC = lignes minutées).
(function () {
  const W = 1080, H = 1920;
  const g = (x, s) => Math.exp(-(x * x) / (2 * s * s));
  const sm = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  const lerp = (a, b, k) => a + (b - a) * k;
  const rng = (s) => () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
  const cv = (w, h, f) => { const c = document.createElement('canvas'); c.width = w; c.height = h; f(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.encoding = THREE.sRGBEncoding; t.anisotropy = 8; return t; };

  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setSize(W, H); renderer.setPixelRatio(1);
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.outputEncoding = THREE.sRGBEncoding; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
  document.getElementById('gl').appendChild(renderer.domElement);
  const scene = new THREE.Scene(); scene.background = new THREE.Color(0x10141c);
  const cam = new THREE.PerspectiveCamera(32, W / H, 0.1, 200);

  // ---------- types ----------
  const TYPES = {
    recruteur: { peau: [0xe9b896, 0xc98d68], cheveux: 0x15131a, sourcil: 0x17151a, iris: 0x5b7ea3, barbe: 0, offX: 0 },
    candidat: { peau: [0xf0c4a0, 0xcf966f], cheveux: 0x4e2c16, sourcil: 0x3d2312, iris: 0x4f7a3a, barbe: 1, offX: 60 } };
  const EMO = { neutre: { b: 0, t: 0, s: 0.1, y: 1 }, sourire: { b: 0.04, t: -0.12, s: 1, y: 0.82 }, doute: { b: 0.1, t: 0.28, s: -0.25, y: 0.9 },
    gene: { b: 0.14, t: -0.32, s: -0.5, y: 1 }, surpris: { b: 0.22, t: -0.05, s: 0.25, y: 1.25 } };

  // ---------- tenue peinte à plat (vue de face), plaquée sur le torse ----------
  function tenueTex(type) {
    return cv(1024, 1024, (c, w, h) => {
      const X = (x) => (x + 3.4) / 6.8 * w, Y = (y) => (0.95 - y) / 5.4 * h, R = rng(7);
      if (type === 'recruteur') {
        const f = c.createLinearGradient(0, 0, w, 0); f.addColorStop(0, '#3b3d4b'); f.addColorStop(.5, '#25262f'); f.addColorStop(1, '#14151b'); c.fillStyle = f; c.fillRect(0, 0, w, h);
        c.strokeStyle = 'rgba(210,215,235,.22)'; c.lineWidth = 2; for (let x = 0; x < w; x += 15) { c.beginPath(); c.moveTo(x, 0); c.lineTo(x, h); c.stroke(); }
        // chemise (V)
        c.fillStyle = '#dfe6f2'; c.beginPath(); c.moveTo(X(-.72), Y(.8)); c.lineTo(X(.72), Y(.8)); c.lineTo(X(.0), Y(-1.5)); c.closePath(); c.fill();
        const sg = c.createLinearGradient(X(-.7), 0, X(.7), 0); sg.addColorStop(0, 'rgba(0,0,0,.22)'); sg.addColorStop(.5, 'rgba(255,255,255,0)'); sg.addColorStop(1, 'rgba(0,0,0,.28)'); c.fillStyle = sg; c.fill();
        // revers
        for (const m of [-1, 1]) { c.beginPath(); c.moveTo(X(m * .78), Y(.82)); c.lineTo(X(m * .02), Y(-1.55)); c.lineTo(X(m * 1.55), Y(-2.2)); c.lineTo(X(m * 1.75), Y(-.55)); c.closePath();
          const lg = c.createLinearGradient(X(m * .2), 0, X(m * 1.7), 0); lg.addColorStop(0, '#3a3c49'); lg.addColorStop(1, '#2a2b35'); c.fillStyle = lg; c.fill();
          c.save(); c.clip(); c.strokeStyle = 'rgba(210,215,235,.2)'; c.lineWidth = 2; for (let x = 0; x < w; x += 15) { c.beginPath(); c.moveTo(x, 0); c.lineTo(x, h); c.stroke(); } c.restore();
          c.strokeStyle = 'rgba(255,255,255,.35)'; c.lineWidth = 3; c.setLineDash([9, 8]); c.beginPath(); c.moveTo(X(m * .8), Y(.78)); c.lineTo(X(m * .06), Y(-1.5)); c.stroke(); c.setLineDash([]);
          c.strokeStyle = 'rgba(0,0,0,.55)'; c.lineWidth = 5; c.beginPath(); c.moveTo(X(m * .78), Y(.82)); c.lineTo(X(m * .02), Y(-1.55)); c.stroke(); }
        // col de chemise
        for (const m of [-1, 1]) { c.fillStyle = m < 0 ? '#eef2f9' : '#cdd7e8'; c.beginPath(); c.moveTo(X(m * .7), Y(.85)); c.lineTo(X(m * .12), Y(.2)); c.lineTo(X(m * .55), Y(-.35)); c.lineTo(X(m * .95), Y(.2)); c.closePath(); c.fill(); }
        // cravate rouge à pois
        c.fillStyle = '#8f1d24'; c.beginPath(); c.moveTo(X(-.2), Y(.25)); c.lineTo(X(.2), Y(.25)); c.lineTo(X(.17), Y(-.05)); c.lineTo(X(.0), Y(-.1)); c.lineTo(X(-.17), Y(-.05)); c.closePath(); c.fill();
        c.beginPath(); c.moveTo(X(-.17), Y(-.1)); c.lineTo(X(.17), Y(-.1)); c.lineTo(X(.34), Y(-2.15)); c.lineTo(X(0), Y(-2.5)); c.lineTo(X(-.34), Y(-2.15)); c.closePath();
        const tg = c.createLinearGradient(X(-.35), 0, X(.35), 0); tg.addColorStop(0, '#b02a31'); tg.addColorStop(.55, '#8f1d24'); tg.addColorStop(1, '#5e1016'); c.fillStyle = tg; c.fill();
        c.save(); c.clip(); c.fillStyle = 'rgba(235,170,160,.8)'; for (let yy = -.2; yy > -2.5; yy -= .22) for (let xx = -.4; xx < .45; xx += .2) { c.beginPath(); c.arc(X(xx + (Math.round((yy + .2) / -.22) % 2 ? .1 : 0)), Y(yy), 4.5, 0, 7); c.fill(); } c.restore();
        // boutons, pochette
        c.fillStyle = '#0d0d11'; for (const [x, y] of [[0, -3.35], [0, -3.85]]) { c.beginPath(); c.arc(X(x), Y(y), 11, 0, 7); c.fill(); }
        c.fillStyle = '#f3f3f6'; c.beginPath(); c.moveTo(X(1.5), Y(-1.15)); c.lineTo(X(1.95), Y(-1.15)); c.lineTo(X(1.9), Y(-1.4)); c.lineTo(X(1.55), Y(-1.4)); c.closePath(); c.fill();
      } else {
        const f = c.createLinearGradient(0, 0, w, 0); f.addColorStop(0, '#7a4b28'); f.addColorStop(.5, '#4f2f17'); f.addColorStop(1, '#2a180b'); c.fillStyle = f; c.fillRect(0, 0, w, h);
        for (let i = 0; i < 2500; i++) { c.fillStyle = `rgba(${R() > .5 ? '255,220,170' : '0,0,0'},${R() * .07})`; c.fillRect(R() * w, R() * h, 2 + R() * 14, 1); }
        // t-shirt noir moulé
        c.fillStyle = '#17171c'; c.beginPath(); c.moveTo(X(-.9), Y(.85)); c.quadraticCurveTo(X(0), Y(-.7), X(.9), Y(.85)); c.lineTo(X(1.6), Y(-4.6)); c.lineTo(X(-1.6), Y(-4.6)); c.closePath(); c.fill();
        const tg = c.createLinearGradient(X(-1.6), 0, X(1.6), 0); tg.addColorStop(0, 'rgba(0,0,0,.35)'); tg.addColorStop(.5, 'rgba(255,255,255,.07)'); tg.addColorStop(1, 'rgba(0,0,0,.4)'); c.fillStyle = tg; c.fill();
        c.fillStyle = 'rgba(255,255,255,.05)'; for (const m of [-1, 1]) { c.beginPath(); c.ellipse(X(m * .85), Y(-1.2), 120, 60, m * .2, 0, 7); c.fill(); }
        c.strokeStyle = 'rgba(0,0,0,.6)'; c.lineWidth = 6; c.beginPath(); c.moveTo(X(0), Y(-.55)); c.lineTo(X(0), Y(-3)); c.stroke();
        // col rond du t-shirt
        c.strokeStyle = '#0c0c10'; c.lineWidth = 16; c.beginPath(); c.moveTo(X(-.82), Y(.8)); c.quadraticCurveTo(X(0), Y(-.6), X(.82), Y(.8)); c.stroke();
        // revers cuir
        for (const m of [-1, 1]) { c.beginPath(); c.moveTo(X(m * 1.0), Y(.85)); c.lineTo(X(m * .7), Y(-1.3)); c.lineTo(X(m * 1.5), Y(-3.3)); c.lineTo(X(m * 2.1), Y(-1.4)); c.lineTo(X(m * 1.9), Y(-.2)); c.closePath();
          const lg = c.createLinearGradient(X(m * .7), 0, X(m * 2.1), 0); lg.addColorStop(0, '#6b4122'); lg.addColorStop(1, '#8a5630'); c.fillStyle = lg; c.fill();
          c.strokeStyle = 'rgba(255,230,190,.35)'; c.lineWidth = 4; c.stroke(); c.strokeStyle = 'rgba(0,0,0,.6)'; c.lineWidth = 3; c.setLineDash([10, 8]); c.beginPath(); c.moveTo(X(m * 1.05), Y(.7)); c.lineTo(X(m * .78), Y(-1.3)); c.lineTo(X(m * 1.5), Y(-3.1)); c.stroke(); c.setLineDash([]); }
        // chaîne
        c.strokeStyle = '#e6c35a'; c.lineWidth = 7; c.beginPath(); c.moveTo(X(-.8), Y(.65)); c.quadraticCurveTo(X(0), Y(-1.0), X(.8), Y(.65)); c.stroke();
        c.fillStyle = '#e6c35a'; c.beginPath(); c.arc(X(0), Y(-.72), 18, 0, 7); c.fill(); c.fillStyle = '#9b7a22'; c.beginPath(); c.arc(X(0), Y(-.72), 8, 0, 7); c.fill();
      }
      // ombre de l'encolure / du cou et lumière sur les épaules
      const sh = c.createRadialGradient(X(0), Y(1.0), 10, X(0), Y(1.0), 260); sh.addColorStop(0, 'rgba(0,0,0,.55)'); sh.addColorStop(1, 'rgba(0,0,0,0)'); c.fillStyle = sh; c.fillRect(0, 0, w, h);
    });
  }
  const pinstripe = () => cv(256, 256, (c, w, h) => { c.fillStyle = '#25262f'; c.fillRect(0, 0, w, h); c.strokeStyle = 'rgba(210,215,235,.22)'; c.lineWidth = 2; for (let x = 0; x < w; x += 15) { c.beginPath(); c.moveTo(x, 0); c.lineTo(x, h); c.stroke(); } });
  const cuir = () => cv(256, 256, (c, w, h) => { const R = rng(3); c.fillStyle = '#5d3a1e'; c.fillRect(0, 0, w, h); for (let i = 0; i < 1500; i++) { c.fillStyle = `rgba(${R() > .5 ? '255,220,170' : '0,0,0'},${R() * .08})`; c.fillRect(R() * w, R() * h, 2 + R() * 10, 1); } });
  const peauTex = (base) => cv(512, 512, (c, w, h) => { const R = rng(11); c.fillStyle = '#' + base.toString(16).padStart(6, '0'); c.fillRect(0, 0, w, h);
    for (let i = 0; i < 9000; i++) { c.fillStyle = `rgba(${R() > .5 ? '255,235,215' : '120,70,50'},${R() * .05})`; c.fillRect(R() * w, R() * h, 1 + R() * 2, 1 + R() * 2); } });
  const eyeTex = (iris) => cv(512, 256, (c, w, h) => { c.fillStyle = '#f2eeea'; c.fillRect(0, 0, w, h);
    const R = rng(5); c.strokeStyle = 'rgba(190,80,80,.25)'; c.lineWidth = 1; for (let i = 0; i < 40; i++) { c.beginPath(); const a = R() * 6.28; c.moveTo(128 + Math.cos(a) * 70, 128 + Math.sin(a) * 70); c.lineTo(128 + Math.cos(a) * (95 + R() * 20), 128 + Math.sin(a) * (95 + R() * 20)); c.stroke(); }
    const gx = 128, gy = 128; const ig = c.createRadialGradient(gx - 6, gy - 8, 3, gx, gy, 46); ig.addColorStop(0, '#fff'); ig.addColorStop(.12, iris); ig.addColorStop(.75, '#1d2a34'); ig.addColorStop(1, '#0a0f14');
    c.fillStyle = ig; c.beginPath(); c.arc(gx, gy, 46, 0, 7); c.fill(); c.strokeStyle = 'rgba(255,255,255,.18)'; c.lineWidth = 2; for (let i = 0; i < 30; i++) { const a = i / 30 * 6.28; c.beginPath(); c.moveTo(gx + Math.cos(a) * 20, gy + Math.sin(a) * 20); c.lineTo(gx + Math.cos(a) * 44, gy + Math.sin(a) * 44); c.stroke(); }
    c.fillStyle = '#000'; c.beginPath(); c.arc(gx, gy, 18, 0, 7); c.fill(); });
  const fibres = (hex) => cv(256, 256, (c, w, h) => { const R = rng(9); c.fillStyle = '#' + hex.toString(16).padStart(6, '0'); c.fillRect(0, 0, w, h);
    for (let i = 0; i < 900; i++) { const l = R() > .5; c.strokeStyle = l ? 'rgba(255,255,255,.10)' : 'rgba(0,0,0,.28)'; c.lineWidth = 1 + R(); const x = R() * w; c.beginPath(); c.moveTo(x, 0); c.bezierCurveTo(x + 8, h * .3, x - 8, h * .6, x + 3, h); c.stroke(); } });
  const bruit = () => cv(256, 256, (c, w, h) => { const R = rng(21); c.clearRect(0, 0, w, h); for (let i = 0; i < 5000; i++) { c.fillStyle = `rgba(30,18,10,${.35 + R() * .5})`; c.fillRect(R() * w, R() * h, 1.5, 1.5); } });

  // ---------- tête ----------
  function formeTete(x, y, z) { // point de sphère unité → tête sculptée
    let X = x * 0.93, Y = y * 1.2, Z = z;
    if (z < 0) Z = z * 1.12;
    const bas = sm(-0.05, -0.95, y);
    X *= 1 - 0.30 * bas;                                                   // menton plus étroit
    if (y < -0.8) Y = -0.8 * 1.2 + (y + 0.8) * 0.55;                       // menton plat
    X *= 1 + 0.09 * g((y + 0.52) / 0.20, 1) * sm(0.2, 0.7, Math.abs(x));   // angle de mâchoire
    X *= 1 + 0.045 * g((y - 0.0) / 0.22, 1);                               // pommettes
    if (z > 0) {
      Z += 0.095 * g((Y - 0.52) / 0.11, 1) * (1 - Math.min(1, Math.abs(X) * 0.5));          // arcades
      Z -= 0.075 * g(Math.hypot(Math.abs(X) - 0.40, Y - 0.30) / 0.17, 1);                    // orbites
      Z += 0.10 * g((Y + 0.9) / 0.16, 1) * g(X / 0.40, 1);                                    // menton
      Z -= 0.045 * g(Math.hypot(Math.abs(X) - 0.56, Y + 0.28) / 0.15, 1);                     // creux des joues
      Z += 0.025 * g(Math.hypot(X, Y + 0.64) / 0.34, 1);                                      // bouche
    }
    return [X, Y, Z];
  }
  const SEG = [80, 60], YBOUCHE = -0.64;
  function construireTete(P, type) {
    const geo = new THREE.SphereGeometry(1, SEG[0], SEG[1]); const pos = geo.attributes.position, n = pos.count;
    const base = new Float32Array(n * 3), poids = new Float32Array(n), col = new Float32Array(n * 3);
    const sk = new THREE.Color(P.peau[0]);
    for (let i = 0; i < n; i++) {
      const [X, Y, Z] = formeTete(pos.getX(i), pos.getY(i), pos.getZ(i)); pos.setXYZ(i, X, Y, Z); base.set([X, Y, Z], i * 3);
      poids[i] = sm(YBOUCHE + 0.04, YBOUCHE - 0.34, Y) * (Z > -0.35 ? 1 : 0) * sm(-0.2, 0.5, Z + 0.2);
      // teinte : joues rosées, ombre sous le menton, barbe
      let m = 1; if (P.barbe) m = 1 - 0.62 * (sm(-0.3, -0.62, Y) * sm(0.2, 0.55, Z + 0.35) + g(Y + 0.5, 0.17) * g(X / 0.34, 1) * 0.55 * (Z > 0 ? 1 : 0)) * (1 - 0.9 * g(Math.hypot(X, Y + 0.64) / 0.22, 1));
      if (P.barbe) m = Math.max(0.4, m);
      const cheek = 1 + 0.06 * g(Math.hypot(Math.abs(X) - 0.5, Y + 0.12) / 0.2, 1);
      col[i * 3] = Math.min(1, m * cheek * (1 + 0.02)); col[i * 3 + 1] = m * (1 - 0.01); col[i * 3 + 2] = m * (P.barbe && m < 0.98 ? 0.92 : 1);
    }
    geo.setAttribute('color', new THREE.BufferAttribute(col, 3)); geo.computeVertexNormals();
    const mat = new THREE.MeshStandardMaterial({ map: peauTex(P.peau[0]), vertexColors: true, roughness: 0.52, metalness: 0, emissive: new THREE.Color(P.peau[1]).multiplyScalar(0.05) });
    const mesh = new THREE.Mesh(geo, mat); mesh.castShadow = true; mesh.receiveShadow = true;
    return { mesh, geo, base, poids };
  }

  function personnage(type, ox) {
    const P = TYPES[type], grp = new THREE.Group(); grp.position.x = ox; scene.add(grp);
    const rc = new THREE.Raycaster(), tete = new THREE.Group(); tete.position.set(0, 2.45, 0);
    const T = construireTete(P, type); tete.add(T.mesh); grp.add(tete); grp.updateMatrixWorld(true);
    const surf = (x, y) => { const M = T.mesh.matrixWorld.clone(); T.mesh.matrixWorld.identity(); rc.set(new THREE.Vector3(x, y, 6), new THREE.Vector3(0, 0, -1)); const h = rc.intersectObject(T.mesh)[0]; T.mesh.matrixWorld.copy(M); return h ? h.point.z : 0.8; };
    const skin = new THREE.MeshStandardMaterial({ map: peauTex(P.peau[0]), roughness: 0.5, emissive: new THREE.Color(P.peau[1]).multiplyScalar(0.05) });
    // oreilles
    for (const m of [-1, 1]) { const o = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 18), skin); o.scale.set(0.14, 0.34, 0.2); o.position.set(m * 1.0, 0.0, -0.08); o.rotation.z = m * -0.12; o.castShadow = true; tete.add(o); }
    // yeux
    const yeux = [];
    for (const m of [-1, 1]) {
      const ex = m * 0.37, ey = 0.30, ez = surf(ex, ey) - 0.07, oeil = new THREE.Group(); oeil.position.set(ex, ey, ez); tete.add(oeil);
      const ball = new THREE.Mesh(new THREE.SphereGeometry(0.2, 32, 24), new THREE.MeshStandardMaterial({ map: eyeTex('#' + P.iris.toString(16).padStart(6, '0')), roughness: 0.12 })); oeil.add(ball);
      const cornee = new THREE.Mesh(new THREE.SphereGeometry(0.205, 32, 24), new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.02, transparent: true, opacity: 0.18, clearcoat: 1 })); oeil.add(cornee);
      const lidMat = new THREE.MeshStandardMaterial({ map: peauTex(P.peau[0]), roughness: 0.55, side: THREE.DoubleSide });
      const haut = new THREE.Group(); haut.add(new THREE.Mesh(new THREE.SphereGeometry(0.222, 32, 16, 0, Math.PI * 2, 0, Math.PI * 0.5), lidMat)); oeil.add(haut);
      const bas = new THREE.Mesh(new THREE.SphereGeometry(0.221, 32, 16, 0, Math.PI * 2, Math.PI * 0.5, Math.PI * 0.5), lidMat); bas.rotation.x = -Math.PI / 2 + 0.0; bas.visible = false;
      const cil = new THREE.Mesh(new THREE.TorusGeometry(0.2, 0.012, 6, 32, Math.PI), new THREE.MeshBasicMaterial({ color: 0x120a08 })); cil.rotation.x = Math.PI / 2; haut.add(cil);
      yeux.push({ oeil, haut, cx: ex, ex: m });
    }
    // sourcils
    const sourcils = [];
    for (const m of [-1, 1]) {
      const pts = [-0.26, -0.13, 0, 0.13, 0.26].map((u, i) => { const x = m * (0.40 + u * m * 1.0 * 0 + u), y = 0.56 + (m < 0 ? 1 : 1) * (0.05 - Math.abs(u - (m > 0 ? -0.05 : 0.05)) * 0.35) + (m > 0 ? -u * 0.08 : u * 0.08); return new THREE.Vector3(x, y, surf(x, y) + 0.03); });
      const curve = new THREE.CatmullRomCurve3(pts), tube = new THREE.Mesh(new THREE.TubeGeometry(curve, 24, 0.05, 8, false), new THREE.MeshStandardMaterial({ color: P.sourcil, roughness: 0.8 }));
      tube.scale.set(1, 1, 0.55); const gb = new THREE.Group(); gb.add(tube); tete.add(gb); sourcils.push({ gb, m });
    }
    // nez
    const nezMat = skin, ny = -0.28;
    const pont = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.15, 0.62, 18), nezMat); pont.position.set(0, 0.05, surf(0, 0.05) + 0.02); pont.rotation.x = -0.18; tete.add(pont);
    const bout = new THREE.Mesh(new THREE.SphereGeometry(0.15, 24, 18), nezMat); bout.position.set(0, ny, surf(0, ny) + 0.075); bout.scale.set(1, 0.9, 1.05); tete.add(bout);
    for (const m of [-1, 1]) { const a = new THREE.Mesh(new THREE.SphereGeometry(0.095, 18, 14), nezMat); a.position.set(m * 0.125, ny - 0.04, surf(m * 0.125, ny - 0.04) + 0.01); a.scale.set(1, 0.95, 0.9); tete.add(a);
      const nar = new THREE.Mesh(new THREE.SphereGeometry(0.04, 10, 8), new THREE.MeshBasicMaterial({ color: 0x2a120c })); nar.position.set(m * 0.07, ny - 0.1, surf(m * 0.07, ny - 0.1) + 0.045); nar.scale.set(0.9, 0.6, 0.5); tete.add(nar); }
    // bouche : lèvres (tubes recalculés), intérieur sombre, dents
    const levreMat = new THREE.MeshStandardMaterial({ color: type === 'recruteur' ? 0xb9645f : 0xb4615a, roughness: 0.38 });
    const interieur = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 16), new THREE.MeshBasicMaterial({ color: 0x2a0a0c })); tete.add(interieur);
    const dents = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.06, 0.04), new THREE.MeshStandardMaterial({ color: 0xf4efe6, roughness: 0.3 })); tete.add(dents);
    let lvH = null, lvB = null;
    const hl = (u) => Math.sqrt(Math.max(0, 1 - u * u));
    function bouche(ouv, sou) {
      const w = 0.30, N = 16, dy = -ouv * 0.30, ptsH = [], ptsB = [], cs = sou * 0.05;
      for (let i = 0; i <= N; i++) { const u = (i / N) * 2 - 1, x = u * w;
        const yh = YBOUCHE + 0.02 * hl(u) + 0.035 * Math.pow(1 - Math.abs(u), 1) * (Math.abs(u) < 0.35 ? 0.5 : 0) + cs * u * u - 0.003, yb = YBOUCHE - 0.045 * hl(u) + dy * hl(u) + cs * u * u * 0.9;
        ptsH.push(new THREE.Vector3(x, yh, surf(x, yh) + 0.025 - 0.0 * 0)); ptsB.push(new THREE.Vector3(x, yb, surf(x, yb + 0.0) + 0.03)); }
      if (lvH) { tete.remove(lvH); lvH.geometry.dispose(); tete.remove(lvB); lvB.geometry.dispose(); }
      lvH = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(ptsH), 32, 0.034, 8), levreMat); lvH.scale.z = 1;
      lvB = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(ptsB), 32, 0.045, 8), levreMat);
      tete.add(lvH); tete.add(lvB);
      const haute = YBOUCHE + 0.01, basse = YBOUCHE - 0.04 + dy;
      interieur.visible = dents.visible = ouv > 0.04; interieur.position.set(0, (haute + basse) / 2, surf(0, YBOUCHE) + 0.0); interieur.scale.set(w * 0.95, Math.max(0.001, (haute - basse) / 2), 0.05);
      dents.position.set(0, haute - 0.045, surf(0, YBOUCHE) + 0.03);
    }
    // cheveux
    const cheveuxMat = new THREE.MeshStandardMaterial({ map: fibres(P.cheveux), color: 0xffffff, roughness: 0.38, metalness: 0.15, bumpMap: fibres(0x808080), bumpScale: 0.25 });
    cheveuxMat.map.wrapS = cheveuxMat.map.wrapT = THREE.RepeatWrapping; cheveuxMat.map.repeat.set(1.5, 1.5);
    const calotte = (tl, sc, rx, y0, z0) => { const m = new THREE.Mesh(new THREE.SphereGeometry(1, 64, 40, 0, Math.PI * 2, 0, tl), cheveuxMat); m.scale.set(...sc); m.position.set(0, y0, z0); m.rotation.x = rx; m.castShadow = true; tete.add(m); return m; };
    const arriere = (sc, t0, t1, y0, z0) => { const m = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32, Math.PI * 0.9, Math.PI * 1.2, t0, t1 - t0), cheveuxMat); m.scale.set(...sc); m.position.set(0, y0, z0); m.castShadow = true; tete.add(m); return m; };
    if (type === 'recruteur') {
      calotte(Math.PI * 0.27, [0.99, 1.26, 1.07], -0.12, 0.02, -0.04); arriere([0.985, 1.24, 1.1], Math.PI * 0.24, Math.PI * 0.64, 0.0, -0.08);
      const meche = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([new THREE.Vector3(0.0, 1.0, 0.82), new THREE.Vector3(0.28, 0.96, 0.9), new THREE.Vector3(0.5, 0.9, 0.9), new THREE.Vector3(0.58, 0.72, 0.86)]), 20, 0.09, 8), cheveuxMat); meche.scale.z = 0.7; tete.add(meche);
      for (const m of [-1, 1]) { const f = new THREE.Mesh(new THREE.SphereGeometry(1, 16, 12), cheveuxMat); f.scale.set(0.06, 0.28, 0.16); f.position.set(m * 0.96, 0.45, 0.02); tete.add(f); }
    } else {
      calotte(Math.PI * 0.29, [1.0, 1.27, 1.1], -0.1, 0.03, -0.04); arriere([0.98, 1.25, 1.1], Math.PI * 0.26, Math.PI * 0.62, 0.0, -0.08);
      const touffe = new THREE.Mesh(new THREE.SphereGeometry(1, 40, 28), cheveuxMat); touffe.scale.set(0.8, 0.46, 0.9); touffe.position.set(0.02, 1.22, 0.3); touffe.rotation.x = -0.45; touffe.rotation.z = 0.1; touffe.castShadow = true; tete.add(touffe);
      for (let i = 0; i < 5; i++) { const m = new THREE.Mesh(new THREE.CapsuleGeometry(0.09, 0.4, 6, 12), cheveuxMat); m.position.set(-0.5 + i * 0.25, 1.1 + (i % 2) * 0.05, 0.66 - Math.abs(i - 2) * 0.07); m.rotation.set(-1.1, 0, (i - 2) * 0.14); tete.add(m); }
    }
    // cou
    const cou = new THREE.Mesh(new THREE.CylinderGeometry(0.78, 1.0, 2.1, 36), skin); cou.position.set(0, 0.85, -0.12); cou.castShadow = true; cou.receiveShadow = true; grp.add(cou);
    for (const m of [-1, 1]) { const s = new THREE.Mesh(new THREE.CapsuleGeometry(0.16, 1.1, 6, 14), skin); s.position.set(m * 0.38, 0.95, 0.5); s.rotation.set(0.2, 0, m * 0.45); grp.add(s); }
    // torse (superellipsoïde modelée) avec la tenue peinte
    const profil = [[0.9, 0.78, 0.78], [0.62, 1.7, 0.98], [0.2, 2.75, 1.2], [-0.3, 3.4, 1.38], [-1.2, 3.5, 1.55], [-2.5, 3.2, 1.55], [-4.6, 2.9, 1.45]];
    const fprof = (y) => { for (let i = 0; i < profil.length - 1; i++) { const a = profil[i], b = profil[i + 1]; if (y <= a[0] && y >= b[0]) { const k = sm(0, 1, (a[0] - y) / (a[0] - b[0])); return [lerp(a[1], b[1], k), lerp(a[2], b[2], k)]; } } return [profil[0][1], profil[0][2]]; };
    const R_ = 100, A_ = 96, tg = new THREE.BufferGeometry(), tp = [], tu = [], ti = [];
    for (let r = 0; r <= R_; r++) { const y = lerp(0.95, -4.6, r / R_), [w, d] = fprof(y);
      for (let a = 0; a <= A_; a++) { const th = (a / A_) * Math.PI * 2, c = Math.cos(th), s = Math.sin(th), e = 2 / 2.5;
        let x = w * Math.sign(c) * Math.pow(Math.abs(c), e), z = d * Math.sign(s) * Math.pow(Math.abs(s), e);
        if (z > 0) { z += 0.22 * g((Math.abs(x) - 1.0) / 0.75, 1) * g((y + 1.15) / 0.65, 1) + 0.08 * g((Math.abs(x) - 3.0) / 0.5, 1) * g((y + 0.25) / 0.5, 1); }
        tp.push(x, y, z); tu.push((x + 3.4) / 6.8, (y + 4.6) / 5.4 * 0 + (0.95 - (0.95 - y)) / 5.4 * 0 + (y - 0.95) / 5.4 + 1); } }
    for (let r = 0; r < R_; r++) for (let a = 0; a < A_; a++) { const i0 = r * (A_ + 1) + a, i1 = i0 + 1, i2 = i0 + A_ + 1, i3 = i2 + 1; ti.push(i0, i2, i1, i1, i2, i3); }
    tg.setAttribute('position', new THREE.Float32BufferAttribute(tp, 3)); tg.setAttribute('uv', new THREE.Float32BufferAttribute(tu, 2)); tg.setIndex(ti); tg.computeVertexNormals();
    const tenue = tenueTex(type), tm = new THREE.MeshStandardMaterial({ map: tenue, roughness: type === 'recruteur' ? 0.7 : 0.45, metalness: 0 });
    const torse = new THREE.Mesh(tg, tm); torse.castShadow = true; torse.receiveShadow = true; grp.add(torse);
    // bras : manches vers les mains jointes sur le bureau
    const manche = new THREE.MeshStandardMaterial({ map: type === 'recruteur' ? pinstripe() : cuir(), roughness: type === 'recruteur' ? 0.7 : 0.4 }); manche.map.wrapS = manche.map.wrapT = THREE.RepeatWrapping; manche.map.repeat.set(2, 2);
    const mains = new THREE.Group(); grp.add(mains);
    for (const m of [-1, 1]) {
      const A = new THREE.Vector3(m * 3.05, -0.55, 0.0), B = new THREE.Vector3(m * 3.0, -2.7, 0.55), C = new THREE.Vector3(m * 0.75, -3.5, 2.5);
      const del = new THREE.Mesh(new THREE.SphereGeometry(1.05, 36, 28), manche); del.position.copy(A).add(new THREE.Vector3(m * 0.15, 0, 0)); del.scale.set(0.95, 1.15, 1.0); del.castShadow = true; grp.add(del);
      const tb = (P1, P2, r1, r2, mat) => { const v = new THREE.Vector3().subVectors(P2, P1), L = v.length(), mesh = new THREE.Mesh(new THREE.CylinderGeometry(r2, r1, L, 32), mat); mesh.position.copy(P1).add(P2).multiplyScalar(0.5); mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), v.normalize()); mesh.castShadow = true; return mesh; };
      grp.add(tb(A, B, 0.98, 0.9, manche)); const cd = new THREE.Mesh(new THREE.SphereGeometry(0.9, 28, 20), manche); cd.position.copy(B); cd.castShadow = true; grp.add(cd);
      grp.add(tb(B, C, 0.9, 0.62, manche));
      const poignet = new THREE.Mesh(new THREE.CylinderGeometry(0.58, 0.58, 0.32, 24), new THREE.MeshStandardMaterial({ color: type === 'recruteur' ? 0xeef2f8 : 0x17171c, roughness: 0.6 })); poignet.position.copy(C).add(new THREE.Vector3(-m * 0.12, -0.02, 0.18)); poignet.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), new THREE.Vector3().subVectors(C, B).normalize()); grp.add(poignet);
      if (m < 0) { const mon = new THREE.Mesh(new THREE.CylinderGeometry(0.46, 0.46, 0.14, 32), new THREE.MeshStandardMaterial({ color: 0xcfd6e2, metalness: 0.9, roughness: 0.25 })); mon.position.copy(C).add(new THREE.Vector3(0.0, 0.22, 0.2)); mon.rotation.x = Math.PI / 2 - 0.5; mon.rotation.z = 0; grp.add(mon);
        const cad = new THREE.Mesh(new THREE.CircleGeometry(0.36, 32), new THREE.MeshStandardMaterial({ color: type === 'recruteur' ? 0xf4f6fa : 0x151515, roughness: 0.2 })); cad.position.copy(mon.position).add(new THREE.Vector3(0, 0.12, 0.08)); cad.rotation.x = -Math.PI / 2 + 0.0; cad.rotation.x = mon.rotation.x - Math.PI / 2 + Math.PI; grp.add(cad); }
    }
    const mainsMesh = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 24), skin); mainsMesh.scale.set(0.95, 0.5, 0.7); mainsMesh.position.set(0, -3.5, 2.7); mainsMesh.castShadow = true; grp.add(mainsMesh);
    for (let i = 0; i < 4; i++) { const d = new THREE.Mesh(new THREE.CapsuleGeometry(0.1, 0.34, 6, 10), skin); d.position.set(-0.45 + i * 0.3, -3.48, 3.05); d.rotation.z = Math.PI / 2; d.rotation.y = (i - 1.5) * 0.15; grp.add(d); }
    // décor : mur, fenêtre sur la ville, plante, bureau
    const villeTex = cv(1024, 1024, (c, w, h) => { const R = rng(33 + ox); const sg = c.createLinearGradient(0, 0, 0, h); sg.addColorStop(0, '#6aa5de'); sg.addColorStop(.65, '#bcd9f0'); sg.addColorStop(1, '#e8f1f8'); c.fillStyle = sg; c.fillRect(0, 0, w, h);
      for (let l = 0; l < 3; l++) { const col = ['#a8bdd6', '#8aa1be', '#6f88a8'][l]; for (let x = -30; x < w; ) { const bw = 70 + R() * 90, bh = 220 + R() * 520 + l * 60; c.fillStyle = col; c.fillRect(x, h - bh * (0.6 + l * 0.18), bw, bh); c.fillStyle = 'rgba(255,255,255,.35)'; for (let yy = h - bh * (0.6 + l * 0.18) + 14; yy < h; yy += 26) for (let xx = x + 8; xx < x + bw - 10; xx += 18) if (R() > .35) c.fillRect(xx, yy, 9, 12); x += bw + R() * 14; } }
      const hz = c.createLinearGradient(0, h * .6, 0, h); hz.addColorStop(0, 'rgba(255,255,255,0)'); hz.addColorStop(1, 'rgba(255,255,255,.55)'); c.fillStyle = hz; c.fillRect(0, h * .6, w, h * .4); });
    const fenetre = new THREE.Mesh(new THREE.PlaneGeometry(26, 20), new THREE.MeshBasicMaterial({ map: villeTex })); fenetre.position.set(0, 3, -9); grp.add(fenetre);
    const murMat = new THREE.MeshStandardMaterial({ color: 0x4a515e, roughness: 0.9 });
    for (const x of [-7.5, 0, 7.5]) { const mon = new THREE.Mesh(new THREE.BoxGeometry(1.2, 22, 0.8), murMat); mon.position.set(x, 3, -8.6); mon.castShadow = true; grp.add(mon); }
    const traverse = new THREE.Mesh(new THREE.BoxGeometry(26, 0.6, 0.6), murMat); traverse.position.set(0, -1.6, -8.5); grp.add(traverse);
    const sol = new THREE.Mesh(new THREE.PlaneGeometry(40, 20), new THREE.MeshStandardMaterial({ color: 0x8c92a0, roughness: 0.5 })); sol.rotation.x = -Math.PI / 2; sol.position.set(0, -4.6, -2); grp.add(sol);
    const bureau = new THREE.Mesh(new THREE.BoxGeometry(24, 0.5, 9), new THREE.MeshStandardMaterial({ color: 0xf2efe9, roughness: 0.25, metalness: 0.05 })); bureau.position.set(0, -4.0, 4.4); bureau.receiveShadow = true; grp.add(bureau);
    const plante = new THREE.Group(); const pot = new THREE.Mesh(new THREE.CylinderGeometry(0.7, 0.55, 1.1, 20), new THREE.MeshStandardMaterial({ color: 0x2e3440, roughness: 0.5 })); pot.position.set(-5.6, -4.0, -5); plante.add(pot);
    const R2 = rng(77); for (let i = 0; i < 14; i++) { const f = new THREE.Mesh(new THREE.SphereGeometry(1, 14, 10), new THREE.MeshStandardMaterial({ color: new THREE.Color().setHSL(0.33, 0.55, 0.25 + R2() * 0.12), roughness: 0.7 })); f.scale.set(0.25, 0.9 + R2() * 0.6, 0.12); f.position.set(-5.6 + (R2() - 0.5) * 0.8, -2.7 + R2() * 0.8, -5 + (R2() - 0.5) * 0.5); f.rotation.z = (R2() - 0.5) * 1.1; f.rotation.y = R2() * 3; plante.add(f); }
    grp.add(plante);

    tete.scale.setScalar(1.3); tete.position.set(0, 2.6, 0.05); // proportions : tête plus petite que les épaules
    return { grp, tete, T, yeux, sourcils, bouche, type, P, skin, torse };
  }

  const ch = { R: personnage('recruteur', 0), C: personnage('candidat', 60) };
  // lumières
  scene.add(new THREE.HemisphereLight(0xcfe3ff, 0x6a5848, 0.55));
  const cle = new THREE.DirectionalLight(0xfff0dc, 1.9); cle.position.set(-9, 11, 16); cle.castShadow = true; cle.shadow.mapSize.set(2048, 2048); cle.shadow.bias = -0.0004; Object.assign(cle.shadow.camera, { left: -9, right: 9, top: 10, bottom: -8, near: 1, far: 60 }); scene.add(cle); scene.add(cle.target);
  const rim = new THREE.DirectionalLight(0xaad0ff, 1.9); rim.position.set(9, 6, -12); scene.add(rim); scene.add(rim.target);
  const rim2 = new THREE.DirectionalLight(0xffd9b0, 0.9); rim2.position.set(-10, 4, -8); scene.add(rim2); scene.add(rim2.target);

  const L = window.SPEC;
  window.maj = function (t) {
    let i = 0; for (let k = 0; k < L.length; k++) if (t >= L[k].t0) i = k;
    const l = L[i], tl = t - l.t0, parle = tl >= 0 && tl <= l.d, p = Math.max(0, Math.min(1, tl / l.d)), e = EMO[l.emotion] || EMO.neutre, c = ch[l.qui], ox = TYPES[c.type].offX;
    // bouche : syllabes ~6,5/s, silences entre les mots
    const mots = l.texte.split(' '), tot = l.texte.length; let acc = 0, ouv = 0;
    if (parle) for (const m of mots) { const a = acc / tot, b = (acc + m.length) / tot; acc += m.length + 1; if (p >= a && p < b) { const q = (p - a) / (b - a); ouv = Math.pow(Math.abs(Math.sin(q * Math.PI * Math.max(1, Math.round(m.length / 2.6)))), 0.8) * (0.55 + 0.45 * Math.sin(t * 9) ** 2) * Math.min(1, q * 8) * Math.min(1, (1 - q) * 8 + 0.3); break; } }
    ouv = Math.min(1, ouv * 1.05);
    // déformation de la mâchoire
    const T = c.T, pos = T.geo.attributes.position; for (let v = 0; v < pos.count; v++) { const w = T.poids[v]; pos.setXYZ(v, T.base[v * 3], T.base[v * 3 + 1] - w * ouv * 0.30, T.base[v * 3 + 2] - w * ouv * 0.05); } pos.needsUpdate = true; T.geo.computeVertexNormals(); T.geo.computeBoundingSphere(); T.mesh.updateMatrixWorld(true);
    c.bouche(ouv, e.s);
    // regard, paupières, sourcils
    const blink = (t % 3.3) < 0.13 ? 1 - Math.abs(((t % 3.3) / 0.13) * 2 - 1) : 0, ouvre = e.y * (1 - blink * 0.97);
    for (const y of c.yeux) { y.haut.rotation.x = lerp(-0.5, 1.42, 1 - Math.min(1, ouvre * 0.9)); y.oeil.children[0].rotation.y = Math.sin(t * 1.3) * 0.05 - y.ex * 0.04; y.oeil.children[0].rotation.x = Math.sin(t * 0.9) * 0.03; }
    for (const s of c.sourcils) { s.gb.position.y = e.b + (parle ? 0.012 * Math.sin(t * 5) : 0); s.gb.rotation.z = -s.m * e.t * 0.5; }
    // tête : respiration, léger mouvement, orientation vers le partenaire
    c.tete.rotation.y = Math.sin(t * 0.8) * 0.05 + (l.qui === 'R' ? 0.04 : -0.04) + (parle ? Math.sin(t * 2.3) * 0.03 : 0);
    c.tete.rotation.x = 0.02 + (parle ? Math.sin(t * 3.1) * 0.02 : 0) + e.t * 0.04; c.tete.rotation.z = Math.sin(t * 0.6) * 0.015 + (l.emotion === 'doute' ? 0.05 : 0);
    c.torse.scale.y = 1 + Math.sin(t * 1.9) * 0.004; c.torse.scale.x = 1 + Math.sin(t * 1.9) * 0.003;
    // caméra : légèrement en contre-plongée (grand, charismatique), avance lentement sur la réplique, coupe franche
    const z = 1 + 0.06 * sm(0, 1, tl / (l.d + 0.3)), dist = 20.5 / z;
    cam.position.set(ox + (l.qui === 'R' ? 0.25 : -0.25) * (1 - sm(0, 1, tl / (l.d + 0.3))), 0.0, dist); cam.lookAt(ox, 0.7, 0);
    for (const l_ of [cle, rim, rim2]) { l_.target.position.set(ox, 0.5, 0); }
    cle.position.set(ox - 9, 11, 16); rim.position.set(ox + 9, 6, -12); rim2.position.set(ox - 10, 4, -8);
    renderer.render(scene, cam);
    const sub = document.getElementById('sub'); sub.textContent = (tl >= -0.05 && tl <= l.d + 0.25) ? l.texte : '';
  };
})();
