// page.js — page de démo : window.setup(cfg) puis window.frame(t, {clé: params}) ; utilisée par render.js (et en direct avec ?live).
(function () {
  const load = u => new Promise((ok, ko) => { const im = new Image(); im.onload = () => ok(im); im.onerror = () => ko(new Error('image ' + u)); im.src = u; });
  let renderer, heads = [], cfg, gl;
  window.setup = async function (c) {
    cfg = c; const D = window.DATA, trio = c.mode === 'trio', sc = c.scale || 1;
    const W = trio ? 1080 : 1080, H = trio ? 960 : 1920; let cw = Math.round(W * sc), ch = Math.round(H * sc); if (c.canvas) { cw = c.canvas.w; ch = c.canvas.h; }
    renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); renderer.setPixelRatio(1); renderer.setSize(cw, ch); renderer.setClearColor(0x000000, 1); document.body.appendChild(renderer.domElement); gl = renderer.getContext();
    heads = [];
    for (let i = 0; i < c.keys.length; i++) { const k = c.keys[i], d = D[k], [im, hd] = await Promise.all([load(d.image), d.imageHD && c.hd !== false ? load(d.imageHD) : null]);
      const view = c.view || (trio ? { x: 540 - 174.4, y: 300, w: 348.8, h: 930 } : { x: 0, y: 0, w: 1080, h: 1920 });
      let yx = null; if (d.yeux) { yx = JSON.parse(JSON.stringify(d.yeux)); if (yx.brows) yx.brows.image = await load(d.yeux.brows.image); if (yx.spec) yx.spec.image = await load(d.yeux.spec.image); }
      const h = new PhotoHead({ THREE, image: im, imageHD: hd, landmarks: d.landmarks, view, config: Object.assign({}, d.config, c.config), yeux: yx });
      h.viewport = trio ? { x: Math.round(i * cw / c.keys.length), y: 0, w: Math.round(cw / c.keys.length), h: ch } : { x: 0, y: 0, w: cw, h: ch }; h.key = k; heads.push(h); }
    return { w: cw, h: ch };
  };
  window.frame = function (t, P) {
    const t0 = performance.now(); renderer.setClearColor(0x000000, 1); renderer.clear();
    for (const h of heads) { h.update(t, (P && P[h.key]) || {}); h.render(renderer, h.viewport); }
    const px = new Uint8Array(4); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);   // force la fin du rendu (mesure fiable)
    return performance.now() - t0;
  };
  window.grab = (type, q) => renderer.domElement.toDataURL(type || 'image/png', q);
  window.timings = () => heads.map(h => ({ k: h.key, upd: h.timing.upd / h.timing.n, ov: h.timing.ov / h.timing.n }));
  window.heads = () => heads;
  if (location.search.includes('live')) (async () => { await window.setup({ keys: Object.keys(window.DATA), mode: 'single', scale: 0.5 }); const f = ts => { const t = ts / 1000, P = {}; Object.keys(window.DATA).forEach((k, i) => P[k] = Anim.testParams(t, i)); window.frame(t, P); requestAnimationFrame(f); }; requestAnimationFrame(f); })();
})();
