// lowpoly2 : personnages PS2. Tête = relief sculpté (gonflement du masque du portrait + relief MediaPipe + bosses) texturée par projection frontale du portrait ;
// corps = torse lofté, revers/col/cravate en volumes extrudés, bras cylindriques, mains à 4 doigts + pouce articulés.
(function () {
  const { W, H, Q, clamp, rng, canvas, tex, rgb, mix, mat, mesh, plane } = LP;
  const V3 = (x, y, z) => new THREE.Vector3(x, y, z);
  const SPEC = {
    M: { nom: 'Michael', outfit: 'suit', suit: [26, 26, 32], stripe: [104, 104, 118], shirt: [166, 198, 236], tie: [128, 24, 36], dots: [196, 130, 134], vest: null, wide: 1.0, pocketSq: [236, 230, 240], watch: [190, 196, 204], stripeA: 0.85, hand: 1, pbase: 0.046, gr: 0.036, goff: 0.034, gripType: 'grip', toast: [0.12, 0.37, 0.34] },
    O: { nom: 'Onyx', outfit: 'bomber', jacket: [38, 33, 35], jacketHi: [92, 82, 80], tee: [20, 20, 25], chain: [220, 178, 78], rib: [52, 48, 52], wide: 1.04, watch: [60, 64, 72], hand: -1, pbase: 0.071, gr: 0.0295, goff: 0.032, gripType: 'grip', toast: [0.02, 0.36, 0.36] },
    L: { nom: 'Lewis', outfit: 'linen', shirt: [224, 216, 198], gilet: [196, 180, 148], gilet2: [140, 122, 94], wide: 0.97, watch: [196, 202, 212], hand: -1, pbase: 0.0415, gr: 0.008, goff: 0.042, gripType: 'stem', toast: [0.14, 0.37, 0.34] },
  };
  // ---- paramètres de morphologie (défaut = V6 ; variantes : lp2-variantes.js, --variante N)
  const BASE = { hs: 1.17, ww: 0.222, wc: 0.252, ws: 0.286, trap: [0.937, 0.72, 0.475], nexp: 2.9, dz: 1.0, fit: 1.0, neck: 1.0, neckUp: 0, sh: 0.290, shy: 0.300, arm: 1.0, delt: 1.0, pole: 0.12, cre: 1.0, hidden: false };
  const VSEL = (window.VARIANTES || [])[((LP.Q.variante | 0) || 0) - 1];
  const PV = Object.assign({}, BASE, VSEL ? VSEL.p : {});
  let HS = PV.hs;   // échelle de la tête
  const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  const gauss = (dx, dy) => Math.exp(-(dx * dx + dy * dy));

  // ---------------- torse ----------------
  const RY = [-0.10, 0.0, 0.10, 0.20, 0.29, 0.335, 0.362, 0.385, 0.412, 0.440];
  const RX = (() => { const f = PV.trap, fit = PV.fit; return [PV.ww * 0.965, PV.ww, PV.ww + (PV.wc - PV.ww) * 0.45, PV.wc, PV.wc + (PV.ws - PV.wc) * 0.75, PV.ws, PV.ws * f[0], PV.ws * f[1], PV.ws * f[2], 0.100 * (1 + (PV.neck - 1) * 0.9)].map(v => v * fit); })();
  const RZ = [0.108, 0.112, 0.121, 0.129, 0.134, 0.129, 0.114, 0.095, 0.078, 0.069].map(v => v * PV.dz * (0.5 + 0.5 * PV.fit));
  const BW = clamp(1.07 * PV.ws / 0.286, 0.8, 1.3), NEXP = PV.nexp, PER = 1.2, YB = -0.10, YT = 0.44;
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
  const LAP = [[0.056, 0.436], [0.106, 0.426], [0.112, 0.376], [0.176, 0.352], [0.134, 0.170], [0.036, 0.030]];
  const COLO = [[0.038, 0.440], [0.080, 0.434], [0.116, 0.372], [0.062, 0.366]];
  const COL = [[0.046, 0.418], [0.080, 0.408], [0.104, 0.350], [0.062, 0.364]];
  function flap(poly, side, wd, o) {   // plaque polygonale subdivisée, posée sur le torse (z = surface + décalage + relevé), avec jupe sur le contour
    const P = poly.map(p => new THREE.Vector2(side * p[0] * BW, p[1])); const tri = THREE.ShapeUtils.triangulateShape(P.slice(), []); const pos = [], uv = []; const Z = (x, y, up) => frontZ(x, y, wd) + up + (o.roll || 0) * clamp((Math.abs(x) - 0.05) / 0.14, 0, 1);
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
  function skinCol(S) { return S.skinc || [215, 170, 140]; }
  function torsoTex(S) {
    const c = canvas(512, 512), g = c.getContext('2d'), r = rng(S.outfit.length * 13 + 5); const X = (m) => 256 + m * BW * (512 / PER), Yp = (y) => (YT - y) * (512 / (YT - YB));
    const poly = (pts, fill) => { g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(X(p[0]), Yp(p[1])) : g.moveTo(X(p[0]), Yp(p[1]))); g.closePath(); g.fillStyle = fill; g.fill(); };
    const line = (pts, col, w, dash) => { g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(X(p[0]), Yp(p[1])) : g.moveTo(X(p[0]), Yp(p[1]))); g.strokeStyle = col; g.lineWidth = w; g.setLineDash(dash || []); g.stroke(); g.setLineDash([]); };
    if (S.outfit === 'suit') {
      const grd = g.createLinearGradient(0, 0, 0, 512); grd.addColorStop(0, rgb(S.suit, 6)); grd.addColorStop(1, rgb(S.suit, -6)); g.fillStyle = grd; g.fillRect(0, 0, 512, 512);
      g.fillStyle = rgb(S.stripe, 0, S.stripeA); for (let m = -0.7; m < 0.7; m += 0.0235) g.fillRect(X(m) - 0.9, 0, 1.8, 512);
      for (const sgn of [-1, 1]) { g.save(); g.shadowColor = 'rgba(0,0,0,0.38)'; g.shadowBlur = 8; g.shadowOffsetX = 4000; g.shadowOffsetY = 3; g.translate(-4000, 0); poly(LAP.map(p => [sgn * p[0], p[1]]), rgb(S.suit)); g.restore(); }
      const sg = g.createLinearGradient(0, Yp(0.43), 0, Yp(0.03)); sg.addColorStop(0, rgb(S.shirt, -8)); sg.addColorStop(1, rgb(S.shirt, -40)); poly([[-0.064, 0.46], [0.064, 0.46], [0, 0.032]], sg);
      g.strokeStyle = 'rgba(0,0,0,0.45)'; g.lineWidth = 3; g.beginPath(); g.moveTo(X(-0.064), Yp(0.44)); g.lineTo(X(0), Yp(0.032)); g.lineTo(X(0.064), Yp(0.44)); g.stroke();
      g.strokeStyle = rgb(S.suit, -14); g.lineWidth = 2; g.beginPath(); g.moveTo(X(0), Yp(0.032)); g.lineTo(X(0), Yp(-0.1)); g.stroke();
      g.fillStyle = rgb(S.suit, -30); g.fillRect(X(0.088), Yp(0.162), X(0.168) - X(0.088), 3); g.fillStyle = rgb(S.suit, 28); g.fillRect(X(0.088), Yp(0.162) - 2, X(0.168) - X(0.088), 1.5);
      if (S.pocketSq) { poly([[0.100, 0.164], [0.116, 0.206], [0.130, 0.178], [0.146, 0.210], [0.158, 0.164]], rgb(S.pocketSq)); g.strokeStyle = rgb(S.pocketSq, -50, 0.8); g.lineWidth = 1; g.stroke(); }
    } else if (S.outfit === 'bomber') {
      const grd = g.createLinearGradient(0, 0, 0, 512); grd.addColorStop(0, rgb(S.jacket, 8)); grd.addColorStop(1, rgb(S.jacket, -8)); g.fillStyle = grd; g.fillRect(0, 0, 512, 512);
      for (const sx of [-1, 1]) { const rg = g.createRadialGradient(X(sx * 0.15), Yp(0.33), 4, X(sx * 0.15), Yp(0.33), 95); rg.addColorStop(0, rgb(S.jacketHi, 0, 0.5)); rg.addColorStop(1, rgb(S.jacketHi, 0, 0)); g.fillStyle = rg; g.fillRect(0, 0, 512, 512); }
      for (let i = 0; i < 26; i++) { const x = X((r() - 0.5) * 0.52), y = r() * 400 + 30, w = 20 + r() * 34, d = r() < 0.5; g.strokeStyle = d ? 'rgba(0,0,0,0.20)' : rgb(S.jacketHi, 0, 0.16); g.lineWidth = 1.4 + r() * 1.6; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + w * 0.5, y + (r() - 0.5) * 8, x + w, y + (r() - 0.5) * 5); g.stroke(); }
      line([[-0.245, 0.285], [-0.10, 0.262], [0, 0.258], [0.10, 0.262], [0.245, 0.285]], 'rgba(0,0,0,0.35)', 2); line([[-0.245, 0.275], [-0.10, 0.252], [0, 0.248], [0.10, 0.252], [0.245, 0.275]], rgb(S.jacketHi, 0, 0.25), 1, [5, 4]);   // empiècement
      const tee = g.createLinearGradient(0, Yp(0.44), 0, Yp(-0.1)); tee.addColorStop(0, rgb(S.tee, 10)); tee.addColorStop(1, rgb(S.tee, -4));
      poly([[-0.078, 0.46], [0.078, 0.46], [0.108, -0.1], [-0.108, -0.1]], tee);
      g.strokeStyle = 'rgba(255,255,255,0.07)'; g.lineWidth = 3; for (let i = 0; i < 6; i++) { const x = (r() - 0.5) * 0.09, y = 0.34 - i * 0.07; g.beginPath(); g.moveTo(X(x - 0.03), Yp(y)); g.quadraticCurveTo(X(x), Yp(y - 0.02), X(x + 0.03), Yp(y + 0.008)); g.stroke(); }
      const sk = rgb(skinCol(S), 0); g.beginPath(); g.moveTo(X(-0.09), Yp(0.47)); g.lineTo(X(-0.07), Yp(0.43)); g.quadraticCurveTo(X(0), Yp(0.35), X(0.07), Yp(0.43)); g.lineTo(X(0.09), Yp(0.47)); g.closePath(); g.fillStyle = sk; g.fill();
      g.strokeStyle = 'rgba(0,0,0,0.35)'; g.lineWidth = 3; g.beginPath(); g.moveTo(X(-0.07), Yp(0.43)); g.quadraticCurveTo(X(0), Yp(0.35), X(0.07), Yp(0.43)); g.stroke();    // col rond du t-shirt
      for (const sx of [-1, 1]) { const x0 = sx * 0.078, x1 = sx * 0.108; g.strokeStyle = 'rgba(0,0,0,0.6)'; g.lineWidth = 5; g.beginPath(); g.moveTo(X(x0), Yp(0.44)); g.lineTo(X(x1), Yp(-0.1)); g.stroke();
        for (let k = 0; k < 40; k++) { const u = k / 40, x = x0 + (x1 - x0) * u, y = 0.44 - 0.54 * u; g.fillStyle = k % 2 ? 'rgba(150,150,158,0.7)' : 'rgba(84,84,92,0.7)'; g.fillRect(X(x) - (sx > 0 ? -1 : 3), Yp(y), 2, 3); }
        line([[sx * 0.135, 0.16], [sx * 0.19, 0.04]], 'rgba(0,0,0,0.6)', 4); line([[sx * 0.135, 0.16], [sx * 0.19, 0.04]], 'rgba(170,170,178,0.8)', 1.2, [2, 2]); }
    } else {   // linen : chemise + gilet
      g.fillStyle = rgb(S.shirt); g.fillRect(0, 0, 512, 512);
      g.fillStyle = 'rgba(120,100,70,0.05)'; for (let y = 0; y < 512; y += 3) g.fillRect(0, y, 512, 1); g.fillStyle = 'rgba(120,100,70,0.04)'; for (let x = 0; x < 512; x += 3) g.fillRect(x, 0, 1, 512);
      for (let i = 0; i < 22; i++) { const x = r() * 512, y = r() * 480, w = 30 + r() * 50, h = (r() - 0.5) * 30; g.strokeStyle = r() < 0.5 ? 'rgba(110,90,60,0.10)' : 'rgba(255,255,250,0.16)'; g.lineWidth = 3 + r() * 4; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + w / 2, y + h, x + w, y + h * 0.4); g.stroke(); }
      const GP = [[-0.075, 0.46], [-0.155, 0.415], [-0.19, 0.26], [-0.205, -0.1], [0.205, -0.1], [0.19, 0.26], [0.155, 0.415], [0.075, 0.46], [0, 0.17]];
      const gg = g.createLinearGradient(0, Yp(0.44), 0, Yp(-0.1)); gg.addColorStop(0, rgb(S.gilet, 10)); gg.addColorStop(1, rgb(S.gilet, -14)); poly(GP, gg);
      g.fillStyle = 'rgba(90,70,40,0.07)'; for (let y = 0; y < 512; y += 4) g.fillRect(X(-0.21), y, X(0.21) - X(-0.21), 1);
      g.save(); poly(GP, 'rgba(0,0,0,0)'); g.strokeStyle = rgb(S.gilet2); g.lineWidth = 4; g.stroke(); g.restore();
      line([[-0.07, 0.43], [0, 0.185], [0.07, 0.43]], 'rgba(60,45,25,0.5)', 3); line([[-0.062, 0.42], [0, 0.20], [0.062, 0.42]], 'rgba(255,250,235,0.45)', 1, [4, 3]);
      line([[-0.19, 0.25], [-0.198, -0.1]], 'rgba(255,250,235,0.35)', 1, [4, 3]); line([[0.19, 0.25], [0.198, -0.1]], 'rgba(255,250,235,0.35)', 1, [4, 3]);
      const sk = g.createLinearGradient(0, Yp(0.44), 0, Yp(0.28)); sk.addColorStop(0, rgb(skinCol(S), 0)); sk.addColorStop(1, rgb(skinCol(S), -28)); poly([[-0.058, 0.47], [0.058, 0.47], [0.0, 0.30]], sk);
      g.strokeStyle = 'rgba(120,70,50,0.22)'; g.lineWidth = 2; g.beginPath(); g.moveTo(X(-0.05), Yp(0.405)); g.quadraticCurveTo(X(-0.025), Yp(0.395), X(0), Yp(0.402)); g.moveTo(X(0.05), Yp(0.405)); g.quadraticCurveTo(X(0.025), Yp(0.395), X(0), Yp(0.402)); g.stroke();
      poly([[-0.066, 0.43], [-0.046, 0.43], [0.0, 0.27], [0.0, 0.17], [-0.014, 0.17]], rgb(S.shirt, -6)); poly([[0.066, 0.43], [0.046, 0.43], [0.0, 0.27], [0.0, 0.17], [0.014, 0.17]], rgb(S.shirt, 2));
      for (const y of [0.245, 0.205]) { g.fillStyle = 'rgba(120,100,80,0.8)'; g.beginPath(); g.arc(X(0), Yp(y), 3.4, 0, 7); g.fill(); g.fillStyle = 'rgba(255,255,240,0.6)'; g.beginPath(); g.arc(X(-0.003), Yp(y + 0.003), 1.3, 0, 7); g.fill(); }
      for (const y of [0.12, 0.05, -0.02]) { g.fillStyle = rgb(S.gilet2, -30); g.beginPath(); g.arc(X(0), Yp(y), 5.5, 0, 7); g.fill(); g.fillStyle = 'rgba(255,240,210,0.5)'; g.beginPath(); g.arc(X(-0.003), Yp(y + 0.004), 2, 0, 7); g.fill(); }
      for (const sx of [-1, 1]) { line([[sx * 0.09, 0.03], [sx * 0.15, 0.025]], 'rgba(60,45,25,0.5)', 2.5); line([[sx * 0.09, 0.022], [sx * 0.15, 0.017]], 'rgba(255,250,235,0.4)', 1, [3, 3]); }
    }
    return tex(c);
  }
  function lapelTex(S) { const c = canvas(512, 512), g = c.getContext('2d'); const X = (m) => 256 + m * (512 / PER); g.fillStyle = rgb(S.suit, 5); g.fillRect(0, 0, 512, 512); g.fillStyle = rgb(S.stripe, 0, S.stripeA * 0.85); for (let m = -0.7; m < 0.7; m += 0.0235) g.fillRect(X(m) - 0.9, 0, 1.8, 512); return tex(c); }
  function ribTex(col) { const c = canvas(64, 32), g = c.getContext('2d'); for (let x = 0; x < 64; x += 4) { g.fillStyle = rgb(col, x % 8 ? 12 : -8); g.fillRect(x, 0, 4, 32); } g.fillStyle = 'rgba(0,0,0,0.15)'; for (let x = 0; x < 64; x += 8) g.fillRect(x, 0, 1, 32); return tex(c, { repeat: true }); }
  function sleeveTex(S, part) {
    const c = canvas(128, 64), g = c.getContext('2d'), r = rng(31 + (part === 'fo' ? 7 : 0)); const o = S.outfit;
    if (o === 'suit') { g.fillStyle = rgb(S.suit, 4); g.fillRect(0, 0, 128, 64); g.fillStyle = rgb(S.stripe, 0, S.stripeA); for (let i = 0; i < 16; i++) g.fillRect(i * 8 + 3, 0, 1.6, 64); }
    else if (o === 'bomber') { const gr = g.createLinearGradient(0, 0, 128, 0); gr.addColorStop(0, rgb(S.jacket, -14)); gr.addColorStop(0.35, rgb(S.jacketHi, -22)); gr.addColorStop(0.6, rgb(S.jacket, 2)); gr.addColorStop(1, rgb(S.jacket, -16)); g.fillStyle = gr; g.fillRect(0, 0, 128, 64); for (let i = 0; i < 22; i++) { const x = r() * 110, y = r() * 60; g.strokeStyle = r() < 0.55 ? 'rgba(0,0,0,0.30)' : rgb(S.jacketHi, 0, 0.18); g.lineWidth = 1.2 + r() * 1.4; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + 8, y + (r() - 0.5) * 5, x + 18 + r() * 14, y); g.stroke(); } }
    else { g.fillStyle = rgb(S.shirt); g.fillRect(0, 0, 128, 64); g.fillStyle = 'rgba(120,100,70,0.06)'; for (let y = 0; y < 64; y += 2) g.fillRect(0, y, 128, 1); for (let i = 0; i < 12; i++) { const x = r() * 100, y = r() * 56; g.strokeStyle = r() < 0.5 ? 'rgba(110,90,60,0.12)' : 'rgba(255,255,250,0.18)'; g.lineWidth = 2 + r() * 2; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + 12, y + 6, x + 28, y + (r() - 0.5) * 10); g.stroke(); } }
    if (part === 'up' && o !== 'linen') {   // plis de tension : manche tendue sur le biceps/triceps
      const ta = (o === 'bomber' ? 0.36 : 0.22) * PV.cre;
      for (let i = 0; i < 6; i++) { const x = 6 + i * 21 + r() * 6, y = 14 + r() * 26; g.strokeStyle = `rgba(0,0,0,${ta})`; g.lineWidth = 1.2 + r(); g.beginPath(); g.moveTo(x, y + 14); g.quadraticCurveTo(x + 6, y + 4, x + 3, y - 8); g.stroke(); g.strokeStyle = o === 'bomber' ? rgb(S.jacketHi, 0, 0.26) : 'rgba(255,255,255,0.10)'; g.beginPath(); g.moveTo(x + 2.5, y + 14); g.quadraticCurveTo(x + 8.5, y + 4, x + 5.5, y - 8); g.stroke(); }
      const hl = g.createLinearGradient(40, 0, 88, 0); hl.addColorStop(0, 'rgba(255,255,255,0)'); hl.addColorStop(0.5, o === 'bomber' ? 'rgba(255,240,230,0.13)' : 'rgba(255,255,255,0.06)'); hl.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = hl; g.fillRect(40, 8, 48, 40);
    }
    if (part) {   // plis de tissu peints autour du coude : en haut (v=1) pour le haut du bras, en bas (v=0) pour l'avant-bras
      const y0 = part === 'up' ? 0 : 50, y1 = part === 'up' ? 14 : 64;   // canvas : y=0 en haut = v 1
      const fa = (o === 'bomber' ? 0.42 : 0.26) * PV.cre;
      for (let i = 0; i < 7; i++) { const x = 4 + i * 18 + r() * 8, y = y0 + 2 + r() * (y1 - y0 - 6); g.strokeStyle = `rgba(0,0,0,${fa})`; g.lineWidth = 1.4 + r() * 1.2; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + 8, y + (part === 'up' ? 5 : -5), x + 16, y + (r() - 0.5) * 3); g.stroke(); g.strokeStyle = o === 'linen' ? 'rgba(255,255,250,0.22)' : (o === 'bomber' ? rgb(S.jacketHi, 0, 0.22) : 'rgba(255,255,255,0.10)'); g.beginPath(); g.moveTo(x, y + 2.6); g.quadraticCurveTo(x + 8, y + 2.6 + (part === 'up' ? 5 : -5), x + 16, y + 2.6); g.stroke(); }
    }
    return tex(c, { repeat: true });
  }
  function skinArmTex(skin) { const c = canvas(64, 64), g = c.getContext('2d'), r = rng(77); const gr = g.createLinearGradient(0, 0, 64, 0); gr.addColorStop(0, rgb(skin, -26)); gr.addColorStop(0.45, rgb(skin, 6)); gr.addColorStop(1, rgb(skin, -30)); g.fillStyle = gr; g.fillRect(0, 0, 64, 64); g.strokeStyle = 'rgba(86,118,138,0.30)'; g.lineWidth = 2.2; g.beginPath(); g.moveTo(30, 0); g.bezierCurveTo(26, 16, 36, 30, 31, 46); g.lineTo(32, 64); g.moveTo(31, 22); g.quadraticCurveTo(40, 26, 46, 38); g.moveTo(30, 40); g.quadraticCurveTo(22, 44, 17, 54); g.stroke(); g.strokeStyle = 'rgba(230,200,180,0.22)'; g.lineWidth = 3; g.beginPath(); g.moveTo(31, 0); g.bezierCurveTo(27, 16, 37, 30, 32, 46); g.stroke(); for (let i = 0; i < 70; i++) { g.strokeStyle = 'rgba(70,44,28,0.30)'; g.lineWidth = 0.8; const x = r() * 64, y = r() * 60; g.beginPath(); g.moveTo(x, y); g.lineTo(x + (r() - 0.5) * 3, y + 3 + r() * 3); g.stroke(); } return tex(c, { repeat: true }); }
  function tieTex(S) { const c = canvas(64, 256), g = c.getContext('2d'); g.fillStyle = rgb(S.tie); g.fillRect(0, 0, 64, 256); const gr = g.createLinearGradient(0, 0, 64, 0); gr.addColorStop(0, 'rgba(255,255,255,0.14)'); gr.addColorStop(0.5, 'rgba(255,255,255,0)'); gr.addColorStop(1, 'rgba(0,0,0,0.25)'); g.fillStyle = gr; g.fillRect(0, 0, 64, 256);
    if (S.dots !== S.tie) { g.fillStyle = rgb(S.dots); for (let y = 6; y < 256; y += 14) for (let x = 5 + ((y / 14) & 1) * 7; x < 64; x += 14) { g.beginPath(); g.arc(x, y, 2.4, 0, 7); g.fill(); } }
    else { g.strokeStyle = 'rgba(255,255,255,0.07)'; g.lineWidth = 1; for (let i = -64; i < 256; i += 5) { g.beginPath(); g.moveTo(0, i); g.lineTo(64, i + 64); g.stroke(); } }
    return tex(c); }
  function tieGeo(wd, S) {
    const n = 9, pos = [], uv = [], idx = []; const top = 0.395, bot = 0.03;
    for (let i = 0; i <= n; i++) { const u = i / n, y = top + (bot - top) * u; const w = u < 0.08 ? 0.017 : u < 0.9 ? 0.018 + 0.009 * (u - 0.08) / 0.82 : 0.027 * (1 - (u - 0.9) / 0.1) + 0.002;
      for (const s of [-1, 0, 1]) { const x = s * w; pos.push(x, y, frontZ(x * 0.6, y, wd) + 0.010 + 0.0015 * (1 - s * s)); uv.push(0.5 + s * 0.5, 1 - u); } }
    for (let i = 0; i < n; i++) for (let s = 0; s < 2; s++) { const a = i * 3 + s, b = a + 1, c = a + 3, d = c + 1; idx.push(a, c, b, b, c, d); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals(); return g;
  }
  const skinTex = (skin0) => { const lm = 0.3 * skin0[0] + 0.59 * skin0[1] + 0.11 * skin0[2]; const skin = skin0.map((v) => Math.min(255, (lm + (v - lm) * 0.84) * 1.02 + 4)); const c = canvas(4, 64), g = c.getContext('2d'); const gr = g.createLinearGradient(0, 0, 0, 64); gr.addColorStop(0, rgb(skin, -50)); gr.addColorStop(0.5, rgb(skin, -18)); gr.addColorStop(1, rgb(skin, -8)); g.fillStyle = gr; g.fillRect(0, 0, 4, 64); return tex(c); };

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
  const HT = { open: { c: 0.06, th: 0.1, tf: 0 }, rel: { c: 0.30, th: 0.3, tf: 0 }, flat: { c: 0.02, th: 0.05, tf: 0 }, fist: { c: 1, th: 0.9, tf: 0 }, clasp: { c: 0.18, th: 0.3, tf: 0 }, grip: { c: 0.85, th: 0.55, tf: 1 }, stem: { c: 0.95, th: 0.6, tf: 1 } };
  function roundBox(w, h, d, r, sx, sy, sz) {   // boîte arrondie (UV de boîte conservés : un matériau par face possible)
    const g = new THREE.BoxGeometry(w, h, d, sx, sy, sz), p = g.attributes.position, hx = w / 2 - r, hy = h / 2 - r, hz = d / 2 - r, v = new THREE.Vector3(), q = new THREE.Vector3();
    for (let i = 0; i < p.count; i++) { v.set(p.getX(i), p.getY(i), p.getZ(i)); q.set(clamp(v.x, -hx, hx), clamp(v.y, -hy, hy), clamp(v.z, -hz, hz)); const dlt = v.clone().sub(q); if (dlt.lengthSq() > 1e-12) dlt.normalize().multiplyScalar(r); v.copy(q).add(dlt); p.setXYZ(i, v.x, v.y, v.z); }
    g.computeVertexNormals(); return g;
  }
  function palmTex(skin) { const c = canvas(64, 64), g = c.getContext('2d'); const gr = g.createLinearGradient(0, 0, 0, 64); gr.addColorStop(0, rgb(skin, 4)); gr.addColorStop(1, rgb(skin, -12)); g.fillStyle = gr; g.fillRect(0, 0, 64, 64); g.strokeStyle = rgb(skin, -46, 0.55); g.lineWidth = 1.6; g.beginPath(); g.moveTo(8, 36); g.quadraticCurveTo(30, 30, 56, 38); g.moveTo(12, 22); g.quadraticCurveTo(32, 26, 54, 20); g.moveTo(24, 44); g.quadraticCurveTo(36, 54, 34, 62); g.stroke(); g.fillStyle = rgb(skin, 10, 0.5); g.beginPath(); g.ellipse(46, 50, 12, 9, 0, 0, 7); g.fill(); return tex(c); }
  const PH = [[0.040, 0.026, 0.022], [0.044, 0.029, 0.024], [0.041, 0.027, 0.022], [0.033, 0.022, 0.019]], PR = [0.0102, 0.0105, 0.0098, 0.0088];
  function buildHand(skinMat, skinC, full) {   // vraie main stylisée : paume à talon, 4 doigts séparés à 3 phalanges + ongles, pouce à 2 phalanges
    const G = new THREE.Group(); const pm = mat(palmTex(skinC), null, { spec: 0.03, lit: 0.55, rim: 0.6 });
    mesh(G, roundBox(0.080, 0.086, 0.030, 0.011, 4, 4, 2), [skinMat, skinMat, skinMat, skinMat, skinMat, pm], 0, -0.002, 0, 0, 0, 0, true);
    if (!full) return { G, fingers: [], th: null };
    mesh(G, new THREE.SphereGeometry(0.024, 8, 6), skinMat, 0.026, -0.022, -0.004, 0, 0, 0, true);   // talon / base du pouce
    const nailM = mat(null, [236, 196, 184], { spec: 0.5, lit: 0.6 }); const fingers = [];
    for (let i = 0; i < 4; i++) {
      const root = new THREE.Group(); root.position.set(0, 0.043, 0); G.add(root); const js = [root]; let par = root;
      for (let k = 0; k < 3; k++) { const j = k === 0 ? root : new THREE.Group(); if (k > 0) { j.position.y = PH[i][k - 1]; par.add(j); js.push(j); }
        const r0 = PR[i] * (1 - 0.1 * k), r1 = PR[i] * (1 - 0.1 * (k + 1)) - 0.0004, L = PH[i][k];
        const cg = new THREE.CylinderGeometry(r1, r0, L, 7, 1, true); cg.translate(0, L / 2, 0); mesh(j, cg, skinMat, 0, 0, 0, 0, 0, 0, true);
        mesh(j, new THREE.SphereGeometry(r1 * 1.02, 6, 4), skinMat, 0, L, 0, 0, 0, 0, true);
        if (k === 2) mesh(j, new THREE.BoxGeometry(r1 * 1.5, L * 0.5, 0.0016), nailM, 0, L * 0.62, r1 * 0.92, 0, 0, 0, true);
        par = j; }
      fingers.push(js);
    }
    const th = new THREE.Group(); G.add(th); const t1 = new THREE.Group(); th.add(t1);
    const g1 = new THREE.CylinderGeometry(0.0112, 0.0128, 0.036, 8, 1, true); g1.translate(0, 0.018, 0); mesh(t1, g1, skinMat, 0, 0, 0, 0, 0, 0, true); mesh(t1, new THREE.SphereGeometry(0.0112, 6, 4), skinMat, 0, 0.036, 0, 0, 0, 0, true);
    const t2 = new THREE.Group(); t2.position.y = 0.036; t1.add(t2); const g2 = new THREE.CylinderGeometry(0.0092, 0.0108, 0.030, 8, 1, true); g2.translate(0, 0.015, 0); mesh(t2, g2, skinMat, 0, 0, 0, 0, 0, 0, true); mesh(t2, new THREE.SphereGeometry(0.0095, 6, 4), skinMat, 0, 0.030, 0, 0, 0, 0, true);
    mesh(t2, new THREE.BoxGeometry(0.011, 0.013, 0.0016), nailM, 0, 0.022, 0.0088, 0, 0, 0, true);
    return { G, fingers, th, t1, t2 };
  }
  function applyHand(h, s, a) {
    if (!h.th) return; const k = a.c, tn = s * (1 - 2 * (a.tf || 0)), mult = [0.92, 1.0, 1.06, 1.12], base = [0.07, 0.09, 0.11, 0.13];
    h.fingers.forEach((js, i) => { const kk = base[i] * (1 - k) + k * mult[i]; js[0].position.x = tn * (0.0315 - 0.0207 * i); js[0].rotation.set(-1.30 * kk, 0, tn * (1 - k) * (i - 1.5) * -0.05); js[1].rotation.set(-1.55 * kk, 0, 0); js[2].rotation.set(-0.95 * kk, 0, 0); });
    h.th.position.set(tn * 0.040, -0.012, -0.002); h.th.rotation.set(0, 0, -tn * (0.45 - 0.45 * a.th)); h.t1.rotation.set(-0.15 - 0.5 * a.th, 0, 0); h.t2.rotation.set(-0.3 * a.th, 0, 0);
  }

  function limb(prof, L, nS) {   // tube lofté le long de +Y (t=0 en bas) : prof = [[t, rayon], ...]
    const pos = [], uv = [], idx = []; const rings = prof.length;
    for (let i = 0; i < rings; i++) { const t = prof[i][0], r = prof[i][1], y = (t - 0.5) * L; for (let j = 0; j <= nS; j++) { const a = j / nS * Math.PI * 2; pos.push(Math.cos(a) * r, y, Math.sin(a) * r); uv.push(j / nS, t); } }
    for (let i = 0; i < rings - 1; i++) for (let j = 0; j < nS; j++) { const a = i * (nS + 1) + j, b = a + 1, cc = a + nS + 1, d = cc + 1; idx.push(a, cc, b, b, cc, d); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals(); return g;
  }
  // ---------------- accessoires tenus en main (verre translucide, bouteille, cocktail) ----------------
  function buildProp(S) {
    const G = new THREE.Group(); const add = (geo, m, x, y, z, rx, ry, rz, ro) => { const o = mesh(G, geo, m, x, y, z, rx || 0, ry || 0, rz || 0, true); if (ro) o.renderOrder = ro; return o; };
    if (S.outfit === 'suit') {   // tumbler de whisky : verre épais translucide, liquide ambré, glaçons
      const glass = mat(null, [226, 238, 248], { opa: 0.24, spec: 1.0, rim: 1.4, lit: 0.8 }), base = mat(null, [226, 238, 248], { opa: 0.5, spec: 1.0, lit: 0.8 }), liq = mat(null, [216, 124, 32], { opa: 0.9, spec: 0.8, lit: 0.75 }), ice = mat(null, [238, 248, 255], { opa: 0.62, spec: 1.0, lit: 0.8 });
      add(new THREE.CylinderGeometry(0.039, 0.034, 0.092, 18, 1, true), glass, 0, 0, 0, 0, 0, 0, 3); add(new THREE.CylinderGeometry(0.034, 0.034, 0.014, 18), base, 0, -0.039, 0, 0, 0, 0, 3);
      add(new THREE.CylinderGeometry(0.0345, 0.0315, 0.056, 18), liq, 0, -0.006, 0, 0, 0, 0, 1);
      [[-0.011, 0.026, 0.006, 0.4, 0.3], [0.012, 0.024, -0.007, 0.8, 0.5], [0.0, 0.03, 0.015, 0.2, 0.9]].forEach(([x, y, z, a, b]) => add(new THREE.BoxGeometry(0.02, 0.02, 0.02), ice, x, y, z, a, b, 0.2, 2));
      add(new THREE.CylinderGeometry(0.039, 0.039, 0.004, 18, 1, true), mat(null, [255, 255, 255], { opa: 0.5, spec: 1, lit: 0.9 }), 0, 0.046, 0, 0, 0, 0, 3);
    } else if (S.outfit === 'bomber') {   // bouteille de bière brune, étiquette crème, capsule dorée
      const br = mat(null, [96, 50, 18], { spec: 1.0, rim: 1.2, lit: 0.9 });
      add(new THREE.CylinderGeometry(0.0295, 0.0295, 0.118, 16), br, 0, -0.012, 0, 0, 0, 0); add(new THREE.CylinderGeometry(0.0125, 0.0295, 0.042, 16), br, 0, 0.068, 0); add(new THREE.CylinderGeometry(0.0118, 0.0125, 0.052, 12), br, 0, 0.115, 0);
      add(new THREE.CylinderGeometry(0.0138, 0.0138, 0.008, 12), mat(null, [214, 170, 66], { spec: 1.0, lit: 0.9 }), 0, 0.143, 0);
      add(new THREE.CylinderGeometry(0.0302, 0.0302, 0.05, 16, 1, true), mat(null, [232, 220, 188], { spec: 0.2, double: true }), 0, -0.002, 0);
      add(new THREE.CylinderGeometry(0.0304, 0.0304, 0.012, 16, 1, true), mat(null, [168, 36, 40], { spec: 0.2, double: true }), 0, -0.002, 0);
    } else {   // cocktail : coupe à pied, boisson corail, orange, petit parasol
      const glass = mat(null, [226, 238, 248], { opa: 0.24, spec: 1.0, rim: 1.4, lit: 0.8 }), liq = mat(null, [255, 128, 84], { opa: 0.9, spec: 0.8, lit: 0.8 }), st = mat(null, [226, 238, 248], { opa: 0.55, spec: 1.0, lit: 0.8 });
      add(new THREE.CylinderGeometry(0.0065, 0.0065, 0.074, 8), st, 0, 0, 0, 0, 0, 0, 3); add(new THREE.CylinderGeometry(0.03, 0.03, 0.005, 16), st, 0, -0.0385, 0, 0, 0, 0, 3);
      add(new THREE.CylinderGeometry(0.052, 0.010, 0.074, 18, 1, true), glass, 0, 0.074, 0, 0, 0, 0, 3); add(new THREE.CylinderGeometry(0.047, 0.011, 0.062, 18), liq, 0, 0.068, 0, 0, 0, 0, 1);
      add(new THREE.CylinderGeometry(0.0235, 0.0235, 0.0045, 14), mat(null, [255, 150, 34], { spec: 0.4, lit: 0.9 }), 0.040, 0.112, 0.0, 0.2, 0, -0.5, 2);
      add(new THREE.CylinderGeometry(0.0016, 0.0016, 0.085, 5), mat(null, [250, 240, 220], { spec: 0.4 }), -0.012, 0.13, 0.0, 0, 0, 0.18); add(new THREE.ConeGeometry(0.03, 0.02, 10, 1, true), mat(null, [255, 104, 150], { spec: 0.3, double: true }), -0.021, 0.172, 0.0, 0, 0, 0.18);
    }
    return G;
  }
  function chainGeo(wd) {   // chaîne en or fine posée sur le cou/le t-shirt
    const pts = []; for (let k = 0; k <= 20; k++) { const a = (-1 + 2 * k / 20) * 1.55, x = 0.078 * Math.sin(a), yy = 0.428 - 0.062 * Math.pow(Math.cos(a), 2.2); const z = Math.max(-0.018 + 0.086 * Math.cos(a), frontZ(x, yy, wd) + 0.004) + 0.003; pts.push(new THREE.Vector3(x, yy, z)); }
    return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 40, 0.0027, 5, false);
  }

  // ---------------- personnage ----------------
  function buildChar(key) {
    const S = SPEC[key], root = new THREE.Group(), T = new THREE.Group(); root.add(T); const A = { key, S, root, T }; const t0 = LP.TRIS; const wd = S.wide, o = S.outfit;
    const skin = ASSETS[key].head.skin; const lumS = 0.3 * skin[0] + 0.59 * skin[1] + 0.11 * skin[2]; const skinf = skin.map((v) => Math.min(255, (lumS + (v - lumS) * 0.84) * 0.98 + 4)); S.skinc = skinf;
    const mSkin = mat(null, skinf, { spec: 0.03, lit: 0.55, rim: 0.6 });
    const dim = o === 'linen' ? [212, 208, 200] : null; const mJ = mat(torsoTex(S), dim, { spec: o === 'bomber' ? 0.45 : 0.06 }), mL = o === 'suit' ? mat(lapelTex(S), [236, 236, 240], { spec: 0.08, double: true }) : null, mS = mat(sleeveTex(S), dim, { spec: o === 'bomber' ? 0.5 : 0.06 });
    const shirtC = o === 'suit' ? S.shirt : S.shirt || [236, 228, 210], mShirt = mat(null, shirtC, { spec: 0.05 }), mShirtD = mat(null, shirtC, { spec: 0.05, double: true });
    mesh(T, torsoGeo(wd), mJ, 0, 0, 0, 0, 0, 0, true);
    const btn = mat(null, [26, 22, 22], { spec: 0.6 });
    if (o === 'suit') {
      for (const sd of [-1, 1]) mesh(T, flap(LAP, sd, wd, { lift: 0.010, roll: 0.010 }), mL, 0, 0, 0, 0, 0, 0, true);
      mesh(T, new THREE.CylinderGeometry(0.108 + (PV.neck - 1) * 0.075, 0.118 + (PV.neck - 1) * 0.075, 0.040, 18, 1, true, 0.9, Math.PI * 2 - 1.8), mat(sleeveTex(S, 'up'), [215, 215, 220], { spec: 0.08, double: true }), 0, 0.424, -0.012, 0, 0, 0, true);
      mesh(T, new THREE.CylinderGeometry(0.087 + (PV.neck - 1) * 0.07, 0.091 + (PV.neck - 1) * 0.07, 0.05 + PV.neckUp * 0.6, 18, 1, true), mShirtD, 0, 0.441 + PV.neckUp * 0.3, -0.014, 0, 0, 0, true);
      mesh(T, tieGeo(wd, S), mat(tieTex(S), null, { spec: 0.25 }), 0, 0, 0, 0, 0, 0, true);
      mesh(T, bevBox(0.044, 0.032, 0.026, 0.006), mat(tieTex(S), null, { spec: 0.2 }), 0, 0.402, frontZ(0, 0.402, wd) + 0.012, 0, 0, 0, true);
      for (const y of [0.02, -0.05]) mesh(T, new THREE.CylinderGeometry(0.0085, 0.0085, 0.006, 8), btn, 0, y, frontZ(0, y, wd) + 0.008, Math.PI / 2, 0, 0, true);
    } else if (o === 'bomber') {
      mesh(T, new THREE.CylinderGeometry(0.104 + (PV.neck - 1) * 0.075, 0.116 + (PV.neck - 1) * 0.075, 0.056, 20, 1, true, 0.62, Math.PI * 2 - 1.24), mat(ribTex(S.rib), null, { spec: 0.15, double: true }), 0, 0.432, -0.014, 0, 0, 0, true);
      mesh(T, chainGeo(wd), mat(null, S.chain, { spec: 1.0, lit: 0.85, rim: 1.2 }), 0, 0, 0, 0, 0, 0, true);
      mesh(T, bevBox(0.014, 0.020, 0.006, 0.002), mat(null, S.chain, { spec: 1.0, lit: 0.85 }), 0, 0.372, frontZ(0, 0.372, wd) + 0.008, 0, 0, 0, true);
    } else {
      for (const sd of [-1, 1]) mesh(T, flap(COLO, sd, wd, { lift: 0.009, roll: 0.006 }), mShirtD, 0, 0, 0, 0, 0, 0, true);
      mesh(T, new THREE.CylinderGeometry(0.086 + (PV.neck - 1) * 0.07, 0.092 + (PV.neck - 1) * 0.07, 0.026, 18, 1, true, 0.95, Math.PI * 2 - 1.9), mShirtD, 0, 0.428, -0.016, 0, 0, 0, true);
    }
    // cou fin et long
    mesh(T, new THREE.CylinderGeometry(0.073 * PV.neck, 0.088 * PV.neck, 0.21 + PV.neckUp * 1.4, 14, 1, false), mat(skinTex(skin), null, { spec: 0, lit: 0.5, rim: 0.6 }), 0, 0.455 + PV.neckUp * 0.7, -0.030, 0, 0, 0, true);
    A.shoulder = PV.sh * wd; A.shoulderY = PV.shy;
    // bras organiques : profils effilés (léger biceps, avant-bras musclé près du coude, poignet net), plis peints, coude doux
    const skinC = skinf; const mSkinArm = mat(skinArmTex(skinC), null, { spec: 0.03, lit: 0.55, rim: 0.6 });
    const rib = mat(ribTex(S.rib || [60, 56, 60]), null, { spec: 0.1, double: true }), sUp = mat(sleeveTex(S, 'up'), dim, { spec: o === 'bomber' ? 0.5 : 0.06 }), sFo = mat(sleeveTex(S, 'fo'), dim, { spec: o === 'bomber' ? 0.5 : 0.06 });
    const sPlain = mat(sleeveTex(S), dim, { spec: o === 'bomber' ? 0.5 : 0.06 }); const kS = o === 'bomber' ? 1.12 : o === 'linen' ? 0.97 : 1.0;
    const kA = (t) => 1 + (PV.arm - 1) * (1 - t * 0.0), kF = (t) => 1 + (PV.arm - 1) * (1 - t * 0.85);
    const upG = limb([[0, 0.064], [0.12, 0.0695], [0.32, 0.0745], [0.55, 0.0675], [0.8, 0.0565], [1, 0.0505]].map(p => [p[0], p[1] * kS * kA(p[0])]), 0.30, 18);
    const foProf = (o === 'bomber' ? [[0, 0.0515 * kS], [0.18, 0.0555 * kS], [0.65, 0.047 * kS], [0.92, 0.0425], [1, 0.039]] : [[0, 0.0505], [0.18, 0.0535], [0.55, 0.0432], [1, 0.0348]]).map(p => [p[0], p[1] * kF(p[0])]);
    const foG = o === 'linen' ? limb([[0, 0.0505 * kS * kF(0)], [0.4, 0.0495 * kS * kF(0.3)], [1, 0.0432 * kS * kF(0.4)]], 0.112, 16) : limb(foProf, 0.26, 16);
    const foSkinG = limb([[0, 0.0425 * kF(0.4)], [0.22, 0.0425 * kF(0.5)], [0.65, 0.034 * kF(0.8)], [1, 0.0295]], 0.168, 14);
    A.arms = {}; for (const side of ['L', 'R']) {
      const s = side === 'R' ? 1 : -1;
      const cap = mesh(T, new THREE.SphereGeometry(0.0685 * kS * PV.delt * (0.6 + 0.4 * PV.arm), 18, 12), sPlain, 0, 0, 0, 0, 0, 0, true);
      const up = mesh(T, upG, sUp, 0, 0, 0, 0, 0, 0, true);
      const elb = mesh(T, new THREE.SphereGeometry(0.0515 * kS * kF(0), 14, 10), sFo, 0, 0, 0, 0, 0, 0, true);
      let fo, fo2 = null, cuff = null, roll = null, roll2 = null;
      if (o === 'linen') { fo = mesh(T, foG, sFo, 0, 0, 0, 0, 0, 0, true); fo2 = mesh(T, foSkinG, mSkinArm, 0, 0, 0, 0, 0, 0, true); roll = mesh(T, new THREE.TorusGeometry(0.0495, 0.0118, 8, 18), mat(sleeveTex(S), [214, 208, 198], { spec: 0.05 }), 0, 0, 0, 0, 0, 0, true); roll2 = mesh(T, new THREE.TorusGeometry(0.0462, 0.0058, 6, 18), mat(null, [168, 156, 136], { spec: 0.04 }), 0, 0, 0, 0, 0, 0, true); }
      else { fo = mesh(T, foG, sFo, 0, 0, 0, 0, 0, 0, true); const cr = o === 'suit' ? 0.0335 : 0.0345, cl = o === 'suit' ? 0.05 : 0.055; const cg = limb([[0, cr], [1, cr * (o === 'suit' ? 1.0 : 0.97)]], cl, 16); cuff = mesh(T, cg, o === 'suit' ? mShirtD : rib, 0, 0, 0, 0, 0, 0, true); }
      const wrist = mesh(T, new THREE.CylinderGeometry(0.0285, 0.0300, 0.075, 12), mSkin, 0, 0, 0, 0, 0, 0, true);
      const act = (s === S.hand); const hand = buildHand(mSkin, skinC, act); hand.G.scale.setScalar(0.95); T.add(hand.G); hand.G.traverse(q => q.frustumCulled = false);
      let watch = null; if (s > 0 && o !== 'bomber') watch = mesh(T, new THREE.CylinderGeometry(0.044, 0.044, 0.022, 14, 1, false), mat(null, S.watch, { spec: 0.9 }), 0, 0, 0, 0, 0, 0, true);
      if (act && !PV.hidden) { const prop = buildProp(S); prop.position.set(0, S.goff, -(S.gr + 0.008)); prop.rotation.z = s * Math.PI / 2; hand.G.add(prop); A.prop = prop; }
      if (act && PV.hidden) { const prop = buildProp(S); prop.position.set(S.hand * 0.17, 0.12 + S.pbase, 0.46); root.add(prop); A.prop = prop; }
      A.arms[side] = { cap, up, elb, fo, fo2, roll, roll2, cuff, wrist, hand, watch };
    }
    // tête (pivot plus haut : cou plus long)
    const piv = new THREE.Group(); piv.position.set(0, 0.488 + PV.neckUp, 0); T.add(piv); A.pivot = piv; const Hd = new THREE.Group(); Hd.position.set(0, 0.13, 0.02); Hd.scale.setScalar(HS); piv.add(Hd); A.head = Hd;
    buildHead(A, key, S); if (key === 'L') A.glasses = glassesBuild(Hd, ASSETS[key].head, A);
    A.tris = LP.TRIS - t0; return A;
  }

  // ---------------- poses : un bras actif tient l'objet, l'autre est caché sous le comptoir ----------------
  const L1 = 0.30, L2 = 0.28;
  const mirV = (a) => [-a[0], a[1], a[2]];
  function grip(S, G, phi) {   // main-poing refermée autour d'un objet : doigts qui s'enroulent autour de l'axe vertical, objet côté paume
    phi = phi || 0; const hd = [-Math.cos(phi), Math.sin(phi), 0], pn = [0, 0, 1], off = S.goff, depth = S.gr + 0.008;
    const P = [G[0] - hd[0] * off - pn[0] * depth, G[1] - hd[1] * off - pn[1] * depth, G[2] - hd[2] * off - pn[2] * depth];
    return { t: [P[0] - hd[0] * 0.036 * 0.95, P[1] - hd[1] * 0.036 * 0.95, P[2] - hd[2] * 0.036 * 0.95], p: [PV.pole, -1, -0.30], pn, hd, h: S.gripType };
  }
  const IDLE = { t: [0.30, 0.03, 0.10], p: [PV.pole * 0.6, -1, -0.4], pn: [-0.3, -1, 0], hd: null, h: 'rel' };
  const PD = (lean, A, o) => Object.assign({ lean, yaw: 0, roll: 0, shrug: 0, swirl: 0, head: [0, 0, 0], A, B: IDLE }, o || {});
  const POSES = {
    hold: PD(0.02, (S) => grip(S, [0.12, 0.165, 0.46], 0), { head: [0.02, 0, 0] }),
    lean: PD(0.10, (S) => grip(S, [0.11, 0.165, 0.52], 0), { head: [-0.06, 0, 0] }),
    lift: PD(0.03, (S) => grip(S, [0.12, 0.31, 0.42], -0.12), { yaw: -0.04, head: [0, 0.04, 0.02] }),
    swirl: PD(0.03, (S) => grip(S, [0.12, 0.31, 0.42], -0.12), { swirl: 1, yaw: 0.03, head: [0, -0.03, -0.02] }),
    chin: PD(0.04, (S) => grip(S, [0.16, 0.40, 0.28], -0.25), { yaw: 0.03, head: [0.05, -0.05, -0.05] }),
    drink: PD(0.02, (S) => grip(S, [0.062, 0.512, 0.168], -0.85), { head: [-0.13, 0.05, 0.05] }),
    shrug: PD(0, (S) => grip(S, [0.12, 0.165, 0.46], 0), { shrug: 0.8, roll: 0.03, head: [0, 0, 0.08] }),
    toast: PD(0.02, (S) => grip(S, S.toast, -0.18), { head: [0.02, 0, 0] }),
  };
  Object.assign(POSES, { rest: POSES.hold, joined: POSES.hold, crossed: POSES.hold, proud: POSES.hold, chest: POSES.hold, point: POSES.lift, explain: POSES.lift, explain2: POSES.swirl });
  const mirArm = (a) => ({ t: mirV(a.t), p: mirV(a.p), pn: mirV(a.pn), hd: a.hd ? mirV(a.hd) : null, h: a.h });
  const resArm = (a) => { const H = HT[a.h]; return { t: a.t, p: a.p, pn: a.pn, hd: a.hd || null, c: H.c, th: H.th, tf: H.tf }; };
  function resolve(name, key) {
    const p = POSES[name] || POSES.hold, S = SPEC[key], act = PV.hidden ? p.B : p.A(S), idl = p.B; let R, L;
    if (S.hand > 0) { R = act; L = mirArm(idl); } else { L = mirArm(act); R = idl; }
    return { lean: p.lean, yaw: p.yaw, roll: p.roll, shrug: p.shrug, swirl: p.swirl, head: p.head, R: resArm(R), L: resArm(L) };
  }
  function blend(a, b, k) {
    const m = (x, y) => x + (y - x) * k, v = (x, y) => x.map((e, i) => m(e, y[i]));
    const arm = (x, y) => { const hx = x.hd || y.hd, hy = y.hd || x.hd; return { t: v(x.t, y.t), p: v(x.p, y.p), pn: v(x.pn, y.pn), hd: hx ? v(hx, hy) : null, hk: m(x.hd ? 1 : 0, y.hd ? 1 : 0), c: m(x.c, y.c), th: m(x.th, y.th), tf: m(x.tf, y.tf) }; };
    return { lean: m(a.lean, b.lean), yaw: m(a.yaw, b.yaw), roll: m(a.roll, b.roll), shrug: m(a.shrug, b.shrug), swirl: m(a.swirl, b.swirl), head: v(a.head, b.head), R: arm(a.R, b.R), L: arm(a.L, b.L) };
  }
  const Y = V3(0, 1, 0), _m = new THREE.Matrix4();
  function segPlace(o, a, b) { const d = b.clone().sub(a), m = a.clone().add(b).multiplyScalar(0.5); o.position.copy(m); o.quaternion.setFromUnitVectors(Y, d.clone().normalize()); }
  function applyPose(A, pose) {
    A.T.rotation.set(pose.lean, pose.yaw, pose.roll); A.pivot.rotation.set(pose.head[0], pose.head[1], pose.head[2]);
    for (const side of ['L', 'R']) {
      const s = side === 'R' ? 1 : -1, a = pose[side], Sv = V3(s * A.shoulderY * 0 + s * A.shoulder, A.shoulderY + pose.shrug * 0.04, -0.005), Tv = V3(a.t[0], a.t[1], a.t[2]), pole = V3(a.p[0], a.p[1], a.p[2]).normalize();
      if (pose.swirl && s === A.S.hand) { Tv.x += 0.016 * pose.swirl * Math.sin((A.time || 0) * 5.5); Tv.z += 0.016 * pose.swirl * Math.cos((A.time || 0) * 5.5); }
      const d = Tv.clone().sub(Sv); let len = d.length(); const mx = L1 + L2 - 0.004; if (len > mx) { d.multiplyScalar(mx / len); len = mx; } const dir = d.clone().normalize();
      const aa = (L1 * L1 - L2 * L2 + len * len) / (2 * len), h = Math.sqrt(Math.max(L1 * L1 - aa * aa, 0)); const pp = pole.clone().sub(dir.clone().multiplyScalar(pole.dot(dir))).normalize();
      const E = Sv.clone().add(dir.clone().multiplyScalar(aa)).add(pp.multiplyScalar(h)), Hn = Sv.clone().add(d), fd = Hn.clone().sub(E).normalize();
      const o = A.arms[side]; o.cap.position.copy(Sv); segPlace(o.up, Sv, E); o.elb.position.copy(E);
      if (o.fo2) { const P40 = E.clone().lerp(Hn, 0.40); segPlace(o.fo, E, P40); segPlace(o.fo2, P40, Hn); const q = new THREE.Quaternion().setFromUnitVectors(V3(0, 0, 1), fd); o.roll.position.copy(P40); o.roll.quaternion.copy(q); o.roll2.position.copy(P40).addScaledVector(fd, 0.020); o.roll2.quaternion.copy(q); }
      else { segPlace(o.fo, E, Hn.clone().addScaledVector(fd, -0.022)); o.cuff.position.copy(Hn).addScaledVector(fd, -0.004); o.cuff.quaternion.setFromUnitVectors(Y, fd); }
      o.wrist.position.copy(Hn).addScaledVector(fd, 0.020); o.wrist.quaternion.setFromUnitVectors(Y, fd);
      if (o.watch) { o.watch.position.copy(Hn).addScaledVector(fd, -0.052); o.watch.quaternion.setFromUnitVectors(Y, fd); }
      const hdir = a.hd ? fd.clone().lerp(V3(a.hd[0], a.hd[1], a.hd[2]).normalize(), a.hk == null ? 1 : a.hk).normalize() : fd; let pn = V3(a.pn[0], a.pn[1], a.pn[2]);
      pn.sub(hdir.clone().multiplyScalar(pn.dot(hdir))); if (pn.length() < 0.05) pn = V3(0, -1, 0).sub(hdir.clone().multiplyScalar(-hdir.y)); pn.normalize();
      const Zb = pn.clone().negate(), Xb = hdir.clone().cross(Zb).normalize(); _m.makeBasis(Xb, hdir, Zb); const hg = o.hand.G; hg.quaternion.setFromRotationMatrix(_m); hg.position.copy(Hn).addScaledVector(hdir, 0.036 * 0.95);
      applyHand(o.hand, s, a);
    }
  }
  LP.Char = { torsoTex, SPEC, buildChar, resolve, blend, applyPose, composeFace, morphHead, HS };
})();
