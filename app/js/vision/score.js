// Score d'une série sur une cible à zones. JavaScript pur.
//
// Règle appliquée : un impact prend la valeur de la zone la plus haute que son bord touche.
// Le bord du trou est à un demi-calibre du centre de l'impact. Sans calibre connu, on compte au centre du trou.
// C'est une estimation : en compétition, le comptage se fait à la jauge.

// distanceMm : distance du centre de l'impact au centre de la cible.
export function pointsImpact(distanceMm, modele, calibreMm = 0) {
  const bord = Math.max(0, distanceMm - (calibreMm > 0 ? calibreMm / 2 : 0));
  let points = 0;
  for (const z of modele.zones || []) {
    if (bord <= z.diametre_mm / 2 && z.valeur > points) points = z.valeur;
  }
  // Mouche : le bord du trou touche la zone de mouche. Exception, la carabine 10 m (« point-emporte ») : la mouche compte
  // quand le point blanc du 10 est enlevé en entier par le plomb. Il faut alors connaître le calibre ; sans lui, pas de mouche.
  const mouche = modele.mouche_mm > 0 && (modele.mouche_regle === 'point-emporte'
    ? calibreMm > modele.mouche_mm && distanceMm <= (calibreMm - modele.mouche_mm) / 2
    : bord <= modele.mouche_mm / 2);
  return { points, mouche };
}

// impactsMm : [{ xMm, yMm }] autour du centre de la cible.
export function scoreSerie(impactsMm, modele, calibreMm = 0) {
  if (!modele || !(modele.zones || []).length) return null;
  const valeurMax = Math.max(...modele.zones.map((z) => z.valeur));
  let total = 0, mouches = 0;
  const details = impactsMm.map((m) => {
    const r = pointsImpact(Math.hypot(m.xMm, m.yMm), modele, calibreMm);
    total += r.points;
    if (r.mouche) mouches++;
    return r;
  });
  return { total, max: valeurMax * impactsMm.length, mouches, details, calibreConnu: calibreMm > 0 };
}
