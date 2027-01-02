// SECOND PASSAGE. Fait dire à l'appli, hors navigateur, les phrases du carnet pour une liste de carnets lus sur l'entrée standard.
// Entrée : [{ aujourdhui, seances: [{ date_locale, controlee }] }] ; sortie : [[phrases]]. Aucun calcul ici : seulement l'appel des fonctions de l'appli.
import { echeances } from '../../app/js/carnet.js';
import { phrasesCarnet } from '../../app/js/ecran-materiel.js';
let texte = ''; for await (const morceau of process.stdin) texte += morceau;
console.log(JSON.stringify(JSON.parse(texte).map((c) => phrasesCarnet(echeances(c.seances, c.aujourdhui, []), c.aujourdhui))));
