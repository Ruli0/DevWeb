// RENDU.Cine : caméra de cinématique, déterministe (état = fonction de t uniquement, aucune dérive d'une image à l'autre).
// Un « plan » = { d, de:{pos,cible,fov}, vers:{pos,cible,fov}, ease, orbite?, handheld, focus|focusSur, rack, roll }
//   - travelling : de/vers différents (ease 'inout' ou 'lin')   - fixe : vers absent
//   - orbite : { centre:[x,y,z], rayon, a0, a1 (rad), hauteur, hauteur1 } autour du centre
//   - plongée / contre-plongée : positions de/vers + « cible » (helpers Cine.plongee / Cine.contrePlongee)
//   - handheld : amplitude 0..1 (0,25 = respiration, 1 = épaule)
//   - mise au point : focus (m) ou focusSur:[x,y,z] (distance recalculée) ; rack:{de:[x,y,z]|m, vers:[x,y,z]|m, t0, t1 (0..1 du plan)}
//   - ouverture : 0 = tout net ; ~1 = plan moyen flou de fond marqué ; ~2.5 = très ouvert
// const seq = RENDU.Cine.sequence(plans); const st = seq.at(t); RENDU.Cine.appliquer(camera, st); post.render(..., st.dof)
(function (g) {
  const R = g.RENDU = g.RENDU || {}; const T = THREE;
  const lerp = (a, b, k) => a + (b - a) * k, clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const EASE = { lin: (u) => u, inout: (u) => u * u * (3 - 2 * u), doux: (u) => u * u * u * (u * (u * 6 - 15) + 10), out: (u) => 1 - (1 - u) * (1 - u), in: (u) => u * u };
  // bruit lisse déterministe (somme de sinus incommensurables) dans [-1,1]
  const bruit = (t, s) => (Math.sin(t * 1.13 + s * 12.9) * 0.5 + Math.sin(t * 2.31 + s * 78.2 + 1.7) * 0.3 + Math.sin(t * 4.77 + s * 37.7 + 0.4) * 0.2);
  const V = (a) => new T.Vector3(a[0], a[1], a[2]);

  function etat(p, tl, tg, idx) {
    const u = clamp(tl / p.d, 0, 1), e = (EASE[p.ease] || EASE.inout)(u);
    let pos, cib, fov;
    if (p.orbite) { const o = p.orbite, a = lerp(o.a0, o.a1, e), h = lerp(o.hauteur, o.hauteur1 == null ? o.hauteur : o.hauteur1, e), c = V(o.centre), r = lerp(o.rayon, o.rayon1 == null ? o.rayon : o.rayon1, e);
      pos = new T.Vector3(c.x + Math.sin(a) * r, c.y + h, c.z + Math.cos(a) * r); cib = c.clone().add(V(o.visee || [0, 0, 0])); fov = lerp(p.de ? p.de.fov : 35, p.vers ? p.vers.fov : (p.de ? p.de.fov : 35), e); }
    else { const A = p.de, B = p.vers || p.de; pos = V(A.pos).lerp(V(B.pos), e); cib = V(A.cible).lerp(V(B.cible), e); fov = lerp(A.fov || 35, B.fov || A.fov || 35, e); }
    // handheld : décalage de position (m) + petite rotation de visée (via déplacement de la cible) + roulis (rad)
    const h = p.handheld || 0, s = idx * 3.7 + 1, roll0 = p.roll || 0;
    let roll = roll0 * (typeof roll0 === 'number' ? 1 : 0);
    if (h > 0) {
      pos.x += bruit(tg * 0.9, s) * 0.012 * h; pos.y += bruit(tg * 1.1, s + 1) * 0.010 * h + Math.sin(tg * 1.6) * 0.004 * h; pos.z += bruit(tg * 0.7, s + 2) * 0.010 * h;
      const dir = cib.clone().sub(pos), L = dir.length(); const yaw = bruit(tg * 1.3, s + 3) * 0.0045 * h, pit = bruit(tg * 1.5, s + 4) * 0.0035 * h;
      const right = new T.Vector3().crossVectors(dir, new T.Vector3(0, 1, 0)).normalize(), up = new T.Vector3().crossVectors(right, dir).normalize();
      cib.addScaledVector(right, yaw * L).addScaledVector(up, pit * L); roll += bruit(tg * 0.8, s + 5) * 0.004 * h;
    }
    // mise au point
    const dist = (f) => Array.isArray(f) ? pos.distanceTo(V(f)) : f;
    let focus = p.focus != null ? p.focus : p.focusSur ? dist(p.focusSur) : cib.distanceTo(pos);
    if (p.rack) { const r = p.rack, k = EASE.doux(clamp((u - r.t0) / (r.t1 - r.t0), 0, 1)); focus = lerp(dist(r.de), dist(r.vers), k); }
    return { pos, cible: cib, fov, roll, plan: idx, tl, u, dof: { focus, aperture: p.ouverture == null ? 0.8 : p.ouverture }, coupe: tl < 1 / 30 };
  }

  R.Cine = {
    EASE, bruit,
    sequence(plans) {
      const deb = []; let t = 0; for (const p of plans) { deb.push(t); t += p.d; }
      return { duree: t, debuts: deb, plans,
        at(tg) { let i = 0; for (let k = 0; k < plans.length; k++) if (tg >= deb[k]) i = k; return etat(plans[i], tg - deb[i], tg, i); } };
    },
    appliquer(cam, st) {
      cam.position.copy(st.pos); cam.up.set(0, 1, 0); cam.lookAt(st.cible);
      if (st.roll) { const f = st.cible.clone().sub(st.pos).normalize(); cam.rotateOnWorldAxis(f, st.roll); cam.up.applyAxisAngle(f, st.roll); }
      if (cam.fov !== st.fov) { cam.fov = st.fov; cam.updateProjectionMatrix(); }
      cam.updateMatrixWorld();
    },
    // helpers de plans (cible = [x,y,z] du sujet, ex. la poitrine)
    travelling(de, vers, cible, d, o) { return Object.assign({ d, de: { pos: de, cible, fov: 35 }, vers: { pos: vers, cible, fov: 35 }, ease: 'inout' }, o || {}); },
    plongee(pos, cible, d, o) { return Object.assign({ d, de: { pos, cible, fov: 38 }, vers: { pos: [pos[0], pos[1] - 0.25, pos[2] + 0.2], cible, fov: 38 }, ease: 'inout' }, o || {}); },
    contrePlongee(pos, cible, d, o) { return Object.assign({ d, de: { pos, cible, fov: 34 }, vers: { pos: [pos[0], pos[1] + 0.12, pos[2] - 0.2], cible, fov: 34 }, ease: 'inout' }, o || {}); },
    // champ / contre-champ de deux personnages face à face : A (x gauche) et B (x droit) ; épaule du partenaire au premier plan
    champContrechamp(a, b, o) { o = Object.assign({ dist: 2.2, haut: 1.55, ecart: 0.55, fov: 32, d: 2.2, cibleY: 1.55 }, o || {});
      const dir = new T.Vector3(b[0] - a[0], 0, b[2] - a[2]).normalize(), perp = new T.Vector3(-dir.z, 0, dir.x);
      const mk = (from, to, sgn) => { const p = new T.Vector3(...from).addScaledVector(dir, -sgn * o.dist).addScaledVector(perp, sgn * o.ecart); p.y = o.haut;
        return { d: o.d, de: { pos: [p.x, p.y, p.z], cible: [to[0], o.cibleY, to[2]], fov: o.fov }, vers: { pos: [p.x + dir.x * 0.18 * sgn, p.y - 0.03, p.z + dir.z * 0.18 * sgn], cible: [to[0], o.cibleY, to[2]], fov: o.fov }, ease: 'inout', handheld: 0.3, focusSur: [to[0], o.cibleY, to[2]] }; };
      return [mk(a, b, 1), mk(b, a, -1)]; },
  };
})(window);
