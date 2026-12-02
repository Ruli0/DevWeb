// RENDU.Post : post-traitement « cinématique PS3 » léger, sans dépendance (THREE global r149), compatible swiftshader.
// Chaîne : scène (HalfFloat linéaire, MSAA, supersampling facultatif) -> demi-résolution + CoC -> bokeh (disque en spirale)
//          -> bloom (pyramide « dual filter » : 13 taps descendants, tente montante) + halation rouge-orangé large
//          -> composite : aberration chromatique radiale, mélange profondeur de champ, filmique (ACES), étalonnage chaud
//          (ombres froides / hautes lumières orangées), netteté des contours, vignettage, grain argentique, sRGB + dither.
// Utilisation : const post = new RENDU.Post(renderer, 1080, 1920, RENDU.PRESETS.final); post.render(scene, camera, t, dofFocus);
(function (g) {
  const R = g.RENDU = g.RENDU || {};
  const T = THREE;

  // ---------- préréglages ----------
  // Les valeurs en pixels sont exprimées pour 1080 de large et mises à l'échelle automatiquement.
  R.PRESETS = {
    final: { ss: 1.5, msaa: 4, bloom: 0.45, bloomSeuil: 1.05, bloomMip: 5, halation: 0.3, dof: true, dofRayon: 16, dofTaps: 28, ca: 0.0016,
      grain: 0.045, vignette: 0.42, nettete: 0.35, expo: 1.0, saturation: 1.08, contraste: 1.08,
      chaud: [1.07, 1.0, 0.87], ombres: [0.93, 1.0, 1.1], lumieres: [1.08, 1.0, 0.9] },
    apercu: { ss: 1, msaa: 4, bloom: 0.45, bloomSeuil: 1.05, bloomMip: 4, halation: 0.3, dof: true, dofRayon: 12, dofTaps: 14, ca: 0.0016,
      grain: 0.04, vignette: 0.42, nettete: 0.3, expo: 1.0, saturation: 1.08, contraste: 1.08,
      chaud: [1.07, 1.0, 0.87], ombres: [0.93, 1.0, 1.1], lumieres: [1.08, 1.0, 0.9] },
    minimal: { ss: 1, msaa: 0, bloom: 0, bloomSeuil: 1, bloomMip: 1, halation: 0, dof: false, dofRayon: 0, dofTaps: 8, ca: 0,
      grain: 0.03, vignette: 0.35, nettete: 0, expo: 1.0, saturation: 1.05, contraste: 1.05,
      chaud: [1.05, 1.0, 0.9], ombres: [0.96, 1.0, 1.05], lumieres: [1.05, 1.0, 0.92] },
  };

  const VERT = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
  const mat = (frag, uniforms, defs) => new T.ShaderMaterial({ vertexShader: VERT, fragmentShader: frag, uniforms, defines: defs || {}, depthTest: false, depthWrite: false, toneMapped: false });

  const F_COC = `
    varying vec2 vUv; uniform sampler2D tScene, tDepth; uniform vec2 texel; uniform float near, far, focus, aperture, maxR;
    float lin(float d){ float z = d*2.0-1.0; return 2.0*near*far/(far+near - z*(far-near)); }
    float coc(vec2 uv){ float dist = lin(texture2D(tDepth, uv).x); float c = aperture*(dist-focus)/max(dist,0.01); return clamp(c, -1.0, 1.0); }
    void main(){
      // sous-échantillonnage 2x2 + CoC signé (>0 fond, <0 premier plan) dans alpha
      vec3 c = vec3(0.0); float k = 0.0; vec2 o = texel*0.5;
      c += texture2D(tScene, vUv+vec2(-o.x,-o.y)).rgb; c += texture2D(tScene, vUv+vec2(o.x,-o.y)).rgb;
      c += texture2D(tScene, vUv+vec2(-o.x,o.y)).rgb;  c += texture2D(tScene, vUv+vec2(o.x,o.y)).rgb;
      float cc = coc(vUv); cc = (abs(cc) < 0.5/maxR) ? 0.0 : cc;
      gl_FragColor = vec4(c*0.25, cc);
    }`;
  const F_DOF = `
    varying vec2 vUv; uniform sampler2D tIn; uniform vec2 texel; uniform float maxR; // maxR en pixels de la demi-résolution
    #define TAPS ${'${TAPS}'}
    void main(){
      vec4 ctr = texture2D(tIn, vUv); float rc = abs(ctr.a)*maxR;
      vec3 acc = ctr.rgb; float wsum = 1.0;
      float ga = 2.39996323;
      for (int i = 1; i < TAPS; i++){
        float fi = float(i); float r = sqrt(fi/float(TAPS)); float a = fi*ga;
        vec2 d = vec2(cos(a), sin(a))*r;
        // rayon : celui du centre ; si le centre est net, on cherche quand même les voisins flous qui débordent (premier plan)
        float R_ = max(rc, 0.0);
        vec2 off = d*R_*texel;
        vec4 s = texture2D(tIn, vUv + off);
        float rs = abs(s.a)*maxR;
        float dist = length(d)*R_;
        // un échantillon contribue s'il flou lui-même assez pour atteindre le centre, ou s'il est derrière un centre flou
        float w = clamp(rs - dist + 1.0, 0.0, 1.0);
        if (s.a < ctr.a - 0.02) w = 1.0;          // fond derrière un premier plan flou : on mélange
        if (ctr.a > 0.02 && s.a < 0.0) w *= 0.0;  // fond flou ne prend pas le premier plan net
        // bokeh : les hautes lumières brillent davantage dans le disque
        float lum = dot(s.rgb, vec3(0.3,0.59,0.11)); w *= 1.0 + 1.6*smoothstep(0.9, 3.0, lum);
        acc += s.rgb*w; wsum += w;
      }
      gl_FragColor = vec4(acc/wsum, ctr.a);
    }`;
  const F_BRIGHT = `
    varying vec2 vUv; uniform sampler2D tIn; uniform float seuil;
    void main(){ vec3 c = texture2D(tIn, vUv).rgb; float l = max(max(c.r,c.g),c.b);
      float k = clamp((l - seuil)/max(l,1e-3), 0.0, 1.0); k = k*k*(3.0-2.0*k)*0.9 + max(l-seuil,0.0)*0.1; 
      gl_FragColor = vec4(c*k, 1.0); }`;
  const F_DOWN = `
    varying vec2 vUv; uniform sampler2D tIn; uniform vec2 texel;
    void main(){ vec2 t = texel; vec3 a = texture2D(tIn, vUv).rgb*0.5;
      a += (texture2D(tIn, vUv+vec2(-t.x,-t.y)).rgb + texture2D(tIn, vUv+vec2(t.x,-t.y)).rgb + texture2D(tIn, vUv+vec2(-t.x,t.y)).rgb + texture2D(tIn, vUv+vec2(t.x,t.y)).rgb)*0.125;
      a += (texture2D(tIn, vUv+vec2(-2.0*t.x,0.0)).rgb + texture2D(tIn, vUv+vec2(2.0*t.x,0.0)).rgb + texture2D(tIn, vUv+vec2(0.0,-2.0*t.y)).rgb + texture2D(tIn, vUv+vec2(0.0,2.0*t.y)).rgb)*0.0625;
      a = a*0.5 + (texture2D(tIn, vUv+vec2(-2.0*t.x,-2.0*t.y)).rgb + texture2D(tIn, vUv+vec2(2.0*t.x,-2.0*t.y)).rgb + texture2D(tIn, vUv+vec2(-2.0*t.x,2.0*t.y)).rgb + texture2D(tIn, vUv+vec2(2.0*t.x,2.0*t.y)).rgb)*0.03125;
      gl_FragColor = vec4(a, 1.0); }`;
  const F_UP = `
    varying vec2 vUv; uniform sampler2D tIn, tBase; uniform vec2 texel;
    void main(){ vec2 t = texel; vec3 a = texture2D(tIn, vUv).rgb*4.0;
      a += (texture2D(tIn, vUv+vec2(-t.x,0.0)).rgb + texture2D(tIn, vUv+vec2(t.x,0.0)).rgb + texture2D(tIn, vUv+vec2(0.0,-t.y)).rgb + texture2D(tIn, vUv+vec2(0.0,t.y)).rgb)*2.0;
      a += texture2D(tIn, vUv+vec2(-t.x,-t.y)).rgb + texture2D(tIn, vUv+vec2(t.x,-t.y)).rgb + texture2D(tIn, vUv+vec2(-t.x,t.y)).rgb + texture2D(tIn, vUv+vec2(t.x,t.y)).rgb;
      gl_FragColor = vec4((a/16.0 + texture2D(tBase, vUv).rgb)*0.5, 1.0); }`;
  const F_COMP = `
    varying vec2 vUv; uniform sampler2D tScene, tDof, tBloom, tHalo; uniform vec2 texelS, res; uniform float time;
    uniform float ca, bloom, halation, grain, vignette, nettete, expo, saturation, contraste, useDof, ss, maxRs;
    uniform vec3 chaud, ombres, lumieres;
    vec3 samp(vec2 uv){ vec2 o = texelS*(ss>1.01 ? 0.5 : 0.0);
      if (ss<=1.01) return texture2D(tScene, uv).rgb;
      return (texture2D(tScene, uv+vec2(-o.x,-o.y)).rgb + texture2D(tScene, uv+vec2(o.x,-o.y)).rgb + texture2D(tScene, uv+vec2(-o.x,o.y)).rgb + texture2D(tScene, uv+vec2(o.x,o.y)).rgb)*0.25; }
    vec3 caSamp(vec2 uv){ vec2 d = uv-0.5; float r2 = dot(d,d);
      if (ca <= 0.0) return samp(uv);
      float k = ca*r2*4.0; return vec3(samp(uv + d*k).r, samp(uv).g, samp(uv - d*k).b); }
    float hash(vec2 p){ vec3 p3 = fract(vec3(p.xyx)*0.1031); p3 += dot(p3, p3.yzx+33.33); return fract((p3.x+p3.y)*p3.z); }
    vec3 aces(vec3 x){ return clamp((x*(2.51*x+0.03))/(x*(2.43*x+0.59)+0.14), 0.0, 1.0); }
    vec3 enc(vec3 c){ return mix(c*12.92, 1.055*pow(c, vec3(1.0/2.4))-0.055, step(0.0031308, c)); }
    void main(){
      vec3 c = caSamp(vUv);
      // netteté : masque flou léger, uniquement sur la scène nette (contours PS3 francs)
      if (nettete > 0.0){ vec2 t = 1.0/res; vec3 bl = (samp(vUv+vec2(t.x,0.0))+samp(vUv-vec2(t.x,0.0))+samp(vUv+vec2(0.0,t.y))+samp(vUv-vec2(0.0,t.y)))*0.25; 
        c += clamp(c-bl, -0.15, 0.15)*nettete*2.0; }
      float coc = 0.0;
      if (useDof > 0.5){ vec4 d = texture2D(tDof, vUv); coc = abs(d.a); float k = smoothstep(0.02, 0.35, coc); c = mix(c, d.rgb, k); }
      vec3 b = texture2D(tBloom, vUv).rgb, h = texture2D(tHalo, vUv).rgb;
      c += b*bloom + h*vec3(1.0,0.38,0.16)*halation;
      c *= expo;
      c = aces(c*0.95);
      // étalonnage : teinte chaude globale, ombres froides / hautes lumières chaudes
      float l = dot(c, vec3(0.2126,0.7152,0.0722));
      c *= chaud;
      c *= mix(ombres, lumieres, smoothstep(0.1, 0.8, l));
      c = mix(vec3(l), c, saturation);
      c = (c-0.5)*contraste+0.5; c = max(c, 0.0);
      // vignettage ovale doux
      vec2 q = (vUv-0.5)*vec2(1.0, 0.78); float v = smoothstep(0.1, 0.75, length(q)); c *= 1.0 - vignette*v*v*1.3;
      c = enc(clamp(c, 0.0, 1.0));
      // grain argentique (plus visible dans les tons moyens)
      float gr = hash(gl_FragCoord.xy + time*61.7) + hash(gl_FragCoord.xy*1.37 + time*17.3) - 1.0;
      float lum2 = dot(c, vec3(0.333)); c += gr*grain*(1.2 - abs(lum2-0.45)*1.4);
      c += (hash(gl_FragCoord.xy + 7.7) - 0.5)/255.0;
      gl_FragColor = vec4(c, 1.0);
    }`;

  class Post {
    constructor(renderer, W, H, opt) {
      this.r = renderer; this.W = W; this.H = H; this.o = Object.assign({}, R.PRESETS.final, opt || {});
      this.frame = 0; this.stats = {};
      const o = this.o, sw = Math.round(W * o.ss), sh = Math.round(H * o.ss);
      const rt = (w, h, extra) => new T.WebGLRenderTarget(Math.max(1, w | 0), Math.max(1, h | 0), Object.assign({ type: T.HalfFloatType, format: T.RGBAFormat, minFilter: T.LinearFilter, magFilter: T.LinearFilter, depthBuffer: false, stencilBuffer: false }, extra || {}));
      this.rtS = rt(sw, sh, { depthBuffer: true, samples: o.msaa || 0 });
      this.rtS.depthTexture = new T.DepthTexture(sw, sh); this.rtS.depthTexture.type = T.UnsignedIntType;
      // depth séparé non multisamplé si le MSAA ne résout pas la profondeur
      this.hw = W >> 1; this.hh = H >> 1;
      this.rtH = rt(this.hw, this.hh); this.rtD = rt(this.hw, this.hh);
      this.mips = []; this.ups = []; let w = this.hw, h = this.hh;
      const n = Math.max(1, o.bloomMip);
      for (let i = 0; i < n; i++) { w = Math.max(2, w >> 1); h = Math.max(2, h >> 1); this.mips.push(rt(w, h)); this.ups.push(rt(w, h)); }
      this.rtB = rt(this.hw, this.hh);
      const mR = o.dofRayon * (W / 1080) * 0.5; // rayon max en pixels demi-résolution
      this.mCoc = mat(F_COC, { tScene: { value: null }, tDepth: { value: null }, texel: { value: new T.Vector2(1 / sw, 1 / sh) }, near: { value: 0.1 }, far: { value: 200 }, focus: { value: 5 }, aperture: { value: 0.5 }, maxR: { value: mR } });
      this.mDof = mat(F_DOF.replace('${TAPS}', String(o.dofTaps)), { tIn: { value: null }, texel: { value: new T.Vector2(1 / this.hw, 1 / this.hh) }, maxR: { value: mR } });
      this.mBright = mat(F_BRIGHT, { tIn: { value: null }, seuil: { value: o.bloomSeuil } });
      this.mDown = mat(F_DOWN, { tIn: { value: null }, texel: { value: new T.Vector2() } });
      this.mUp = mat(F_UP, { tIn: { value: null }, tBase: { value: null }, texel: { value: new T.Vector2() } });
      this.mComp = mat(F_COMP, { tScene: { value: null }, tDof: { value: null }, tBloom: { value: null }, tHalo: { value: null }, texelS: { value: new T.Vector2(1 / sw, 1 / sh) }, res: { value: new T.Vector2(W, H) }, time: { value: 0 },
        ca: { value: o.ca }, bloom: { value: o.bloom }, halation: { value: o.halation }, grain: { value: o.grain }, vignette: { value: o.vignette }, nettete: { value: o.nettete },
        expo: { value: o.expo }, saturation: { value: o.saturation }, contraste: { value: o.contraste }, useDof: { value: o.dof ? 1 : 0 }, ss: { value: o.ss }, maxRs: { value: mR },
        chaud: { value: new T.Vector3(...o.chaud) }, ombres: { value: new T.Vector3(...o.ombres) }, lumieres: { value: new T.Vector3(...o.lumieres) } });
      this.quad = new T.Mesh(new T.BufferGeometry(), this.mComp); this.quad.frustumCulled = false;
      this.quad.geometry.setAttribute('position', new T.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
      this.quad.geometry.setAttribute('uv', new T.Float32BufferAttribute([0, 0, 2, 0, 0, 2], 2));
      this.sc = new T.Scene(); this.sc.add(this.quad); this.cam = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    }
    pass(m, target) { this.quad.material = m; this.r.setRenderTarget(target); this.r.render(this.sc, this.cam); }
    // dof : { focus (m), aperture (0..~3) } ; t : secondes (grain)
    render(scene, camera, t, dof) {
      const r = this.r, o = this.o, u = this.mComp.uniforms;
      r.toneMapping = T.NoToneMapping; r.outputEncoding = T.LinearEncoding;
      r.setRenderTarget(this.rtS); r.clear(); r.render(scene, camera);
      let src = this.rtS.texture;
      const useDof = o.dof && dof && dof.aperture > 0;
      u.useDof.value = useDof ? 1 : 0;
      const k = this.mCoc.uniforms;
      k.tScene.value = src; k.tDepth.value = this.rtS.depthTexture; k.near.value = camera.near; k.far.value = camera.far;
      k.focus.value = dof ? dof.focus : 5; k.aperture.value = dof ? dof.aperture : 0;
      this.pass(this.mCoc, this.rtH);              // demi-résolution + CoC
      let half = this.rtH;
      if (useDof) { this.mDof.uniforms.tIn.value = half.texture; this.pass(this.mDof, this.rtD); half = this.rtD; }
      u.tDof.value = this.rtD.texture;
      // bloom
      if (o.bloom > 0 || o.halation > 0) {
        this.mBright.uniforms.tIn.value = this.rtH.texture; this.mBright.uniforms.seuil.value = o.bloomSeuil; this.pass(this.mBright, this.rtB);
        let prev = this.rtB;
        for (let i = 0; i < this.mips.length; i++) { const m = this.mDown; m.uniforms.tIn.value = prev.texture; m.uniforms.texel.value.set(1 / prev.width, 1 / prev.height); this.pass(m, this.mips[i]); prev = this.mips[i]; }
        const n = this.mips.length; this.pass2copy(this.mips[n - 1], this.ups[n - 1]);
        for (let i = n - 2; i >= 0; i--) { const m = this.mUp; m.uniforms.tIn.value = this.ups[i + 1].texture; m.uniforms.tBase.value = this.mips[i].texture; m.uniforms.texel.value.set(1 / this.ups[i + 1].width, 1 / this.ups[i + 1].height); this.pass(m, this.ups[i]); }
        u.tBloom.value = this.ups[Math.min(1, n - 1)].texture; u.tHalo.value = this.ups[Math.min(Math.max(2, n - 2), n - 1)].texture;
      } else { u.tBloom.value = this.rtH.texture; u.tHalo.value = this.rtH.texture; u.bloom.value = 0; u.halation.value = 0; }
      u.bloom.value = o.bloom; u.halation.value = o.halation;
      u.tScene.value = src; u.time.value = (t || 0) % 97.0 + (this.frame++ % 3) * 0.0;
      this.pass(this.mComp, null);
    }
    pass2copy(a, b) { this.mUp.uniforms.tIn.value = a.texture; this.mUp.uniforms.tBase.value = this.blackTex || (this.blackTex = (() => { const d = new T.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); d.needsUpdate = true; return d; })()); this.mUp.uniforms.texel.value.set(1 / a.width, 1 / a.height); this.pass(this.mUp, b); }
  }
  R.Post = Post;
})(window);
