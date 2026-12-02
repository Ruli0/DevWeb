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
    uniform float hm, breath, sway, lean, shrug, tableY, mir, rise, depthK, hRef, thick; uniform vec4 hand;
    attribute float hgt; attribute float wall;
    varying vec2 vUv; varying vec3 vW; varying float vH, vWall;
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
      vUv = uv; vWall = wall;
      vec3 p = position; p.z = (hgt - hRef) * depthK - wall * thick * depthK;
      vec4 w = modelMatrix * vec4(deform(p, uv), 1.0); vH = w.y - tableY;
      if (mir > 0.5) w.y = 2.0 * tableY - w.y;
      vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w;
    }`;

  const FS = `
    uniform sampler2D map, bgTex, hTex; uniform vec2 dpx, invRes;
    uniform vec3 key, shade, rimL, rimR, wrapL, wrapR, lift; uniform float appear, expo, rimK, rimW, speak, bottomDark, keyDir, wrapK;
    uniform float relight, shadowK, aoK, specK, rimK2, nStr, hScale, wm, hmeter, wallDark;
    uniform vec3 Lk, Ck, Ls, Cs, Lf, Cf, CskyA, CgrdA;
    varying vec2 vUv; varying vec3 vW; varying float vH, vWall;
    vec3 lin(vec3 c){ return mix(c/12.92, pow((c+0.055)/1.055, vec3(2.4)), step(0.04045, c)); }
    float Hh(vec2 uv){ return texture2D(hTex, vec2(uv.x, 1.0 - uv.y)).r * hScale; }       // hauteur (m)
    void main(){
      vec4 t = texture2D(map, vUv); float a = t.a;
      float ab1 = texture2D(map, vUv, 1.3).a; a = smoothstep(0.04, 0.96, mix(a, ab1, 0.55));
      float isWall = step(0.001, vWall);
      a = mix(a, 1.0, isWall);
      a *= appear; if (a < 0.02) discard;
      vec3 c = lin(t.rgb);
      vec3 V = normalize(cameraPosition - vW);
      // normale : carte de hauteur (front) ou géométrie (jupe)
      float e = 0.0045;
      float gx = (Hh(vUv + vec2(e, 0.0)) - Hh(vUv - vec2(e, 0.0))) / (2.0 * e * wm);
      float gy = (Hh(vUv + vec2(0.0, e)) - Hh(vUv - vec2(0.0, e))) / (2.0 * e * hmeter);
      vec3 N = normalize(vec3(-gx * nStr, -gy * nStr, 1.0));
      vec3 Nw = normalize(cross(dFdx(vW), dFdy(vW))); if (dot(Nw, V) < 0.0) Nw = -Nw;
      N = normalize(mix(N, Nw, isWall));
      float h0 = Hh(vUv);
      // éclairage (espace monde ; le carton n'est pas tourné) -------------------------------------------------
      float nk = max(dot(N, Lk), 0.0), ns = max(dot(N, Ls), 0.0), nf = max(dot(N, Lf), 0.0);
      // ombre portée de la clé : lancer de rayon dans la carte de hauteur
      float sh = 0.0;
      vec2 lxy = Lk.xy; float ll = max(length(lxy), 1e-3); vec2 dir = lxy / ll / vec2(wm, hmeter);
      float slope = Lk.z / ll;
      for (int i = 1; i <= 12; i++) { float d = float(i) * 0.012; float rz = h0 + slope * d + 0.004; float hz = Hh(vUv + dir * d); sh = max(sh, smoothstep(0.0, 0.025, hz - rz)); }
      float vis = 1.0 - shadowK * sh * (1.0 - isWall);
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
      c = mix(c, c * (1.0 - wallDark), isWall);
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
    const pos = [], uv = [], hg = [], wl = [], idx = []; const id = new Int32Array(vx * vy).fill(-1), idw = new Int32Array(vx * vy).fill(-1);
    const add = (i, j, wall) => { const u = i / nx, v = j / ny; pos.push((u - 0.5) * wm, (0.5 - v) * hm, 0); uv.push(u, 1 - v); hg.push(bilin(H, u, v) * H.scale); wl.push(wall); return pos.length / 3 - 1; };
    // sommets : tout sommet d'une case « pleine » (les 4 coins dans F)
    const full = (i, j) => inF(i, j) && inF(i + 1, j) && inF(i, j + 1) && inF(i + 1, j + 1);
    const ens = (i, j) => { if (id[j * vx + i] < 0) id[j * vx + i] = add(i, j, 0); return id[j * vx + i]; };
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) if (full(i, j)) { const a = ens(i, j), b = ens(i + 1, j), c = ens(i, j + 1), d = ens(i + 1, j + 1); idx.push(a, c, b, b, c, d); }
    // jupe : arêtes de contour (une seule case pleine adjacente) extrudées vers l'arrière
    const ensW = (i, j) => { if (idw[j * vx + i] < 0) idw[j * vx + i] = add(i, j, 1); return idw[j * vx + i]; };
    const edge = (i0, j0, i1, j1, ci, cj) => { if (full(ci, cj)) return; const a = id[j0 * vx + i0], b = id[j1 * vx + i1]; const aw = ensW(i0, j0), bw = ensW(i1, j1); idx.push(a, b, bw, a, bw, aw); };
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) if (full(i, j)) {
      edge(i, j, i + 1, j, i, j - 1); edge(i, j + 1, i + 1, j + 1, i, j + 1); edge(i, j, i, j + 1, i - 1, j); edge(i + 1, j, i + 1, j + 1, i + 1, j); }
    const geo = new T.BufferGeometry();
    geo.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); geo.setAttribute('uv', new T.Float32BufferAttribute(uv, 2));
    geo.setAttribute('hgt', new T.Float32BufferAttribute(hg, 1)); geo.setAttribute('wall', new T.Float32BufferAttribute(wl, 1)); geo.setIndex(idx);
    geo.boundingSphere = new T.Sphere(new T.Vector3(0, 0, 0), Math.max(wm, hm)); return geo;
  }

  // light : { Lk, Ck, Ls, Cs, Lf, Cf, sky, ground } (directions vers la lumière, monde ; couleurs linéaires)
  const LUM = {
    Lk: [-0.50, 0.50, 0.70], Ck: [1.00, 0.80, 0.58],     // clé chaude de face-gauche, un peu au-dessus
    Ls: [0.62, 0.22, -0.75], Cs: [1.55, 0.62, 0.28],     // soleil couchant bas, derrière à droite (contre-jour orange)
    Lf: [0.70, 0.10, 0.70], Cf: [0.16, 0.22, 0.42],      // remplissage froid (ciel/mer) de face-droite
    sky: [0.34, 0.38, 0.52], ground: [0.30, 0.22, 0.17]  // ambiance : ciel violacé en haut, sable chaud en bas
  };
  R.LUM = LUM;

  // Applique le relief à un carton. opts : { depth (m, plage totale de hauteur, déf. 0.45), thick (épaisseur de la jupe, m), cell (px de grille), relight, light, hRef }
  R.appliquer = (carton, h, opts) => {
    opts = Object.assign({ depth: 0.45, thick: 0.07, cell: 4, relight: 1, hRef: 0.28, nStr: 1, shadowK: 0.75, aoK: 0.6, specK: 0.10, rimK2: 0.55, wallDark: 0.55 }, opts || {});
    const L = Object.assign({}, LUM, opts.light || {});
    const H = lireHauteurs(h.img, h.meta); H.scale = 1;            // hauteurs normalisées par zmax (1,2) : mètres = f * zmax * depth
    const zmax = h.meta.zmax;
    // hauteurs en unités de mètres/depth : le vertex shader multiplie par depthK = zmax*depth ; hRef en même unité (normalisé)
    const geo = construire(carton, H, opts.cell);
    const tex = (() => { const n = H.w * H.h, d = new Uint16Array(n); for (let i = 0; i < n; i++) d[i] = T.DataUtils.toHalfFloat(H.f[i]);
      const t = new T.DataTexture(d, H.w, H.h, T.RedFormat, T.HalfFloatType); t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.generateMipmaps = true; t.wrapS = t.wrapT = T.ClampToEdgeWrapping; t.needsUpdate = true; return t; })();
    const U = carton.mat.uniforms, v3 = (a, s) => new T.Vector3(a[0] * (s || 1), a[1] * (s || 1), a[2] * (s || 1));
    const nl = (a) => new T.Vector3(a[0], a[1], a[2]).normalize();
    const extra = { hTex: { value: tex }, depthK: { value: zmax * opts.depth }, hRef: { value: opts.hRef / zmax * 1.0 }, thick: { value: opts.thick / (zmax * opts.depth) * 1.0 },
      hScale: { value: zmax * opts.depth }, wm: { value: carton.wm }, hmeter: { value: carton.hm }, relight: { value: opts.relight }, shadowK: { value: opts.shadowK }, aoK: { value: opts.aoK },
      specK: { value: opts.specK }, rimK2: { value: opts.rimK2 }, nStr: { value: opts.nStr }, wallDark: { value: opts.wallDark },
      Lk: { value: nl(L.Lk) }, Ck: { value: v3(L.Ck) }, Ls: { value: nl(L.Ls) }, Cs: { value: v3(L.Cs) }, Lf: { value: nl(L.Lf) }, Cf: { value: v3(L.Cf) }, CskyA: { value: v3(L.sky) }, CgrdA: { value: v3(L.ground) } };
    // hRef et thick sont donnés en mètres dans opts ; le vertex shader calcule z = (hgt - hRef)*depthK - wall*thick*depthK  =>  hgt en unités normalisées
    // (hRef normalisé = hRef_m / (zmax*depth) ; thick normalisé = thick_m / (zmax*depth)) : on recalcule à chaque changement de depth via R.regler
    Object.assign(U, extra);
    for (const m of [carton.mat, carton.matMir]) { m.vertexShader = VS; if (m === carton.mat) m.fragmentShader = FS; m.needsUpdate = true; if (m !== carton.mat) { m.uniforms.depthK = U.depthK; m.uniforms.hRef = U.hRef; m.uniforms.thick = U.thick; } }
    carton.mesh.geometry = carton.mirror.geometry = geo; carton.geo = geo;
    carton.reliefOpts = opts; carton.reliefZmax = zmax; carton.reliefN = geo.attributes.position.count;
    R.regler(carton, {});
    return carton;
  };
  // réglage à chaud : { depth, thick, hRef, relight, nStr, shadowK, aoK, specK, rimK2 }
  R.regler = (carton, o) => {
    const p = carton.reliefOpts = Object.assign(carton.reliefOpts, o), U = carton.mat.uniforms, zm = carton.reliefZmax;
    const k = Math.max(zm * p.depth, 1e-4);
    U.depthK.value = o.depth === 0 ? 0 : k; U.hRef.value = p.hRef / k; U.thick.value = p.thick / k; U.hScale.value = k;
    for (const n of ['relight', 'nStr', 'shadowK', 'aoK', 'specK', 'rimK2']) U[n].value = p[n];
    if (o.depth === 0) { U.depthK.value = 0; U.hScale.value = 1e-4; }
  };
})(window);
