/*
 * Le personnage récurrent de la chaîne « avis » : un double stylisé de l'auteur, en papier découpé, le même dans chaque vidéo.
 * Version 2D (SVG). Il est fait d'un squelette simple : chaque pose est une liste d'angles, donc en ajouter une coûte une ligne.
 *   svg(pose, allure)          le dessin, dans un repère où les pieds sont en (0, 0) et la tête vers le haut (y négatif)
 *   jouer(c, el, pose, t0, d)  son petit mouvement (respiration, geste), en répétitions finies
 *   PLACES                     où il se tient dans chaque décor, à quelle taille, et les poses que le décor accepte
 * Les angles : 0 = vers le bas, 90 = vers la droite de l'image, 180 = vers le haut, négatif = vers la gauche.
 */
(function (racine, fabrique) {
  const api = fabrique();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else { racine.Avis = racine.Avis || {}; racine.Avis.personnage = api; }
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  const PEAU = '#f3c6a0', PAPIER = '#f6f1e7';
  // Les trois allures proposées à l'auteur ; il en choisit une (studio/avis/style.js, "personnage").
  const ALLURES = {
    hibou: { nom: 'Le hibou (la mascotte choisie)', hibou: true },
    bonnet: { nom: 'Le bonnet', coiffe: 'bonnet', couleurCoiffe: '#ff8a3d', cheveux: '#3a2a22', haut: '#2f7f8a', bas: '#22323f', chaussures: '#f2c14e' },
    casquette: { nom: 'La casquette', coiffe: 'casquette', couleurCoiffe: '#5b8cff', cheveux: '#2a2018', haut: '#f2c14e', bas: '#2b3a55', chaussures: '#e0564a' },
    boucles: { nom: 'Les boucles et les lunettes', coiffe: 'boucles', cheveux: '#4a3020', haut: '#e0564a', bas: '#2e3b4e', chaussures: '#f6f1e7', lunettes: true },
  };
  // Les poses : [bras gauche, avant-bras gauche], [bras droit, avant-bras droit], [cuisse g., tibia g.], [cuisse d., tibia d.].
  // « gauche » et « droite » sont celles de l'image. dos : vu de dos (pas de visage). bassin : hauteur du bassin (assis = plus bas).
  const POSES = {
    debout: { bg: [-10, -4], bd: [10, 4], jg: [-5, -2], jd: [5, 2] },
    salue: { bg: [-10, -4], bd: [140, 172], jg: [-5, -2], jd: [5, 2], geste: 'bd' },
    montre: { bg: [-12, -6], bd: [82, 88], jg: [-5, -2], jd: [8, 3], geste: 'bd' },
    reflechit: { bg: [-28, 62], bd: [26, 158], jg: [-5, -2], jd: [5, 2], penche: -4 },
    marche: { bg: [-26, -44], bd: [22, 40], jg: [-22, -6], jd: [24, 42], geste: 'marche' },
    assis: { bg: [-34, 28], bd: [34, -28], jg: [-58, -4], jd: [58, 4], bassin: -118 },
    grimpe: { bg: [-152, -176], bd: [136, 168], jg: [-52, 12], jd: [34, -12], dos: true, geste: 'grimpe' },
  };
  const L = { bras: 82, avant: 78, cuisse: 96, tibia: 100 };
  const rad = (a) => (a * Math.PI) / 180;
  const bout = (p, angle, longueur) => [p[0] + Math.sin(rad(angle)) * longueur, p[1] + Math.cos(rad(angle)) * longueur];
  const f = (n) => Math.round(n * 10) / 10;
  // Un membre en papier : un trait épais, bordé d'un liseré clair (le bord du papier découpé).
  const trait = (pts, largeur, couleur) => { const d = `M${pts.map((p) => `${f(p[0])} ${f(p[1])}`).join(' L')}`; return `<path d="${d}" fill="none" stroke="${PAPIER}" stroke-width="${largeur + 12}" stroke-linecap="round" stroke-linejoin="round"/><path d="${d}" fill="none" stroke="${couleur}" stroke-width="${largeur}" stroke-linecap="round" stroke-linejoin="round"/>`; };
  const BORD = `stroke="${PAPIER}" stroke-width="7" stroke-linejoin="round" paint-order="stroke"`;

  // Le hibou de verre : la mascotte du compte (l'auteur : « Je verrais plus un hibou qu'un personnage pour la référence », puis
  // « Fais le hibou couleur verre transparent et plus petit », 16 nov.).
  // Mêmes poses que le personnage, lues autrement : ses ailes sont ses bras (seul l'angle du haut du bras compte), il n'a pas de dos.
  // Mêmes noms de groupes (.elan, .tete-p, .bg, .bd, .jg, .jd), donc le même mouvement dans jouer().
  function hibou(pose) {
    const P = POSES[pose] || POSES.debout;
    // En verre (demande de l'auteur : « couleur verre transparent ») : des aplats bleutés très transparents, un liseré blanc,
    // des reflets. Pas de dégradé SVG : un dégradé défini dans un plan caché ne s'applique plus (piège des décors).
    const VERRE = 'fill="#bfe6ff" fill-opacity=".26"', FONCE = 'fill="#9fd4f5" fill-opacity=".36"';
    const BORDV = 'stroke="#ffffff" stroke-opacity=".9" stroke-width="5" stroke-linejoin="round"';
    const reflet = (d, l) => `<path d="${d}" fill="none" stroke="#ffffff" stroke-opacity=".75" stroke-width="${l}" stroke-linecap="round"/>`;
    const aile = (cls, x, angle, miroir) => `<g transform="translate(${x} -262) rotate(${f(-angle)})"><g class="${cls}"><path d="M0 -6 C${miroir * 62} 30 ${miroir * 58} 150 ${miroir * 8} 196 C${miroir * -34} 140 ${miroir * -30} 40 0 -6 Z" ${FONCE} ${BORDV}/>${reflet(`M${miroir * 22} 40 Q${miroir * 34} 90 ${miroir * 20} 140`, 5)}</g></g>`;
    const patte = (cls, x) => `<g transform="translate(${x} -8)"><g class="${cls}"><path d="M0 0 L-22 14 M0 0 L0 20 M0 0 L22 14" fill="none" stroke="#ffffff" stroke-opacity=".8" stroke-width="10" stroke-linecap="round"/></g></g>`;
    const corps = `<ellipse cx="0" cy="-168" rx="124" ry="170" ${VERRE} ${BORDV}/><ellipse cx="0" cy="-138" rx="80" ry="118" fill="#ffffff" fill-opacity=".16"/>`
      + [[-30, -190], [30, -190], [0, -150], [-34, -112], [34, -112], [0, -74]].map(([x, y]) => `<path d="M${x - 13} ${y} Q${x} ${y + 16} ${x + 13} ${y}" fill="none" stroke="#ffffff" stroke-opacity=".55" stroke-width="5" stroke-linecap="round"/>`).join('')
      + reflet('M-98 -230 Q-112 -160 -92 -90', 9);
    // La tête : deux aigrettes, deux grands yeux ronds, un petit bec. Les pupilles regardent vers le geste.
    const regard = pose === 'montre' ? 9 : pose === 'reflechit' ? -6 : 0, yT = -338;
    const oeil = (x) => `<circle cx="${x}" cy="${yT}" r="52" fill="#ffffff" fill-opacity=".72" ${BORDV}/><circle cx="${x + regard}" cy="${yT + (pose === 'reflechit' ? -8 : 2)}" r="24" fill="#17283a" fill-opacity=".9"/><circle cx="${x + regard + 8}" cy="${yT - 8 + (pose === 'reflechit' ? -8 : 0)}" r="8" fill="#ffffff"/>`;
    const tete = `<path d="M-112 ${yT - 46} L-128 ${yT - 150} L-52 ${yT - 96} Z M112 ${yT - 46} L128 ${yT - 150} L52 ${yT - 96} Z" ${FONCE} ${BORDV}/><ellipse cx="0" cy="${yT}" rx="128" ry="112" ${VERRE} ${BORDV}/>${reflet(`M-104 ${yT - 44} Q-72 ${yT - 92} -22 ${yT - 100}`, 8)}<g class="yeux">${oeil(-52)}${oeil(52)}</g><ellipse class="bouche" cx="0" cy="${yT + 62}" rx="26" ry="0.1" fill="#5a1630" fill-opacity=".92"/><path class="bec" d="M-17 ${yT + 34} L17 ${yT + 34} L0 ${yT + 70} Z" fill="#ffffff" fill-opacity=".8" ${BORDV}/>`;
    return `<g class="perso hibou" data-pose="${pose}"><g class="elan"><g transform="rotate(${P.penche || 0})">${patte('jg', -44)}${patte('jd', 44)}${corps}${aile('bg', -104, P.bg[0], -1)}${aile('bd', 104, P.bd[0], 1)}<g class="tete-p">${tete}</g></g></g></g>`;
  }

  // Le hibou 2 (présentateur) : le même hibou de verre, mais articulé pour être animé image par image (plans.js, animer()).
  // Groupes : .h2-pos (place, vol) > #h2-hibou > .h2-corps (respiration, écrasement, depuis les pieds) > ailes .h2-ag / .h2-ad
  // (épaules), .h2-tete (inclinaison autour du cou) > sourcils .h2-sg / .h2-sd (forme = émotion), pupilles .h2-pg / .h2-pd (regard),
  // paupières .h2-lg / .h2-ld (clignement), bouche .h2-bouche et bec du bas .h2-mach (synchro labiale).
  const SOURCILS = {
    neutre: [[-92, -416, -52, -436, -14, -418], [14, -418, 52, -436, 92, -416]],
    defi: [[-94, -418, -52, -416, -14, -400], [14, -436, 52, -470, 94, -440]],
    choc: [[-94, -440, -52, -474, -12, -446], [12, -446, 52, -474, 94, -440]],
    agace: [[-94, -432, -52, -420, -12, -396], [12, -396, 52, -420, 94, -432]],
    panique: [[-94, -404, -52, -418, -12, -446], [12, -446, 52, -418, 94, -404]],
    joie: [[-94, -424, -52, -462, -12, -430], [12, -430, 52, -462, 94, -424]],
  };
  const sourcil = (v) => `M${v[0]} ${v[1]} Q${v[2]} ${v[3]} ${v[4]} ${v[5]}`;
  // Costume « prince » (option presentateur.costume) : couronne dans la tête, cape derrière le corps (.h2-cape ondule, voir plans.js),
  // col d'hermine et broche devant les ailes. Sans option : aucune de ces pièces, le dessin est inchangé.
  function costumePrince() {
    const OR = 'fill="#ffcf3a"', LIS = 'stroke="#ffffff" stroke-opacity=".95" stroke-width="6" stroke-linejoin="round"';
    const hem = 'Q-165 6 -130 -8 Q-95 8 -60 -6 Q-30 8 0 -4 Q30 8 60 -6 Q95 8 130 -8 Q165 6 200 -16';
    const cape = '<defs><mask id="h2-mcape" maskUnits="userSpaceOnUse" x="-400" y="-400" width="800" height="500"><rect x="-400" y="-400" width="800" height="500" fill="#fff"/><ellipse cx="0" cy="-168" rx="120" ry="166" fill="#5c5c5c"/></mask></defs>'
      + '<g mask="url(#h2-mcape)"><g class="h2-cape">'
      + `<path d="M-112 -262 C-150 -230 -196 -120 -200 -16 ${hem} C196 -120 150 -230 112 -262 Q0 -290 -112 -262 Z" fill="#d02a55" ${LIS}/>`
      + `<path d="M-200 -16 ${hem} L196 -58 Q100 -44 0 -52 Q-100 -44 -196 -58 Z" fill="#ffb3c6"/>`
      + '<path d="M-84 -250 Q-124 -140 -146 -40 M-34 -230 Q-48 -140 -52 -60 M34 -230 Q48 -140 52 -60 M84 -250 Q124 -140 146 -40" fill="none" stroke="#9c1a3e" stroke-opacity=".5" stroke-width="6" stroke-linecap="round"/>'
      + `<path d="M-200 -16 ${hem}" fill="none" stroke="#ffcf3a" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>`
      + '</g></g>';
    const queue = ([x, y]) => `<path d="M${x} ${y} l-4 -10 q4 -4 8 0 z" fill="#2a2230"/>`;
    const col = '<path d="M-124 -250 Q-124 -214 -86 -206 Q-62 -196 -40 -204 Q0 -190 40 -204 Q62 -196 86 -206 Q124 -214 124 -250 Q0 -276 -124 -250 Z" fill="#fbfbff" stroke="#b7c9e6" stroke-width="4" stroke-linejoin="round"/>'
      + [[-104, -224], [-76, -210], [-46, -212], [0, -204], [46, -212], [76, -210], [104, -224], [-60, -226], [60, -226]].map(queue).join('')
      + `<circle cx="0" cy="-206" r="13" ${OR} stroke="#ffffff" stroke-width="4"/><circle cx="0" cy="-206" r="6.5" fill="#ff3f8e" stroke="#ffffff" stroke-width="2"/>`;
    const couronne = `<g transform="translate(0 -432) scale(1.18) translate(0 432)"><path d="M-46 -430 L-46 -490 L-25 -460 L0 -505 L25 -460 L46 -490 L46 -430 Z" ${OR} stroke="#ffffff" stroke-width="5" stroke-linejoin="round"/><path d="M-46 -444 H46" stroke="#e0a020" stroke-width="5"/>`
      + '<circle cx="-46" cy="-492" r="7" fill="#ffe9a0" stroke="#fff" stroke-width="3"/><circle cx="0" cy="-507" r="8" fill="#ffe9a0" stroke="#fff" stroke-width="3"/><circle cx="46" cy="-492" r="7" fill="#ffe9a0" stroke="#fff" stroke-width="3"/>'
      + '<circle cx="0" cy="-436" r="8" fill="#ff3f8e" stroke="#fff" stroke-width="2.5"/><circle cx="-26" cy="-437" r="5.5" fill="#3fa0ff" stroke="#fff" stroke-width="2.5"/><circle cx="26" cy="-437" r="5.5" fill="#3fa0ff" stroke="#fff" stroke-width="2.5"/></g>';
    return { cape, col, couronne };
  }
  // Costumes de princesse (option presentateur.revele : id) : le hibou arrive en prince puis se déguise au moment de la révélation (plans.js).
  // Même repère que costumePrince : { cape (derrière le corps), col (devant les ailes), couronne (dans la tête) }.
  function costumeRevele(id) {
    const LIS = 'stroke="#ffffff" stroke-opacity=".95" stroke-width="6" stroke-linejoin="round"';
    const hem = 'Q-165 6 -130 -8 Q-95 8 -60 -6 Q-30 8 0 -4 Q30 8 60 -6 Q95 8 130 -8 Q165 6 200 -16';
    const robe = (c1, c2, c3, plus, large) => {   // robe / cape qui ondule (.h2-cape2) derrière le corps
      const L = large || 0;
      return '<defs><mask id="h2-mcape2" maskUnits="userSpaceOnUse" x="-400" y="-400" width="800" height="500"><rect x="-400" y="-400" width="800" height="500" fill="#fff"/><ellipse cx="0" cy="-168" rx="120" ry="166" fill="#5c5c5c"/></mask></defs>'
        + '<g mask="url(#h2-mcape2)"><g class="h2-cape2">'
        + `<path d="M-112 -262 C${-150 - L} -230 ${-196 - L} -120 ${-200 - L} -16 ${hem} C${196 + L} -120 ${150 + L} -230 112 -262 Q0 -290 -112 -262 Z" fill="${c1}" ${LIS}/>`
        + `<path d="M${-200 - L} -16 ${hem} L${196 + L} -58 Q100 -44 0 -52 Q-100 -44 ${-196 - L} -58 Z" fill="${c2}"/>`
        + `<path d="M-84 -250 Q-124 -140 -146 -40 M-34 -230 Q-48 -140 -52 -60 M34 -230 Q48 -140 52 -60 M84 -250 Q124 -140 146 -40" fill="none" stroke="${c3}" stroke-opacity=".45" stroke-width="6" stroke-linecap="round"/>`
        + `<path d="M${-200 - L} -16 ${hem}" fill="none" stroke="${c3}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>${plus || ''}</g></g>`;
    };
    const flocon = (x, y, s, c) => `<path d="M${x - s} ${y} H${x + s} M${x} ${y - s} V${y + s} M${x - s * 0.7} ${y - s * 0.7} L${x + s * 0.7} ${y + s * 0.7} M${x + s * 0.7} ${y - s * 0.7} L${x - s * 0.7} ${y + s * 0.7}" stroke="${c}" stroke-width="4" stroke-linecap="round" fill="none"/>`;
    const etoile = (x, y, r, c) => `<path d="M${x} ${y - r} L${x + r * 0.3} ${y - r * 0.3} L${x + r} ${y} L${x + r * 0.3} ${y + r * 0.3} L${x} ${y + r} L${x - r * 0.3} ${y + r * 0.3} L${x - r} ${y} L${x - r * 0.3} ${y - r * 0.3} Z" fill="${c}" stroke="#fff" stroke-width="2.5" stroke-linejoin="round"/>`;
    const fleur = (x, y, r, c) => [0, 72, 144, 216, 288].map((a) => `<circle cx="${(x + r * 1.15 * Math.cos(a * Math.PI / 180)).toFixed(1)}" cy="${(y + r * 1.15 * Math.sin(a * Math.PI / 180)).toFixed(1)}" r="${r}" fill="${c}" stroke="#fff" stroke-width="2.5"/>`).join('') + `<circle cx="${x}" cy="${y}" r="${(r * 0.7).toFixed(1)}" fill="#ffd45c" stroke="#fff" stroke-width="2"/>`;
    const col = (c, plus) => `<path d="M-124 -250 Q-124 -214 -86 -206 Q-62 -196 -40 -204 Q0 -190 40 -204 Q62 -196 86 -206 Q124 -214 124 -250 Q0 -276 -124 -250 Z" fill="${c}" stroke="#ffffff" stroke-width="4" stroke-linejoin="round"/>${plus || ''}`;
    const noeud = (x, y, c, s) => `<g transform="translate(${x} ${y}) scale(${s || 1})"><path d="M0 0 L-34 -20 Q-44 0 -34 20 Z M0 0 L34 -20 Q44 0 34 20 Z" fill="${c}" stroke="#fff" stroke-width="4" stroke-linejoin="round"/><circle r="9" fill="${c}" stroke="#fff" stroke-width="4"/></g>`;
    if (id === 'elsa') {
      return {
        cape: robe('#8fd3ff', '#e4f6ff', '#4a9fe0', [[-110, -120], [110, -90], [-50, -50], [60, -150], [0, -100]].map(([x, y]) => flocon(x, y, 11, '#ffffff')).join('')),
        col: col('#e9f8ff', `<circle cx="0" cy="-206" r="11" fill="#bfeaff" stroke="#fff" stroke-width="4"/>`) + '<path d="M104 -300 Q158 -260 132 -190 Q118 -150 128 -110" fill="none" stroke="#f3d77a" stroke-width="30" stroke-linecap="round"/><path d="M104 -300 Q158 -260 132 -190 Q118 -150 128 -110" fill="none" stroke="#ffffff" stroke-opacity=".55" stroke-width="6" stroke-dasharray="14 12" stroke-linecap="round"/>' + noeud(128, -108, '#7fd0ff', 0.7),
        couronne: '<g transform="translate(0 -432) scale(1.18) translate(0 432)"><path d="M-48 -430 L-56 -500 L-30 -462 L-12 -520 L6 -462 L28 -508 L38 -462 L58 -496 L50 -430 Z" fill="#bfeaff" stroke="#ffffff" stroke-width="5" stroke-linejoin="round"/><path d="M-48 -442 H50" stroke="#5fb4ee" stroke-width="5"/><circle cx="-12" cy="-520" r="6" fill="#fff"/><circle cx="28" cy="-508" r="5" fill="#fff"/></g>',
      };
    }
    if (id === 'belle') {
      return {
        cape: robe('#ffcf3a', '#fff0a8', '#e0a020', etoile(-96, -90, 9, '#fff6c8') + etoile(96, -70, 9, '#fff6c8'), 40),
        col: col('#ffe27a', `<g transform="translate(0 -206)"><circle r="17" fill="#e8264a" stroke="#fff" stroke-width="4"/><circle r="8" fill="#b01034"/><path d="M0 14 L-12 40 M0 14 L14 38" stroke="#2fa05a" stroke-width="6" stroke-linecap="round"/></g>`),
        couronne: noeud(-52, -470, '#ffcf3a', 1.3) + '<path d="M-44 -440 Q0 -462 44 -440" fill="none" stroke="#e0a020" stroke-width="7" stroke-linecap="round"/>' + `<g transform="translate(44 -452)"><circle r="14" fill="#e8264a" stroke="#fff" stroke-width="3"/><circle r="6" fill="#b01034"/></g>`,
      };
    }
    if (id === 'raiponce') {
      const tresse = 'M-60 -300 C-170 -260 -190 -120 -150 -20 C-130 40 -150 70 -120 90';
      return {
        cape: robe('#c9a6f0', '#efe0ff', '#8a5ccf', fleur(-90, -80, 8, '#ff9fd0') + fleur(100, -100, 8, '#ff9fd0'))
          + `<g class="h2-natte"><path d="${tresse}" fill="none" stroke="#e9b93a" stroke-width="44" stroke-linecap="round"/><path d="${tresse}" fill="none" stroke="#ffe27a" stroke-width="14" stroke-opacity=".8" stroke-dasharray="18 22" stroke-linecap="round"/>${fleur(-170, -180, 9, '#d58cff')}${fleur(-168, -80, 9, '#ff9fd0')}${fleur(-128, 12, 9, '#d58cff')}</g>`,
        col: col('#efe0ff', fleur(0, -208, 11, '#ff9fd0')),
        couronne: '<path d="M-100 -432 Q0 -482 100 -432" fill="none" stroke="#3fb06a" stroke-width="9" stroke-linecap="round"/>' + fleur(-70, -452, 14, '#d58cff') + fleur(0, -470, 16, '#ff9fd0') + fleur(70, -452, 14, '#d58cff'),
      };
    }
    const meche = (x, y, r, c) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${c}" stroke="#ffffff" stroke-opacity=".85" stroke-width="3"/>`;
    const plume = (c1, c2) => `<g transform="translate(70 -462) rotate(24)"><path d="M0 0 C-16 -34 -10 -78 0 -110 C10 -78 16 -34 0 0 Z" fill="${c1}" stroke="#fff" stroke-width="4" stroke-linejoin="round"/><path d="M0 0 V-100" stroke="${c2}" stroke-width="4"/></g>`;
    const perles = (c, y) => [-96, -64, -32, 0, 32, 64, 96].map((x, i) => `<circle cx="${x}" cy="${y + Math.abs(x) * 0.12 + 4}" r="7" fill="${c}" stroke="#fff" stroke-width="2.5"/>`).join('');
    if (id === 'ariel') {
      const ecailles = [[-110, -100], [-50, -70], [20, -110], [90, -80], [-20, -40], [60, -30], [-90, -30]].map(([x, y]) => `<path d="M${x - 14} ${y} Q${x} ${y - 20} ${x + 14} ${y}" fill="none" stroke="#ffffff" stroke-opacity=".7" stroke-width="5" stroke-linecap="round"/>`).join('');
      return {
        cape: robe('#2fbf9a', '#bdf3e0', '#1b8f78', ecailles, 20),
        col: col('#c58cf0', `<g transform="translate(0 -204)"><path d="M-24 8 Q-24 -22 0 -22 Q24 -22 24 8 Q0 22 -24 8 Z" fill="#ffd1e8" stroke="#fff" stroke-width="4"/><path d="M0 -22 V14 M-12 -18 L-14 10 M12 -18 L14 10" stroke="#e58fb8" stroke-width="3" fill="none"/></g>`),
        couronne: '<path d="M-114 -400 Q-150 -340 -128 -290 M114 -400 Q150 -340 128 -290" fill="none" stroke="#e8402a" stroke-width="30" stroke-linecap="round"/>' + meche(-82, -448, 28, '#e8402a') + meche(82, -448, 28, '#e8402a') + meche(-36, -472, 30, '#f2603a') + meche(36, -472, 30, '#f2603a') + meche(0, -486, 26, '#e8402a'),
      };
    }
    if (id === 'tiana') {
      return {
        cape: robe('#7ccf3a', '#e6ffb8', '#4d9a1a', [[-100, -90], [60, -100], [-30, -50], [100, -40]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="9" fill="#ffffff" fill-opacity=".75"/>`).join(''), 30),
        col: col('#ffffff', `<path d="M-60 -214 Q0 -190 60 -214" fill="none" stroke="#7ccf3a" stroke-width="8" stroke-linecap="round"/><circle cx="0" cy="-200" r="9" fill="#ffd45c" stroke="#fff" stroke-width="3"/>`),
        couronne: meche(0, -474, 30, '#4a2a1a') + '<path d="M-70 -432 Q0 -470 70 -432" fill="none" stroke="#dfe8ee" stroke-width="10" stroke-linecap="round"/><path d="M-22 -452 L0 -486 L22 -452 Z" fill="#7ccf3a" stroke="#fff" stroke-width="5" stroke-linejoin="round"/>',
      };
    }
    if (id === 'pocahontas') {
      return {
        cape: robe('#c98a4b', '#f3d3a8', '#8a5a2a', '', 10),
        col: col('#f3d3a8', perles('#2fc2c8', -214)) + '<path d="M-104 -300 Q-150 -240 -126 -150 M104 -300 Q150 -240 126 -150" fill="none" stroke="#1c1418" stroke-width="30" stroke-linecap="round"/>',
        couronne: '<path d="M-114 -400 Q-150 -350 -130 -300 M114 -400 Q150 -350 130 -300" fill="none" stroke="#1c1418" stroke-width="34" stroke-linecap="round"/><path d="M-100 -436 Q0 -470 100 -436" fill="none" stroke="#1c1418" stroke-width="22" stroke-linecap="round"/><path d="M-96 -440 Q0 -474 96 -440" fill="none" stroke="#2fc2c8" stroke-width="9" stroke-linecap="round"/>' + plume('#ff5d4a', '#a31d10'),
      };
    }
    if (id === 'merida') {
      const boucles = [[-104, -428], [-122, -372], [-110, -318], [104, -428], [122, -372], [110, -318], [-62, -466], [62, -466], [0, -482], [-32, -480], [34, -480]];
      return {
        cape: robe('#2f7f8f', '#bfe6ee', '#1a5360', '<path d="M-100 -70 L-60 -100 L-20 -70 L20 -100 L60 -70 L100 -100" fill="none" stroke="#ffd45c" stroke-width="5" stroke-linecap="round"/>', 25),
        col: col('#d9b98a', `<path d="M-30 -208 Q0 -230 30 -208 Q0 -186 -30 -208 Z" fill="none" stroke="#7a5a2a" stroke-width="5"/>`),
        couronne: boucles.map(([x, y], i) => meche(x, y, 26 + (i % 3) * 2, i % 2 ? '#e0501e' : '#ef6a2a')).join(''),
      };
    }
    if (id === 'noel') {   // bonnet et écharpe de Noël (option presentateur.costume : 'noel')
      return {
        cape: '',
        col: '<path d="M-124 -246 Q-124 -210 -86 -202 Q0 -186 86 -202 Q124 -210 124 -246 Q0 -276 -124 -246 Z" fill="#d6283f" stroke="#fff" stroke-width="4" stroke-linejoin="round"/><path d="M-100 -232 L-84 -204 M-50 -236 L-40 -198 M10 -236 L14 -196 M60 -234 L66 -198 M104 -228 L96 -204" stroke="#ffffff" stroke-opacity=".85" stroke-width="9" stroke-linecap="round"/><path d="M70 -204 Q96 -150 76 -92 L110 -90 Q128 -150 104 -206 Z" fill="#d6283f" stroke="#fff" stroke-width="4" stroke-linejoin="round"/>',
        couronne: '<path d="M-92 -440 C-70 -540 10 -600 86 -566 C70 -530 98 -480 104 -440 Z" fill="#e03a3a" stroke="#ffffff" stroke-width="5" stroke-linejoin="round"/><rect x="-108" y="-462" width="216" height="34" rx="17" fill="#ffffff" stroke="#e6eefc" stroke-width="3"/><circle cx="88" cy="-568" r="22" fill="#ffffff" stroke="#e6eefc" stroke-width="3"/>',
      };
    }
    // cendrillon (par défaut)
    return {
      cape: robe('#8fc8ff', '#e4f2ff', '#4a8fe0', etoile(-100, -100, 9, '#ffffff') + etoile(90, -60, 8, '#ffffff') + etoile(-40, -40, 7, '#ffffff'), 30),
      col: col('#ffffff', noeud(0, -200, '#6fb4ff', 0.9)),
      couronne: '<g transform="translate(0 -432) scale(1.1) translate(0 432)"><path d="M-80 -432 Q0 -490 80 -432" fill="none" stroke="#e8e8f4" stroke-width="9" stroke-linecap="round"/><path d="M-30 -452 L0 -488 L30 -452 Z" fill="#cfe8ff" stroke="#fff" stroke-width="5" stroke-linejoin="round"/><circle cx="0" cy="-466" r="7" fill="#6fb4ff" stroke="#fff" stroke-width="3"/></g>' + noeud(-70, -450, '#6fb4ff', 0.8),
    };
  }
  function hibou2(opts) {
    const yT = -338, K = opts && opts.costume === 'prince' ? costumePrince() : opts && opts.costume ? costumeRevele(opts.costume) : { cape: '', col: '', couronne: '' };
    const R = opts && opts.revele ? costumeRevele(opts.revele) : null;
    if (R) { K.cape = `<g class="h2-pr-d">${K.cape}</g><g class="h2-rv-d" opacity="0">${R.cape}</g>`; K.col = `<g class="h2-pr-f">${K.col}</g><g class="h2-rv-f" opacity="0">${R.col}</g>`; K.couronne = `<g class="h2-pr-t">${K.couronne}</g><g class="h2-rv-t" opacity="0">${R.couronne}</g>`; }
    const VERRE = 'fill="#c9ecff" fill-opacity=".34"', FONCE = 'fill="#a6d8f7" fill-opacity=".46"';
    const BORDV = 'stroke="#ffffff" stroke-opacity=".95" stroke-width="7" stroke-linejoin="round"';
    const reflet = (d, l) => `<path d="${d}" fill="none" stroke="#ffffff" stroke-opacity=".8" stroke-width="${l}" stroke-linecap="round"/>`;
    const aile = (cls, x, m) => `<g transform="translate(${x} -262)"><g class="${cls}"><path d="M0 -6 C${m * 62} 30 ${m * 58} 150 ${m * 8} 196 C${m * -34} 140 ${m * -30} 40 0 -6 Z" ${FONCE} ${BORDV}/>${reflet(`M${m * 22} 40 Q${m * 34} 90 ${m * 20} 140`, 5)}<path d="M${m * 4} 196 l${m * -10} 18 M${m * 18} 178 l${m * 2} 20 M${m * -10} 180 l${m * -18} 12" stroke="#ffffff" stroke-opacity=".85" stroke-width="6" stroke-linecap="round"/></g></g>`;
    const patte = (x) => `<path d="M${x} -8 l-22 14 M${x} -8 l0 20 M${x} -8 l22 14" fill="none" stroke="#ffd45c" stroke-width="11" stroke-linecap="round"/>`;
    const corps = `<ellipse cx="0" cy="-168" rx="124" ry="170" ${VERRE} ${BORDV}/><ellipse cx="0" cy="-130" rx="82" ry="112" fill="#ffffff" fill-opacity=".2"/>`
      + [[-30, -190], [30, -190], [0, -150], [-34, -112], [34, -112], [0, -74]].map(([x, y]) => `<path d="M${x - 13} ${y} Q${x} ${y + 16} ${x + 13} ${y}" fill="none" stroke="#ffffff" stroke-opacity=".6" stroke-width="5" stroke-linecap="round"/>`).join('')
      + reflet('M-98 -230 Q-112 -160 -92 -90', 9);
    const oeil = (x, c) => `<clipPath id="h2-c${c}"><circle cx="${x}" cy="${yT}" r="50"/></clipPath><circle cx="${x}" cy="${yT}" r="52" fill="#ffffff" fill-opacity=".9" ${BORDV}/>`
      + `<g clip-path="url(#h2-c${c})"><g class="h2-p${c}"><circle cx="${x}" cy="${yT + 2}" r="26" fill="#121c28"/><circle cx="${x + 9}" cy="${yT - 8}" r="9" fill="#ffffff"/><circle cx="${x - 8}" cy="${yT + 12}" r="4" fill="#ffffff" fill-opacity=".8"/></g>`
      + `<rect class="h2-l${c}" x="${x - 56}" y="${yT - 56}" width="112" height="0" fill="#8fb8d6"/></g><circle cx="${x}" cy="${yT}" r="52" fill="none" ${BORDV}/>`;
    const tete = `<path d="M-112 ${yT - 46} L-128 ${yT - 150} L-52 ${yT - 96} Z M112 ${yT - 46} L128 ${yT - 150} L52 ${yT - 96} Z" ${FONCE} ${BORDV}/><ellipse cx="0" cy="${yT}" rx="128" ry="112" ${VERRE} ${BORDV}/>${K.couronne}`
      + reflet(`M-104 ${yT - 44} Q-72 ${yT - 92} -22 ${yT - 100}`, 8)
      + `<ellipse cx="-92" cy="${yT + 48}" rx="22" ry="12" fill="#ff7aa2" fill-opacity=".45"/><ellipse cx="92" cy="${yT + 48}" rx="22" ry="12" fill="#ff7aa2" fill-opacity=".45"/>`
      + oeil(-52, 'g') + oeil(52, 'd')
      + `<path class="h2-sg" d="${sourcil(SOURCILS.neutre[0])}" fill="none" stroke="#2a3a52" stroke-width="15" stroke-linecap="round"/><path class="h2-sd" d="${sourcil(SOURCILS.neutre[1])}" fill="none" stroke="#2a3a52" stroke-width="15" stroke-linecap="round"/>`
      + `<ellipse class="h2-bouche" cx="0" cy="${yT + 52}" rx="22" ry="0.1" fill="#5a1630"/><ellipse cx="0" cy="${yT + 52}" rx="10" ry="0.1" class="h2-langue" fill="#ff6f91"/>`
      + `<g transform="translate(0 ${yT + 44})"><g class="h2-mach"><path d="M-14 0 L14 0 L0 22 Z" fill="#ffc94d" stroke="#ffffff" stroke-width="4" stroke-linejoin="round"/></g></g>`
      + `<path d="M-19 ${yT + 26} L19 ${yT + 26} L0 ${yT + 52} Z" fill="#ffd45c" stroke="#ffffff" stroke-width="5" stroke-linejoin="round"/>`;
    // La triche : la réponse écrite sur le flanc, sous l'aile gauche (visible seulement quand il la soulève). Texte posé par plans.js.
    const triche = '<text class="h2-triche" x="0" y="0" transform="translate(-132 -72) rotate(-82)" font-size="44" font-weight="900" font-family="Inter, Arial, sans-serif" fill="#ffd45c" stroke="#13233d" stroke-width="8" paint-order="stroke" opacity="0"></text>';
    return `<g class="h2-pos"><g id="h2-hibou"><g class="h2-corps">${K.cape}${patte(-44)}${patte(44)}${corps}${triche}${aile('h2-ag', -104, -1)}${aile('h2-ad', 104, 1)}${K.col}<g class="h2-tete">${tete}</g></g></g></g>`;
  }

  function svg(pose = 'debout', allure = 'bonnet', opts = {}) {
    if (allure === 'hibou') return hibou(pose);
    if (allure === 'hibou2') return hibou2(opts);
    const P = POSES[pose] || POSES.debout, A = ALLURES[allure] || ALLURES.bonnet;
    const yB = P.bassin || -200, yE = yB - 150;                    // bassin et épaules
    // Chaque membre est dessiné autour de son articulation (l'origine de son groupe) : il tourne autour d'elle sans calcul.
    const membre = (cls, origine, angles, l1, l2, largeur, couleur, extremite) => {
      const coude = bout([0, 0], angles[0], l1), main = bout(coude, angles[1], l2);
      return `<g transform="translate(${f(origine[0])} ${f(origine[1])})"><g class="${cls}">${trait([[0, 0], coude, main], largeur, couleur)}${extremite(main, angles[1])}</g></g>`;
    };
    const main = (p) => `<circle cx="${f(p[0])}" cy="${f(p[1])}" r="21" fill="${PEAU}" ${BORD}/>`;
    const pied = (p, a) => `<ellipse cx="${f(p[0] + (P.dos ? 0 : Math.sign(a || 1) * 12))}" cy="${f(p[1] + 6)}" rx="34" ry="19" fill="${A.chaussures}" ${BORD}/>`;
    const jambes = membre('jg', [-30, yB], P.jg, L.cuisse, L.tibia, 40, A.bas, pied) + membre('jd', [30, yB], P.jd, L.cuisse, L.tibia, 40, A.bas, pied);
    const bras = (cls, x, angles) => membre(cls, [x, yE + 18], angles, L.bras, L.avant, 32, A.haut, main);
    const torse = `<path d="M-62 ${yE} Q0 ${yE - 26} 62 ${yE} L56 ${yB + 14} Q0 ${yB + 34} -56 ${yB + 14} Z" fill="${A.haut}" ${BORD}/>`
      + (A.coiffe === 'bonnet' && !P.dos ? `<path d="M-16 ${yE + 2} L-12 ${yE + 46} M16 ${yE + 2} L12 ${yE + 46}" stroke="${PAPIER}" stroke-width="5" stroke-linecap="round" opacity=".8"/>` : '');
    // La tête : de face (deux yeux, un sourire) ou de dos (les cheveux seuls).
    const yT = yE - 74;
    let tete = `<circle cx="0" cy="${yT}" r="64" fill="${P.dos ? A.cheveux : PEAU}" ${BORD}/>`;
    if (!P.dos) {
      tete += `<circle cx="-22" cy="${yT + 2}" r="7" fill="#22232a"/><circle cx="22" cy="${yT + 2}" r="7" fill="#22232a"/><path d="M-20 ${yT + 26} Q0 ${yT + 44} 20 ${yT + 26}" fill="none" stroke="#22232a" stroke-width="6" stroke-linecap="round"/>`;
      if (A.lunettes) tete += `<g fill="none" stroke="#22232a" stroke-width="5"><circle cx="-22" cy="${yT + 2}" r="19"/><circle cx="22" cy="${yT + 2}" r="19"/><path d="M-3 ${yT + 2} H3"/></g>`;
    }
    if (A.coiffe === 'bonnet') tete += `<path d="M-66 ${yT - 22} C-66 ${yT - 100} 66 ${yT - 100} 66 ${yT - 22} Z" fill="${A.couleurCoiffe}" ${BORD}/><rect x="-70" y="${yT - 38}" width="140" height="26" rx="12" fill="${A.couleurCoiffe}" ${BORD}/><circle cx="0" cy="${yT - 88}" r="15" fill="${PAPIER}"/>`;
    if (A.coiffe === 'casquette') tete += `<path d="M-64 ${yT - 22} C-64 ${yT - 90} 64 ${yT - 90} 64 ${yT - 22} Z" fill="${A.couleurCoiffe}" ${BORD}/>${P.dos ? '' : `<path d="M10 ${yT - 28} H104 Q112 ${yT - 16} 96 ${yT - 12} H10 Z" fill="${A.couleurCoiffe}" ${BORD}/>`}<path d="M-64 ${yT - 12} Q-70 ${yT + 16} -58 ${yT + 26}" fill="none" stroke="${A.cheveux}" stroke-width="12" stroke-linecap="round"/>`;
    if (A.coiffe === 'boucles') tete += [[-52, -34], [-28, -58], [2, -66], [32, -56], [54, -32], [-62, -6], [62, -6]].map(([x, y]) => `<circle cx="${x}" cy="${yT + y}" r="24" fill="${A.cheveux}" ${BORD}/>`).join('');
    // De dos (escalade) : les bras passent derrière le torse ; de face, devant.
    const bg = bras('bg', -54, P.bg), bd = bras('bd', 54, P.bd);
    const corps = P.dos ? `${bg}${bd}${jambes}${torse}` : `${jambes}${torse}${bg}${bd}`;
    return `<g class="perso" data-pose="${pose}"><g class="elan"><g transform="rotate(${P.penche || 0})">${corps}<g class="tete-p">${tete}</g></g></g></g>`;
  }

  // Le mouvement : il respire toujours ; certaines poses ont un geste (la main qui salue, le pas, la traction).
  // Tout passe par l'attribut « transform » des groupes (jamais par les propriétés x, y ou rotation de GSAP, qui se repèrent
  // dans l'image entière et décalent un dessin déjà placé par un groupe parent).
  // deja : le personnage est déjà en place à t0 (pas d'entrée), pour qu'il soit visible dès l'image 0.
  function jouer(c, el, pose, t0, d, deja) {
    const P = POSES[pose] || POSES.debout, q = (s) => el.querySelector(s);
    const fois = (periode) => Math.max(1, Math.floor(d / periode));
    const tr = (g, de, vers, plus, t) => c.ft(g, { attr: { transform: de } }, Object.assign({ attr: { transform: vers } }, plus), t);
    if (!deja) {
      c.ft(q('.perso'), { opacity: 0 }, { opacity: 1, duration: 0.2 }, t0 + 0.15);
      tr(q('.perso'), 'translate(0 70) scale(0.6)', 'translate(0 0) scale(1)', { duration: 0.5, ease: 'back.out(1.8)' }, t0 + 0.15);
    }
    tr(q('.tete-p'), 'translate(0 0)', 'translate(0 -7)', { duration: 0.9, ease: 'sine.inOut', yoyo: true, repeat: 2 * fois(1.8) - 1 }, t0 + 0.7);
    const balance = (cls, de, vers, periode) => tr(q(cls), `rotate(${de})`, `rotate(${vers})`, { duration: periode / 2, ease: 'sine.inOut', yoyo: true, repeat: 2 * fois(periode) - 1 }, t0 + 0.7);
    if (q('.hibou') && P.geste !== 'grimpe') { tr(q('.elan'), 'translate(0 0)', 'translate(0 -12)', { duration: 1.0, ease: 'sine.inOut', yoyo: true, repeat: 2 * fois(2.0) - 1 }, t0 + 0.7); if (!P.geste) { balance('.bg', -4, 6, 1.0); balance('.bd', 4, -6, 1.0); } }
    if (P.geste === 'bd') balance('.bd', -7, 9, 0.7);
    if (P.geste === 'marche') { balance('.jg', -12, 14, 0.9); balance('.jd', 12, -14, 0.9); balance('.bg', 10, -12, 0.9); balance('.bd', -10, 12, 0.9); }
    if (P.geste === 'grimpe') { balance('.bg', -5, 7, 2.2); tr(q('.elan'), 'translate(0 0)', 'translate(0 -16)', { duration: 1.1, ease: 'sine.inOut', yoyo: true, repeat: 2 * fois(2.2) - 1 }, t0 + 0.7); }
  }

  // Où il se tient dans chaque décor (pieds en x, y sur l'image 1080 × 1920), à quelle taille, et dans quelles poses.
  // Règle : le centre de sa tête (y − 424 × taille) reste au-dessus de 1200, pour que les sous-titres (1300 à 1430)
  // passent sur son torse ou ses jambes, jamais sur son visage.
  const PLACES = {
    cave: { x: 250, y: 1884, taille: 1.7, poses: ['reflechit', 'debout', 'montre', 'salue'], figurant: true },
    robot: { x: 232, y: 1884, taille: 1.7, poses: ['montre', 'reflechit', 'debout', 'salue'] },
    scene: { x: 566, y: 1668, taille: 1.3, poses: ['salue', 'debout', 'montre'] },
    mur: { x: 540, y: 1560, taille: 1.3, poses: ['grimpe'], figurant: true },
    salon: { x: 596, y: 1700, taille: 1.3, poses: ['reflechit', 'debout', 'montre', 'assis'] },
    riziere: { x: 760, y: 1560, taille: 0.95, poses: ['marche', 'debout', 'salue'] },
    champ: { x: 210, y: 1640, taille: 1.2, poses: ['montre', 'debout', 'reflechit', 'salue'] },
    supermarche: { x: 860, y: 1640, taille: 1.2, poses: ['reflechit', 'montre', 'debout'] },
  };

  // Les places sont réglées pour le personnage (visage à 424 au-dessus des pieds). Le hibou, lui, est petit et vole sur place :
  // il se tient à la même abscisse, juste au-dessus de la bande des sous-titres (qui commence à 1300), dans tous les décors.
  const VISAGE = { hibou: 338, defaut: 424 };
  const placer = (allure, place) => (allure === 'hibou' ? { x: place.x, y: 1282, taille: 0.6 } : { x: place.x, y: place.y, taille: place.taille });
  return { ALLURES, POSES, PLACES, VISAGE, SOURCILS, placer, svg, jouer };
});
