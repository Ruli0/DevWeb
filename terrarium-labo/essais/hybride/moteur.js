// Moteur « hybride » : portrait en relief décimé (maillage Delaunay) + texture = tête animée PhotoHead rendue en basse résolution, look PS1/PS2.
// Dérivé de essais/lowpoly/lowpoly.js (décor, post-traitement) ; personnages = essais/hybride/maillages/*.json + essais/2d5/photohead.js.
// Déterministe : l'image à l'instant t ne dépend que de t. Appel : await init(opts) puis frame(t[, surcharge]) puis capture().
(function () {
  const Q = (window.OPTS = Object.assign({ W: 540, H: 960, grid: 1, levels: [28, 32, 28], dither: 1.0, aff: 0.0, tex: 512, bilin: 1, relief: 1.0, hRef: 0.12, thick: 0.03, relight: 0.4, steps: 12, sun: 1, nflat: 0.5, dos: 0, fovK: 0.88 }, window.OPTS || {})), W = Q.W, H = Q.H;

  let renderer, rt, scene, camera, postScene, postCam, postMat, PLAN;
  const U = { uGrid: { value: new THREE.Vector2(W * Q.grid * 0.5, H * Q.grid * 0.5) }, uLightDir: { value: new THREE.Vector3(0.35, 0.55, 0.75).normalize() },
    uKeyCol: { value: new THREE.Vector3(0.95, 0.74, 0.55) }, uAmb: { value: new THREE.Vector3(0.52, 0.42, 0.60) } };
  const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
  function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };

  // ---------- shader commun ----------
  const VS = `
uniform vec2 uGrid; uniform vec3 uLightDir, uKeyCol, uAmb; uniform float uLit, uAff;
varying vec2 vUv; varying vec3 vUW; varying vec3 vCol;
void main(){
  vec4 wp = modelMatrix*vec4(position,1.0);
  vec3 n = normalize(mat3(modelMatrix)*normal);
  float l = max(dot(n,uLightDir),0.0); l = floor(l*4.0+0.5)/4.0;
  vCol = mix(vec3(1.0), uAmb+uKeyCol*l, uLit);
  vec4 p = projectionMatrix*viewMatrix*wp;
  if(p.w>0.01){ vec2 ndc=p.xy/p.w; ndc=floor(ndc*uGrid+0.5)/uGrid; p.xy=ndc*p.w; }   // vertex snapping (grille écran)
  gl_Position=p; vUv=uv; vUW=vec3(uv*p.w,p.w);
}`;
  const FS = `
uniform sampler2D uMap; uniform vec3 uTint; uniform vec2 uOff; uniform float uAff;
varying vec2 vUv; varying vec3 vUW; varying vec3 vCol;
void main(){
  vec2 uvA = vUW.xy/vUW.z; vec2 uv = mix(vUv, uvA, uAff) + uOff;   // texture affine (PS1) mélangée à la perspective
  vec4 t = texture2D(uMap, uv); if(t.a<0.5) discard;
  gl_FragColor = vec4(t.rgb*uTint*vCol, 1.0);
}`;
  function canvas(w, h) { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); g.imageSmoothingEnabled = false; return c; }
  function tex(c, repeat) { const t = new THREE.CanvasTexture(c); t.magFilter = t.minFilter = THREE.NearestFilter; t.generateMipmaps = false; if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping; return t; }
  const rgb = (c, d) => { d = d || 0; return `rgb(${clamp(c[0] + d, 0, 255) | 0},${clamp(c[1] + d, 0, 255) | 0},${clamp(c[2] + d, 0, 255) | 0})`; };
  const WHITE = (() => { const c = canvas(2, 2); c.getContext('2d').fillStyle = '#fff'; c.getContext('2d').fillRect(0, 0, 2, 2); return tex(c); })();
  function mat(map, tint, o) {
    o = o || {}; tint = tint || [255, 255, 255];
    const m = new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: FS, side: o.double ? THREE.DoubleSide : THREE.FrontSide,
      uniforms: { uGrid: U.uGrid, uLightDir: U.uLightDir, uKeyCol: U.uKeyCol, uAmb: U.uAmb, uMap: { value: map || WHITE }, uTint: { value: new THREE.Vector3(tint[0] / 255, tint[1] / 255, tint[2] / 255) },
        uLit: { value: o.lit == null ? 1 : o.lit }, uAff: { value: o.aff == null ? 0 : o.aff }, uOff: { value: new THREE.Vector2() } } });
    return m;
  }
  let TRIS = 0;
  // ---------- boîte biseautée (44 triangles) ou simple (12) ----------
  function cbox(w, h, d, b, rects) {
    rects = rects || {}; const Hh = [w / 2, h / 2, d / 2], pos = [], nor = [], uv = [];
    const V = (c, a) => new THREE.Vector3(c[0] * (a === 0 ? Hh[0] : Hh[0] - b), c[1] * (a === 1 ? Hh[1] : Hh[1] - b), c[2] * (a === 2 ? Hh[2] : Hh[2] - b));
    const corners = []; for (const x of [-1, 1]) for (const y of [-1, 1]) for (const z of [-1, 1]) corners.push([x, y, z]);
    function uvOf(p, ax, sg, rc) {
      let u, v; const nx = p.x / w + 0.5, ny = p.y / h + 0.5, nz = p.z / d + 0.5;
      if (ax === 2) { u = sg > 0 ? nx : 1 - nx; v = ny; } else if (ax === 0) { u = sg > 0 ? 1 - nz : nz; v = ny; } else { u = nx; v = sg > 0 ? 1 - nz : nz; }
      u = clamp(u, 0, 1); v = clamp(v, 0, 1); return [rc[0] + (rc[2] - rc[0]) * u, rc[1] + (rc[3] - rc[1]) * v];
    }
    function tri(A, B, C) {
      let n = B.clone().sub(A).cross(C.clone().sub(A)); if (n.lengthSq() < 1e-12) return; n.normalize();
      if (n.dot(A.clone().add(B).add(C)) < 0) { const t = B; B = C; C = t; n.negate(); }
      const ax = Math.abs(n.x) >= Math.abs(n.y) && Math.abs(n.x) >= Math.abs(n.z) ? 0 : (Math.abs(n.y) >= Math.abs(n.z) ? 1 : 2), sg = n.getComponent(ax) > 0 ? 1 : -1;
      const rc = rects[(sg > 0 ? 'p' : 'n') + 'xyz'[ax]] || [0, 0, 1, 1];
      for (const P of [A, B, C]) { pos.push(P.x, P.y, P.z); nor.push(n.x, n.y, n.z); uv.push(...uvOf(P, ax, sg, rc)); }
    }
    for (let a = 0; a < 3; a++) for (const s of [-1, 1]) {
      const p = (a + 1) % 3, q = (a + 2) % 3; const cs = corners.filter(c => c[a] === s).sort((m, n) => Math.atan2(m[q], m[p]) - Math.atan2(n[q], n[p]));
      const v = cs.map(c => V(c, a)); tri(v[0], v[1], v[2]); tri(v[0], v[2], v[3]);
    }
    if (b > 0) {
      for (let a = 0; a < 3; a++) for (let bb = a + 1; bb < 3; bb++) { const c3 = 3 - a - bb; for (const sa of [-1, 1]) for (const sb of [-1, 1]) {
        const c1 = [0, 0, 0], c2 = [0, 0, 0]; c1[a] = c2[a] = sa; c1[bb] = c2[bb] = sb; c1[c3] = -1; c2[c3] = 1;
        const q = [V(c1, a), V(c2, a), V(c2, bb), V(c1, bb)]; tri(q[0], q[1], q[2]); tri(q[0], q[2], q[3]); } }
      for (const c of corners) tri(V(c, 0), V(c, 1), V(c, 2));
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); return g;
  }
  function mesh(parent, geo, m, x, y, z, rx, ry, rz, count) {
    const o = new THREE.Mesh(geo, m); o.position.set(x || 0, y || 0, z || 0); o.rotation.set(rx || 0, ry || 0, rz || 0); parent.add(o); o.frustumCulled = false;
    if (count) TRIS += geo.attributes.position.count / 3; return o;
  }
  function plane(parent, w, h, m, x, y, z, rx) { const g = new THREE.PlaneGeometry(w, h); return mesh(parent, g, m, x, y, z, rx || 0, 0, 0); }

  const DEFORM_SRC = `vec3 deform(vec3 p, vec2 uv){
      float v = uv.y, u = uv.x;
      float yb = p.y + 0.5 * hm;
      float chest = smoothstep(0.08, 0.40, v) * (1.0 - smoothstep(0.78, 0.97, v));
      p.y += yb * breath * 0.007;
      p.x *= 1.0 + breath * 0.006 * chest;
      p.y += breath * 0.006 * chest;
      p.y += shrug * 0.014 * smoothstep(0.22, 0.42, v) * (1.0 - smoothstep(0.62, 0.82, v));
      float s = 1.0 + lean * 0.035; p.x *= s; p.y = -0.5 * hm + (p.y + 0.5 * hm) * s; p.z += lean * 0.05 * smoothstep(0.0, 0.6, v);
      p.x += sway * pow(v, 1.5);
      float bump = smoothstep(0.03, 0.10, v) * (1.0 - smoothstep(0.20, 0.34, v)) * exp(-pow((u - 0.5) / 0.30, 2.0));
      vec2 hc = vec2(0.0, -0.5 * hm + 0.12 * hm); vec2 dd = p.xy - hc; float ra = hand.z * bump, cr = cos(ra), sr = sin(ra);
      dd = vec2(cr * dd.x - sr * dd.y, sr * dd.x + cr * dd.y) * (1.0 + hand.w * bump); p.xy = hc + dd;
      p.x += hand.x * bump; p.y += hand.y * bump;
      float cm = smoothstep(0.04, 0.12, v) * (1.0 - smoothstep(0.24, 0.36, v)) * smoothstep(0.12, 0.3, abs(u - 0.5));   // manchettes et montre
      p.x += cuff.x * cm * sign(u - 0.5); p.y += cuff.y * cm * smoothstep(0.5, 0.75, u);
      p.y += rise;
      return p;
    }
    `;
  const TABLE = 0.75;
  // ---------- décor : plage au coucher du soleil ----------
  const sky = {};
  function skyTex() {
    const c = canvas(4, 256), g = c.getContext('2d'); const stops = [[0, [255, 240, 160]], [2, [255, 214, 112]], [5, [255, 160, 84]], [9, [244, 104, 108]], [14, [206, 74, 140]], [21, [142, 52, 152]], [34, [84, 40, 132]], [60, [54, 28, 100]]];
    const col = e => { e = Math.floor(e / 1.5) * 1.5; for (let i = 0; i < stops.length - 1; i++) if (e <= stops[i + 1][0]) { const k = (e - stops[i][0]) / (stops[i + 1][0] - stops[i][0]); return stops[i][1].map((v, j) => v + (stops[i + 1][1][j] - v) * clamp(k, 0, 1)); } return stops[stops.length - 1][1]; };
    for (let y = 0; y < 256; y++) { const yw = 140 - y * (170 / 256); const e = yw <= 0 ? 0 : Math.atan(yw / 280) * 180 / Math.PI; g.fillStyle = rgb(col(e)); g.fillRect(0, y, 4, 1); } return tex(c);
  }
  function sunTex() { const c = canvas(40, 40), g = c.getContext('2d'); for (let y = 0; y < 40; y++) for (let x = 0; x < 40; x++) { const d = Math.hypot(x - 19.5, y - 19.5); const col = d < 11 ? [255, 250, 206] : d < 14 ? [255, 226, 130] : d < 17 ? [255, 176, 96] : d < 20 ? [250, 128, 100] : null; if (col && (d < 14 || ((x + y) & 1) === 0 || d < 17)) { g.fillStyle = rgb(col); g.fillRect(x, y, 1, 1); } } return tex(c); }
  function seaTex(near, seed) {   // bandes de mer : base dégradée + traits clairs (vaguelettes)
    const c = canvas(64, 16), g = c.getContext('2d'), r = rng(seed);
    const base = [[70, 52, 120], [96, 56, 130], [150, 70, 130], [220, 100, 110], [250, 150, 90]][near];
    for (let y = 0; y < 16; y++) { g.fillStyle = rgb(base, (y % 4 < 2 ? 0 : -12) + (15 - y) * 0.0); g.fillRect(0, y, 64, 1); }
    for (let i = 0; i < 18; i++) { const y = (r() * 16) | 0, x = (r() * 64) | 0, l = 4 + ((r() * 8) | 0); g.fillStyle = rgb([255, 190 + ((r() * 40) | 0), 130 + ((r() * 60) | 0)], -near * 12); g.fillRect(x, y, l, 1); g.fillStyle = rgb(base, -30); g.fillRect((x + 9) % 64, (y + 1) % 16, l - 1, 1); }
    return tex(c, true);
  }
  function glitterTex() { const c = canvas(32, 32), g = c.getContext('2d'), r = rng(5); for (let y = 0; y < 32; y += 2) { const n = 1 + ((r() * 3) | 0); for (let i = 0; i < n; i++) { const w = 2 + ((r() * 8) | 0), x = (r() * 28) | 0; g.fillStyle = r() < 0.5 ? '#fff3b8' : '#ffd070'; g.fillRect(x, y, w, 1); } } return tex(c, true); }
  function woodTex(kind) { const c = canvas(64, 64), g = c.getContext('2d'), r = rng(kind === 'top' ? 4 : 8); const cols = [[168, 96, 52], [148, 80, 44], [182, 108, 58], [132, 70, 40]];
    if (kind === 'top') { for (let y = 0; y < 64; y += 16) { const col = cols[(y / 16) % 4]; g.fillStyle = rgb(col, 10); g.fillRect(0, y, 64, 16); for (let i = 0; i < 14; i++) { g.fillStyle = rgb(col, -16); g.fillRect((r() * 60) | 0, y + 1 + ((r() * 14) | 0), 4 + ((r() * 14) | 0), 1); } g.fillStyle = rgb(col, -44); g.fillRect(0, y, 64, 1); } }
    else { for (let x = 0; x < 64; x += 8) { const col = cols[(x / 8) % 4]; g.fillStyle = rgb(col); g.fillRect(x, 0, 8, 64); for (let i = 0; i < 10; i++) { g.fillStyle = rgb(col, -18); g.fillRect(x + 1 + ((r() * 6) | 0), (r() * 60) | 0, 1, 3 + ((r() * 14) | 0)); } g.fillStyle = rgb(col, -46); g.fillRect(x, 0, 1, 64); g.fillStyle = rgb(col, 18); g.fillRect(x + 1, 0, 1, 64); } g.fillStyle = '#5a2e1a'; g.fillRect(0, 30, 64, 3); g.fillStyle = '#f0b060'; g.fillRect(0, 29, 64, 1); }
    return tex(c, true); }
  function sandTex() { const c = canvas(32, 32), g = c.getContext('2d'), r = rng(12); g.fillStyle = 'rgb(236,176,128)'; g.fillRect(0, 0, 32, 32); for (let i = 0; i < 60; i++) { g.fillStyle = r() < 0.5 ? 'rgb(246,196,142)' : 'rgb(214,150,112)'; g.fillRect((r() * 32) | 0, (r() * 32) | 0, 1 + ((r() * 2) | 0), 1); } return tex(c, true); }
  function starTex() { const c = canvas(15, 15), g = c.getContext('2d'); g.fillStyle = '#fff'; for (let i = 0; i < 15; i++) { const w = 1 + (7 - Math.abs(i - 7)) * 0; g.fillRect(7, i, 1, 1); g.fillRect(i, 7, 1, 1); } for (let i = 3; i < 12; i++) if (Math.abs(i - 7) > 0 && Math.abs(i - 7) < 5) { g.fillStyle = '#fff6c0'; g.fillRect(i, i, 1, 1); g.fillRect(i, 14 - i, 1, 1); } g.fillStyle = '#fff'; g.fillRect(6, 6, 3, 3); g.fillStyle = '#ffe9a0'; g.fillRect(6, 7, 3, 1); g.fillRect(7, 6, 1, 3); return tex(c); }
  function bulbTex() { const c = canvas(9, 9), g = c.getContext('2d'); g.fillStyle = 'rgb(255,214,120)'; g.fillRect(4, 0, 1, 9); g.fillRect(0, 4, 9, 1); g.fillStyle = 'rgb(255,236,170)'; g.fillRect(2, 2, 5, 5); g.fillStyle = '#fffbe0'; g.fillRect(3, 3, 3, 3); return tex(c); }

  function buildDecor() {
    const D = new THREE.Group(); D.position.y = TABLE; scene.add(D); const un = (m) => m;
    const skyM = mat(skyTex(), null, { lit: 0 }); plane(D, 700, 170, skyM, 0, 55, -280);   // mur de ciel (bandes)
    const sunM = mat(sunTex(), null, { lit: 0 }); const sx = 280 * Math.tan(3.2 * Math.PI / 180), sy = 0.5 + 280 * Math.tan(4.6 * Math.PI / 180); plane(D, 42, 42, sunM, sx, sy, -270, 0);
    // nuages en bandes (plans plats unlit)
    const cl = (x, y, w, h, c) => plane(D, w, h, mat(null, c, { lit: 0 }), x, y, -265);
    cl(-60, 37, 90, 3, [255, 150, 140]); cl(-70, 34, 60, 2, [232, 110, 140]); cl(50, 48, 110, 3.5, [220, 100, 150]); cl(65, 44.5, 70, 2, [255, 140, 140]); cl(-20, 62, 90, 3, [180, 80, 150]); cl(40, 24, 60, 1.6, [255, 190, 120]); cl(-90, 20, 50, 1.6, [255, 180, 120]);
    // mer : 5 plans, textures différentes, défilement latéral (écrêté en pas)
    sky.seas = []; const zs = [-9, -14, -26, -52, -110, -285];
    for (let i = 0; i < 5; i++) { const zA = zs[i], zB = zs[i + 1], t = seaTex(i, 20 + i), m = mat(t, null, { lit: 0 }); t.repeat.set([60, 90, 120, 160, 200][i], 1); const o = plane(D, 800, Math.abs(zB - zA), m, 0, -1.2 + i * 0.0005, (zA + zB) / 2, -Math.PI / 2); sky.seas.push({ m, speed: [0.03, 0.022, 0.016, 0.01, 0.006][i] * (i % 2 ? -1 : 1), t }); }
    // reflet du soleil (bande de scintillement), qui suit la direction soleil -> caméra
    const gt = glitterTex(), gm = mat(gt, null, { lit: 0 }); const nearZ = -9.2, farZ = -270, gx = z => sx * ((3.5 - z) / (3.5 + 270)), gw = z => 0.35 + (-z) * 0.045; gt.repeat.set(1, 6);
    { const g = new THREE.BufferGeometry(), p = [], u = []; const a = [[gx(nearZ) - gw(nearZ), -1.18, nearZ, 0, 0], [gx(nearZ) + gw(nearZ), -1.18, nearZ, 1, 0], [gx(farZ) + gw(farZ), -1.18, farZ, 1, 1], [gx(farZ) - gw(farZ), -1.18, farZ, 0, 1]];
      for (const i of [0, 1, 2, 0, 2, 3]) { p.push(a[i][0], a[i][1], a[i][2]); u.push(a[i][3], a[i][4]); } g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(u, 2)); g.setAttribute('normal', new THREE.Float32BufferAttribute(new Array(18).fill(0).map((_, i) => i % 3 === 1 ? 1 : 0), 3)); const o = new THREE.Mesh(g, mat(gt, null, { lit: 0, double: true })); o.frustumCulled = false; D.add(o); sky.glit = o.material; }
    // sable + écume
    const st = sandTex(); st.repeat.set(60, 4); plane(D, 800, 8.4, mat(st, null, { lit: 0 }), 0, -1.2, -4.8, -Math.PI / 2);
    plane(D, 800, 1.4, mat(null, [188, 120, 116], { lit: 0 }), 0, -1.19, -8.6, -Math.PI / 2);
    sky.foam = plane(D, 800, 0.35, mat(null, [255, 236, 226], { lit: 0 }), 0, -1.18, -9.0, -Math.PI / 2);
    // palmiers en blocs
    sky.palms = [];
    function palm(x, y, z, h, lean, seed, flip) {
      const G = new THREE.Group(); G.position.set(x, 0, z); D.add(G); const r = rng(seed); const mt = mat(null, [74, 44, 40], { lit: 0 }), mt2 = mat(null, [104, 62, 52], { lit: 0 });
      let px = 0, py = -1.2; const n = 7; for (let i = 0; i < n; i++) { const hh = (h + 1.2) / n; mesh(G, cbox(0.22 - i * 0.012, hh * 1.05, 0.22 - i * 0.012, 0), i % 2 ? mt : mt2, px, py + hh / 2, 0); px += lean / n; py += hh; }
      const crown = new THREE.Group(); crown.position.set(px, py, 0); G.add(crown); const fm = [mat(null, [26, 60, 62], { lit: 0 }), mat(null, [44, 36, 78], { lit: 0 }), mat(null, [34, 78, 70], { lit: 0 })];
      for (let k = 0; k < 9; k++) { const a = k / 9 * Math.PI * 2 + r() * 0.3, f = new THREE.Group(); f.rotation.y = a; crown.add(f); const L = 0.9 + r() * 0.5; let ang = 0.5 + r() * 0.2, cx = 0, cy = 0;
        for (let s = 0; s < 3; s++) { const sl = L / 3, w = [0.2, 0.16, 0.1][s]; const o = mesh(f, cbox(sl, 0.016, w, 0), fm[(k + s) % 3], cx + Math.cos(ang) * sl / 2, cy + Math.sin(ang) * sl / 2, 0, 0, 0, ang); cx += Math.cos(ang) * sl; cy += Math.sin(ang) * sl; ang -= 0.55 + r() * 0.25; } }
      if (flip) G.scale.x = -1; sky.palms.push({ crown, base: 0, seed }); return G;
    }
    palm(-1.55, 0, -3.4, 3.7, 0.5, 1, false); palm(1.7, 0, -4.6, 4.4, -0.6, 2, true); palm(-4.2, 0, -6.5, 3.6, 0.7, 3, false); palm(4.6, 0, -7.5, 3.9, -0.5, 4, true);
    // parasols
    function parasol(x, z, c1, c2) { const G = new THREE.Group(); G.position.set(x, 0, z); D.add(G); mesh(G, cbox(0.06, 2.4, 0.06, 0), mat(null, [200, 190, 180], { lit: 0 }), 0, -1.2 + 1.2, 0);
      const cv = canvas(16, 4), g = cv.getContext('2d'); for (let i = 0; i < 8; i++) { g.fillStyle = rgb(i % 2 ? c1 : c2); g.fillRect(i * 2, 0, 2, 4); } const tx = tex(cv); const geo = new THREE.ConeGeometry(1.15, 0.45, 8, 1, true); mesh(G, geo, mat(tx, null, { lit: 0, double: true }), 0, 1.45, 0); mesh(G, cbox(0.1, 0.1, 0.1, 0), mat(null, c1, { lit: 0 }), 0, 1.7, 0); }
    parasol(-3.0, -5.2, [255, 244, 230], [230, 70, 110]); parasol(3.1, -6.0, [255, 238, 150], [240, 120, 60]); parasol(-6.5, -9, [255, 244, 230], [240, 120, 60]);
    // guirlandes lumineuses (2 niveaux) : câble + ampoules (sprites)
    sky.bulbs = []; const bt = bulbTex(), bm = mat(bt, null, { lit: 0 });
    function garland(z, y0, sag, span, n, seed) { const r = rng(seed); let prev = null; for (let i = 0; i <= n; i++) { const u = i / n, x = -span + 2 * span * u, y = y0 - sag * Math.sin(Math.PI * u); if (prev) { const dx = x - prev[0], dy = y - prev[1], L = Math.hypot(dx, dy); mesh(D, cbox(L, 0.012, 0.012, 0), mat(null, [30, 20, 40], { lit: 0 }), (x + prev[0]) / 2, (y + prev[1]) / 2, z, 0, 0, Math.atan2(dy, dx)); } prev = [x, y]; if (i < n) { } }
      for (let i = 0; i <= n * 2; i++) { const u = i / (n * 2), x = -span + 2 * span * u, y = y0 - sag * Math.sin(Math.PI * u) - 0.05; const b = plane(D, 0.2, 0.2, bm, x, y, z + 0.01); sky.bulbs.push({ b, ph: r() }); } }
    garland(-2.3, 1.72, 0.45, 3.2, 8, 1); garland(-4.3, 2.4, 0.5, 4.5, 8, 2);
    // comptoir en bois
    const wt = woodTex('top'), wf = woodTex('front'); wt.repeat.set(2, 1); wf.repeat.set(14, 2);
    plane(D, 10, 1.2, mat(wt, null, { lit: 1 }), 0, 0, 0.12 + 0.0, -Math.PI / 2); mesh(D, cbox(10, 0.14, 1.3, 0.02), mat(woodTex('top'), null, { lit: 1 }), 0, -0.07, 0.1);
    plane(D, 10, 3, mat(wf, null, { lit: 1 }), 0, -1.5, 0.76);
    const lip = mesh(D, cbox(10, 0.05, 0.08, 0), mat(null, [110, 56, 32], { lit: 1 }), 0, 0.02, 0.72);

    // fanions du comptoir (rompent la grande face plane du comptoir) + liteau + lanternes
    { const cols = [[255, 92, 130], [255, 210, 80], [60, 190, 190], [250, 130, 60], [250, 244, 230]], ms = cols.map((c) => mat(null, c, { lit: 0 })); let k = 0;
      for (let x = -4.6; x < 4.7; x += 0.34, k++) { const g = new THREE.BufferGeometry(), sag = 0.05 * Math.sin((x + 4.6) * 2.3), y = 0.0 + sag;
        g.setAttribute('position', new THREE.Float32BufferAttribute([x - 0.15, y - 0.02, 0.79, x + 0.15, y - 0.02, 0.79, x, y - 0.34, 0.79], 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 1, 0, 0.5, 1], 2)); g.setAttribute('normal', new THREE.Float32BufferAttribute([0, 0, 1, 0, 0, 1, 0, 0, 1], 3));
        const o = new THREE.Mesh(g, ms[k % ms.length]); o.frustumCulled = false; o.material.side = THREE.DoubleSide; D.add(o); TRIS += 1; }
      mesh(D, cbox(10, 0.03, 0.03, 0), mat(null, [60, 36, 30], { lit: 0 }), 0, -0.015, 0.785, 0, 0, 0, true);
      mesh(D, cbox(10, 0.16, 0.06, 0), mat(woodTex('top'), null, { lit: 1 }), 0, -1.45, 0.8, 0, 0, 0, true); }
    // quelques accessoires sur le comptoir (visibles surtout au plan final)
    const prop = (x, col, h) => { mesh(D, cbox(0.1, h, 0.1, 0.01), mat(null, col, { lit: 1 }), x, h / 2 + 0.02, 0.5); mesh(D, cbox(0.012, 0.16, 0.012, 0), mat(null, [255, 255, 255], { lit: 0 }), x + 0.02, h + 0.1, 0.5, 0, 0, -0.3); mesh(D, cbox(0.07, 0.03, 0.07, 0), mat(null, [250, 90, 120], { lit: 0 }), x + 0.05, h + 0.18, 0.5); };
    prop(-1.25, [255, 160, 70], 0.16); prop(1.2, [250, 110, 140], 0.16);
    sky.sparkTex = starTex();
  }

  // =====================================================================================================
  //  HYBRIDE : portrait en relief décimé (maillage Delaunay ~4 000 triangles) + texture = tête animée PhotoHead rendue en basse résolution
  // =====================================================================================================
  const PXM = 0.85 / 1080, SM = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  const loadImg = (u) => new Promise((ok, ko) => { const im = new Image(); im.onload = () => ok(im); im.onerror = () => ko(new Error('image ' + u)); im.src = u; });
  const getJSON = (u) => fetch(u).then((r) => r.json());
  const ID = { M: 'michael', O: 'onyx', L: 'lewis' };
  const VS_C = `
    attribute vec3 wcol;
    uniform vec2 uGrid; uniform float hm, breath, sway, lean, shrug, rise, uBack, uRelight, uSteps, uSun, uTilt; uniform vec4 hand; uniform vec2 cuff;
    uniform vec3 Lk, Ck, Ls, Cs, Lf, Cf, Camb;
    varying vec2 vUv; varying vec3 vCol, vWall;
    ${DEFORM_SRC}
    void main(){
      vUv = uv; vWall = wcol; vec3 p = deform(position, uv);
      p.x += uTilt * (p.y + 0.5 * hm) * smoothstep(0.0, 1.0, (p.y + 0.5 * hm) / hm) * 0.0;
      vec4 wp = modelMatrix * vec4(p, 1.0);
      vec3 n = normalize(mat3(modelMatrix) * normal), nf = normalize(mat3(modelMatrix) * vec3(0.0, 0.0, 1.0));
      vec3 La = Camb + Ck * max(dot(n, Lk), 0.0) + Cf * max(dot(n, Lf), 0.0) + Cs * uSun * max(dot(n, Ls), 0.0) * smoothstep(0.6, 0.1, n.z);
      vec3 L0 = Camb + Ck * max(dot(nf, Lk), 0.0) + Cf * max(dot(nf, Lf), 0.0);
      float rl = dot(La, vec3(0.3, 0.5, 0.2)) / dot(L0, vec3(0.3, 0.5, 0.2)); vec3 rt = (La / L0) / max(rl, 0.05);
      vec3 c = mix(vec3(1.0), clamp(rl, 0.6, 1.4) * mix(vec3(1.0), rt, 0.15), uRelight);
      c = floor(c * uSteps + 0.5) / uSteps;                       // éclairage par sommet par paliers
      vCol = c * (1.0 - 0.30 * uBack);
      vec4 q = projectionMatrix * viewMatrix * wp;
      if (q.w > 0.01) { vec2 ndc = q.xy / q.w; ndc = floor(ndc * uGrid + 0.5) / uGrid; q.xy = ndc * q.w; }   // vertex snapping
      gl_Position = q;
    }`;
  const FS_C = `
    uniform sampler2D uMap; uniform float uBack, uExpo, uAlpha, uDbg; uniform vec3 uTint;
    varying vec2 vUv; varying vec3 vCol, vWall;
    void main(){
      vec4 t = texture2D(uMap, vUv);
      if (t.a < 0.5) discard;
      if (uBack > 0.5) t = vec4(vWall, 1.0);
      gl_FragColor = vec4(uDbg > 0.5 ? (uBack > 0.5 ? vec3(0.2, 0.2, 1.0) : vec3(0.8)) * vCol : t.rgb * vCol * uTint * uExpo, 1.0);
    }`;
  function geoFromMesh(m, zK, hRef, thick) {
    const n = m.x.length, wm = 1080 * PXM, hm = m.h * PXM, P = [], Z = [];
    for (let i = 0; i < n; i++) { P.push([(m.x[i] / 1080 - 0.5) * wm, (m.y[i] / m.h - 0.5) * hm]); Z.push((m.z[i] - hRef) * zK); }
    const UV = (i) => [m.u[i], m.v[i]];
    const fp = [], fu = [], fn = [], third = new Map();
    for (let k = 0; k < m.tri.length; k += 3) {
      let a = m.tri[k], b = m.tri[k + 1], c = m.tri[k + 2];
      const A = [P[a][0], P[a][1], Z[a]], B = [P[b][0], P[b][1], Z[b]], C = [P[c][0], P[c][1], Z[c]];
      let u = [B[0] - A[0], B[1] - A[1], B[2] - A[2]], v = [C[0] - A[0], C[1] - A[1], C[2] - A[2]];
      let nn = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
      if (nn[2] < 0) { const t = b; b = c; c = t; nn = nn.map((x) => -x); }
      nn[0] *= (1 - Q.nflat); nn[1] *= (1 - Q.nflat); const l = Math.hypot(...nn) || 1; nn = nn.map((x) => x / l);
      for (const i of [a, b, c]) { fp.push(P[i][0], P[i][1], Z[i]); fu.push(...UV(i)); fn.push(...nn); }
      for (const [x, y, w] of [[a, b, c], [b, c, a], [c, a, b]]) third.set(Math.min(x, y) + '_' + Math.max(x, y), w);
    }
    const front = new THREE.BufferGeometry(); front.setAttribute('position', new THREE.Float32BufferAttribute(fp, 3)); front.setAttribute('uv', new THREE.Float32BufferAttribute(fu, 2)); front.setAttribute('normal', new THREE.Float32BufferAttribute(fn, 3));
    // dos (copie à plat reculée) + parois de contour
    const zb = (i) => Z[i] - thick, bp = [], bu = [], bn = [], bc = [];
    for (let k = 0; k < (Q.dos ? m.btri.length : 0); k += 3) { const t = [m.btri[k], m.btri[k + 1], m.btri[k + 2]]; for (const i of [t[0], t[2], t[1]]) { bp.push(P[i][0], P[i][1], zb(i)); bu.push(...UV(i)); bn.push(0, 0, -1); bc.push(m.c[3 * i] / 255, m.c[3 * i + 1] / 255, m.c[3 * i + 2] / 255); } }
    for (const [a, b] of m.bedges) {
      const w = third.get(Math.min(a, b) + '_' + Math.max(a, b)); let ex = P[b][0] - P[a][0], ey = P[b][1] - P[a][1], nx = ey, ny = -ex; const l = Math.hypot(nx, ny) || 1; nx /= l; ny /= l;
      const mx = (P[a][0] + P[b][0]) / 2, my = (P[a][1] + P[b][1]) / 2; if (w != null && (P[w][0] - mx) * nx + (P[w][1] - my) * ny > 0) { nx = -nx; ny = -ny; }
      const q = [[a, Z[a]], [b, Z[b]], [b, zb(b)], [a, zb(a)]], nrm = [nx * 0.9, ny * 0.9, -0.2];
      for (const o of [0, 1, 2, 0, 2, 3]) { const [i, z] = q[o]; bp.push(P[i][0], P[i][1], z); bu.push(m.ui[i], m.vi[i]); bn.push(...nrm); bc.push(m.c[3 * i] / 255, m.c[3 * i + 1] / 255, m.c[3 * i + 2] / 255); }
    }
    const back = new THREE.BufferGeometry(); back.setAttribute('position', new THREE.Float32BufferAttribute(bp, 3)); back.setAttribute('uv', new THREE.Float32BufferAttribute(bu, 2)); back.setAttribute('normal', new THREE.Float32BufferAttribute(bn, 3)); back.setAttribute('wcol', new THREE.Float32BufferAttribute(bc, 3));
    front.boundingSphere = back.boundingSphere = new THREE.Sphere(new THREE.Vector3(), Math.max(wm, hm));
    return { front, back, tris: fp.length / 9 + bp.length / 9 };
  }
  const CHARS = {};
  async function buildChars(L) {
    const meta = await getJSON('/essais/2d5/decoupe2/meta2.json');
    for (const k of ['M', 'O', 'L']) {
      const n = ID[k]; const [rgba, hd, lm, m] = await Promise.all([loadImg(`/essais/2d5/decoupe2/${n}_rgba.png`), loadImg(`/essais/2d5/decoupe2/${n}_hd.png`), getJSON(`/essais/3d/landmarks/${n}.json`), getJSON(`/essais/hybride/maillages/${n}.json`)]);
      const mt = meta[n], Hp = mt.y1 - mt.y0, hm = Hp * PXM;
      const head = new PhotoHead({ THREE, image: rgba, imageHD: hd, landmarks: lm, view: { x: 0, y: mt.y0, w: 1080, h: Hp }, config: {} });
      const tw = Q.tex, rtex = new THREE.WebGLRenderTarget(tw, Math.round(tw * Hp / 1080), { format: THREE.RGBAFormat, type: THREE.UnsignedByteType, minFilter: Q.bilin ? THREE.LinearFilter : THREE.NearestFilter, magFilter: Q.bilin ? THREE.LinearFilter : THREE.NearestFilter, generateMipmaps: false, depthBuffer: true });
      const g = geoFromMesh(m, Q.relief, Q.hRef, Q.thick);
      const U = { uGrid: U_GRID, hm: { value: hm }, breath: { value: 0 }, sway: { value: 0 }, lean: { value: 0 }, shrug: { value: 0 }, rise: { value: 0 }, uBack: { value: 0 }, uRelight: { value: Q.relight }, uSteps: { value: Q.steps }, uSun: { value: Q.sun }, uTilt: { value: 0 },
        hand: { value: new THREE.Vector4() }, cuff: { value: new THREE.Vector2() }, Lk: { value: new THREE.Vector3(-0.38, 0.45, 0.81).normalize() }, Ck: { value: new THREE.Vector3(1.0, 0.82, 0.62) }, Ls: { value: new THREE.Vector3(0.62, 0.22, -0.75).normalize() }, Cs: { value: new THREE.Vector3(1.55, 0.62, 0.28) },
        Lf: { value: new THREE.Vector3(0.65, 0.10, 0.75).normalize() }, Cf: { value: new THREE.Vector3(0.26, 0.30, 0.48) }, Camb: { value: new THREE.Vector3(0.50, 0.44, 0.52) },
        uDbg: { value: Q.dbg || 0 }, uMap: { value: rtex.texture }, uExpo: { value: 1.0 }, uTint: { value: new THREE.Vector3(1.04, 0.97, 0.90) } };
      const mk = (back) => new THREE.ShaderMaterial({ vertexShader: VS_C, fragmentShader: FS_C, side: back ? THREE.DoubleSide : THREE.FrontSide, uniforms: Object.assign({}, U, { uBack: { value: back ? 1 : 0 } }) });
      const root = new THREE.Group(), fm = new THREE.Mesh(g.front, mk(false)), bm = new THREE.Mesh(g.back, mk(true)); fm.frustumCulled = bm.frustumCulled = false; root.add(fm, bm); scene.add(root);
      CHARS[k] = { k, n, head, rtex, root, fm, bm, U, uf: fm.material.uniforms, ub: bm.material.uniforms, hm, wm: 1080 * PXM, tris: g.tris };
    }
  }
  const U_GRID = { value: new THREE.Vector2() };

  // ---------- init / image ----------
  let SHOTS, FREEZE, AUX, seq, IMP, anim, Lg, GAINV = 1.6, DIAL = 'amis-legumes-hb', TOTAL = 40.2;
  const TAU = Math.PI * 2, PH = { M: 0.3, O: 2.1, L: 4.4 };
  async function init(o) {
    o = o || {}; DIAL = o.dialogue || DIAL; GAINV = o.gain || 1.6;
    renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true, alpha: false }); renderer.setPixelRatio(1); renderer.setSize(W, H, false); renderer.outputEncoding = THREE.LinearEncoding; document.body.appendChild(renderer.domElement);
    rt = new THREE.WebGLRenderTarget(W, H, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: true });
    scene = new THREE.Scene(); scene.background = new THREE.Color(0x201030); camera = new THREE.PerspectiveCamera(36, W / H, 0.1, 700);
    U_GRID.value.copy(U.uGrid.value);
    buildDecor(); window.TRIS_DECOR = TRIS;
    anim = await getJSON(`/videos/dialogues/${DIAL}/anim.json`); await buildChars();
    window.TRIS_CHARS = { M: CHARS.M.tris, O: CHARS.O.tris, L: CHARS.L.tris };
    Lg = anim.lignes; SHOTS = PLANS_DIALOGUE.shots; FREEZE = PLANS_DIALOGUE.freeze || 1e9; AUX = PLANS_DIALOGUE.auraX || 0.62; TOTAL = PLANS_DIALOGUE.fin;
    const FS = Q.fovK, plans = SHOTS.map((e, k) => Object.assign({}, e.plan, e.aura ? {} : { de: Object.assign({}, e.plan.de, { fov: e.plan.de.fov * FS }), vers: Object.assign({}, e.plan.vers, { fov: e.plan.vers.fov * FS }) }, { d: (k + 1 < SHOTS.length ? SHOTS[k + 1].t0 : Math.min(FREEZE, TOTAL)) - e.t0 }));
    seq = RENDU.Cine.sequence(plans); IMP = SHOTS.filter((e) => e.impact).map((e) => ({ t: e.impactT != null ? e.impactT : e.t0, amp: e.impact }));
    // post : palette réduite + tramage de Bayer 8x8
        // post : palette réduite + tramage de Bayer 8x8
    const B = [0, 32, 8, 40, 2, 34, 10, 42, 48, 16, 56, 24, 50, 18, 58, 26, 12, 44, 4, 36, 14, 46, 6, 38, 60, 28, 52, 20, 62, 30, 54, 22, 3, 35, 11, 43, 1, 33, 9, 41, 51, 19, 59, 27, 49, 17, 57, 25, 15, 47, 7, 39, 13, 45, 5, 37, 63, 31, 55, 23, 61, 29, 53, 21];
    const bd = new Uint8Array(64 * 4); B.forEach((v, i) => { const x = Math.round((v + 0.5) / 64 * 255); bd[i * 4] = bd[i * 4 + 1] = bd[i * 4 + 2] = x; bd[i * 4 + 3] = 255; });
    const bt = new THREE.DataTexture(bd, 8, 8, THREE.RGBAFormat); bt.magFilter = bt.minFilter = THREE.NearestFilter; bt.wrapS = bt.wrapT = THREE.RepeatWrapping; bt.needsUpdate = true;
    postMat = new THREE.ShaderMaterial({ uniforms: { tDiffuse: { value: rt.texture }, tBayer: { value: bt }, uLev: { value: new THREE.Vector3(...Q.levels) }, uAmt: { value: Q.dither } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.0,1.0); }',
      fragmentShader: `uniform sampler2D tDiffuse, tBayer; uniform vec3 uLev; uniform float uAmt; varying vec2 vUv;
void main(){ vec3 c = texture2D(tDiffuse, vUv).rgb; c = clamp((c-0.5)*1.06+0.5+vec3(0.015,0.0,-0.01), 0.0, 1.0);
  float b = texture2D(tBayer, gl_FragCoord.xy/8.0).r; vec3 L = uLev-1.0; c = floor(c*L + 0.5 + (b-0.5)*uAmt)/L; gl_FragColor = vec4(c,1.0); }` });
    postScene = new THREE.Scene(); postCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); postScene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), postMat));
    window.pret = true;
  }
  const ENV = (t, a, b) => SM(a, a + 0.4, t) * (1 - SM(b - 0.45, b, t));
  const speak = (k, t) => { let v = 0; for (const l of Lg) if (l.qui === k) v = Math.max(v, SM(l.t0 - 0.12, l.t0 + 0.1, t) * (1 - SM(l.t0 + l.d, l.t0 + l.d + 0.35, t))); return v; };
  function corps(k, t, sp) {
    const REA = PLANS_DIALOGUE.reactions, GES = PLANS_DIALOGUE.gestes, ph = PH[k]; let lean = 0.22 * sp, shrug = 0, r = { smile: 0, brow: 0, browDown: 0, roll: 0, pitch: 0, gaze: 0, browA: 0, squint: 0, jaw: 0, upLip: 0, asym: 0, cheek: 0 };
    for (const e of REA) if (e.k === k && t > e.t0 - 0.1 && t < e.t1 + 0.1) { const v = ENV(t, e.t0, e.t1); for (const n in r) r[n] += (e[n] || 0) * v; lean += (e.lean || 0) * v; }
    for (const g of GES) if (g.k === k) { const x = t - g.t; if (x < 0 || x > g.d * 2) continue; const v = SM(0, 0.18, x) * (1 - SM(g.d * 0.45, g.d * 1.6, x)); lean += (g.lean || 0) * v; shrug += (g.shrug || 0) * v; }
    let en = 0; const PJ = anim.personnages[k]; if (sp > 0.05) { for (let i = 0; i < 5; i++) en += Anim.fromAnim(PJ, t - 0.1 * i, 30).jawOpen || 0; en = Math.min(1, en / 5 * 1.6) * sp; }
    let er = 0; for (const e of REA) if (e.k === k && !e.aura) er = Math.max(er, ENV(t, e.t0, e.t1)); en = Math.max(en, 0.9 * er);
    const lis = (x) => Math.max(-1, Math.min(1, x));
    // corps : plus ample que les cartons (bascule du buste = sway/lean x2, respiration x1,5) pour lire en basse définition
    const b = { breath: 1.5 * (0.75 + 0.5 * sp) * Math.sin(TAU * t / 3.9 + ph), sway: 0.016 * Math.sin(TAU * t / 7.3 + ph * 1.3) + 0.006 * Math.sin(TAU * t / 3.1 + ph), lean: Math.min(1.2, lean), shrug: Math.min(1, shrug),
      hs: 0.006 * Math.sin(TAU * t / 3.1 + ph) + 0.009 * en * (0.5 + 0.5 * Math.sin(TAU * t / 1.15 + ph * 2)) * (1 + 0.5 * er),
      hr: 0.0175 * lis(0.4 * Math.sin(TAU * t / 4.3 + ph) + 0.6 * en * Math.sin(TAU * t / 1.4 + ph)),
      hx: 0.002 * Math.sin(TAU * t / 2.7 + ph) + 0.003 * en * Math.sin(TAU * t / 1.7 + ph * 2), hy: 0.0015 * Math.sin(TAU * t / 3.3 + ph) + 0.0025 * en * Math.sin(TAU * t / 1.9 + ph),
      cx: 0.0015 * Math.sin(TAU * t / 2.2 + ph + 1) + 0.0025 * en * Math.sin(TAU * t / 1.6 + ph), cy: 0.0012 * Math.sin(TAU * t / 2.9 + ph) + 0.0018 * en * Math.sin(TAU * t / 1.3 + ph),
      yaw: (0.10 * Math.sin(TAU * t / 6.1 + ph) + 0.06 * en * Math.sin(TAU * t / 1.9 + ph * 2)), en };
    return { b, r };
  }
  const SMK = ['jawOpen', 'mouthFunnel', 'mouthPucker', 'mouthStretch', 'lowerLipDown', 'upperLipUp', 'mouthSmile'], KW = [0.34, 0.27, 0.18, 0.12, 0.09];
  function animLisse(k, t) { const P0 = anim.personnages[k], p = Anim.fromAnim(P0, t, 30, { poseGain: GAINV }), acc = {};
    KW.forEach((w, i) => { const q = Anim.fromAnim(P0, t + 0.03 - i / 30, 30, { poseGain: GAINV }); for (const n of SMK) acc[n] = (acc[n] || 0) + w * (q[n] || 0); });
    for (const n of SMK) if (p[n] !== undefined || acc[n]) p[n] = acc[n]; const qc = Anim.fromAnim(P0, t + 0.02, 30); if (qc.mouthClose !== undefined) p.mouthClose = qc.mouthClose; return p; }
  function formeBouche(p) { if (p.jawOpen) p.jawOpen *= 0.65; if (p.mouthStretch) p.mouthStretch *= 0.75; if (p.mouthFunnel) p.mouthFunnel *= 0.85; if (p.upperLipUp) p.upperLipUp *= 0.4; if (p.lowerLipDown) p.lowerLipDown *= 0.8; }
  function secousse(st, t) {
    let ya = 0, pi = 0, ro = 0, pu = 0;
    for (const m of IMP) { const dt = t - m.t; if (dt < 0 || dt > 1.2) continue; const d = Math.exp(-dt / 0.16);
      ya += m.amp * 0.012 * d * Math.cos(TAU * 11 * dt); pi += m.amp * 0.010 * d * Math.cos(TAU * 8.3 * dt + 1.2); ro += m.amp * 0.012 * d * Math.cos(TAU * 6.5 * dt + 0.5); pu += m.amp * 0.035 * d * Math.cos(TAU * 5 * dt); }
    if (!ya && !pi && !ro) return;
    const dir = st.cible.clone().sub(st.pos), Ld = dir.length(); dir.normalize(); const right = new THREE.Vector3().crossVectors(dir, new THREE.Vector3(0, 1, 0)).normalize(), up = new THREE.Vector3().crossVectors(right, dir).normalize();
    st.cible.addScaledVector(right, ya * Ld).addScaledVector(up, pi * Ld); st.pos.addScaledVector(dir, pu); st.roll += ro;
  }
  const _fr = new THREE.Frustum(), _m4 = new THREE.Matrix4();
  // ov : surcharge de test { who, yaw (deg), pitch (deg), d (m), fov, close } pour les gros plans / orbites
  function frame(tReel, ov) {
    const t0p = performance.now(), t = Math.min(tReel, FREEZE), st = seq.at(t), sh = SHOTS[st.plan];
    if (sh.plan.zoom) { const z = sh.plan.zoom, u = Math.min(1, st.tl / z.dur); st.fov /= 1 + (z.k - 1) * (1 - (1 - u) * (1 - u) * (1 - u)); }
    const TA = SHOTS[SHOTS.length - 1].t0, isAura = t >= TA, XN = { M: -0.8, O: 0, L: 0.8 }, XA = { M: -AUX, O: 0, L: AUX };
    if (ov && ov.who) { const xx = (ov.aura ? XA : XN)[ov.who], y = ov.yaw * Math.PI / 180, p = (ov.pitch || 0) * Math.PI / 180, d = ov.d || 1.0, cy = ov.cy || 1.40;
      st.pos.set(xx + Math.sin(y) * d * Math.cos(p), cy + Math.sin(p) * d, Math.cos(y) * d * Math.cos(p)); st.cible.set(xx, cy - 0.02, 0); st.fov = ov.fov || 24; st.roll = 0; }
    else secousse(st, t);
    RENDU.Cine.appliquer(camera, st); camera.aspect = W / H; camera.updateProjectionMatrix();
    camera.updateMatrixWorld(); camera.matrixWorldInverse.copy(camera.matrixWorld).invert(); _fr.setFromProjectionMatrix(_m4.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    const ENT = PLANS_DIALOGUE.entrees, ED = PLANS_DIALOGUE.entreeDur || 0.9;
    for (const k of ['M', 'O', 'L']) {
      const C = CHARS[k], x = isAura ? XA[k] : XN[k], z = k === 'O' ? (isAura ? 0.05 : -0.012) : 0, en = ENT.find((e) => e.k === k);
      let ap = 1, rs = 0; if (en && !en.present) { const xx = t - en.t0; if (xx < 0) ap = 0; else { const uu = Math.min(1, xx / ED); ap = uu > 0 ? 1 : 0; rs = uu >= 1 ? 0 : -(1 - Math.ceil(uu * 6) / 6) * 0.95; } }
      if (ov && ov.who) ap = 1, rs = 0;
      C.root.position.set(x, TABLE - 0.016 + C.hm / 2 + rs, z); C.root.updateMatrixWorld(true);
      C.root.visible = ap > 0 && _fr.intersectsObject(C.fm); if (!C.root.visible) continue;
      const sp = speak(k, t), { b, r } = corps(k, t, sp), U = C.U;
      // pas d'animation continue : 15 Hz pour le corps (effet « jeu à 15 i/s » léger), le visage reste à 30
      const tq = Math.floor(t * 15) / 15, cq = corps(k, tq, sp).b;
      U.breath.value = cq.breath; U.sway.value = cq.sway; U.lean.value = cq.lean; U.shrug.value = cq.shrug; U.hand.value.set(cq.hx, cq.hy, cq.hr || 0, cq.hs || 0); U.cuff.value.set(cq.cx || 0, cq.cy || 0);
      C.root.rotation.set(0, cq.yaw * 0.6 * (k === 'L' ? -1 : 1) + (isAura ? { M: 0.14, O: 0, L: -0.14 }[k] : 0), 0);
      U.uExpo.value = (1.12 + 0.0) * (0.82 + 0.18 * sp);
      const p = animLisse(k, t);
      p.mouthSmile = (p.mouthSmile || 0) + r.smile; p.browUpA = r.browA; p.jawOpen = (p.jawOpen || 0) + r.jaw; if (r.jaw > 0.05) { p.mouthClose = 0; p.mouthPucker = 0; p.mouthFunnel = 0; } p.upperLipUp = (p.upperLipUp || 0) + r.upLip; p.smileAsym = r.asym; p.cheekUp = r.cheek; if (r.squint) p.blink = Math.max(p.blink || 0, r.squint); p.browUp = (p.browUp || 0) + r.brow; p.browDown = (p.browDown || 0) + r.browDown;
      p.roll = (p.roll || 0) + r.roll + 0.7 * Math.sin(TAU * t / 5.3 + PH[k]); p.pitch = (p.pitch || 0) + r.pitch + 0.6 * Math.sin(TAU * t / 6.7 + PH[k] * 2); p.gazeX = Math.max(-1, Math.min(1, (p.gazeX || 0) + r.gaze));
      if (ov && ov.dbg) Object.assign(p, ov.dbg);
      formeBouche(p); C.head.update(t, p);
      const prev = renderer.getRenderTarget(), cc = new THREE.Color(), ca = renderer.getClearAlpha(); renderer.getClearColor(cc);
      renderer.setRenderTarget(C.rtex); renderer.setClearColor(0x000000, 0); renderer.clear(true, true, false); C.head.render(renderer, null); renderer.setRenderTarget(prev); renderer.setClearColor(cc, ca);
    }
    // décor animé (pas à pas)
    const T = t, T8 = Math.floor(T * 8) / 8, T4 = Math.floor(T * 4) / 4;
    sky.seas.forEach(s => { s.m.uniforms.uOff.value.x = (T8 * s.speed) % 1; }); sky.glit.uniforms.uOff.value.y = ((T8 * 0.25) % 1); sky.foam.position.z = -9.0 + Math.sin(T4 * 2.1) * 0.12;
    sky.palms.forEach((p, i) => { p.crown.rotation.z = Math.sin(T4 * 1.3 + i * 1.7) * 0.025; p.crown.rotation.y = Math.sin(T4 * 0.7 + i) * 0.05; });
    sky.bulbs.forEach(b => { const on = ((Math.floor(T * 3 + b.ph * 5) + (b.ph > 0.7 ? 1 : 0)) % 4) !== 3; b.b.scale.setScalar(on ? 1 : 0.7); });
    renderer.setRenderTarget(rt); renderer.setClearColor(0x201030, 1); renderer.clear(); renderer.render(scene, camera); renderer.setRenderTarget(null); renderer.render(postScene, postCam);
    return performance.now() - t0p;
  }
  window.dumpTex = (k) => { const C = CHARS[k], w = C.rtex.width, h = C.rtex.height, px = new Uint8Array(w * h * 4); renderer.readRenderTargetPixels(C.rtex, 0, 0, w, h, px); const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'), im = g.createImageData(w, h);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = ((h - 1 - y) * w + x) * 4, j = (y * w + x) * 4; im.data[i] = px[j]; im.data[i + 1] = px[j + 1]; im.data[i + 2] = px[j + 2]; im.data[i + 3] = 255; } g.putImageData(im, 0, 0); return c.toDataURL('image/png'); };
  window.init = init; window.frame = frame; window.capture = () => renderer.domElement.toDataURL('image/png'); window.Q = Q;
})();
