// relief.js : donne un vrai volume (maillage-relief + relighting) à un RENDU.Carton de essais/2d5/carton.js.
//   Usage :  const h = await RELIEF.chargerCarte('/essais/forme/profondeur/cartes', 'michael');   // {img, meta}
//            RELIEF.appliquer(carton, h, { depth: 0.45, thick: 0.07, light: {...} });             // AVANT que page.js règle les uniforms de c.mat
//   Le carton garde son moteur de visage (renderHead, body(), place(), mirror, uniforms key/shade/bgTex/wrapK/...) : on remplace seulement
//   la géométrie (grille fine sur la silhouette, hauteur par sommet, jupe d'épaisseur sur le contour) et les shaders (même déformation du corps).
//   Le relighting se fait en RAPPORT : albédo * (éclairage_relief / éclairage_plat), donc le style illustré est conservé et seules les
//   différences de forme (normales tirées de la carte de profondeur, ombres portées de la carte de hauteur, contre-jour) modulent l'image.
//   Uniforms ajoutés (c.mat.uniforms) : depthK (0 = carton plat ... 1), relight (0..1), shadowK, aoK, specK, rimK2, nStr, Lk/Ck (clé), Ls/Cs (soleil), Cam (ambiance).
(function (g) {
  const T = THREE, R = g.RELIEF = g.RELIEF || {};
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));

  R.chargerCarte = async (dir, name) => {
    const load = (u) => new Promise((ok, ko) => { const im = new Image(); im.onload = () => ok(im); im.onerror = () => ko(new Error('image ' + u)); im.src = u; });
    const [img, meta] = await Promise.all([load(`${dir}/${name}_h.png`), fetch(`${dir}/${name}_h.json`).then((r) => r.json())]);
    return { img, meta };
  };

  const VS = `
    uniform float hm, breath, sway, lean, shrug, tableY, mir, rise, depthK, hRef, layerZ; uniform vec4 hand;
    attribute float hgt;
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
      p.x += (hand.x + hand.z * (u - 0.5) * 2.0) * bump; p.y += hand.y * bump;
      p.y += rise;
      return p;
    }
    void main(){
      vUv = uv;
      vec3 p = position; p.z = (hgt - hRef) * depthK - layerZ;
      vec4 w = modelMatrix * vec4(deform(p, uv), 1.0); vH = w.y - tableY;
      if (mir > 0.5) w.y = 2.0 * tableY - w.y;
      vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w;
    }`;

  const FS = `
    uniform sampler2D map, bgTex, hTex; uniform vec2 dpx, invRes;
    uniform vec3 key, shade, rimL, rimR, wrapL, wrapR, lift; uniform float appear, expo, rimK, rimW, speak, bottomDark, keyDir, wrapK;
    uniform float relight, shadowK, aoK, specK, rimK2, nStr, hScale, wm, hmeter, layerDark, isLayer;
    uniform vec3 Lk, Ck, Ls, Cs, Lf, Cf, CskyA, CgrdA;
    varying vec2 vUv; varying vec3 vW; varying float vH;
    vec3 lin(vec3 c){ return mix(c/12.92, pow((c+0.055)/1.055, vec3(2.4)), step(0.04045, c)); }
    float Hh(vec2 uv){ return texture2D(hTex, vec2(uv.x, 1.0 - uv.y)).r * hScale; }       // hauteur (m)
    void main(){
      vec4 t = texture2D(map, vUv); float a = t.a;
      float ab1 = texture2D(map, vUv, 1.3).a; a = smoothstep(0.04, 0.96, mix(a, ab1, 0.55));
      a *= appear; if (a < 0.02) discard;
      vec3 c = lin(t.rgb);
      if (isLayer > 0.5) {   // couche d'épaisseur : albédo peint, assombri, sans lancer de rayon
        float kk = smoothstep(0.05, 0.95, vUv.x * keyDir + (1.0 - keyDir) * 0.5 + (keyDir < 0.0 ? 1.0 : 0.0));
        gl_FragColor = vec4(c * mix(key, shade, kk * 0.9) * (1.0 - layerDark) * expo * mix(0.80, 1.0, speak), a); return;
      }
      vec3 V = normalize(cameraPosition - vW);
      // normale : carte de hauteur (front) ou géométrie (jupe)
      float e = 0.0045;
      float gx = (Hh(vUv + vec2(e, 0.0)) - Hh(vUv - vec2(e, 0.0))) / (2.0 * e * wm);
      float gy = (Hh(vUv + vec2(0.0, e)) - Hh(vUv - vec2(0.0, e))) / (2.0 * e * hmeter);
      vec2 gg = vec2(gx, gy) * nStr; float gl = length(gg); gg *= min(1.0, 1.1 / max(gl, 1e-4));
      vec3 N = normalize(vec3(-gg, 1.0));
      float h0 = Hh(vUv);
      // éclairage (espace monde ; le carton n'est pas tourné) -------------------------------------------------
      float nk = max(dot(N, Lk), 0.0), ns = max(dot(N, Ls), 0.0), nf = max(dot(N, Lf), 0.0);
      // ombre portée de la clé : lancer de rayon dans la carte de hauteur
      float sh = 0.0;
      vec2 lxy = Lk.xy; float ll = max(length(lxy), 1e-3); vec2 dir = lxy / ll / vec2(wm, hmeter);
      float slope = Lk.z / ll;
      for (int i = 1; i <= 12; i++) { float d = float(i) * 0.012; float rz = h0 + slope * d + 0.004; float hz = Hh(vUv + dir * d); sh = max(sh, smoothstep(0.0, 0.025, hz - rz)); }
      float vis = 1.0 - shadowK * sh;
      // occlusion ambiante : hauteur locale moins hauteur floutée (mip) -> creux assombris
      float hb = texture2D(hTex, vec2(vUv.x, 1.0 - vUv.y), 4.0).r * hScale;
      float ao = clamp(1.0 - aoK * max(hb - h0, 0.0) * 6.0, 0.0, 1.0);
      vec3 amb = mix(CgrdA, CskyA, N.y * 0.5 + 0.5) * ao;
      vec3 lit = amb + Ck * nk * vis + Cs * ns * (0.35 + 0.65 * ao) + Cf * nf * ao;
      vec3 ref = mix(CgrdA, CskyA, 0.5) + Ck * max(Lk.z, 0.0) + Cf * max(Lf.z, 0.0);
      vec3 rel = lit / max(ref, vec3(0.05));
      float lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
      // contre-jour du soleil sur les arêtes (Fresnel x orientation vers le soleil), plus fort sur les zones claires
      float fres = pow(1.0 - max(dot(N, V), 0.0), 2.5);
      vec3 rim = Cs * fres * ns * rimK2 * (0.4 + 0.9 * (1.0 - smoothstep(0.1, 0.6, lum)));
      // spéculaire doux (Blinn) sur la clé, plus visible sur les tons moyens-clairs (peau)
      vec3 Hv = normalize(Lk + V); float sp = pow(max(dot(N, Hv), 0.0), 28.0) * vis * specK * smoothstep(0.08, 0.5, lum);
      // couleur de base : l'ancien étalonnage peint garde (1-relight) du poids, le relighting prend le reste
      float k = smoothstep(0.05, 0.95, vUv.x * keyDir + (1.0 - keyDir) * 0.5 + (keyDir < 0.0 ? 1.0 : 0.0));
      vec3 painted = mix(key, shade, k * 0.9);
      c *= mix(painted, rel, relight);
      c *= 0.80 + 0.20 * smoothstep(0.0, 0.30, vUv.y);
      c *= mix(1.0, 0.72, bottomDark * (1.0 - smoothstep(0.0, 0.16, vUv.y)));
      c += (rim + sp * Ck) * relight;
      c *= 1.0 - layerDark * isLayer;
      c *= expo * mix(0.80, 1.0, speak);
      // light wrap (identique au carton plat)
      vec3 bg = texture2D(bgTex, gl_FragCoord.xy * invRes, 1.5).rgb;
      float ab = texture2D(map, vUv, 2.6).a;
      float eW = clamp((0.88 - ab) * 2.6, 0.0, 1.0); eW = eW * eW * (3.0 - 2.0 * eW);
      float edgeM = smoothstep(0.03, 0.10, vUv.x) * smoothstep(0.03, 0.10, 1.0 - vUv.x);
      eW *= edgeM;
      float side = clamp(0.5 + 0.5 * N.x * 1.5, 0.0, 1.0);
      c = mix(c, c * 0.8 + bg * mix(wrapL, wrapR, side) * 0.55, eW * wrapK);
      c += lift * (1.0 - clamp(lum * 2.5, 0.0, 1.0));
      gl_FragColor = vec4(c, a);
    }`;

  // ---- construction du maillage ------------------------------------------------------------------------------
  function lireHauteurs(img, meta) {
    const w = img.naturalWidth, h = img.naturalHeight, cv = document.createElement('canvas'); cv.width = w; cv.height = h;
    const x = cv.getContext('2d', { willReadFrequently: true }); x.drawImage(img, 0, 0); const d = x.getImageData(0, 0, w, h).data;
    const f = new Float32Array(w * h); for (let i = 0; i < w * h; i++) f[i] = (d[4 * i] * 256 + d[4 * i + 1]) / 65535;     // R = octet haut, G = octet bas
    return { w, h, f };
  }
  function bilin(H, u, v) {     // u,v dans [0,1], v vers le BAS (ligne 0 = haut)
    const x = clamp(u * H.w - 0.5, 0, H.w - 1), y = clamp(v * H.h - 0.5, 0, H.h - 1), x0 = Math.floor(x), y0 = Math.floor(y), x1 = Math.min(x0 + 1, H.w - 1), y1 = Math.min(y0 + 1, H.h - 1), fx = x - x0, fy = y - y0;
    return (H.f[y0 * H.w + x0] * (1 - fx) + H.f[y0 * H.w + x1] * fx) * (1 - fy) + (H.f[y1 * H.w + x0] * (1 - fx) + H.f[y1 * H.w + x1] * fx) * fy;
  }
  function construire(carton, H, cell) {
    const wm = carton.wm, hm = carton.hm, y0 = carton.y0, hp = carton.h, img = carton.o.rgba;
    const nx = Math.round(1080 / cell), ny = Math.round(hp / cell), vx = nx + 1, vy = ny + 1;
    // alpha de la découpe, réduit à la grille (max sur la case, pour dilater la silhouette)
    const cv = document.createElement('canvas'); cv.width = 1080; cv.height = hp; const cx = cv.getContext('2d', { willReadFrequently: true }); cx.drawImage(img, 0, y0, 1080, hp, 0, 0, 1080, hp);
    const ad = cx.getImageData(0, 0, 1080, hp).data; const av = new Float32Array(vx * vy);
    for (let j = 0; j < vy; j++) for (let i = 0; i < vx; i++) { let m = 0; const px = i * cell, py = j * cell, r = Math.ceil(cell * 0.75);
      for (let yy = Math.max(0, py - r); yy <= Math.min(hp - 1, py + r); yy += 2) for (let xx = Math.max(0, px - r); xx <= Math.min(1079, px + r); xx += 2) { const a = ad[4 * (yy * 1080 + xx) + 3]; if (a > m) m = a; }
      av[j * vx + i] = m / 255; }
    const inF = (i, j) => i >= 0 && j >= 0 && i < vx && j < vy && av[j * vx + i] > 0.05;
    const pos = [], uv = [], hg = [], idx = []; const id = new Int32Array(vx * vy).fill(-1);
    const add = (i, j) => { const u = i / nx, v = j / ny; pos.push((u - 0.5) * wm, (0.5 - v) * hm, 0); uv.push(u, 1 - v); hg.push(bilin(H, u, v) * H.scale); return pos.length / 3 - 1; };
    // sommets : tout sommet d'une case « pleine » (les 4 coins dans F)
    const full = (i, j) => inF(i, j) && inF(i + 1, j) && inF(i, j + 1) && inF(i + 1, j + 1);
    const ens = (i, j) => { if (id[j * vx + i] < 0) id[j * vx + i] = add(i, j); return id[j * vx + i]; };
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) if (full(i, j)) { const a = ens(i, j), b = ens(i + 1, j), c = ens(i, j + 1), d = ens(i + 1, j + 1); idx.push(a, c, b, b, c, d); }
    const geo = new T.BufferGeometry();
    geo.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); geo.setAttribute('uv', new T.Float32BufferAttribute(uv, 2));
    geo.setAttribute('hgt', new T.Float32BufferAttribute(hg, 1)); geo.setIndex(idx);
    geo.boundingSphere = new T.Sphere(new T.Vector3(0, 0, 0), Math.max(wm, hm)); return geo;
  }

  // light : { Lk, Ck, Ls, Cs, Lf, Cf, sky, ground } (directions vers la lumière, monde ; couleurs linéaires)
  const LUM = {
    Lk: [-0.38, 0.45, 0.81], Ck: [1.00, 0.82, 0.62],     // clé chaude de face-gauche, un peu au-dessus
    Ls: [0.62, 0.22, -0.75], Cs: [1.55, 0.62, 0.28],     // soleil couchant bas, derrière à droite (contre-jour orange)
    Lf: [0.65, 0.10, 0.75], Cf: [0.26, 0.30, 0.48],      // remplissage froid (ciel/mer) de face-droite
    sky: [0.42, 0.44, 0.58], ground: [0.34, 0.26, 0.20]  // ambiance : ciel violacé en haut, sable chaud en bas
  };
  R.LUM = LUM;

  // Applique le relief à un carton. opts : { depth (m, plage totale de hauteur, déf. 0.45), thick (épaisseur, m), layers (nb de couches d'épaisseur), cell (px de grille), relight (0..1), light, hRef (m : hauteur placée en z=0) }
  R.appliquer = (carton, h, opts) => {
    opts = Object.assign({ depth: 0.45, thick: 0.06, layers: 5, cell: 4, relight: 0.85, hRef: 0.16, nStr: 0.8, shadowK: 0.5, aoK: 0.5, specK: 0.10, rimK2: 0.55, layerDark: 0.5 }, opts || {});
    const L = Object.assign({}, LUM, opts.light || {});
    const H = lireHauteurs(h.img, h.meta); H.scale = 1; const zmax = h.meta.zmax;
    const geo = construire(carton, H, opts.cell);
    const tex = (() => { const n = H.w * H.h, d = new Uint16Array(n); for (let i = 0; i < n; i++) d[i] = T.DataUtils.toHalfFloat(H.f[i]);
      const t = new T.DataTexture(d, H.w, H.h, T.RedFormat, T.HalfFloatType); t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.generateMipmaps = true; t.wrapS = t.wrapT = T.ClampToEdgeWrapping; t.needsUpdate = true; return t; })();
    const U = carton.mat.uniforms, v3 = (a) => new T.Vector3(a[0], a[1], a[2]), nl = (a) => v3(a).normalize();
    Object.assign(U, { hTex: { value: tex }, depthK: { value: 1 }, hRef: { value: 0 }, layerZ: { value: 0 }, hScale: { value: 1 }, wm: { value: carton.wm }, hmeter: { value: carton.hm },
      relight: { value: 1 }, shadowK: { value: 1 }, aoK: { value: 1 }, specK: { value: 1 }, rimK2: { value: 1 }, nStr: { value: 1 }, layerDark: { value: opts.layerDark }, isLayer: { value: 0 },
      Lk: { value: nl(L.Lk) }, Ck: { value: v3(L.Ck) }, Ls: { value: nl(L.Ls) }, Cs: { value: v3(L.Cs) }, Lf: { value: nl(L.Lf) }, Cf: { value: v3(L.Cf) }, CskyA: { value: v3(L.sky) }, CgrdA: { value: v3(L.ground) } });
    carton.mat.vertexShader = VS; carton.mat.fragmentShader = FS; carton.mat.needsUpdate = true;
    carton.matMir.vertexShader = VS; carton.matMir.uniforms.hRef = U.hRef; carton.matMir.uniforms.layerZ = { value: 0 }; carton.matMir.uniforms.depthK = carton.mirK = { value: 0 }; carton.matMir.needsUpdate = true;
    carton.mesh.geometry = carton.mirror.geometry = geo; carton.geo = geo;
    // couches d'épaisseur : copies décalées vers l'arrière, même silhouette (alpha de la texture), assombries ; masquées de face (R.actualiser)
    carton.layers = [];
    for (let i = 1; i <= opts.layers; i++) {
      const uu = Object.assign({}, U, { layerZ: { value: 0 }, isLayer: { value: 1 } });
      const m = new T.ShaderMaterial({ vertexShader: VS, fragmentShader: FS, side: T.DoubleSide, alphaToCoverage: true, uniforms: uu });
      const ms = new T.Mesh(geo, m); ms.frustumCulled = false; carton.mesh.add(ms); carton.layers.push(ms);
    }
    carton.reliefOpts = opts; carton.reliefZmax = zmax; carton.reliefN = geo.attributes.position.count;
    R.regler(carton, {}); return carton;
  };
  // réglage à chaud : { depth, thick, hRef, relight, nStr, shadowK, aoK, specK, rimK2 } ; depth = 0 -> carton plat
  R.regler = (carton, o) => {
    const p = carton.reliefOpts = Object.assign(carton.reliefOpts, o), U = carton.mat.uniforms, zm = carton.reliefZmax;
    const k = Math.max(zm * p.depth, 1e-5); U.depthK.value = k; U.hRef.value = p.hRef / k; U.hScale.value = k; if (p.depth === 0) U.depthK.value = 0; carton.mirK.value = U.depthK.value * 0.3;
    for (const n of ['relight', 'nStr', 'shadowK', 'aoK', 'specK', 'rimK2']) U[n].value = p[n];
    carton.layers.forEach((l, i) => { l.material.uniforms.layerZ.value = p.thick * (i + 1) / carton.layers.length; });
  };
  // à appeler chaque image avant le rendu : les couches d'épaisseur ne servent qu'au-delà de ~2,5 degrés de côté / de plongée
  R.actualiser = (carton, cam) => {
    const d = cam.position.clone().sub(carton.mesh.position).normalize(), on = Math.acos(clamp(d.z, -1, 1)) > 0.04;
    carton.layers.forEach((l) => { l.visible = on; });
  };
})(window);
