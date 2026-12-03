// lowpoly2 : personnages PS2. Tête = relief sculpté (gonflement du masque du portrait + relief MediaPipe + bosses) texturée par projection frontale du portrait ;
// corps = torse lofté, revers/col/cravate en volumes extrudés, bras cylindriques, mains à 4 doigts + pouce articulés.
(function () {
  const { W, H, Q, clamp, rng, canvas, tex, rgb, mix, mat, mesh, plane } = LP;
  const V3 = (x, y, z) => new THREE.Vector3(x, y, z);
  const SPEC = {
    M: { nom: 'Michael', suit: [26, 26, 32], stripe: [104, 104, 118], shirt: [166, 198, 236], tie: [128, 24, 36], dots: [196, 130, 134], vest: null, wide: 1.0, pocketSq: [236, 230, 240], watch: [190, 196, 204], stripeA: 0.85 },
    O: { nom: 'Onyx', suit: [22, 22, 27], stripe: [44, 44, 54], shirt: [36, 36, 46], tie: [104, 20, 44], dots: [128, 38, 62], vest: null, wide: 1.07, pocketSq: null, watch: [60, 64, 72], stripeA: 0.5 },
    L: { nom: 'Lewis', suit: [24, 32, 66], stripe: [104, 120, 176], shirt: [244, 244, 248], tie: [30, 52, 160], dots: [48, 74, 188], vest: [28, 38, 78], wide: 0.97, pocketSq: null, watch: [196, 202, 212], stripeA: 0.9 },
  };
  const HS = 1.28;   // échelle de la tête
  const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  const gauss = (dx, dy) => Math.exp(-(dx * dx + dy * dy));

  // ---------------- torse ----------------
  const RY = [-0.10, 0.0, 0.10, 0.20, 0.30, 0.345, 0.372, 0.390, 0.412, 0.435];
  const RX = [0.290, 0.300, 0.315, 0.330, 0.342, 0.352, 0.350, 0.262, 0.170, 0.120];
  const RZ = [0.125, 0.130, 0.140, 0.150, 0.155, 0.150, 0.135, 0.110, 0.092, 0.082];
  const NEXP = 4.4, PER = 1.2, YB = -0.10, YT = 0.435;
  function interp(arr, y) { if (y <= RY[0]) return arr[0]; for (let i = 0; i < RY.length - 1; i++) if (y <= RY[i + 1]) { const k = (y - RY[i]) / (RY[i + 1] - RY[i]); return arr[i] + (arr[i + 1] - arr[i]) * k; } return arr[arr.length - 1]; }
  function frontZ(x, y, wd) { const wx = interp(RX, y) * wd, wz = interp(RZ, y), q = Math.min(Math.abs(x) / wx, 1); return wz * Math.pow(1 - Math.pow(q, NEXP), 1 / NEXP); }
  const tu = (x) => 0.5 + x / PER, tv = (y) => (y - YB) / (YT - YB);
  function torsoGeo(wd) {
    const N = 36, pos = [], uv = [], idx = []; const rings = RY.length;
    for (let i = 0; i < rings; i++) {
      const wx = RX[i] * wd, wz = RZ[i]; let s = 0, prev = null; const pts = [];
      for (let j = 0; j <= N; j++) { const a = (j / N) * Math.PI * 2, sx = Math.sin(a), cz = Math.cos(a); pts.push([wx * Math.sign(sx) * Math.pow(Math.abs(sx), 2 / NEXP), wz * Math.sign(cz) * Math.pow(Math.abs(cz), 2 / NEXP)]); }
      // longueur d'arc signée depuis le centre avant (j=0), sens +x
      const arc = new Array(N + 1).fill(0); for (let j = 1; j <= N; j++) arc[j] = arc[j - 1] + Math.hypot(pts[j][0] - pts[j - 1][0], pts[j][1] - pts[j - 1][1]); const tot = arc[N];
      for (let j = 0; j <= N; j++) { const sg = j <= N / 2 ? arc[j] : arc[j] - tot; pos.push(pts[j][0], RY[i], pts[j][1]); uv.push(tu(sg), tv(RY[i])); }
    }
    for (let i = 0; i < rings - 1; i++) for (let j = 0; j < N; j++) { const a = i * (N + 1) + j, b = a + 1, c = a + N + 1, d = c + 1; idx.push(a, b, c, b, d, c); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals(); return g;
  }
  const LAP = [[0.072, 0.430], [0.138, 0.420], [0.150, 0.372], [0.246, 0.350], [0.182, 0.170], [0.050, 0.030]];
  const COL = [[0.046, 0.418], [0.080, 0.408], [0.104, 0.350], [0.062, 0.364]];
  function flap(poly, side, wd, o) {   // plaque polygonale subdivisée, posée sur le torse (z = surface + décalage + relevé), avec jupe sur le contour
    const P = poly.map(p => new THREE.Vector2(side * p[0], p[1])); const tri = THREE.ShapeUtils.triangulateShape(P.slice(), []); const pos = [], uv = []; const Z = (x, y, up) => frontZ(x, y, wd) + up + (o.roll || 0) * clamp((Math.abs(x) - 0.05) / 0.14, 0, 1);
    const push = (A, B, C, up, flipTo) => { let a = A, b = B, c = C; const za = Z(a.x, a.y, up), zb = Z(b.x, b.y, up), zc = Z(c.x, c.y, up); const nz = (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x); if (nz < 0) { const t = b; b = c; c = t; } for (const v of [a, b, c]) { pos.push(v.x, v.y, Z(v.x, v.y, up)); uv.push(tu(v.x), tv(v.y)); } };
    const sub = (a, b, c, d) => { const ab = a.distanceTo(b), bc = b.distanceTo(c), ca = c.distanceTo(a), m = Math.max(ab, bc, ca); if (m < 0.024 || d > 5) { push(a, b, c, o.lift); return; } if (ab === m) { const mm = a.clone().add(b).multiplyScalar(0.5); sub(a, mm, c, d + 1); sub(mm, b, c, d + 1); } else if (bc === m) { const mm = b.clone().add(c).multiplyScalar(0.5); sub(a, b, mm, d + 1); sub(a, mm, c, d + 1); } else { const mm = c.clone().add(a).multiplyScalar(0.5); sub(a, b, mm, d + 1); sub(mm, b, c, d + 1); } };
    for (const t of tri) sub(P[t[0]], P[t[1]], P[t[2]], 0);
    // jupe
    const cen = P.reduce((s, p) => s.add(p), new THREE.Vector2()).multiplyScalar(1 / P.length);
    for (let i = 0; i < P.length; i++) { const A = P[i], B = P[(i + 1) % P.length], n = Math.max(1, Math.ceil(A.distanceTo(B) / 0.024)); for (let k = 0; k < n; k++) { const p0 = A.clone().lerp(B, k / n), p1 = A.clone().lerp(B, (k + 1) / n); const out = new THREE.Vector2((p0.x + p1.x) / 2 - cen.x, (p0.y + p1.y) / 2 - cen.y);
      const q = [[p0, o.lift], [p1, o.lift], [p1, -0.004], [p0, -0.004]]; const pv = q.map(([p, u]) => new THREE.Vector3(p.x, p.y, Z(p.x, p.y, u))); const tris = [[0, 1, 2], [0, 2, 3]];
      for (const t of tris) { let [a, b, c] = t.map(j => pv[j]); const nrm = b.clone().sub(a).cross(c.clone().sub(a)); if (nrm.x * out.x + nrm.y * out.y < 0) { const tmp = b; b = c; c = tmp; } for (const v of [a, b, c]) { pos.push(v.x, v.y, v.z); uv.push(tu(v.x), tv(v.y)); } } } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.computeVertexNormals(); return g;
  }
  function torsoTex(S) {
    const c = canvas(512, 512), g = c.getContext('2d'); const X = (m) => 256 + m * (512 / PER), Yp = (y) => (YT - y) * (512 / (YT - YB));
    const grd = g.createLinearGradient(0, 0, 0, 512); grd.addColorStop(0, rgb(S.suit, 6)); grd.addColorStop(1, rgb(S.suit, -6)); g.fillStyle = grd; g.fillRect(0, 0, 512, 512);
    g.fillStyle = rgb(S.stripe, 0, S.stripeA); for (let m = -0.7; m < 0.7; m += 0.0235) g.fillRect(X(m) - 0.9, 0, 1.8, 512);
    // ligne d'ouverture + chemise / gilet
    const poly = (pts, fill) => { g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(X(p[0]), Yp(p[1])) : g.moveTo(X(p[0]), Yp(p[1]))); g.closePath(); g.fillStyle = fill; g.fill(); };
    const vshirt = [[-0.075, 0.44], [0.075, 0.44], [0.0, 0.032]];
    for (const sgn of [-1, 1]) { g.save(); g.shadowColor = 'rgba(0,0,0,0.38)'; g.shadowBlur = 8; g.shadowOffsetX = 4000; g.shadowOffsetY = 3; g.translate(-4000, 0); poly(LAP.map(p => [sgn * p[0], p[1]]), rgb(S.suit)); g.restore(); }
    const sg = g.createLinearGradient(0, Yp(0.43), 0, Yp(0.03)); sg.addColorStop(0, rgb(S.shirt, -8)); sg.addColorStop(1, rgb(S.shirt, -40)); poly(vshirt, sg);
    if (S.vest) { const vp = [[-0.082, 0.262], [-0.0, 0.03], [0.082, 0.262], [0.07, 0.262]]; poly([[-0.092, 0.262], [0, 0.026], [0.092, 0.262]], rgb(S.vest, 4)); g.fillStyle = rgb(S.stripe, 0, 0.85); for (let m = -0.1; m < 0.1; m += 0.0235) g.fillRect(X(m) - 0.7, Yp(0.26), 1.4, Yp(0.03) - Yp(0.26)); poly([[-0.04, 0.262], [0, 0.20], [0.04, 0.262]], rgb(S.shirt, -10)); }
    // ombre interne de l'ouverture
    g.strokeStyle = 'rgba(0,0,0,0.45)'; g.lineWidth = 3; g.beginPath(); g.moveTo(X(-0.075), Yp(0.43)); g.lineTo(X(0), Yp(0.032)); g.lineTo(X(0.075), Yp(0.43)); g.stroke();
    // couture centrale et poche
    g.strokeStyle = rgb(S.suit, -14); g.lineWidth = 2; g.beginPath(); g.moveTo(X(0), Yp(0.032)); g.lineTo(X(0), Yp(-0.1)); g.stroke();
    g.fillStyle = rgb(S.suit, -30); g.fillRect(X(0.115), Yp(0.162), X(0.215) - X(0.115), 3); g.fillStyle = rgb(S.suit, 28); g.fillRect(X(0.115), Yp(0.162) - 2, X(0.215) - X(0.115), 1.5);
    if (S.pocketSq) { poly([[0.130, 0.164], [0.150, 0.208], [0.170, 0.178], [0.188, 0.212], [0.200, 0.164]], rgb(S.pocketSq)); g.strokeStyle = rgb(S.pocketSq, -50, 0.8); g.lineWidth = 1; g.stroke(); }
    return tex(c);
  }
  function lapelTex(S) { const c = canvas(512, 512), g = c.getContext('2d'); const X = (m) => 256 + m * (512 / PER); g.fillStyle = rgb(S.suit, 5); g.fillRect(0, 0, 512, 512); g.fillStyle = rgb(S.stripe, 0, S.stripeA * 0.85); for (let m = -0.7; m < 0.7; m += 0.0235) g.fillRect(X(m) - 0.9, 0, 1.8, 512); return tex(c); }
  function sleeveTex(S) { const c = canvas(128, 64), g = c.getContext('2d'); g.fillStyle = rgb(S.suit, 4); g.fillRect(0, 0, 128, 64); g.fillStyle = rgb(S.stripe, 0, S.stripeA); for (let i = 0; i < 16; i++) g.fillRect(i * 8 + 3, 0, 1.6, 64); return tex(c, { repeat: true }); }
  function tieTex(S) { const c = canvas(64, 256), g = c.getContext('2d'); g.fillStyle = rgb(S.tie); g.fillRect(0, 0, 64, 256); const gr = g.createLinearGradient(0, 0, 64, 0); gr.addColorStop(0, 'rgba(255,255,255,0.14)'); gr.addColorStop(0.5, 'rgba(255,255,255,0)'); gr.addColorStop(1, 'rgba(0,0,0,0.25)'); g.fillStyle = gr; g.fillRect(0, 0, 64, 256);
    if (S.dots !== S.tie) { g.fillStyle = rgb(S.dots); for (let y = 6; y < 256; y += 14) for (let x = 5 + ((y / 14) & 1) * 7; x < 64; x += 14) { g.beginPath(); g.arc(x, y, 2.4, 0, 7); g.fill(); } }
    else { g.strokeStyle = 'rgba(255,255,255,0.07)'; g.lineWidth = 1; for (let i = -64; i < 256; i += 5) { g.beginPath(); g.moveTo(0, i); g.lineTo(64, i + 64); g.stroke(); } }
    return tex(c); }
  function tieGeo(wd, S) {
    const n = 9, pos = [], uv = [], idx = []; const top = 0.372, bot = 0.03;
    for (let i = 0; i <= n; i++) { const u = i / n, y = top + (bot - top) * u; const w = u < 0.08 ? 0.020 : u < 0.9 ? 0.022 + 0.010 * (u - 0.08) / 0.82 : 0.032 * (1 - (u - 0.9) / 0.1) + 0.002;
      for (const s of [-1, 0, 1]) { const x = s * w; pos.push(x, y, frontZ(x * 0.6, y, wd) + 0.010 + 0.0015 * (1 - s * s)); uv.push(0.5 + s * 0.5, 1 - u); } }
    for (let i = 0; i < n; i++) for (let s = 0; s < 2; s++) { const a = i * 3 + s, b = a + 1, c = a + 3, d = c + 1; idx.push(a, c, b, b, c, d); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals(); return g;
  }
  const skinTex = (skin0) => { const skin = skin0.map((v, i) => Math.min(255, v * 1.14 + [10, 14, 16][i])); const c = canvas(4, 64), g = c.getContext('2d'); const gr = g.createLinearGradient(0, 0, 0, 64); gr.addColorStop(0, rgb(skin, -50)); gr.addColorStop(0.5, rgb(skin, -18)); gr.addColorStop(1, rgb(skin, -8)); g.fillStyle = gr; g.fillRect(0, 0, 4, 64); return tex(c); };

  function bevBox(w, h, d, b) { const sh = new THREE.Shape(); const x = (w - 2 * b) / 2, y = (h - 2 * b) / 2; sh.moveTo(-x, -y); sh.lineTo(x, -y); sh.lineTo(x, y); sh.lineTo(-x, y); sh.closePath();
    const g = new THREE.ExtrudeGeometry(sh, { depth: d - 2 * b, bevelEnabled: true, bevelThickness: b, bevelSize: b, bevelSegments: 1, curveSegments: 1 }); g.translate(0, 0, -(d - 2 * b) / 2); g.computeVertexNormals(); return g; }
  function oct(r0, r1, len, open) { const g = new THREE.CylinderGeometry(r1, r0, len, 8, 1, !!open); g.rotateY(Math.PI / 8); return g; }
  // ---------------- tête ----------------
  function ovalHW(oval) { return (Y) => { let m = -1; for (let i = 0; i < oval.length; i++) { const a = oval[i], b = oval[(i + 1) % oval.length]; if ((a[1] - Y) * (b[1] - Y) <= 0 && a[1] !== b[1]) { const t = (Y - a[1]) / (b[1] - a[1]); m = Math.max(m, Math.abs(a[0] + (b[0] - a[0]) * t)); } } return m; }; }
  function buildHead(A, key, S) {
    const AS = ASSETS[key], hd = AS.head, nv = hd.nv, base = new Float32Array(hd.pos), pos = new Float32Array(base), uv = new Float32Array(nv * 2), spc = new Float32Array(nv);
    const hw = ovalHW(hd.oval); let ovTop = -9; hd.oval.forEach(p => ovTop = Math.max(ovTop, p[1]));
    const eL = hd.eyeL, eR = hd.eyeR, bL = hd.browL, bR = hd.browR, mc = hd.mouthC, cL = hd.mouthCorners[0], cR = hd.mouthCorners[1];
    const w = { jaw: new Float32Array(nv), brL: new Float32Array(nv), brR: new Float32Array(nv), smL: new Float32Array(nv), smR: new Float32Array(nv), mo: new Float32Array(nv) };
    let topY = -9, wMax = 0;
    for (let i = 0; i < nv; i++) {
      const x = base[i * 3], y = base[i * 3 + 1]; uv[i * 2] = (x + hd.XW) / (2 * hd.XW); uv[i * 2 + 1] = (y - hd.YMIN) / (hd.YMAX - hd.YMIN);
      const h = hw(y), face = h < 0 ? 0 : smooth(h + 0.010, h - 0.004, Math.abs(x)) * (y < ovTop ? 1 : 0); spc[i] = face > 0.5 ? 0.0 : 0.30;
      w.jaw[i] = smooth(mc[1] - 0.006, mc[1] - 0.030, y) * face;
      w.brL[i] = gauss((x - bL[0]) / 0.034, (y - bL[1]) / 0.017) * face; w.brR[i] = gauss((x - bR[0]) / 0.034, (y - bR[1]) / 0.017) * face;
      w.smL[i] = gauss((x - cL[0]) / 0.022, (y - cL[1]) / 0.020) * face; w.smR[i] = gauss((x - cR[0]) / 0.022, (y - cR[1]) / 0.020) * face;
      w.mo[i] = gauss((x - mc[0]) / 0.034, (y - mc[1]) / 0.022) * face;
      if (y > topY) topY = y; if (Math.abs(y - 0.03) < 0.006) wMax = Math.max(wMax, Math.abs(x));
    }
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); geo.setAttribute('aSpec', new THREE.BufferAttribute(spc, 1)); geo.setIndex(hd.idx); geo.computeVertexNormals();
    // images
    const img = AS.img; const fc = canvas(hd.TW, hd.TH), fg = fc.getContext('2d'); const cache = {};
    A.headGeo = geo; A.headW = w; A.headBase = base; A.hd = hd; A.fc = fc; A.fg = fg; A.faceCache = cache; A.faceImgs = img;
    const hm = mat(null, null, { spec: 0.0, rim: 1.0, lit: 0.5 }); A.faceMat = hm; A.faceKey = '';
    const Hd = A.head, m = mesh(Hd, geo, hm, 0, 0, 0, 0, 0, 0, true); A.headMesh = m;
    // arrière du crâne (demi-ellipsoïde derrière la feuille), couleur des cheveux
    const bg = new THREE.SphereGeometry(1, 18, 10, Math.PI, Math.PI); const bm = mat(null, hd.hair, { spec: 0.1 });
    const bk = mesh(Hd, bg, bm, 0, 0.03, -0.004, 0, 0, 0, true); bk.scale.set(wMax * 0.93, (topY - 0.03) * 0.97, 0.10);
    A.hairCol = hd.hair; A.headTop = topY;
  }
  function composeFace(A, st) {
    const lipless = st.mouth !== 0 && st.mouth !== 4, closed = st.blink ? 1 : 0, key = (lipless ? 'n' : 'b') + closed + (lipless ? st.mouth : '');
    if (A.faceKey === key) return; A.faceKey = key; let T = A.faceCache[key];
    if (!T) {
      const g = A.fg, hd = A.hd, im = A.faceImgs; g.globalCompositeOperation = 'source-over'; g.clearRect(0, 0, hd.TW, hd.TH);
      g.drawImage(lipless ? (closed ? im.both : im.nolips) : (closed ? im.noeyes : im.head), 0, 0);
      if (lipless || closed) { g.globalCompositeOperation = 'destination-in'; g.drawImage(im.head, 0, 0); g.globalCompositeOperation = 'source-over'; }
      if (lipless) paintMouth(g, hd, st.mouth);
      const c2 = canvas(hd.TW, hd.TH); c2.getContext('2d').drawImage(A.fc, 0, 0); T = A.faceCache[key] = tex(c2);
    }
    A.faceMat.uniforms.uMap.value = T;
  }
  function paintMouth(g, hd, m) {
    const [c1, c2, up, lo, i13, i14] = hd.lipTex; const mx = (c1[0] + c2[0]) / 2, my = (i13[1] + i14[1]) / 2, mw = (c2[0] - c1[0]) / 2; const lip = hd.lip.map((v, i) => v + ([255, 150, 140][i] - v) * 0.12), cl = (d, a) => rgb(lip, d, a);
    const cfg = { 1: [5, 1.0], 2: [13, 1.02], 3: [26, 1.06], 6: [24, 0.6], 5: [20, 1.16] }[m] || [4, 1]; const open = cfg[0], Wd = mw * cfg[1]; const tup = clamp((i13[1] - up[1]) * 0.8, 4, 8), tlo = clamp((lo[1] - i14[1]) * 0.85, 5, 10);
    g.save(); g.translate(mx, my);
    const path = () => { g.beginPath(); if (m === 6) { g.ellipse(0, open * 0.45, Wd, open * 0.8, 0, 0, Math.PI * 2); } else { g.moveTo(-Wd, 0); g.quadraticCurveTo(0, -2 - open * 0.12, Wd, 0); g.quadraticCurveTo(0, open * 1.75 + 3, -Wd, 0); g.closePath(); } };
    // lèvres (traits épais sous la cavité)
    g.lineCap = 'round'; g.lineJoin = 'round';
    if (m !== 6) {
      g.beginPath(); g.moveTo(-Wd, 0); g.quadraticCurveTo(0, -2 - open * 0.12, Wd, 0); g.strokeStyle = cl(-34); g.lineWidth = tup * 2.2 + 3; g.globalAlpha = 0.25; g.stroke(); g.globalAlpha = 1; g.lineWidth = tup * 1.8; g.stroke();
      g.beginPath(); g.moveTo(-Wd, 0); g.quadraticCurveTo(0, open * 1.75 + 3, Wd, 0); g.strokeStyle = cl(-10); g.lineWidth = tlo * 2.2 + 3; g.globalAlpha = 0.25; g.stroke(); g.globalAlpha = 1; g.lineWidth = tlo * 1.9; g.stroke();
      g.beginPath(); g.moveTo(-Wd * 0.4, open * 0.85 + tlo * 0.85); g.quadraticCurveTo(0, open * 0.85 + tlo * 1.0, Wd * 0.4, open * 0.85 + tlo * 0.85); g.strokeStyle = 'rgba(255,225,215,0.22)'; g.lineWidth = 3; g.stroke();
    } else { path(); g.strokeStyle = cl(-14); g.lineWidth = tup * 1.7; g.stroke(); g.strokeStyle = cl(-34, 0.5); g.lineWidth = tup * 1.7 + 3; g.globalAlpha = 0.35; g.stroke(); g.globalAlpha = 1; }
    // cavité
    path(); const cg = g.createLinearGradient(0, -4, 0, open * 1.6 + 4); cg.addColorStop(0, '#2a0c12'); cg.addColorStop(1, '#14060a'); g.fillStyle = cg; g.fill();
    g.save(); path(); g.clip();
    if (open > 8 || m === 5) { // dents du haut
      const th = m === 5 ? open * 0.72 + 2 : Math.min(open * 0.5 + 2, 15); const tg = g.createLinearGradient(0, -4, 0, th); tg.addColorStop(0, '#d8d2c8'); tg.addColorStop(0.25, '#fbf8f0'); tg.addColorStop(1, '#ece5d8'); g.fillStyle = tg; g.fillRect(-Wd, -6, Wd * 2, th + 6);
      g.fillStyle = 'rgba(120,110,100,0.35)'; for (let i = -4; i <= 4; i++) g.fillRect(i * Wd / 4.6 - 0.6, -4, 1.2, th + 4); g.fillStyle = 'rgba(110,90,80,0.25)'; g.fillRect(-Wd, th - 1, Wd * 2, 2);
      if (m === 5 || open > 22) { const lg = g.createLinearGradient(0, open * 1.1, 0, open * 1.7); lg.addColorStop(0, '#ece6da'); lg.addColorStop(1, '#bdb3a4'); g.fillStyle = lg; g.fillRect(-Wd * 0.8, open * (m === 5 ? 1.0 : 1.05), Wd * 1.6, open); }
    }
    if (open > 11 && m !== 5) { g.fillStyle = '#a63e4c'; g.beginPath(); g.ellipse(0, open * 1.05, Wd * 0.5, open * 0.5, 0, 0, 7); g.fill(); g.fillStyle = 'rgba(255,150,150,0.25)'; g.beginPath(); g.ellipse(0, open * 0.95, Wd * 0.25, open * 0.18, 0, 0, 7); g.fill(); }
    g.restore();
    path(); g.strokeStyle = 'rgba(32,8,12,0.75)'; g.lineWidth = 1.6; g.stroke();
    g.restore();
  }
  const BROW = { n: [0, 0, 0, 0], up: [0.7, 0, 0.7, 0], doubt: [1.0, -0.2, -0.15, 0.9], down: [-0.25, 0.9, -0.25, 0.9], happy: [0.35, -0.2, 0.35, -0.2], wide: [1.3, 0, 1.3, 0] };   // [upL, skewL, upR, skewR]
  function morphHead(A, f) {   // f: jaw, brow(name), smile, funnel
    const base = A.headBase, p = A.headGeo.attributes.position.array, w = A.headW, hd = A.hd, nv = hd.nv; const b = BROW[f.brow || 'n'] || BROW.n; const bLx = Math.abs(hd.browL[0]), bRx = Math.abs(hd.browR[0]);
    const jaw = f.jaw || 0, sm = f.smile || 0, fun = f.fun || 0;
    for (let i = 0; i < nv; i++) {
      let x = base[i * 3], y = base[i * 3 + 1], z = base[i * 3 + 2];
      y -= jaw * 0.030 * w.jaw[i]; z -= jaw * 0.010 * w.jaw[i];
      const sL = (Math.abs(x) - bLx) / 0.035, sR = (Math.abs(x) - bRx) / 0.035;   // L/R : côté du sujet MediaPipe (x<0 / x>0)
      y += w.brL[i] * (b[0] * 0.012 + b[1] * 0.010 * sL) + w.brR[i] * (b[2] * 0.012 + b[3] * 0.010 * sR);
      y += (w.smL[i] + w.smR[i]) * sm * 0.0105; x += (w.smR[i] - w.smL[i]) * sm * 0.006; z += (w.smL[i] + w.smR[i]) * sm * 0.004;
      x *= 1 - 0.28 * fun * w.mo[i]; z += w.mo[i] * fun * 0.006;
      p[i * 3] = x; p[i * 3 + 1] = y; p[i * 3 + 2] = z;
    }
    A.headGeo.attributes.position.needsUpdate = true;
  }
  const LENS = [[130, 323], [142, 316], [210, 314], [232, 320], [239, 334], [236, 352], [224, 378], [205, 389], [165, 388], [142, 372], [129, 345]];
  function glassesBuild(Hd, hd, A) {   // lunettes de Lewis : cadre extrudé fin qui épouse le relief du visage + pont + branches
    const gm = mat(null, [188, 192, 204], { spec: 0.9 }), base = A.headBase, Hs = 0.0046; const grid = new Map();
    for (let i = 0; i < hd.nv; i++) grid.set(Math.round((base[i * 3] + hd.XW) / Hs) + ',' + Math.round((base[i * 3 + 1] - hd.YMIN) / Hs), base[i * 3 + 2]);
    const zAt = (x, y) => { const fx = (x + hd.XW) / Hs, fy = (y - hd.YMIN) / Hs, i = Math.floor(fx), j = Math.floor(fy), tx = fx - i, ty = fy - j; const g = (a, b) => { const v = grid.get(a + ',' + b); return v == null ? 0 : v; }; return (g(i, j) * (1 - tx) + g(i + 1, j) * tx) * (1 - ty) + (g(i, j + 1) * (1 - tx) + g(i + 1, j + 1) * tx) * ty; };
    const X = (px) => -hd.XW + px / hd.TW * 2 * hd.XW, Yq = (py) => hd.YMAX - py / hd.TH * (hd.YMAX - hd.YMIN);
    const grp = new THREE.Group(); Hd.add(grp);
    for (const mirror of [false, true]) {
      const pts = LENS.map(([x, y]) => [X(mirror ? 511 - x : x), Yq(y)]); if (mirror) pts.reverse(); const sh = new THREE.Shape(); pts.forEach((p, i) => i ? sh.lineTo(p[0], p[1]) : sh.moveTo(p[0], p[1]));
      const cx = pts.reduce((s, p) => s + p[0], 0) / pts.length, cy = pts.reduce((s, p) => s + p[1], 0) / pts.length, ho = new THREE.Path(); pts.slice().reverse().forEach((p, i) => { const q = [cx + (p[0] - cx) * 0.915, cy + (p[1] - cy) * 0.875]; i ? ho.lineTo(q[0], q[1]) : ho.moveTo(q[0], q[1]); }); sh.holes.push(ho);
      const g = new THREE.ExtrudeGeometry(sh, { depth: 0.0022, bevelEnabled: false }); const P = g.attributes.position; for (let i = 0; i < P.count; i++) P.setZ(i, P.getZ(i) + zAt(P.getX(i), P.getY(i)) + 0.006); g.computeVertexNormals();
      mesh(grp, g, mat(null, [150, 146, 146], { spec: 1.0, double: true, lit: 0.5 }), 0, 0, 0, 0, 0, 0, true);
      // branche : de l'angle externe vers l'oreille
      const ox = X(mirror ? 511 - 129 : 129), oy = Yq(330), oz = zAt(ox, oy) + 0.007; const s = mirror ? 1 : -1;
      const rod = mesh(grp, new THREE.BoxGeometry(0.0035, 0.0035, 0.10), mat(null, [150, 146, 146], { spec: 0.8, lit: 0.5 }), ox + s * 0.006, oy, oz - 0.05, 0, s * -0.1, 0, true);
    }
    const bz = zAt(0, Yq(330)) + 0.008; mesh(grp, new THREE.BoxGeometry(0.018, 0.0045, 0.0045), mat(null, [150, 146, 146], { spec: 1.0, lit: 0.5 }), 0, Yq(333), bz, 0, 0, 0, true);
    return grp;
  }
  const cbox = (w, h, d) => new THREE.BoxGeometry(w, h, d);

  // ---------------- mains ----------------
  const FING = [{ x: 0.030, len: [0.034, 0.022, 0.019], r: 0.0104 }, { x: 0.010, len: [0.038, 0.025, 0.021], r: 0.0106 }, { x: -0.010, len: [0.035, 0.024, 0.020], r: 0.0100 }, { x: -0.028, len: [0.028, 0.018, 0.017], r: 0.0090 }];
  function seg(parent, len, r0, r1, m, tip) { const g = new THREE.CylinderGeometry(r1, r0, len + r0 * 0.7, 6, 1, !tip); g.translate(0, len / 2 - r0 * 0.35, 0); return mesh(parent, g, m, 0, 0, 0, 0, 0, 0, true); }
  function buildHand(skinMat) {
    const G = new THREE.Group(), fingers = [];
    mesh(G, new THREE.BoxGeometry(0.084, 0.078, 0.028), skinMat, 0, 0.0, 0, 0, 0, 0, true);
    mesh(G, new THREE.BoxGeometry(0.086, 0.014, 0.024), skinMat, 0, 0.04, 0.004, 0, 0, 0, true);             // ligne des phalanges
    for (const f of FING) {
      const root = new THREE.Group(); root.position.set(f.x, 0.043, 0.0); G.add(root); const chain = [root]; let par = root;
      seg(root, f.len[0], f.r, f.r * 0.93, skinMat); const j2 = new THREE.Group(); j2.position.y = f.len[0]; root.add(j2); seg(j2, f.len[1], f.r * 0.93, f.r * 0.86, skinMat);
      const j3 = new THREE.Group(); j3.position.y = f.len[1]; j2.add(j3); seg(j3, f.len[2], f.r * 0.86, f.r * 0.74, skinMat, true); fingers.push([root, j2, j3]);
    }
    const th = new THREE.Group(); G.add(th); const t1 = new THREE.Group(); th.add(t1); seg(t1, 0.036, 0.0125, 0.0112, skinMat); const t2 = new THREE.Group(); t2.position.y = 0.036; t1.add(t2); seg(t2, 0.028, 0.0112, 0.0098, skinMat, true);
    mesh(G, new THREE.BoxGeometry(0.030, 0.040, 0.020), skinMat, 0.036, -0.012, -0.004, 0, 0, -0.3, true);   // base du pouce
    return { G, fingers, th, t1, t2 };
  }
  const HT = { open: { c: [0.05, 0.09, 0.12, 0.18], th: 0.15, sp: 0.25 }, rel: { c: [0.25, 0.32, 0.40, 0.48], th: 0.3, sp: 0.10 }, flat: { c: [0, 0.02, 0.04, 0.07], th: 0.05, sp: 0.06 }, fist: { c: [1, 1, 1, 1], th: 0.9, sp: 0 }, point: { c: [0, 1, 1, 1], th: 0.55, sp: 0.02 }, clasp: { c: [0.5, 0.58, 0.66, 0.74], th: 0.35, sp: 0.04 } };
  function applyHand(h, s, a) {
    const c = a.c; h.fingers.forEach((f, i) => { const k = c[i], sp = a.sp * (i - 1.5) * -0.5 * s * 0.5; f[0].rotation.set(-1.35 * k, 0, sp * (1 - k * 0.8)); f[1].rotation.set(-1.65 * k, 0, 0); f[2].rotation.set(-1.0 * k, 0, 0); });
    h.th.position.set(s * 0.040, -0.012, -0.002); h.th.rotation.set(0, 0, -s * (0.5 - 0.5 * a.th)); h.t1.rotation.set(-0.15 - 0.55 * a.th, 0, 0); h.t2.rotation.set(-0.35 * a.th, 0, 0);
  }

  // ---------------- personnage ----------------
  function buildChar(key) {
    const S = SPEC[key], root = new THREE.Group(), T = new THREE.Group(); root.add(T); const A = { key, S, root, T }; const t0 = LP.TRIS; const wd = S.wide;
    const skin = ASSETS[key].head.skin, mSkin = mat(null, skin, { spec: 0.05 }), mJ = mat(torsoTex(S), null, { spec: 0.06 }), mL = mat(lapelTex(S), [236, 236, 240], { spec: 0.08, double: true }), mS = mat(sleeveTex(S), null, { spec: 0.06 }), mShirt = mat(null, S.shirt, { spec: 0.05 }), mShirtD = mat(null, S.shirt, { spec: 0.05, double: true });
    mesh(T, torsoGeo(wd), mJ, 0, 0, 0, 0, 0, 0, true);
    for (const sd of [-1, 1]) mesh(T, flap(LAP, sd, wd, { lift: 0.011, roll: 0.012 }), mL, 0, 0, 0, 0, 0, 0, true);
    // col de veste dressé et plat (ouvert devant) + col de chemise droit (sans ailes)
    mesh(T, new THREE.CylinderGeometry(0.108, 0.116, 0.045, 16, 1, true, 0.62, Math.PI * 2 - 1.24), mat(sleeveTex(S), [215, 215, 220], { spec: 0.08, double: true }), 0, 0.424, -0.012, 0, 0, 0, true);
    mesh(T, new THREE.CylinderGeometry(0.092, 0.096, 0.055, 16, 1, true), mShirtD, 0, 0.428, -0.012, 0, 0, 0, true);
    mesh(T, tieGeo(wd, S), mat(tieTex(S), null, { spec: 0.25 }), 0, 0, 0, 0, 0, 0, true);
    const knot = mesh(T, bevBox(0.048, 0.036, 0.03, 0.007), mat(tieTex(S), null, { spec: 0.2 }), 0, 0.392, frontZ(0, 0.392, wd) + 0.016, 0, 0, 0, true);
    const btn = mat(null, [26, 22, 22], { spec: 0.6 }); for (const y of S.vest ? [0.15, 0.08, 0.01] : [0.02, -0.05]) mesh(T, new THREE.CylinderGeometry(0.0095, 0.0095, 0.006, 8), btn, S.vest ? 0.0 : 0.0, y, frontZ(0, y, wd) + 0.008, Math.PI / 2, 0, 0, true);
    // cou
    const neck = mesh(T, new THREE.CylinderGeometry(0.078, 0.112, 0.18, 12, 1, false), mat(skinTex(skin), null, { spec: 0, lit: 0.5, rim: 0.6 }), 0, 0.44, -0.02, 0, 0, 0, true);
    A.shoulder = 0.352 * wd;
    // bras
    A.arms = {}; for (const side of ['L', 'R']) {
      const s = side === 'R' ? 1 : -1;
      const cap = mesh(T, bevBox(0.17, 0.085, 0.25, 0.024), mS, 0, 0, 0, 0, 0, 0, true);
      const up = mesh(T, oct(0.074, 0.084, 0.30, true), mS, 0, 0, 0, 0, 0, 0, true);
      const elb = mesh(T, bevBox(0.128, 0.128, 0.128, 0.026), mS, 0, 0, 0, 0, 0, 0, true);
      const fo = mesh(T, oct(0.056, 0.074, 0.28, true), mS, 0, 0, 0, 0, 0, 0, true);
      const cuff = mesh(T, oct(0.060, 0.060, 0.05, true), mShirtD, 0, 0, 0, 0, 0, 0, true);
      const hand = buildHand(mSkin); T.add(hand.G); hand.G.traverse(o => o.frustumCulled = false);
      let watch = null; if (s > 0) { watch = mesh(T, new THREE.CylinderGeometry(0.063, 0.063, 0.026, 8, 1, false), mat(null, S.watch, { spec: 0.9 }), 0, 0, 0, 0, 0, 0, true); }
      const sb = []; for (let i = 0; i < 3; i++) sb.push(mesh(T, new THREE.SphereGeometry(0.0075, 5, 4), btn, 0, 0, 0, 0, 0, 0, true));
      A.arms[side] = { cap, up, elb, fo, cuff, hand, watch, sb };
    }
    // tête
    const piv = new THREE.Group(); piv.position.set(0, 0.47, 0); T.add(piv); A.pivot = piv; const Hd = new THREE.Group(); Hd.position.set(0, 0.13, 0.02); Hd.scale.setScalar(HS); piv.add(Hd); A.head = Hd;
    buildHead(A, key, S); if (key === 'L') A.glasses = glassesBuild(Hd, ASSETS[key].head, A);
    A.tris = LP.TRIS - t0; return A;
  }

  // ---------------- poses ----------------
  const L1 = 0.30, L2 = 0.28;
  const mirV = (a) => [-a[0], a[1], a[2]];
  const REST = { t: [0.36, 0.05, 0.40], p: [0.8, -0.6, -0.2], pn: [0, -1, 0], h: 'rel' };
  const POSES = {
    rest: { lean: 0, yaw: 0, roll: 0, shrug: 0, head: [0, 0, 0], R: REST, L: 'mir' },
    joined: { lean: 0.02, yaw: 0, roll: 0, shrug: 0, head: [0.02, 0, 0], R: { t: [0.050, 0.095, 0.46], p: [0.8, -0.5, -0.1], pn: [-1, -0.25, 0.1], h: 'clasp' }, L: { t: [-0.050, 0.082, 0.44], p: [-0.8, -0.5, -0.1], pn: [1, -0.2, 0.1], h: 'clasp' } },
    explain: { lean: 0.03, yaw: -0.05, roll: 0, shrug: 0, head: [0, 0.05, 0.03], R: { t: [0.34, 0.52, 0.40], p: [0.6, -1, -0.3], pn: [-0.3, 0.8, 0.5], h: 'open' }, L: 'mir' },
    explain2: { lean: 0.05, yaw: 0, roll: 0, shrug: 0, head: [0.03, 0, -0.03], R: { t: [0.30, 0.44, 0.44], p: [0.7, -1, -0.2], pn: [-0.7, 0.4, 0.5], h: 'open' }, L: { t: [-0.30, 0.42, 0.42], p: [-0.7, -1, -0.2], pn: [0.7, 0.4, 0.5], h: 'open' } },
    chin: { lean: 0.05, yaw: 0.04, roll: 0.02, shrug: 0, head: [0.07, -0.08, -0.08], R: { t: [0.05, 0.41, 0.20], p: [0.6, -1, 0.1], pn: [-0.5, 0.3, -0.7], h: 'fist' }, L: { t: [0.15, 0.13, 0.34], p: [-0.2, -1, 0.1], pn: [-0.4, 0.4, -0.5], h: 'rel' } },
    shrug: { lean: 0, yaw: 0, roll: 0.03, shrug: 1, head: [0, 0, 0.1], R: { t: [0.44, 0.24, 0.40], p: [0.3, -1, -0.2], pn: [-0.1, 1, 0.3], h: 'open' }, L: 'mir' },
    crossed: { lean: -0.02, yaw: 0, roll: 0, shrug: 0, head: [-0.02, 0.05, 0.04], R: { t: [-0.20, 0.17, 0.25], p: [0.4, -1, 0.1], pn: [0.2, -0.6, -0.8], h: 'rel' }, L: { t: [0.22, 0.225, 0.31], p: [-0.2, -1, 0.1], pn: [-0.2, -0.5, -0.8], h: 'fist' } },
    lean: { lean: 0.2, yaw: 0, roll: 0, shrug: 0, head: [-0.1, 0, 0], R: { t: [0.40, 0.05, 0.52], p: [0.8, -0.6, -0.2], pn: [0, -1, 0], h: 'flat' }, L: 'mir' },
    point: { lean: 0.06, yaw: -0.06, roll: 0, shrug: 0, head: [0, 0.07, -0.04], R: { t: [0.26, 0.40, 0.56], p: [0.7, -0.7, -0.2], pn: [-0.8, -0.5, 0], h: 'point' }, L: { t: [-0.06, 0.09, 0.42], p: [-0.8, -0.5, -0.1], pn: [0.8, -0.3, 0.2], h: 'fist' } },
    chest: { lean: 0, yaw: 0, roll: 0, shrug: 0.3, head: [-0.06, 0, 0.05], R: { t: [-0.10, 0.20, 0.20], p: [0.8, -0.6, -0.4], pn: [0.2, -0.2, -1], h: 'flat' }, L: { t: [-0.31, 0.05, 0.40], p: [-0.8, -0.6, -0.2], pn: [0, -1, 0], h: 'rel' } },
    proud: { lean: -0.04, yaw: 0, roll: 0, shrug: 0, head: [-0.03, 0, 0.06], R: { t: [0.050, 0.095, 0.46], p: [0.8, -0.5, -0.1], pn: [-1, -0.25, 0.1], h: 'clasp' }, L: { t: [-0.050, 0.082, 0.44], p: [-0.8, -0.5, -0.1], pn: [1, -0.2, 0.1], h: 'clasp' } },
  };
  function resArm(a) { const H = HT[a.h]; return { t: a.t, p: a.p, pn: a.pn, c: H.c, th: H.th, sp: H.sp }; }
  function resolve(name) { const p = POSES[name] || POSES.rest; const Rr = p.R, Ll = p.L === 'mir' ? { t: mirV(Rr.t), p: mirV(Rr.p), pn: mirV(Rr.pn), h: Rr.h } : p.L; return { lean: p.lean, yaw: p.yaw, roll: p.roll, shrug: p.shrug, head: p.head, R: resArm(Rr), L: resArm(Ll) }; }
  function blend(a, b, k) {
    const m = (x, y) => x + (y - x) * k, v = (x, y) => x.map((e, i) => m(e, y[i])); const arm = (x, y) => ({ t: v(x.t, y.t), p: v(x.p, y.p), pn: v(x.pn, y.pn), c: v(x.c, y.c), th: m(x.th, y.th), sp: m(x.sp, y.sp) });
    return { lean: m(a.lean, b.lean), yaw: m(a.yaw, b.yaw), roll: m(a.roll, b.roll), shrug: m(a.shrug, b.shrug), head: v(a.head, b.head), R: arm(a.R, b.R), L: arm(a.L, b.L) };
  }
  const Y = V3(0, 1, 0), _q = new THREE.Quaternion(), _m = new THREE.Matrix4();
  function segPlace(o, a, b) { const d = b.clone().sub(a), m = a.clone().add(b).multiplyScalar(0.5); o.position.copy(m); o.quaternion.setFromUnitVectors(Y, d.clone().normalize()); }
  function applyPose(A, pose) {
    A.T.rotation.set(pose.lean, pose.yaw, pose.roll); A.pivot.rotation.set(pose.head[0], pose.head[1], pose.head[2]);
    for (const side of ['L', 'R']) {
      const s = side === 'R' ? 1 : -1, a = pose[side], Sv = V3(s * A.shoulder, 0.305 + pose.shrug * 0.04, -0.005), Tv = V3(a.t[0], a.t[1], a.t[2]), pole = V3(a.p[0], a.p[1], a.p[2]).normalize();
      const d = Tv.clone().sub(Sv); let len = d.length(); const mx = L1 + L2 - 0.004; if (len > mx) { d.multiplyScalar(mx / len); len = mx; } const dir = d.clone().normalize();
      const aa = (L1 * L1 - L2 * L2 + len * len) / (2 * len), h = Math.sqrt(Math.max(L1 * L1 - aa * aa, 0)); const pp = pole.clone().sub(dir.clone().multiplyScalar(pole.dot(dir))).normalize();
      const E = Sv.clone().add(dir.clone().multiplyScalar(aa)).add(pp.multiplyScalar(h)), Hn = Sv.clone().add(d), fd = Hn.clone().sub(E).normalize();
      const o = A.arms[side]; o.cap.position.copy(Sv); o.cap.position.y += 0.034; o.cap.position.x += s * 0.012; o.cap.rotation.z = -s * 0.08; segPlace(o.up, Sv, E); o.elb.position.copy(E); segPlace(o.fo, E, Hn.clone().addScaledVector(fd, -0.02));
      o.cuff.position.copy(Hn).addScaledVector(fd, -0.012); o.cuff.quaternion.setFromUnitVectors(Y, fd);
      if (o.watch) { o.watch.position.copy(Hn).addScaledVector(fd, -0.046); o.watch.quaternion.copy(o.cuff.quaternion); }
      o.sb.forEach((b, i) => { b.position.copy(Hn).addScaledVector(fd, -0.075 - i * 0.0).add(V3(0, 0, 0)); const ang = (i - 1) * 0.5; const nrm = V3(0, 0, 1); const ax = fd.clone().cross(nrm); const side2 = fd.clone().cross(V3(0, 1, 0)); b.position.addScaledVector(side2.normalize(), (i - 1) * 0.014); b.position.y += 0.052; b.visible = false; });
      // main : base (Y = doigts, Z = dos de la main, X = Y x Z)
      let pn = V3(a.pn[0], a.pn[1], a.pn[2]); pn.sub(fd.clone().multiplyScalar(pn.dot(fd))); if (pn.length() < 0.05) pn = V3(0, -1, 0).sub(fd.clone().multiplyScalar(-fd.y)); pn.normalize();
      const Zb = pn.clone().negate(), Xb = fd.clone().cross(Zb).normalize(); _m.makeBasis(Xb, fd, Zb); const hg = o.hand.G; hg.quaternion.setFromRotationMatrix(_m); hg.position.copy(Hn).addScaledVector(fd, 0.036);
      applyHand(o.hand, s, a);
    }
  }
  LP.Char = { torsoTex, SPEC, buildChar, resolve, blend, applyPose, composeFace, morphHead, HS };
})();
