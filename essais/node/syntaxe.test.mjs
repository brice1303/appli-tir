// Chaque module de l'appli doit au moins se lire : un nom déclaré deux fois suffit à empêcher l'appli de s'ouvrir.
// Les modules qui touchent au navigateur ne peuvent pas être lancés ici ; on vérifie donc leur syntaxe, sans les exécuter.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const APP = join(dirname(fileURLToPath(import.meta.url)), '../../app');
const modules = [...readdirSync(join(APP, 'js')).filter((f) => f.endsWith('.js')).map((f) => `js/${f}`),
  ...readdirSync(join(APP, 'js/vision')).filter((f) => f.endsWith('.js')).map((f) => `js/vision/${f}`), 'sw.js'];

test('tous les modules de l\'appli se lisent sans erreur de syntaxe', () => {
  assert.ok(modules.length >= 18, `modules trouvés : ${modules.length}`);
  for (const f of modules) {
    const r = spawnSync(process.execPath, ['--input-type=module', '--check'], { input: readFileSync(join(APP, f)), encoding: 'utf8' });
    assert.equal(r.status, 0, `${f} : ${(r.stderr || '').split('\n').slice(0, 4).join(' | ')}`);
  }
});

// Tous les fichiers du dossier de l'appli, sauf le service worker lui-même.
function fichiers(dossier, prefixe = '') {
  return readdirSync(dossier).flatMap((nom) => (statSync(join(dossier, nom)).isDirectory() ? fichiers(join(dossier, nom), `${prefixe}${nom}/`) : [`${prefixe}${nom}`]));
}

test('tout fichier de l\'appli (modules, styles, données, images, page) est dans la liste gardée pour l\'usage sans réseau, et rien d\'autre', () => {
  const sw = readFileSync(join(APP, 'sw.js'), 'utf8'), liste = [...sw.matchAll(/^\s+'([^']+)',$/gm)].map((m) => m[1]);
  const presents = fichiers(APP).filter((f) => f !== 'sw.js' && !f.startsWith('.'));
  assert.ok(presents.length >= 25, `fichiers trouvés : ${presents.length}`);
  for (const f of presents) assert.ok(liste.includes(f), `${f} manque dans la liste de sw.js`);
  for (const f of liste.filter((l) => l !== './')) assert.ok(presents.includes(f), `sw.js garde ${f}, qui n'existe pas`);
  assert.equal(new Set(liste).size, liste.length, 'un fichier est listé deux fois dans sw.js');
});
