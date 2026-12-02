// look.js : « look PS2/PS3 cinématique » appliqué par-dessus des GLB existants (three.js r149, script classique, global LookPS3).
//   LookPS3.PRESETS['ps3-cinematique'] ; LookPS3.preset(nom, surcharges)
//   LookPS3.convertir(racine, P)   : matériaux PBR -> Phong sans spéculaire (éclairage baked), textures réduites, peau/costume regradés, facettes
//   LookPS3.eclairage(scene, o)    : hémisphérique + 1 directionnelle dure, pas d'ombres
//   new LookPS3.Post(renderer, P)  : rendu basse résolution interne -> agrandi (flou + netteté + bloom léger + grain + vignette + dither)
//   LookPS3.cv(w,h,fn,opts)        : texture canvas peinte (espace gamma, sans mipmap)
// Flux couleur volontairement « gamma » (comme une PS2) : pas de sRGB/linéaire, pas de tone mapping.
(function (g) {
  'use strict';
  const T = THREE;
  const L = g.LookPS3 = {};
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const sm = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  const rng = L.rng = (s) => () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);

  L.PRESETS = {
    'ps3-cinematique': {
      interne: [540, 960], sortie: [1080, 1920],
      tex: { body: 512, head: 384, hair: 128, autre: 64 }, niveaux: 40, // taille max des textures ; niveaux de couleur par canal (posterisation douce)
      facette: 0.55,                                   // 0 = normales lisses, 1 = facettes pleines
      peau: { ombre: [0.27, 0.15, 0.08], clair: [0.90, 0.63, 0.38], force: 0.92, lissage: 1 },
      costume: { contraste: 1.5, pivot: 0.12, rayures: 1.9, chaud: [1.04, 1.0, 0.97] },
      chemise: [0.70, 0.78, 1.0],                      // teinte multipliée sur les pixels clairs peu saturés (chemise bleu-lavande)
      cheveux: { gain: 0.55, reflet: [0.10, 0.12, 0.17] },
      lumiere: { ciel: 0xfff2dd, sol: 0x8a6a4a, hemi: 1.0, cle: 0.85, clePos: [1.5, 2.8, 2.5], cleCoul: 0xffe2bd },
      post: { flou: 0.45, nettete: 0.75, bloom: 0.16, bloomSeuil: 0.72, grain: 0.04, vignette: 0.32, saturation: 1.2, contraste: 1.08, chaud: [1.05, 1.0, 0.93], noir: [0.015, 0.015, 0.03], dither: 1, niveaux: 48, letterbox: 0 },
    },
  };
  L.preset = (nom, o) => { const b = JSON.parse(JSON.stringify(L.PRESETS[nom || 'ps3-cinematique'])); const m = (a, c) => { for (const k in c) { if (c[k] && typeof c[k] === 'object' && !Array.isArray(c[k])) m(a[k] = a[k] || {}, c[k]); else a[k] = c[k]; } return a; }; return m(b, o || {}); };

  // ---------------------------------------------------------------- textures peintes
  L.cv = (w, h, f, o) => { o = o || {}; const c = document.createElement('canvas'); c.width = w; c.height = h; f(c.getContext('2d'), w, h);
    const t = new T.CanvasTexture(c); t.encoding = T.LinearEncoding; t.generateMipmaps = false; t.minFilter = t.magFilter = o.nearest ? T.NearestFilter : T.LinearFilter; t.anisotropy = 1;
    if (o.repeat) t.wrapS = t.wrapT = T.RepeatWrapping; return t; };
  // dessin « bruit de peinture » : petits traits aléatoires clairs/sombres, pour casser les aplats
  L.grainer = (c, w, h, n, a, s) => { const r = rng(s || 3); for (let i = 0; i < n; i++) { c.fillStyle = `rgba(${r() > 0.5 ? '255,255,255' : '0,0,0'},${r() * a})`; c.fillRect(r() * w, r() * h, 1 + r() * 3, 1 + r() * 3); } };

  // ---------------------------------------------------------------- conversion des matériaux
  const imgDe = (m) => m && m.map && m.map.image;
  function reduire(img, taille, traiter) {
    const w0 = img.width || img.naturalWidth, h0 = img.height || img.naturalHeight; const k = Math.min(1, taille / Math.max(w0, h0));
    const w = Math.max(8, Math.round(w0 * k)), h = Math.max(8, Math.round(h0 * k));
    const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(img, 0, 0, w, h);
    if (traiter) { const d = x.getImageData(0, 0, w, h); traiter(d.data, w, h); x.putImageData(d, 0, 0); } return c;
  }
  const mixc = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
  // regrade pixel : mode 'peau' (toute la texture visage, sauf zones très sombres/rouges), 'corps' (costume + chemise + mains)
  function regrader(P, mode) {
    const pe = P.peau, co = P.costume, Q = P.niveaux || 0, ch = P.chemise;
    return (d) => {
      for (let i = 0; i < d.length; i += 4) {
        let r = d[i] / 255, g = d[i + 1] / 255, b = d[i + 2] / 255; const lum = 0.3 * r + 0.59 * g + 0.11 * b, mx = Math.max(r, g, b), mn = Math.min(r, g, b), sat = mx > 0 ? (mx - mn) / mx : 0;
        const orange = r > g * 1.08 && g > b * 1.02 && g > 0.52 * r && lum > 0.2 && sat > 0.18 && sat < 0.75;
        const peau = mode === 'peau' ? (lum > 0.13 && g > 0.42 * r) : orange && lum > 0.26;
        if (peau) {
          const t = sm(0.12, 0.85, lum), tc = mixc(pe.ombre, pe.clair, t), f = pe.force * (mode === 'peau' ? clamp((lum - 0.1) * 6, 0, 1) : 1);
          r += (tc[0] - r) * f; g += (tc[1] - g) * f; b += (tc[2] - b) * f;
        } else if (mode === 'corps') {
          if (lum < 0.30 && sat < 0.35) { // costume sombre : contraste des rayures, ton chaud
            const l2 = clamp(co.pivot + (lum - co.pivot) * co.contraste * (lum > co.pivot ? co.rayures / co.contraste : 1), 0.02, 0.9), k = lum > 0.001 ? l2 / lum : 1;
            r = clamp(r * k * co.chaud[0], 0, 1); g = clamp(g * k * co.chaud[1], 0, 1); b = clamp(b * k * co.chaud[2], 0, 1);
          } else if (lum > 0.5 && sat < 0.2 && ch) { r *= ch[0]; g *= ch[1]; b *= ch[2]; } // chemise claire -> bleu lavande
          else if (r > 1.6 * g && r > 1.6 * b) { r = clamp(r * 1.1, 0, 1); } // cravate rouge un peu plus profonde
        }
        if (Q) { r = Math.round(r * (Q - 1)) / (Q - 1); g = Math.round(g * (Q - 1)) / (Q - 1); b = Math.round(b * (Q - 1)) / (Q - 1); }
        d[i] = r * 255; d[i + 1] = g * 255; d[i + 2] = b * 255;
      }
    };
  }
  function tex(canvas, src) { const t = new T.CanvasTexture(canvas); t.encoding = T.LinearEncoding; t.flipY = src ? src.flipY : false; t.wrapS = src ? src.wrapS : T.RepeatWrapping; t.wrapT = src ? src.wrapT : T.RepeatWrapping; t.generateMipmaps = false; t.minFilter = t.magFilter = T.LinearFilter; t.anisotropy = 1; return t; }

  function patchFacettes(mat, k) {
    mat.onBeforeCompile = (sh) => {
      sh.uniforms.uFacette = { value: k };
      sh.fragmentShader = 'uniform float uFacette;\n' + sh.fragmentShader.replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\n' +
        '{ vec3 fn = normalize(cross(dFdx(vViewPosition), dFdy(vViewPosition))); if (dot(fn, normal) < 0.0) fn = -fn; normal = normalize(mix(normal, fn, uFacette)); }');
    };
    mat.customProgramCacheKey = () => 'ps3facette';
  }

  const memo = new Map();
  function convMat(m, P) {
    if (memo.has(m)) return memo.get(m);
    const nom = (m.name || '').toLowerCase(), T0 = P.tex; let out;
    const base = { shininess: 0, specular: 0x000000, flatShading: false };
    if (/hair/.test(nom)) {
      const img = imgDe(m), c = img ? reduire(img, T0.hair, (d) => { const hc = P.cheveux; for (let i = 0; i < d.length; i += 4) { const lum = (0.3 * d[i] + 0.59 * d[i + 1] + 0.11 * d[i + 2]) / 255, v = Math.pow(lum, 0.8) * hc.gain; d[i] = (v + hc.reflet[0] * lum) * 255; d[i + 1] = (v + hc.reflet[1] * lum) * 255; d[i + 2] = (v + hc.reflet[2] * lum) * 255; } }) : null;
      out = new T.MeshPhongMaterial(Object.assign(base, { map: c ? tex(c, m.map) : null, color: 0xffffff, alphaTest: m.alphaTest || 0.5, side: T.DoubleSide, transparent: false }));
      patchFacettes(out, P.facette * 0.5);
    } else if (/eye/.test(nom)) {
      const img = imgDe(m); out = new T.MeshBasicMaterial({ map: img ? tex(reduire(img, T0.autre * 2), m.map) : null, color: 0xe8e8e8 });
    } else if (/head|face|visage/.test(nom) || /body|corps/.test(nom)) {
      const img = imgDe(m), tete = /head|face|visage/.test(nom), taille = tete ? T0.head : T0.body;
      const c = img ? reduire(img, taille, regrader(P, tete ? 'peau' : 'corps')) : null;
      out = new T.MeshPhongMaterial(Object.assign(base, { map: c ? tex(c, m.map) : null, color: 0xffffff, skinning: false }));
      patchFacettes(out, P.facette);
    } else { // montre, pochette...
      const img = imgDe(m); out = new T.MeshPhongMaterial(Object.assign(base, { map: img ? tex(reduire(img, T0.autre), m.map) : null, color: m.color ? m.color.clone() : 0xffffff, specular: /steel|metal/.test(nom) ? 0x555555 : 0x000000, shininess: /steel/.test(nom) ? 30 : 0 }));
      patchFacettes(out, P.facette);
    }
    out.name = m.name; memo.set(m, out); return out;
  }
  L.convertir = function (racine, P) {
    P = P || L.preset(); memo.clear();
    racine.traverse((n) => { if (!n.isMesh) return; n.castShadow = false; n.receiveShadow = false;
      n.material = Array.isArray(n.material) ? n.material.map((m) => convMat(m, P)) : convMat(n.material, P); });
    return racine;
  };
  // teinte globale de la lumière : hémisphérique + 1 directionnelle dure, sans ombre
  L.eclairage = function (scene, o) {
    o = Object.assign({ ciel: 0xfff2dd, sol: 0x8a6a4a, hemi: 1, cle: 0.85, clePos: [1.5, 2.8, 2.5], cleCoul: 0xffe2bd, cible: [0, 1, 0] }, o || {});
    const h = new T.HemisphereLight(o.ciel, o.sol, o.hemi), d = new T.DirectionalLight(o.cleCoul, o.cle); d.position.set(...o.clePos); d.target.position.set(...o.cible); d.castShadow = false;
    scene.add(h, d, d.target); return { hemi: h, cle: d };
  };

  // ---------------------------------------------------------------- post-process : rendu interne -> sortie
  const VS = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
  const FS = `precision highp float; varying vec2 vUv; uniform sampler2D tex; uniform vec2 uPx; uniform vec2 uSortie; uniform float uT;
    uniform float uFlou, uNet, uBloom, uSeuil, uGrain, uVig, uSat, uCon, uNiv, uDith, uLb; uniform vec3 uChaud, uNoir;
    float h21(vec2 p){ p = fract(p*vec2(123.34, 456.21)); p += dot(p, p+45.32); return fract(p.x*p.y); }
    vec3 S(vec2 uv){ return texture2D(tex, uv).rgb; }
    void main(){
      vec2 uv = vUv; vec3 c = S(uv);
      vec3 b1 = (S(uv+vec2(uPx.x,0.))+S(uv-vec2(uPx.x,0.))+S(uv+vec2(0.,uPx.y))+S(uv-vec2(0.,uPx.y)))*0.25;
      vec3 fl = mix(c, (c*2.0+b1*2.0)*0.25 + c*0.0, 0.0); fl = mix(c, (c+b1)*0.5, clamp(uFlou,0.,1.));
      vec3 b2 = (S(uv+uPx*vec2(1.5,1.5))+S(uv+uPx*vec2(-1.5,1.5))+S(uv+uPx*vec2(1.5,-1.5))+S(uv+uPx*vec2(-1.5,-1.5)))*0.25;
      vec3 o = fl + (fl - b2) * uNet;                                   // netteté (accentue les contours nets)
      vec3 bl = vec3(0.0); for(int i=0;i<8;i++){ float a = float(i)*0.785398; bl += max(S(uv + vec2(cos(a),sin(a))*uPx*7.0) - uSeuil, 0.0); }
      for(int i=0;i<8;i++){ float a = float(i)*0.785398+0.39; bl += max(S(uv + vec2(cos(a),sin(a))*uPx*14.0) - uSeuil, 0.0)*0.7; }
      o += bl/12.0 * uBloom * 2.0 * vec3(1.0,0.92,0.8);
      o *= uChaud; float l = dot(o, vec3(0.3,0.59,0.11)); o = mix(vec3(l), o, uSat); o = (o-0.5)*uCon+0.5; o = max(o, uNoir);
      vec2 q = vUv - 0.5; float v = 1.0 - uVig * smoothstep(0.25, 0.85, length(q*vec2(1.0,0.78))*1.45); o *= v;
      vec2 px = vUv * uSortie;
      float gr = h21(floor(px*0.5) + fract(uT*7.13)*37.0) - 0.5; o += gr * uGrain;
      float bayer = (mod(px.x,2.0)*2.0 + mod(px.y,2.0)*1.0 + (mod(px.x,2.0)==1.0 && mod(px.y,2.0)==1.0 ? 0.0:0.0)) / 4.0 - 0.375; // dither 2x2
      o = floor(o*uNiv + 0.5 + bayer*uDith) / uNiv;
      float lb = step(uLb, vUv.y) * step(vUv.y, 1.0-uLb); o *= lb;
      gl_FragColor = vec4(clamp(o,0.,1.), 1.0);
    }`;
  L.Post = class {
    constructor(renderer, P) {
      this.r = renderer; this.P = P; const [iw, ih] = P.interne, [sw, sh] = P.sortie, p = P.post;
      this.rt = new T.WebGLRenderTarget(iw, ih, { minFilter: T.LinearFilter, magFilter: T.LinearFilter, depthBuffer: true, format: T.RGBAFormat, type: T.UnsignedByteType });
      this.sc = new T.Scene(); this.ca = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1);
      this.mat = new T.ShaderMaterial({ vertexShader: VS, fragmentShader: FS, depthTest: false, depthWrite: false, uniforms: {
        tex: { value: this.rt.texture }, uPx: { value: new T.Vector2(1 / iw, 1 / ih) }, uSortie: { value: new T.Vector2(sw, sh) }, uT: { value: 0 },
        uFlou: { value: p.flou }, uNet: { value: p.nettete }, uBloom: { value: p.bloom }, uSeuil: { value: p.bloomSeuil }, uGrain: { value: p.grain }, uVig: { value: p.vignette },
        uSat: { value: p.saturation }, uCon: { value: p.contraste }, uNiv: { value: p.niveaux }, uDith: { value: p.dither }, uLb: { value: p.letterbox }, uChaud: { value: new T.Vector3(...p.chaud) }, uNoir: { value: new T.Vector3(...p.noir) } } });
      const q = new T.Mesh(new T.PlaneGeometry(2, 2), this.mat); q.frustumCulled = false; this.sc.add(q);
    }
    render(scene, cam, t) { const r = this.r; r.setRenderTarget(this.rt); r.setClearColor(0x000000, 1); r.clear(); r.render(scene, cam); r.setRenderTarget(null);
      this.mat.uniforms.uT.value = t || 0; r.setViewport(0, 0, this.P.sortie[0], this.P.sortie[1]); r.render(this.sc, this.ca); }
  };
})(window);
