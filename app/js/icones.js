// Icônes de l'appli, dessinées pour elle : traits simples sur une grille de 24.
const TRAITS = {
  cible: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.2" fill="currentColor"/>',
  courbe: '<path d="M4 19V5"/><path d="M4 19h16"/><path d="M7 15l4-5 3 3 5-7"/>',
  materiel: '<rect x="4" y="8" width="16" height="11" rx="2"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/><path d="M4 13h16"/>',
  chrono: '<circle cx="12" cy="13.5" r="7.5"/><path d="M12 9.5v4l2.5 2"/><path d="M9.5 3h5"/>',
  camera: '<path d="M4 8h3l1.5-2h7L17 8h3v11H4z"/><circle cx="12" cy="13.5" r="3.5"/>',
  essai: '<path d="M9 3h6"/><path d="M10 3v6l-5 9a2 2 0 0 0 1.8 3h10.4a2 2 0 0 0 1.8-3l-5-9V3"/><path d="M7.5 15h9"/>',
  chevron: '<path d="M9 5l7 7-7 7"/>',
  photo: '<rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="12" cy="12" r="3.2"/><circle cx="12" cy="12" r="0.6"/><path d="M16.5 8.5h1"/>',
  fermer: '<path d="M6 6l12 12"/><path d="M18 6L6 18"/>',
  coche: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  defaire: '<path d="M9 7L4 12l5 5"/><path d="M4 12h10a6 6 0 0 1 0 12h-2" transform="translate(0 -5)"/>',
  corbeille: '<path d="M5 7h14"/><path d="M10 7V4h4v3"/><path d="M7 7l1 13h8l1-13"/>',
  plus: '<path d="M12 5v14"/><path d="M5 12h14"/>',
  haut: '<path d="M12 19V5"/><path d="M6 11l6-6 6 6"/>',
  bas: '<path d="M12 5v14"/><path d="M6 13l6 6 6-6"/>',
  gauche: '<path d="M19 12H5"/><path d="M11 6l-6 6 6 6"/>',
  droite: '<path d="M5 12h14"/><path d="M13 6l6 6-6 6"/>',
  main: '<path d="M12 21a6 6 0 0 1-6-6v-3.5a1.5 1.5 0 0 1 3 0V5a1.5 1.5 0 0 1 3 0v5.5V7a1.5 1.5 0 0 1 3 0v4a1.5 1.5 0 0 1 3 0v4a6 6 0 0 1-6 6z"/>',
};

// Rend le code SVG d'une icône. Décorative : le texte du bouton ou aria-label porte le sens.
export function icone(nom, taille = 24) {
  return `<svg width="${taille}" height="${taille}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">${TRAITS[nom] || ''}</svg>`;
}
