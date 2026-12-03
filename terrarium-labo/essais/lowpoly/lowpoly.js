// Moteur « PS1 / low poly » : tout en three.js (r149), rendu interne 270x480, sommets accrochés à une grille, textures 64x64 nearest,
// éclairage par sommet par paliers, texture affine (wobble), tramage de Bayer + palette réduite en post-traitement.
// Déterministe : l'image à l'instant t ne dépend que de t. Appel : init(PLAN, opts) puis frame(t) puis capture().
(function () {
  const W = 270, H = 480;
  const Q = (window.OPTS = Object.assign({ grid: 0.5, aff: 0.8, levels: [26, 30, 26], dither: 1.0, gags: 1, fov: 28 }, window.OPTS || {}));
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

  // ---------- personnages ----------
  const SPEC = {
    M: { nom: 'Michael', skin: [217, 166, 126], hair: [236, 190, 84], hair2: [206, 152, 52], brow: [186, 140, 60], iris: [104, 132, 150], suit: [30, 30, 36], stripe: [100, 100, 112], shirt: [166, 198, 236], tie: [150, 26, 40], dots: [214, 150, 152], tieLen: 34, vest: null, stubble: 0, wide: 1.0 },
    O: { nom: 'Onyx', skin: [213, 157, 116], hair: [58, 38, 30], hair2: [40, 26, 22], brow: [40, 28, 24], iris: [80, 86, 54], suit: [26, 26, 31], stripe: [52, 52, 60], shirt: [38, 38, 46], tie: [112, 22, 44], dots: [150, 52, 74], tieLen: 34, vest: null, stubble: 1, wide: 1.08 },
    L: { nom: 'Lewis', skin: [232, 192, 162], hair: [214, 224, 240], hair2: [168, 176, 192], brow: [150, 156, 168], iris: [112, 156, 210], suit: [28, 38, 74], stripe: [112, 126, 182], shirt: [240, 240, 246], tie: [34, 60, 172], dots: [34, 60, 172], tieLen: 42, vest: [34, 46, 90], stubble: 0, wide: 0.96 },
  };
  function jacketTex(S) {
    const c = canvas(64, 64), g = c.getContext('2d'); const R = (x, y, w, h, col) => { g.fillStyle = col; g.fillRect(x, y, w, h); };
    R(0, 0, 64, 64, rgb(S.suit)); for (let x = 2; x < 64; x += 6) R(x, 0, 1, 64, rgb(S.stripe));
    R(0, 0, 3, 64, rgb(S.suit, -12)); R(61, 0, 3, 64, rgb(S.suit, -12));
    const hw = y => Math.round(10 * (1 - y / 36));
    for (let y = 0; y < 36; y++) { const h = hw(y), lo = Math.round(20 - 14 * (y / 36));   // revers : zone un peu plus claire + liseré
      for (const s of [-1, 1]) { const xa = s > 0 ? 32 + h : 32 - lo, wd = lo - h; R(s > 0 ? 32 + h : 32 - lo, y, wd + 0, 1, rgb(S.suit, 14)); R(s > 0 ? 32 + lo - 1 : 32 - lo, y, 1, 1, rgb(S.suit, -26)); R(s > 0 ? 32 + h : 32 - h - 1, y, 1, 1, rgb(S.suit, -30)); } }
    if (S.vest) { for (let y = 20; y < 64; y++) { const h = y < 44 ? Math.round(9 * (1 - (y - 20) / 24)) + 1 : 0; const a = 32 - 15, b = 32 + 15; R(a, y, b - a, 1, rgb(S.vest)); for (let x = a; x < b; x += 5) R(x, y, 1, 1, rgb(S.vest, 24)); if (y < 44) R(32 - h, y, 2 * h, 1, rgb(S.shirt)); }
      for (const y of [48, 55, 62]) R(31, y, 2, 2, '#9aa'); }
    for (let y = 0; y < 36; y++) { const h = hw(y); R(32 - h, y, 2 * h, 1, rgb(S.shirt)); R(32 - h, y, 1, 1, rgb(S.shirt, -30)); R(32 + h - 1, y, 1, 1, rgb(S.shirt, -30)); }
    // cravate
    R(29, 1, 7, 5, rgb(S.tie)); R(29, 5, 7, 1, rgb(S.tie, -40));
    for (let y = 6; y < S.tieLen; y++) { const h = y < 20 ? 2 + (y - 6) / 10 : 3.6 * (1 - (y - 20) / (S.tieLen - 20)) + 0.4; const hh = Math.round(h); R(32 - hh, y, 2 * hh + 1, 1, rgb(S.tie, y % 2 ? 0 : 0)); R(32 - hh, y, 1, 1, rgb(S.tie, -35)); }
    if (S.dots !== S.tie) for (let y = 8; y < S.tieLen - 2; y += 3) for (let x = 30 + ((y / 3) & 1); x < 36; x += 3) R(x, y, 1, 1, rgb(S.dots));
    R(30, 2, 2, 1, rgb(S.tie, 40));
    if (!S.vest) { R(32, 40, 1, 24, rgb(S.suit, -28)); R(31, 46, 3, 3, rgb(S.suit, 30)); R(31, 56, 3, 3, rgb(S.suit, 30)); }
    R(46, 40, 11, 1, rgb(S.suit, 30)); R(46, 41, 11, 1, rgb(S.suit, -24)); R(8, 44, 7, 1, rgb(S.suit, 16)); // poche poitrine
    if (S.nom === 'Michael') R(47, 36, 5, 3, rgb(S.shirt, -10));   // pochette
    return tex(c);
  }
  function sleeveTex(S) { const c = canvas(16, 16), g = c.getContext('2d'); g.fillStyle = rgb(S.suit); g.fillRect(0, 0, 16, 16); g.fillStyle = rgb(S.stripe); for (let x = 1; x < 16; x += 5) g.fillRect(x, 0, 1, 16); g.fillStyle = rgb(S.suit, -14); g.fillRect(0, 0, 1, 16); g.fillRect(15, 0, 1, 16); return tex(c); }
  function handTex(S) { const c = canvas(16, 16), g = c.getContext('2d'); g.fillStyle = rgb(S.skin); g.fillRect(0, 0, 16, 16); g.fillStyle = rgb(S.skin, -34); for (const x of [4, 8, 12]) g.fillRect(x, 8, 1, 8); g.fillStyle = rgb(S.skin, -16); g.fillRect(0, 7, 16, 1); return tex(c); }
  function hairTex(col, col2, seed) { const c = canvas(16, 16), g = c.getContext('2d'), r = rng(seed); g.fillStyle = rgb(col); g.fillRect(0, 0, 16, 16); for (let i = 0; i < 26; i++) { g.fillStyle = rgb(r() < 0.5 ? col2 : col, r() < 0.5 ? 14 : -10); g.fillRect((r() * 16) | 0, (r() * 16) | 0, 2, 1 + ((r() * 3) | 0)); } return tex(c); }

  const faceCache = {};
  function faceTex(key, S, st) {
    const id = key + [st.mouth, st.blink, st.brow, st.wide, st.squint, st.gx].join('|'); if (faceCache[id]) return faceCache[id];
    const c = canvas(64, 64), g = c.getContext('2d'); const R = (x, y, w, h, col) => { g.fillStyle = col; g.fillRect(x, y, w, h); };
    const skin = S.skin, sh = rgb(skin, -26), sh2 = rgb(skin, -14), dark = '#3a1318', lip = rgb([skin[0] - 30, skin[1] - 62, skin[2] - 40]), teeth = '#f6f1e6', brow = rgb(S.brow);
    R(0, 0, 64, 64, rgb(skin)); R(0, 0, 3, 64, sh2); R(61, 0, 3, 64, sh2); R(0, 58, 64, 6, sh2);
    for (const x of [14, 49]) R(x, 36, 5, 3, rgb(skin, 8));  // pommettes claires
    // frange (texture du front)
    if (key === 'M') { for (let x = 0; x < 64; x++) { const h = 4 + ((x * 7 + (x >> 2) * 5) % 5); R(x, 0, 1, h, rgb(x % 6 < 3 ? S.hair : S.hair2)); } }
    else if (key === 'O') { for (let x = 0; x < 64; x++) R(x, 0, 1, 3 + (x < 8 || x > 55 ? 3 : 0), rgb(S.hair)); }
    else { for (let x = 0; x < 64; x++) R(x, 0, 1, 3 + (x < 30 ? 3 + ((x * 3) % 4) : 0), rgb(x % 5 < 2 ? S.hair2 : S.hair)); }
    // yeux
    const ex = [19, 45], ey = 27;
    ex.forEach((cx, k) => {
      const eyeH = st.wide ? 7 : 5;
      if (st.squint) { R(cx - 4, ey + 1, 2, 1, '#2a1a18'); R(cx - 2, ey, 5, 1, '#2a1a18'); R(cx + 3, ey + 1, 2, 1, '#2a1a18'); R(cx - 3, ey + 2, 7, 1, sh); }
      else if (st.blink) { R(cx - 5, ey, 10, 1, '#2a1a18'); R(cx - 5, ey + 1, 10, 1, sh); }
      else {
        R(cx - 5, ey - (eyeH >> 1), 10, eyeH, '#f4f1ee'); R(cx - 5, ey - (eyeH >> 1), 1, 1, rgb(skin)); R(cx + 4, ey - (eyeH >> 1), 1, 1, rgb(skin));
        const ix = cx - 2 + (st.gx || 0); R(ix, ey - (eyeH >> 1) + 1, 4, eyeH - 1, rgb(S.iris)); R(ix + 1, ey - 1 + (eyeH > 5 ? 0 : 0), 2, 2, '#14100e'); R(ix, ey - (eyeH >> 1) + 1, 1, 1, '#fff');
        R(cx - 5, ey - (eyeH >> 1) - 1, 10, 1, '#2a1a18'); R(cx - 5, ey + (eyeH >> 1) + 1, 10, 1, sh);
      }
    });
    // sourcils : 12 px de large, épais ; tilt > 0 = intérieur plus bas (regard sévère)
    const B = { n: [[0, 1.6], [0, 1.6]], up: [[3, -0.5], [3, -0.5]], doubt: [[4, -1.6], [-1, 2.6]], down: [[-1, 3], [-1, 3]], happy: [[2, -1], [2, -1]], wide: [[4, -1], [4, -1]] }[st.brow || 'n'];
    [[12, 0], [40, 1]].forEach(([x0, k]) => { const [lift, tilt] = B[k]; for (let i = 0; i < 12; i++) { const j = k === 0 ? i : 11 - i; const y = 18 - lift + Math.round(tilt * (j - 5.5) / 5.5); R(x0 + i, y, 1, 3, brow); } });
    // nez
    R(32, 29, 2, 9, sh2); R(29, 39, 3, 2, rgb(skin, -46)); R(34, 39, 3, 2, rgb(skin, -46)); R(31, 37, 4, 2, rgb(skin, -20));
    // barbe de 3 jours (Onyx)
    if (S.stubble) { const r = rng(9); for (let y = 34; y < 62; y++) for (let x = 3; x < 61; x++) { const nearM = y > 41 && y < 47 && x > 18 && x < 46, p = y > 54 ? 0.95 : nearM ? 0.55 : (y > 44 ? 0.62 : 0.2) * (x < 14 || x > 49 ? 1.2 : 0.8); if (r() < p) R(x, y, 1, 1, y > 54 ? '#4a362e' : '#6e5042'); } }
    // bouche
    const m = st.mouth, cx = 32, my = 48;
    if (m === 0) { R(24, my, 16, 1, dark); R(22, my - 1, 2, 1, lip); R(40, my - 1, 2, 1, lip); R(26, my + 1, 12, 1, lip); R(25, my - 1, 14, 1, rgb([skin[0] - 14, skin[1] - 36, skin[2] - 24])); }
    else if (m === 1) { R(25, my - 1, 14, 3, dark); R(24, my - 2, 16, 1, lip); R(26, my + 2, 12, 1, lip); }
    else if (m === 2) { R(24, my - 2, 16, 6, dark); R(25, my - 2, 14, 2, teeth); R(24, my - 3, 16, 1, lip); R(25, my + 4, 14, 1, lip); R(28, my + 2, 8, 2, '#c4505e'); }
    else if (m === 3) { R(23, my - 3, 18, 9, dark); R(24, my - 3, 16, 2, teeth); R(27, my + 2, 10, 3, '#c4505e'); R(23, my - 4, 18, 1, lip); R(24, my + 6, 16, 1, lip); }
    else if (m === 6) { R(28, my - 3, 8, 8, dark); R(29, my - 4, 6, 1, lip); R(29, my + 5, 6, 1, lip); R(27, my - 2, 1, 6, lip); R(36, my - 2, 1, 6, lip); }
    else if (m === 4) { R(26, my, 12, 1, dark); R(24, my - 1, 2, 1, dark); R(38, my - 1, 2, 1, dark); R(22, my - 2, 2, 1, dark); R(40, my - 2, 2, 1, dark); R(21, my - 3, 1, 2, sh); R(42, my - 3, 1, 2, sh); R(27, my + 1, 10, 1, lip); }
    else { // sourire dents blanches
      R(20, my - 4, 24, 1, dark); R(21, my - 3, 22, 1, dark); R(21, my - 2, 22, 6, dark); R(23, my + 4, 18, 1, dark); R(26, my + 5, 12, 1, dark);
      R(22, my - 3, 20, 1, teeth); R(22, my - 2, 20, 4, teeth); for (let x = 25; x < 42; x += 4) R(x, my - 3, 1, 5, '#cfc8bc'); R(24, my + 2, 16, 1, '#cfc8bc'); R(24, my + 3, 16, 1, '#9b2f3c'); R(19, my - 5, 2, 1, sh); R(43, my - 5, 2, 1, sh); R(18, my - 7, 1, 3, sh); R(45, my - 7, 1, 3, sh);
    }
    return (faceCache[id] = tex(c));
  }
  function glassesTex() {
    const c = canvas(64, 64), g = c.getContext('2d'); const R = (x, y, w, h, col) => { g.fillStyle = col; g.fillRect(x, y, w, h); }; const col = '#8a93a2';
    for (const cx of [19, 45]) { R(cx - 9, 21, 18, 1, col); R(cx - 9, 33, 18, 1, col); R(cx - 9, 21, 1, 13, col); R(cx + 8, 21, 1, 13, col); R(cx - 8, 22, 16, 11, 'rgba(0,0,0,0)'); }
    R(28, 24, 8, 1, col); R(0, 23, 10, 1, col); R(54, 23, 10, 1, col); return tex(c);
  }

  function buildChar(key) {
    const S = SPEC[key], root = new THREE.Group(), T = new THREE.Group(); root.add(T); const A = { key, S, root, T, tris: 0 };
    const t0 = TRIS; const tJ = jacketTex(S), tS = sleeveTex(S), tH = handTex(S);
    const mJ = mat(tJ, null, { aff: Q.aff }), mS = mat(tS, null, { aff: Q.aff }), mSkin = mat(null, S.skin, { aff: 0 }), mHand = mat(tH, null, { aff: 0 }), mShirt = mat(null, S.shirt);
    const wd = S.wide;
    mesh(T, cbox(0.62 * wd, 0.52, 0.30, 0.05), mJ, 0, 0.14, 0, 0, 0, 0, true);                   // tronc + épaules
    for (const s of [-1, 1]) mesh(T, cbox(0.15, 0.14, 0.2, 0.03), mS, s * (0.335 * wd), 0.31, 0, 0, 0, 0, true);   // épaulettes
    mesh(T, cbox(0.12, 0.10, 0.12, 0), mSkin, 0, 0.43, 0, 0, 0, 0, true);                        // cou
    mesh(T, cbox(0.16, 0.05, 0.16, 0), mShirt, 0, 0.405, 0.005, 0, 0, 0, true);                   // col de chemise
    A.shoulder = 0.335 * wd;
    // bras : segments créés une fois, repositionnés à chaque image
    A.arms = {}; for (const side of ['L', 'R']) {
      const up = mesh(T, cbox(0.12, 0.34, 0.12, 0), mS, 0, 0, 0, 0, 0, 0, true), fo = mesh(T, cbox(0.105, 0.30, 0.105, 0), mS, 0, 0, 0, 0, 0, 0, true),
        cuff = mesh(T, cbox(0.115, 0.045, 0.115, 0), mShirt, 0, 0, 0, 0, 0, 0, true), hand = mesh(T, cbox(0.095, 0.105, 0.05, 0), mHand, 0, 0, 0, 0, 0, 0, true),
        finger = mesh(T, cbox(0.03, 0.085, 0.03, 0), mHand, 0, 0, 0, 0, 0, 0, true);
      A.arms[side] = { up, fo, cuff, hand, finger };
    }
    // tête
    const Hd = new THREE.Group(); Hd.position.set(0, 0.46, 0); Hd.scale.setScalar(1.16); T.add(Hd); A.head = Hd;
    mesh(Hd, cbox(0.25, 0.28, 0.25, 0.025), mSkin, 0, 0.14, 0, 0, 0, 0, true);
    A.faceMat = mat(faceTex(key, S, { mouth: 0 }), null, { aff: 0 }); const fp = plane(Hd, 0.20, 0.23, A.faceMat, 0, 0.14, 0.1265); TRIS += 2;
    for (const s of [-1, 1]) mesh(Hd, cbox(0.03, 0.07, 0.045, 0), mSkin, s * 0.14, 0.12, 0, 0, 0, 0, true);   // oreilles
    mesh(Hd, cbox(0.05, 0.07, 0.05, 0), mat(null, [S.skin[0] - 14, S.skin[1] - 16, S.skin[2] - 14], { aff: 0 }), 0, 0.12, 0.15, 0, 0, 0, true);   // nez
    const hm = mat(hairTex(S.hair, S.hair2, key.charCodeAt(0)), null, { aff: 0 }), hm2 = mat(hairTex(S.hair2, S.hair, key.charCodeAt(0) + 3), null, { aff: 0 }), r = rng(key.charCodeAt(0) * 7);
    if (key === 'M') {   // boucles blondes : plusieurs blocs jaunes
      mesh(Hd, cbox(0.27, 0.07, 0.27, 0), hm, 0, 0.30, -0.005, 0, 0, 0, true); mesh(Hd, cbox(0.27, 0.2, 0.07, 0), hm2, 0, 0.2, -0.13, 0, 0, 0, true);
      for (const s of [-1, 1]) mesh(Hd, cbox(0.035, 0.14, 0.2, 0.01), hm2, s * 0.135, 0.22, -0.02, 0, 0, 0, true);
      for (let i = 0; i < 6; i++) { const x = -0.105 + i * 0.042, y = 0.275 + (i % 2) * 0.012; mesh(Hd, cbox(0.056, 0.06, 0.06, 0), i % 2 ? hm : hm2, x, y, 0.125 + (i % 3) * 0.004, r() * 0.5, r() * 0.5, r() * 0.6 - 0.3, true); }
      for (let i = 0; i < 6; i++) mesh(Hd, cbox(0.07, 0.07, 0.07, 0), i % 2 ? hm : hm2, (r() - 0.5) * 0.2, 0.34 + r() * 0.015, (r() - 0.5) * 0.2, r(), r(), r(), true);
      for (const s of [-1, 1]) mesh(Hd, cbox(0.07, 0.07, 0.07, 0), hm, s * 0.14, 0.3, 0.05, 0.3, 0.2 * s, 0.4 * s, true);
    } else if (key === 'O') {   // coupe plaquée en arrière
      mesh(Hd, cbox(0.27, 0.06, 0.27, 0), hm, 0, 0.305, -0.005, 0.05, 0, 0, true); mesh(Hd, cbox(0.27, 0.19, 0.07, 0), hm2, 0, 0.2, -0.13, 0, 0, 0, true);
      for (const s of [-1, 1]) mesh(Hd, cbox(0.03, 0.1, 0.2, 0.008), hm2, s * 0.135, 0.23, -0.02, 0, 0, 0, true);
      mesh(Hd, cbox(0.2, 0.04, 0.12, 0.01), hm, 0, 0.335, 0.02, -0.18, 0, 0, true);
    } else {   // argenté + lunettes en boîtes
      mesh(Hd, cbox(0.27, 0.06, 0.27, 0), hm, 0, 0.305, -0.005, 0, 0, 0, true); mesh(Hd, cbox(0.27, 0.19, 0.07, 0), hm2, 0, 0.2, -0.13, 0, 0, 0, true);
      for (const s of [-1, 1]) mesh(Hd, cbox(0.03, 0.1, 0.2, 0.008), hm2, s * 0.135, 0.23, -0.02, 0, 0, 0, true);
      mesh(Hd, cbox(0.15, 0.045, 0.12, 0), hm, -0.05, 0.335, 0.07, -0.2, 0, 0.18, true);
      const gm = mat(glassesTex(), null, { aff: 0 }); plane(Hd, 0.2, 0.2, gm, 0, 0.14, 0.168); TRIS += 2;
      for (const s of [-1, 1]) mesh(Hd, cbox(0.012, 0.012, 0.19, 0), mat(null, [138, 147, 162]), s * 0.123, 0.165, 0.07, 0, 0, 0, true);
      if (Q.gags) { A.wheat = new THREE.Group(); const wm = mat(null, [226, 190, 82], { aff: 0 }); mesh(A.wheat, cbox(0.012, 0.15, 0.012, 0), wm, 0, 0.075, 0, 0, 0, 0, true); mesh(A.wheat, cbox(0.026, 0.06, 0.02, 0), mat(null, [244, 206, 96]), 0, 0.17, 0, 0, 0, 0, true); A.wheat.position.set(0.04, 0.085, 0.145); A.wheat.rotation.set(0.35, 0, -1.0); Hd.add(A.wheat); }
    }
    A.tris = TRIS - t0; return A;
  }

  // ---------- poses (cinématique inverse à deux segments) ----------
  const L1 = 0.30, L2 = 0.28;
  const mir = (a) => [-a[0], a[1], a[2]];
  const REST = { t: [0.31, 0.05, 0.40], p: [0.8, -0.6, -0.2], roll: 0, fist: 0, point: 0 };
  const P = (o) => o;
  const POSES = {
    rest: { lean: 0, yaw: 0, roll: 0, shrug: 0, head: [0, 0, 0], R: REST, L: 'mir' },
    joined: { lean: 0.02, yaw: 0, roll: 0, shrug: 0, head: [0.02, 0, 0], R: { t: [0.045, 0.085, 0.46], p: [0.8, -0.5, -0.1], roll: 0.3, fist: 1 }, L: { t: [-0.045, 0.07, 0.45], p: [-0.8, -0.5, -0.1], roll: -0.3, fist: 1 } },
    explain: { lean: 0.03, yaw: -0.05, roll: 0, shrug: 0, head: [0, 0.05, 0.03], R: { t: [0.46, 0.46, 0.32], p: [0.6, -1, -0.3], roll: 0, fist: 0 }, L: 'mir' },
    explain2: { lean: 0.05, yaw: 0, roll: 0, shrug: 0, head: [0.03, 0, -0.03], R: { t: [0.45, 0.38, 0.40], p: [0.7, -1, -0.2], roll: 0.4, fist: 0 }, L: { t: [-0.45, 0.35, 0.38], p: [-0.7, -1, -0.2], roll: -0.4, fist: 0 } },
    chin: { lean: 0.05, yaw: 0.04, roll: 0.02, shrug: 0, head: [0.07, -0.08, -0.08], R: { t: [0.065, 0.49, 0.21], p: [0.4, -1, 0.3], roll: 0.2, fist: 1 }, L: { t: [0.15, 0.13, 0.34], p: [-0.2, -1, 0.1], roll: 0, fist: 1 } },
    shrug: { lean: 0, yaw: 0, roll: 0.03, shrug: 1, head: [0, 0, 0.1], R: { t: [0.60, 0.20, 0.34], p: [0.2, -1, -0.2], roll: 0, fist: 0 }, L: 'mir' },
    crossed: { lean: -0.02, yaw: 0, roll: 0, shrug: 0, head: [-0.02, 0.05, 0.04], R: { t: [-0.24, 0.20, 0.27], p: [0.3, -1, 0.3], roll: 0, fist: 1 }, L: { t: [0.25, 0.235, 0.32], p: [-0.3, -1, 0.3], roll: 0, fist: 1 } },
    lean: { lean: 0.2, yaw: 0, roll: 0, shrug: 0, head: [-0.1, 0, 0], R: { t: [0.40, 0.05, 0.52], p: [0.8, -0.6, -0.2], roll: 0, fist: 0 }, L: 'mir' },
    point: { lean: 0.06, yaw: -0.06, roll: 0, shrug: 0, head: [0, 0.07, -0.04], R: { t: [0.32, 0.38, 0.56], p: [0.7, -0.7, -0.2], roll: 0, fist: 1, point: 1 }, L: { t: [-0.06, 0.09, 0.42], p: [-0.8, -0.5, -0.1], roll: 0, fist: 1 } },
    chest: { lean: 0, yaw: 0, roll: 0, shrug: 0.3, head: [-0.06, 0, 0.05], R: { t: [-0.10, 0.20, 0.20], p: [0.8, -0.6, -0.4], roll: 0.5, fist: 0 }, L: { t: [-0.31, 0.05, 0.40], p: [-0.8, -0.6, -0.2], roll: 0, fist: 0 } },
    proud: { lean: -0.04, yaw: 0, roll: 0, shrug: 0, head: [-0.03, 0, 0.06], R: { t: [0.045, 0.085, 0.46], p: [0.8, -0.5, -0.1], roll: 0.3, fist: 1 }, L: { t: [-0.045, 0.07, 0.45], p: [-0.8, -0.5, -0.1], roll: -0.3, fist: 1 } },
  };
  function resolve(name) {
    const p = POSES[name] || POSES.rest; const Rr = p.R, Ll = p.L === 'mir' ? { t: mir(Rr.t), p: mir(Rr.p), roll: -Rr.roll, fist: Rr.fist, point: 0 } : p.L;
    return { lean: p.lean, yaw: p.yaw, roll: p.roll, shrug: p.shrug, head: p.head, R: Object.assign({ point: 0 }, Rr), L: Object.assign({ point: 0 }, Ll) };
  }
  function blend(a, b, k) {
    const m = (x, y) => x + (y - x) * k, v = (x, y) => x.map((e, i) => m(e, y[i]));
    const arm = (x, y) => ({ t: v(x.t, y.t), p: v(x.p, y.p), roll: m(x.roll, y.roll), fist: m(x.fist, y.fist), point: m(x.point, y.point) });
    return { lean: m(a.lean, b.lean), yaw: m(a.yaw, b.yaw), roll: m(a.roll, b.roll), shrug: m(a.shrug, b.shrug), head: v(a.head, b.head), R: arm(a.R, b.R), L: arm(a.L, b.L) };
  }
  const Y = new THREE.Vector3(0, 1, 0), _q = new THREE.Quaternion(), _qr = new THREE.Quaternion();
  function seg(o, a, b, roll) { const d = b.clone().sub(a), m = a.clone().add(b).multiplyScalar(0.5); o.position.copy(m); _q.setFromUnitVectors(Y, d.clone().normalize()); if (roll) { _qr.setFromAxisAngle(Y, roll); _q.multiply(_qr); } o.quaternion.copy(_q); }
  function applyPose(A, pose, side0) {
    A.T.rotation.set(pose.lean, pose.yaw, pose.roll); A.head.rotation.set(pose.head[0], pose.head[1], pose.head[2]);
    for (const side of ['L', 'R']) {
      const s = side === 'R' ? 1 : -1, a = pose[side], Sv = new THREE.Vector3(s * A.shoulder, 0.32 + pose.shrug * 0.04, 0), Tv = new THREE.Vector3(a.t[0], a.t[1], a.t[2]), pole = new THREE.Vector3(a.p[0], a.p[1], a.p[2]).normalize();
      const d = Tv.clone().sub(Sv); let len = d.length(); const mx = L1 + L2 - 0.004; if (len > mx) { d.multiplyScalar(mx / len); len = mx; } const dir = d.clone().normalize();
      const aa = (L1 * L1 - L2 * L2 + len * len) / (2 * len), h = Math.sqrt(Math.max(L1 * L1 - aa * aa, 0)); const pp = pole.clone().sub(dir.clone().multiplyScalar(pole.dot(dir))).normalize();
      const E = Sv.clone().add(dir.clone().multiplyScalar(aa)).add(pp.multiplyScalar(h)), Hn = Sv.clone().add(d), fd = Hn.clone().sub(E).normalize();
      const o = A.arms[side]; seg(o.up, Sv, E, 0); seg(o.fo, E, Hn, 0);
      o.cuff.position.copy(Hn).addScaledVector(fd, -0.015); o.cuff.quaternion.setFromUnitVectors(Y, fd);
      const hp = Hn.clone().addScaledVector(fd, 0.045); o.hand.position.copy(hp); _q.setFromUnitVectors(Y, fd); _qr.setFromAxisAngle(Y, a.roll * s); _q.multiply(_qr); o.hand.quaternion.copy(_q);
      o.hand.scale.set(1 - 0.08 * a.fist, 1 - 0.22 * a.fist, 1 + 0.9 * a.fist); o.hand.position.addScaledVector(fd, -0.012 * a.fist);
      o.finger.visible = a.point > 0.5; o.finger.position.copy(hp).addScaledVector(fd, 0.085).add(new THREE.Vector3(0, 0.012, 0)); o.finger.quaternion.setFromUnitVectors(Y, fd);
    }
  }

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
    const D = new THREE.Group(); scene.add(D); const un = (m) => m;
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
    const wt = woodTex('top'), wf = woodTex('front'); wt.repeat.set(2, 1); wf.repeat.set(2, 1);
    plane(D, 10, 1.2, mat(wt, null, { lit: 1 }), 0, 0, 0.12 + 0.0, -Math.PI / 2); mesh(D, cbox(10, 0.14, 1.3, 0.02), mat(woodTex('top'), null, { lit: 1 }), 0, -0.07, 0.1);
    plane(D, 10, 3, mat(wf, null, { lit: 1 }), 0, -1.5, 0.76);
    const lip = mesh(D, cbox(10, 0.05, 0.08, 0), mat(null, [110, 56, 32], { lit: 1 }), 0, 0.02, 0.72);
    // quelques accessoires sur le comptoir (visibles surtout au plan final)
    const prop = (x, col, h) => { mesh(D, cbox(0.1, h, 0.1, 0.01), mat(null, col, { lit: 1 }), x, h / 2 + 0.02, 0.5); mesh(D, cbox(0.012, 0.16, 0.012, 0), mat(null, [255, 255, 255], { lit: 0 }), x + 0.02, h + 0.1, 0.5, 0, 0, -0.3); mesh(D, cbox(0.07, 0.03, 0.07, 0), mat(null, [250, 90, 120], { lit: 0 }), x + 0.05, h + 0.18, 0.5); };
    prop(-1.25, [255, 160, 70], 0.16); prop(1.2, [250, 110, 140], 0.16);
    sky.sparkTex = starTex();
  }

  // ---------- état d'une image ----------
  const CH = {}, TRIO = { M: { x: -0.47, z: 0, yaw: 0.17 }, O: { x: 0, z: 0.1, yaw: 0 }, L: { x: 0.47, z: 0, yaw: -0.17 } };
  let SEQ = {};
  function buildSeq() {   // suites de poses par personnage : [{t, name}]
    SEQ = { M: [{ t: -1, name: 'rest' }], O: [{ t: -1, name: 'rest' }], L: [{ t: -1, name: 'rest' }] };
    for (const l of PLAN.lignes) { const cut = Math.max(0, l.t0 - 0.13); l.poses.forEach(([f, n], k) => SEQ[l.qui].push({ t: k === 0 ? cut + 0.22 : l.t0 + f * l.d, name: n })); }
    SEQ.M.push({ t: PLAN.trio + 0.05, name: 'joined' }); SEQ.O.push({ t: PLAN.trio + 0.05, name: 'crossed' }); SEQ.L.push({ t: PLAN.trio + 0.05, name: 'proud' });
  }
  function poseAt(key, t) {
    const s = SEQ[key]; let k = 0; for (let i = 0; i < s.length; i++) if (s[i].t <= t) k = i;
    const cur = resolve(s[k].name), prev = resolve(k > 0 ? s[k - 1].name : s[k].name); const p = clamp((t - s[k].t) / 0.16, 0, 1), st = Math.ceil(p * 3 - 1e-6) / 3;   // 3 paliers
    return blend(prev, cur, p >= 1 ? 1 : st);
  }
  function mouthState(key, f, t, line, trioK) {
    const C = PLAN.canaux[key], F = Math.min(f, C.jawOpen.length - 1), F1 = Math.max(0, F - 1);
    let jaw = 0.6 * C.jawOpen[F] + 0.4 * C.jawOpen[F1], smile = C.mouthSmile[F], close = C.mouthClose[F], fun = C.mouthFunnel[F];
    const sm = line && line.emotion === 'sourire' ? 0.9 : 0;
    let m = jaw < 0.10 ? 0 : jaw < 0.26 ? 1 : jaw < 0.5 ? 2 : 3; if (close > 0.7 && jaw < 0.3) m = 0; if (fun > 0.55 && jaw > 0.1 && jaw < 0.6) m = 6;
    if (sm > 0.5 || smile > 0.45) { m = m === 0 ? 4 : (m === 6 ? 2 : 5); }
    return m;
  }
  function faceState(key, t, line, speaking, grinK) {
    const f = Math.round(t * 30), C = PLAN.canaux[key], F = Math.min(f, C.jawOpen.length - 1);
    const st = { mouth: 0, blink: C.eyeBlink[F] > 0.55 ? 1 : 0, brow: 'n', wide: 0, squint: 0, gx: 0 };
    if (grinK != null) {   // plan final : sourire charismatique, dents blanches
      const u = t - (PLAN.trio + grinK);
      st.mouth = u < 0 ? 0 : u < 0.25 ? 4 : 5; st.brow = u < 0 ? 'n' : 'happy'; st.squint = u > 0.5 && u < 5 ? ((Math.floor(t * 2.5 + grinK * 3) % 7 === 0) ? 0 : 0) : 0; st.blink = 0; if (u > 0.55) st.squint = 0; if (u > 0.3 && u < 0.4) st.blink = 1; return st;
    }
    st.mouth = speaking ? mouthState(key, f, t, line) : (C.mouthSmile[F] > 0.45 ? 4 : 0);
    const em = line ? line.emotion : 'neutre';
    if (em === 'doute') st.brow = 'doubt'; else if (em === 'surpris') { st.brow = 'wide'; st.wide = 1; } else if (em === 'sourire') st.brow = 'happy';
    else if (C.browInnerUp[F] > 0.35) st.brow = 'up';
    if (key === 'L' && line && line.i === 9) st.brow = 'n';
    if (C.eyeWide[F] > 0.45) st.wide = 1; st.gx = 0;
    if (st.mouth >= 4 && st.mouth !== 6 && em === 'sourire') st.squint = st.mouth === 5 && !st.blink ? 1 : 0;
    return st;
  }
  const ease = u => u * u * (3 - 2 * u);
  let sparkles = [];
  function init(plan) {
    PLAN = plan; TRIS = 0;
    renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true, alpha: false }); renderer.setPixelRatio(1); renderer.setSize(W, H, false); renderer.outputEncoding = THREE.LinearEncoding; document.body.appendChild(renderer.domElement);
    rt = new THREE.WebGLRenderTarget(W, H, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: true });
    scene = new THREE.Scene(); scene.background = new THREE.Color(0x201030); camera = new THREE.PerspectiveCamera(Q.fov, W / H, 0.1, 700);
    buildDecor(); window.TRIS_DECOR = TRIS;
    for (const k of ['M', 'O', 'L']) { CH[k] = buildChar(k); scene.add(CH[k].root); }
    // étincelles du plan final
    const sm = mat(sky.sparkTex, null, { lit: 0 }); for (let i = 0; i < 6; i++) { const q = new THREE.Mesh(new THREE.PlaneGeometry(0.2, 0.2), sm); q.visible = false; q.frustumCulled = false; scene.add(q); sparkles.push(q); }
    buildSeq();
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
    window.TRIS_CHARS = { M: CH.M.tris, O: CH.O.tris, L: CH.L.tris }; window.pret = true;
  }
  function frame(t0) {
    const T = Math.min(t0, PLAN.freeze), Ti = Math.floor(T * 10) / 10, Tc = Math.floor(T * 15) / 15, T8 = Math.floor(T * 8) / 8, T4 = Math.floor(T * 4) / 4;
    let shot = PLAN.plans[0]; for (const p of PLAN.plans) if (T >= p.t0) shot = p; const trio = shot.qui === 'trio';
    const line = shot.ligne ? PLAN.lignes[shot.ligne - 1] : null;
    for (const k of ['M', 'O', 'L']) {
      const A = CH[k], vis = trio || shot.qui === k; A.root.visible = vis; if (!vis) continue;
      const e = PLAN.entrees[k]; let rise = 0; if (e > 0 || false) { const u = clamp((T - e - 0.02) / 0.5, 0, 1); rise = u >= 1 ? 0 : (1 - Math.min(1, Math.ceil(u * 5) / 5)) * -0.9 + (u > 0.55 && u < 1 ? 0.035 : 0); if (u <= 0) rise = -0.95; }
      const pz = trio ? TRIO[k] : { x: 0, z: 0, yaw: 0 }; A.root.position.set(pz.x, rise, pz.z); A.root.rotation.set(0, pz.yaw, 0);
      const pose = poseAt(k, Tc);   // les poses sont figées par paliers 15 Hz
      // respiration + petite oscillation (10 Hz)
      const sp = !trio && line && line.qui === k, breath = Math.sin(Ti * 2.2 + k.charCodeAt(0)) * 0.006, sway = Math.sin(Ti * 0.9 + k.charCodeAt(0) * 2) * 0.018;
      pose.lean += breath * 1.5; pose.yaw += sway * 0.5; pose.roll += sway * 0.3;
      const f = Math.min(Math.round(T * 30), PLAN.canaux[k].tete[0].length - 1), tt = PLAN.canaux[k].tete; const jawNow = PLAN.canaux[k].jawOpen[f];
      pose.head = [pose.head[0] + tt[0][f] * 0.012 + (sp ? jawNow * 0.03 : 0), pose.head[1] + tt[1][f] * 0.012, pose.head[2] + tt[2][f] * 0.012];
      if (trio) { pose.head[2] += (k === 'M' ? 0.05 : k === 'L' ? -0.06 : 0); }
      applyPose(A, pose); A.root.position.y += breath;
      const grinK = trio ? { M: 0.25, O: 0.5, L: 0.75 }[k] : null;
      const st = faceState(k, trio ? T : t0 > PLAN.freeze ? PLAN.freeze : T, trio ? null : (sp ? line : null), sp, grinK); A.faceMat.uniforms.uMap.value = faceTex(k, A.S, st);
      if (A.wheat) A.wheat.visible = true;
    }
    // caméra : frontale, poussée douce (15 Hz), un coup sec à l'impact
    const u = clamp((Tc - shot.t0) / Math.max(0.1, shot.t1 - shot.t0), 0, 1), dist = shot.d * (1 - shot.push * ease(u)); let cx = 0, shake = 0;
    const tImp = PLAN.impact + 0.0, ti = Tc - tImp; if (ti >= 0 && ti < 0.5 && shot.ligne === 9) shake = Math.sin(ti * 60) * 0.03 * (1 - ti / 0.5);
    const yaw = shot.yaw * Math.PI / 180, ty = trio ? 0.40 : 0.30, cy = shot.cy + (trio ? 0.0 : 0), tz = trio ? 0.05 : 0;
    camera.position.set(Math.sin(yaw) * dist + cx, cy + shake, tz + Math.cos(yaw) * dist); camera.lookAt(0, ty + shake * 0.5, tz); camera.updateMatrixWorld(true);
    // décor animé (pas à pas)
    sky.seas.forEach(s => { s.m.uniforms.uOff.value.x = (T8 * s.speed) % 1; }); sky.glit.uniforms.uOff.value.y = ((T8 * 0.25) % 1); sky.foam.position.z = -9.0 + Math.sin(T4 * 2.1) * 0.12;
    sky.palms.forEach((p, i) => { p.crown.rotation.z = Math.sin(T4 * 1.3 + i * 1.7) * 0.025; p.crown.rotation.y = Math.sin(T4 * 0.7 + i) * 0.05; });
    sky.bulbs.forEach(b => { const on = ((Math.floor(T * 3 + b.ph * 5) + (b.ph > 0.7 ? 1 : 0)) % 4) !== 3; b.b.scale.setScalar(on ? 1 : 0.7); });
    // étincelles sur les sourires du plan final
    sparkles.forEach((q, i) => { q.visible = false; });
    if (trio) { const ks = ['M', 'O', 'L']; sparkles.forEach((q, i) => { const k = ks[i % 3], A = CH[k], t = T - (PLAN.trio + [0.7, 1.0, 1.3][i % 3] + (i >= 3 ? 1.2 : 0)); if (t > 0 && t < 0.45) { const s = [0.3, 0.8, 1, 0.8, 0.4][Math.min(4, Math.floor(t / 0.09))]; q.visible = true; q.scale.setScalar(s * 0.9); q.position.set(TRIO[k].x + (i % 2 ? 0.17 : -0.17), 0.7 + (i >= 3 ? 0.06 : 0) + A.root.position.y, TRIO[k].z + 0.2); q.quaternion.copy(camera.quaternion); } }); }
    renderer.setRenderTarget(rt); renderer.setClearColor(0x201030, 1); renderer.clear(); renderer.render(scene, camera); renderer.setRenderTarget(null); renderer.render(postScene, postCam);
    return 0;
  }
  window.init = init; window.frame = frame; window.capture = () => renderer.domElement.toDataURL('image/png');
})();
