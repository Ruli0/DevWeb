// camera-ps3.js : caméra de cinématique PS2/PS3. Déterministe (état = f(t)), cuts secs, travellings lents, tremblement très léger.
//   const seq = CAMPS3.sequence([ CAMPS3.profil(cible,{...}), CAMPS3.moyenContre(cible,{...}), ... ]); const st = seq.at(t); CAMPS3.appliquer(cam, st);
// Plan : { d, de:{pos,cible,fov}, vers:{pos,cible,fov}, ease, tremble } ; changer de plan = coupe sèche (aucun fondu).
(function (g) {
  const T = THREE, C = g.CAMPS3 = {};
  const E = { lin: (u) => u, inout: (u) => u * u * (3 - 2 * u), doux: (u) => u * u * u * (u * (u * 6 - 15) + 10) };
  const V = (a) => new T.Vector3(a[0], a[1], a[2]);
  const bruit = (t, s) => Math.sin(t * 1.13 + s * 12.9) * 0.5 + Math.sin(t * 2.31 + s * 78.2 + 1.7) * 0.3 + Math.sin(t * 4.77 + s * 37.7 + 0.4) * 0.2;
  const sph = (c, az, dist, dy) => [c[0] + Math.sin(az) * dist, c[1] + dy, c[2] + Math.cos(az) * dist]; // az = 0 : caméra devant (+z), pi/2 : côté +x
  // plan générique autour d'une cible : az (rad), dist, dy (hauteur caméra relative), fov ; dérive = déplacement lent (azimut, distance, dy)
  C.plan = (cible, o) => { o = Object.assign({ az: 0, dist: 2.2, dy: 0, fov: 32, d: 3, ease: 'doux', tremble: 0.25, derive: [0, 0, 0], cibleDy: 0, dfov: 0 }, o || {});
    const ct = [cible[0], cible[1] + o.cibleDy, cible[2]];
    return { d: o.d, de: { pos: sph(cible, o.az, o.dist, o.dy), cible: ct, fov: o.fov }, vers: { pos: sph(cible, o.az + o.derive[0], o.dist + o.derive[1], o.dy + o.derive[2]), cible: ct, fov: o.fov + o.dfov }, ease: o.ease, tremble: o.tremble }; };
  // profil : caméra perpendiculaire au regard du personnage (le personnage regarde +x -> caméra en +z : az = 0 si l'orientation est donnée par axe)
  C.profil = (cible, o) => C.plan(cible, Object.assign({ az: 0, dist: 1.5, dy: 0.0, fov: 30, derive: [0.05, -0.12, 0] }, o || {}));
  // plan moyen en légère contre-plongée : caméra sous la cible, qui regarde vers le haut ; le sujet domine
  C.moyenContre = (cible, o) => C.plan(cible, Object.assign({ az: 0.12, dist: 2.3, dy: -0.35, fov: 32, derive: [-0.06, -0.25, 0.03], cibleDy: 0.0 }, o || {}));
  C.gros = (cible, o) => C.plan(cible, Object.assign({ az: -0.18, dist: 1.5, dy: -0.12, fov: 27, derive: [0.04, -0.1, 0] }, o || {}));
  C.travelling = (de, vers, cible, d, o) => Object.assign({ d, de: { pos: de, cible, fov: 32 }, vers: { pos: vers, cible, fov: 32 }, ease: 'doux', tremble: 0.2 }, o || {});

  function etat(p, tl, tg, idx) {
    const u = Math.max(0, Math.min(1, tl / p.d)), e = (E[p.ease] || E.doux)(u), A = p.de, B = p.vers || p.de;
    const pos = V(A.pos).lerp(V(B.pos), e), cib = V(A.cible).lerp(V(B.cible), e), fov = A.fov + (B.fov - A.fov) * e, h = p.tremble || 0, s = idx * 3.1 + 1;
    pos.x += bruit(tg * 0.8, s) * 0.006 * h; pos.y += bruit(tg * 1.0, s + 1) * 0.005 * h; cib.x += bruit(tg * 1.2, s + 2) * 0.004 * h; cib.y += bruit(tg * 1.4, s + 3) * 0.004 * h;
    return { pos, cible: cib, fov, plan: idx, tl, u };
  }
  C.sequence = (plans) => { const deb = []; let t = 0; for (const p of plans) { deb.push(t); t += p.d; }
    return { duree: t, debuts: deb, plans, at(tg) { let i = 0; for (let k = 0; k < plans.length; k++) if (tg >= deb[k] - 1e-9) i = k; return etat(plans[i], tg - deb[i], tg, i); } }; };
  C.appliquer = (cam, st) => { cam.position.copy(st.pos); cam.up.set(0, 1, 0); cam.lookAt(st.cible); if (cam.fov !== st.fov) { cam.fov = st.fov; cam.updateProjectionMatrix(); } cam.updateMatrixWorld(); };
})(window);
