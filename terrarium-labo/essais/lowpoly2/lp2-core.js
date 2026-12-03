// lowpoly2 : noyau (PS2 « charismatique »). Rendu interne 540x960, éclairage par sommet adouci (clé chaude + remplissage + contre-jour orange + reflet),
// textures bilinéaires (peintes / échantillonnées sur les portraits), vertex snapping léger, post : étalonnage + tramage Bayer doux + grain.
window.LP = (function () {
  const W = 540, H = 960;
  const Q = (window.OPTS = Object.assign({ grid: 1.0, levels: [56, 60, 56], dither: 0.7, grain: 0.035, gags: 0, fov: 28, msaa: 4 }, window.OPTS || {}));
  const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
  const U = {
    uGrid: { value: new THREE.Vector2(W * Q.grid * 0.5, H * Q.grid * 0.5) },
    uKeyDir: { value: new THREE.Vector3(0.42, 0.5, 0.75).normalize() }, uKeyCol: { value: new THREE.Vector3(0.72, 0.60, 0.50) },
    uFillDir: { value: new THREE.Vector3(-0.7, 0.1, 0.5).normalize() }, uFillCol: { value: new THREE.Vector3(0.20, 0.17, 0.30) },
    uAmb: { value: new THREE.Vector3(0.50, 0.42, 0.50) }, uAmb2: { value: new THREE.Vector3(0.34, 0.26, 0.36) },
    uRimDir: { value: new THREE.Vector3(0.55, 0.35, -0.75).normalize() }, uRimCol: { value: new THREE.Vector3(1.0, 0.55, 0.22) },
  };
  function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  const VS = `
uniform vec2 uGrid; uniform vec3 uKeyDir, uKeyCol, uFillDir, uFillCol, uAmb, uAmb2, uRimDir, uRimCol; uniform float uLit, uSpec, uRim;
attribute float aSpec; varying vec2 vUv; varying vec3 vCol; varying vec3 vSp;
void main(){
  vec4 wp = modelMatrix*vec4(position,1.0);
  vec3 n = normalize(mat3(modelMatrix)*normal);
  vec3 V = normalize(cameraPosition-wp.xyz);
  float k = max(dot(n,uKeyDir),0.0), f = max(dot(n,uFillDir),0.0);
  vec3 lit = mix(uAmb2,uAmb,n.y*0.5+0.5) + uKeyCol*k + uFillCol*f;
  float rim = pow(1.0-max(dot(n,V),0.0),2.2)*max(dot(n,uRimDir)*0.7+0.4,0.0);
  vCol = mix(vec3(1.0), lit + uRimCol*rim*uRim, uLit);
  vec3 h = normalize(uKeyDir+V); float sp = pow(max(dot(n,h),0.0), 22.0)*(uSpec+aSpec);
  vSp = uKeyCol*sp*uLit*1.6;
  vec4 p = projectionMatrix*viewMatrix*wp;
  if(p.w>0.01){ vec2 ndc=p.xy/p.w; ndc=floor(ndc*uGrid+0.5)/uGrid; p.xy=ndc*p.w; }
  gl_Position=p; vUv=uv;
}`;
  const FS = `
uniform sampler2D uMap; uniform vec3 uTint; uniform vec2 uOff; uniform float uAlpha, uOpa;
varying vec2 vUv; varying vec3 vCol; varying vec3 vSp;
void main(){
  vec4 t = texture2D(uMap, vUv+uOff); if(t.a<uAlpha) discard;
  gl_FragColor = vec4(t.rgb*uTint*vCol + vSp, uOpa);
}`;
  function canvas(w, h) { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; }
  function tex(c, o) { o = o || {}; const t = c.isTexture ? c : new THREE.CanvasTexture(c); t.magFilter = THREE.LinearFilter; t.minFilter = o.mip ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter; t.generateMipmaps = !!o.mip; if (o.repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping; if (o.nearest) t.magFilter = t.minFilter = THREE.NearestFilter; t.anisotropy = 4; return t; }
  const rgb = (c, d, a) => { d = d || 0; return a == null ? `rgb(${clamp(c[0] + d, 0, 255) | 0},${clamp(c[1] + d, 0, 255) | 0},${clamp(c[2] + d, 0, 255) | 0})` : `rgba(${clamp(c[0] + d, 0, 255) | 0},${clamp(c[1] + d, 0, 255) | 0},${clamp(c[2] + d, 0, 255) | 0},${a})`; };
  const mix = (a, b, k) => a.map((v, i) => v + (b[i] - v) * k);
  const WHITE = (() => { const c = canvas(2, 2), g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, 2, 2); return tex(c); })();
  function mat(map, tint, o) {
    o = o || {}; tint = tint || [255, 255, 255];
    const op = o.opa == null ? 1 : o.opa; return new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: FS, transparent: op < 1, depthWrite: op >= 1, side: o.double ? THREE.DoubleSide : THREE.FrontSide,
      uniforms: Object.assign({}, U, { uMap: { value: map || WHITE }, uTint: { value: new THREE.Vector3(tint[0] / 255, tint[1] / 255, tint[2] / 255) }, uLit: { value: o.lit == null ? 1 : o.lit },
        uSpec: { value: o.spec || 0 }, uRim: { value: o.rim == null ? 1 : o.rim }, uAlpha: { value: o.alpha == null ? 0.5 : o.alpha }, uOpa: { value: op }, uOff: { value: new THREE.Vector2() } }) });
  }
  let TRIS = 0;
  const trisOf = (g) => (g.index ? g.index.count : g.attributes.position.count) / 3;
  function mesh(parent, geo, m, x, y, z, rx, ry, rz, count) {
    const o = new THREE.Mesh(geo, m); o.position.set(x || 0, y || 0, z || 0); o.rotation.set(rx || 0, ry || 0, rz || 0); parent.add(o); o.frustumCulled = false; if (count !== false) TRIS += trisOf(geo); return o;
  }
  function plane(parent, w, h, m, x, y, z, rx) { return mesh(parent, new THREE.PlaneGeometry(w, h), m, x, y, z, rx || 0, 0, 0); }
  function cbox(w, h, d) { return new THREE.BoxGeometry(w, h, d); }
  return { W, H, Q, U, clamp, rng, canvas, tex, rgb, mix, mat, mesh, plane, cbox, WHITE, trisOf, get TRIS() { return TRIS; }, set TRIS(v) { TRIS = v; }, addTris(n) { TRIS += n; } };
})();
