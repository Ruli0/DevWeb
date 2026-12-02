// carton.js : un personnage 2D découpé (RGBA nettoyé) + visage animé (PhotoHead) posé comme un « carton » dans la scène three.js du décor.
//   La tête animée est rendue dans une texture (RGBA : alpha = silhouette de la découpe, déformée avec le maillage), puis collée sur un plan
//   légèrement bombé (relief) avec un shader d'étalonnage : teinte de clé, contre-jour rose (gauche) / bleu (droite) peint sur le contour
//   (alpha érodé), fondu de bas, fondu d'exposition quand le personnage ne parle pas. Alpha-to-coverage (MSAA) = bords lisses.
(function (g) {
  const T = THREE, R = g.RENDU = g.RENDU || {};
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const PX = 0.85 / 1080;                       // mètres par pixel du portrait (carton de 0,85 m de large)

  const VERT = `
    varying vec2 vUv; varying float vZ;
    void main(){ vUv = uv; vZ = position.z; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;
  const FRAG = `
    uniform sampler2D map; uniform vec2 dpx;                  // dpx : un pixel du portrait en uv
    uniform vec3 key, shade, rimL, rimR; uniform float expo, rimK, rimW, speak, bottomDark, keyDir;
    varying vec2 vUv; varying float vZ;
    vec3 lin(vec3 c){ return mix(c/12.92, pow((c+0.055)/1.055, vec3(2.4)), step(0.04045, c)); }
    float A(vec2 o){ return texture2D(map, vUv + o * dpx).a; }
    void main(){
      vec4 t = texture2D(map, vUv); float a = t.a;
      if (a < 0.02) discard;
      vec3 c = lin(t.rgb);
      // clé chaude venant de la gauche (fenêtre), ombre froide à droite
      float k = smoothstep(0.05, 0.95, vUv.x * keyDir + (1.0 - keyDir) * 0.5 + (keyDir < 0.0 ? 1.0 : 0.0));
      c *= mix(key, shade, k * 0.9);
      c *= 0.80 + 0.20 * smoothstep(0.0, 0.30, vUv.y);                 // le bas passe dans l'ombre du bureau
      c *= mix(1.0, 0.72, bottomDark * (1.0 - smoothstep(0.0, 0.16, vUv.y)));
      // contre-jour : bord gauche rose, bord droit bleu, haut du crâne chaud (alpha érodé)
      float w = rimW;
      float eL = a * (1.0 - A(vec2(-w, 0.0))) + a * (1.0 - A(vec2(-0.5 * w, -0.5 * w))) * 0.6;
      float eR = a * (1.0 - A(vec2( w, 0.0))) + a * (1.0 - A(vec2( 0.5 * w, -0.5 * w))) * 0.6;
      float eT = a * (1.0 - A(vec2(0.0, -w)));
      float eL2 = a * (1.0 - A(vec2(-2.2 * w, 0.0))), eR2 = a * (1.0 - A(vec2(2.2 * w, 0.0)));
      float lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
      vec3 rim = rimL * (eL * 1.0 + eL2 * 0.55) + rimR * (eR * 1.0 + eR2 * 0.55) + (rimL + rimR) * 0.45 * eT;
      float edgeM = smoothstep(0.03, 0.10, vUv.x) * smoothstep(0.03, 0.10, 1.0 - vUv.x); c += rim * edgeM * rimK * (0.55 + 0.9 * (1.0 - smoothstep(0.1, 0.6, lum)));   // plus visible sur les costumes sombres
      c *= expo * mix(0.80, 1.0, speak);
      gl_FragColor = vec4(c, a);
    }`;

  class Carton {
    // o : { THREE, renderer, name, rgba (Image), hd (Image), landmarks, meta:{y0,y1}, x, z, tableY, relief, config }
    constructor(o) {
      this.o = o; this.name = o.name; this.r = o.renderer; const m = o.meta;
      this.y0 = m.y0; this.y1 = m.y1; this.h = (m.y1 - m.y0); this.wm = 1080 * PX; this.hm = this.h * PX;
      this.head = new PhotoHead({ THREE: T, image: o.rgba, imageHD: o.hd, landmarks: o.landmarks, view: { x: 0, y: m.y0, w: 1080, h: this.h }, config: Object.assign({}, o.config || {}) });
      this.rts = {}; this.level = 1; this.rt = null; this.speak = 0;
      const tex = new T.Texture(); this.tex = tex;
      // relief : carte de profondeur déduite de l'alpha (flou large) -> plan bombé de 5 cm au plus
      const nx = 54, ny = Math.round(nx * this.h / 1080 * 1.0 * 1.0) * 2, geo = new T.PlaneGeometry(this.wm, this.hm, nx, ny);
      this.geo = geo; this.relief = o.relief == null ? 0.05 : o.relief; this.buildRelief(o.rgba, nx, ny);
      this.mat = new T.ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, side: T.DoubleSide, transparent: false, alphaToCoverage: true,
        uniforms: { map: { value: null }, dpx: { value: new T.Vector2(1 / 1080, 1 / this.h) }, key: { value: new T.Vector3(1.06, 0.97, 0.85) }, shade: { value: new T.Vector3(0.88, 0.92, 1.02) },
          rimL: { value: new T.Vector3(1.0, 0.34, 0.56) }, rimR: { value: new T.Vector3(0.28, 0.5, 1.0) }, expo: { value: 1.25 }, rimK: { value: 0.30 }, rimW: { value: 3.0 }, speak: { value: 1 }, bottomDark: { value: 1 }, keyDir: { value: 1 } } });
      this.mesh = new T.Mesh(geo, this.mat); this.mesh.frustumCulled = false;
      this.mesh.position.set(o.x, o.tableY - 0.016 + this.hm / 2, o.z); this.mesh.name = 'carton-' + o.name;
      this.center = new T.Vector3(o.x, o.tableY + 0.5, o.z);
      o.scene.add(this.mesh); this.mesh.updateMatrixWorld(true);
    }
    buildRelief(img, nx, ny) {
      const c = document.createElement('canvas'), cw = 108, ch = Math.round(108 * this.h / 1080), x = c.getContext('2d'); c.width = cw; c.height = ch;
      x.fillStyle = '#000'; x.fillRect(0, 0, cw, ch); x.drawImage(img, 0, this.y0, 1080, this.h, 0, 0, cw, ch);
      // l'alpha est dans le canal alpha : on le lit via un second canvas
      const d = x.getImageData(0, 0, cw, ch).data; const a = new Float32Array(cw * ch); const c2 = document.createElement('canvas'); c2.width = cw; c2.height = ch; const x2 = c2.getContext('2d'); x2.clearRect(0, 0, cw, ch); x2.drawImage(img, 0, this.y0, 1080, this.h, 0, 0, cw, ch); const d2 = x2.getImageData(0, 0, cw, ch).data;
      for (let i = 0; i < cw * ch; i++) a[i] = d2[4 * i + 3] / 255;
      const blur = (src, r) => { const t = new Float32Array(src.length), o = new Float32Array(src.length);
        for (let j = 0; j < ch; j++) for (let i = 0; i < cw; i++) { let s = 0, n = 0; for (let u = -r; u <= r; u++) { const ii = i + u; if (ii >= 0 && ii < cw) { s += src[j * cw + ii]; n++; } else n++; } t[j * cw + i] = s / n; }
        for (let j = 0; j < ch; j++) for (let i = 0; i < cw; i++) { let s = 0, n = 0; for (let u = -r; u <= r; u++) { const jj = j + u; if (jj >= 0 && jj < ch) s += t[jj * cw + i]; n++; } o[j * cw + i] = s / n; } return o; };
      let b = blur(blur(a, 4), 4);
      const pos = this.geo.attributes.position, uv = this.geo.attributes.uv;
      for (let k = 0; k < pos.count; k++) { const u = uv.getX(k), v = uv.getY(k); const i = clamp(Math.round(u * (cw - 1)), 0, cw - 1), j = clamp(Math.round((1 - v) * (ch - 1)), 0, ch - 1);
        const q = clamp((b[j * cw + i] - 0.15) / 0.75, 0, 1); pos.setZ(k, this.relief * Math.pow(q, 1.4) * (0.4 + 0.6 * clamp(v * 2.2, 0, 1))); }
      pos.needsUpdate = true; this.geo.computeBoundingSphere();
    }
    getRT(level) {
      const key = level.toFixed(3); if (this.rts[key]) return this.rts[key];
      const rt = new T.WebGLRenderTarget(Math.round(1080 * level), Math.round(this.h * level), { format: T.RGBAFormat, type: T.UnsignedByteType, minFilter: T.LinearMipmapLinearFilter, magFilter: T.LinearFilter, generateMipmaps: true, depthBuffer: true, stencilBuffer: false });
      rt.texture.anisotropy = 4; return (this.rts[key] = rt);
    }
    // niveau de résolution selon la taille à l'écran (largeur du carton en pixels de l'image rendue)
    choisirNiveau(cam, W, H) {
      const d = cam.position.distanceTo(this.center), vf = cam.fov * Math.PI / 180, hf = 2 * Math.atan(Math.tan(vf / 2) * W / H), sw = W * this.wm / (2 * d * Math.tan(hf / 2));
      const need = clamp(sw * 1.2 / 1080, 0.3, 1); return [0.375, 0.5, 0.625, 0.75, 0.875, 1].find((l) => l >= need) || 1;
    }
    visible(cam) { cam.updateMatrixWorld(); cam.matrixWorldInverse.copy(cam.matrixWorld).invert(); const f = new T.Frustum().setFromProjectionMatrix(new T.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); return f.intersectsObject(this.mesh); }
    // animation + rendu de la tête dans la texture
    renderHead(t, params, level) {
      this.head.update(t, params); const rt = this.getRT(level), r = this.r;
      const prev = r.getRenderTarget(), cc = new T.Color(), ca = r.getClearAlpha(); r.getClearColor(cc);
      r.setRenderTarget(rt); r.setClearColor(0x000000, 0); r.clear(true, true, false); this.head.render(r, null);
      r.setRenderTarget(prev); r.setClearColor(cc, ca);
      this.mat.uniforms.map.value = rt.texture; this.level = level;
    }
  }
  R.Carton = Carton;
})(window);
