// carton.js : un personnage 2D découpé (RGBA nettoyé) + visage animé (PhotoHead) posé comme un « carton » dans la scène three.js du décor.
//   La tête animée est rendue dans une texture (RGBA : alpha = silhouette de la découpe, déformée avec le maillage), puis collée sur un plan
//   légèrement bombé (relief) avec un shader d'étalonnage : teinte de clé, contre-jour rose (gauche) / bleu (droite) peint sur le contour
//   (alpha érodé), fondu de bas, fondu d'exposition quand le personnage ne parle pas. Alpha-to-coverage (MSAA) = bords lisses.
(function (g) {
  const T = THREE, R = g.RENDU = g.RENDU || {};
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const PX = 0.85 / 1080;                       // mètres par pixel du portrait (carton de 0,85 m de large)

  // déformation douce du carton (déterministe, ancrée au bas) : respiration, sway, penché, haussement d'épaules, mains
  const DEFORM = `
    uniform float hm, breath, sway, lean, shrug, tableY, mir, rise; uniform vec4 hand; uniform vec2 cuff;
    varying vec2 vUv; varying vec3 vW; varying float vH;
    vec3 deform(vec3 p, vec2 uv){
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
    void main(){
      vUv = uv; vec4 w = modelMatrix * vec4(deform(position, uv), 1.0); vH = w.y - tableY;
      if (mir > 0.5) w.y = 2.0 * tableY - w.y;
      vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w;
    }`;
  const FRAG = `
    uniform sampler2D map, bgTex; uniform vec2 dpx, invRes;                  // dpx : un pixel du portrait en uv
    uniform vec3 key, shade, rimL, rimR, wrapL, wrapR, lift; uniform float appear, expo, rimK, rimW, speak, bottomDark, keyDir, wrapK;
    varying vec2 vUv; varying vec3 vW; varying float vH;
    vec3 lin(vec3 c){ return mix(c/12.92, pow((c+0.055)/1.055, vec3(2.4)), step(0.04045, c)); }
    float A(vec2 o, float b){ return texture2D(map, vUv + o * dpx, b).a; }
    void main(){
      vec4 t = texture2D(map, vUv); float a = t.a;
      // bord adouci : on mélange l'alpha net et un alpha légèrement flou
      float ab1 = texture2D(map, vUv, 1.3).a; a = smoothstep(0.04, 0.96, mix(a, ab1, 0.55));
      a *= appear; if (a < 0.02) discard;
      vec3 c = lin(t.rgb);
      float k = smoothstep(0.05, 0.95, vUv.x * keyDir + (1.0 - keyDir) * 0.5 + (keyDir < 0.0 ? 1.0 : 0.0));
      c *= mix(key, shade, k * 0.9);
      c *= 0.80 + 0.20 * smoothstep(0.0, 0.30, vUv.y);
      c *= mix(1.0, 0.72, bottomDark * (1.0 - smoothstep(0.0, 0.16, vUv.y)));
      // contre-jour très doux (alpha flou, large) : plus de liseré net
      float w = rimW, ba = 2.2;
      float eL = a * (1.0 - A(vec2(-w, 0.0), ba)), eR = a * (1.0 - A(vec2(w, 0.0), ba)), eT = a * (1.0 - A(vec2(0.0, -w), ba));
      float lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
      vec3 rim = rimL * eL + rimR * eR + (rimL + rimR) * 0.4 * eT;
      float edgeM = smoothstep(0.03, 0.10, vUv.x) * smoothstep(0.03, 0.10, 1.0 - vUv.x);
      c += rim * edgeM * rimK * (0.55 + 0.9 * (1.0 - smoothstep(0.1, 0.6, lum)));
      c *= expo * mix(0.80, 1.0, speak);
      // light wrap : la lumière du décor (derrière le carton) déborde un peu sur les contours
      vec3 bg = texture2D(bgTex, gl_FragCoord.xy * invRes, 1.5).rgb;
      float ab = texture2D(map, vUv, 2.6).a;
      float e = clamp((0.88 - ab) * 2.6, 0.0, 1.0); e = e * e * (3.0 - 2.0 * e) * edgeM;
      float side = clamp(0.5 + 0.5 * (eR - eL) * 3.0, 0.0, 1.0);
      vec3 wr = mix(wrapL, wrapR, side);
      c = mix(c, c * 0.8 + bg * wr * 0.55, e * wrapK);
      c += lift * (1.0 - clamp(lum * 2.5, 0.0, 1.0));              // noirs relevés vers l'ambiance du décor
      gl_FragColor = vec4(c, a);
    }`;
  // reflet sur le plateau : copie miroir floue (mip), dégradé vertical, à faible alpha ; coupée au bord de la table
  const FRAG_MIR = `
    uniform sampler2D map; uniform vec3 key, shade, tint; uniform float expo, alpha, tableY, zMax, reach, keyDir, appear;
    varying vec2 vUv; varying vec3 vW; varying float vH;
    vec3 lin(vec3 c){ return mix(c/12.92, pow((c+0.055)/1.055, vec3(2.4)), step(0.04045, c)); }
    void main(){
      if (cameraPosition.y < tableY + 0.05) discard;
      if (vH < 0.0 || appear < 0.02) discard;
      float f = clamp(vH / reach, 0.0, 1.0);
      vec4 t = texture2D(map, vUv, 1.6 + 3.2 * f);
      if (t.a < 0.02) discard;
      vec3 col = lin(t.rgb / max(t.a, 0.05));
      vec3 d = vW - cameraPosition; float s = (tableY - cameraPosition.y) / d.y;
      vec3 hit = cameraPosition + s * d;
      if (s <= 0.0 || s >= 1.0 || hit.z > zMax) discard;
      float zf = 1.0 - smoothstep(zMax - 0.12, zMax, hit.z);
      float graz = 1.0 - abs(normalize(d).y);
      float fr = mix(0.55, 1.2, graz * graz);
      float g = pow(1.0 - f, 1.7);
      float k = smoothstep(0.05, 0.95, vUv.x * keyDir + (1.0 - keyDir) * 0.5 + (keyDir < 0.0 ? 1.0 : 0.0));
      col *= mix(key, shade, k * 0.9) * expo * 0.8 * tint;
      gl_FragColor = vec4(col, clamp(t.a * g * alpha * fr * zf * appear, 0.0, 1.0));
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
      const U = this.U = { hm: { value: this.hm }, breath: { value: 0 }, sway: { value: 0 }, lean: { value: 0 }, shrug: { value: 0 }, rise: { value: 0 }, appear: { value: 1 }, tableY: { value: o.tableY }, mir: { value: 0 }, hand: { value: new T.Vector4() }, cuff: { value: new T.Vector2() } };
      const bgDefault = new T.DataTexture(new Uint8Array([40, 40, 40, 255]), 1, 1); bgDefault.needsUpdate = true;
      this.mat = new T.ShaderMaterial({ vertexShader: DEFORM, fragmentShader: FRAG, side: T.DoubleSide, transparent: false, alphaToCoverage: true,
        uniforms: Object.assign({ map: { value: null }, bgTex: { value: bgDefault }, invRes: { value: new T.Vector2(1 / 1080, 1 / 1920) }, dpx: { value: new T.Vector2(1 / 1080, 1 / this.h) }, key: { value: new T.Vector3(1.06, 0.97, 0.85) }, shade: { value: new T.Vector3(0.88, 0.92, 1.02) },
          rimL: { value: new T.Vector3(1.0, 0.34, 0.56) }, rimR: { value: new T.Vector3(0.28, 0.5, 1.0) }, wrapL: { value: new T.Vector3(1.0, 0.9, 0.8) }, wrapR: { value: new T.Vector3(0.85, 0.95, 1.1) }, lift: { value: new T.Vector3(0.004, 0.004, 0.006) },
          expo: { value: 1.25 }, rimK: { value: 0.18 }, rimW: { value: 5.0 }, wrapK: { value: 0.5 }, speak: { value: 1 }, bottomDark: { value: 1 }, keyDir: { value: 1 } }, U) });
      this.mesh = new T.Mesh(geo, this.mat); this.mesh.frustumCulled = false;
      this.mesh.position.set(o.x, o.tableY - 0.016 + this.hm / 2, o.z); this.mesh.name = 'carton-' + o.name;
      // reflet sur le plateau (mêmes sommets déformés, miroir par rapport au plan de la table)
      const UM = Object.assign({}, U, { mir: { value: 1 } });
      this.matMir = new T.ShaderMaterial({ vertexShader: DEFORM, fragmentShader: FRAG_MIR, side: T.DoubleSide, transparent: true, depthTest: false, depthWrite: false,
        uniforms: Object.assign({ map: { value: null }, key: this.mat.uniforms.key, shade: this.mat.uniforms.shade, tint: { value: new T.Vector3(0.9, 0.92, 0.95) }, expo: this.mat.uniforms.expo, keyDir: this.mat.uniforms.keyDir, alpha: { value: 0.34 }, zMax: { value: 0.74 }, reach: { value: 0.30 } }, UM) });
      this.mirror = new T.Mesh(geo, this.matMir); this.mirror.frustumCulled = false; this.mirror.position.copy(this.mesh.position); this.mirror.renderOrder = 5;
      this.center = new T.Vector3(o.x, o.tableY + 0.5, o.z);
      o.scene.add(this.mesh, this.mirror); this.mesh.updateMatrixWorld(true); this.mirror.updateMatrixWorld(true);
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
    // état du corps (déterministe) : b = {breath, sway (m), lean 0..1, shrug 0..1, hx, hy, hz (m)}
    body(b) { const u = this.U; u.breath.value = b.breath; u.sway.value = b.sway; u.lean.value = b.lean; u.shrug.value = b.shrug; u.hand.value.set(b.hx, b.hy, b.hr || 0, b.hs || 0); u.cuff.value.set(b.cx || 0, b.cy || 0); }
    place(x, z) { this.mesh.position.x = this.mirror.position.x = x; this.mesh.position.z = this.mirror.position.z = z; this.mesh.updateMatrixWorld(true); this.mirror.updateMatrixWorld(true); this.center.x = x; }
    visible(cam) { cam.updateMatrixWorld(); cam.matrixWorldInverse.copy(cam.matrixWorld).invert(); const f = new T.Frustum().setFromProjectionMatrix(new T.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); return f.intersectsObject(this.mesh); }
    // animation + rendu de la tête dans la texture
    renderHead(t, params, level) {
      this.head.update(t, params); const rt = this.getRT(level), r = this.r;
      const prev = r.getRenderTarget(), cc = new T.Color(), ca = r.getClearAlpha(); r.getClearColor(cc);
      r.setRenderTarget(rt); r.setClearColor(0x000000, 0); r.clear(true, true, false); this.head.render(r, null);
      r.setRenderTarget(prev); r.setClearColor(cc, ca);
      this.mat.uniforms.map.value = rt.texture; this.matMir.uniforms.map.value = rt.texture; this.level = level;
    }
  }
  R.Carton = Carton;
})(window);
