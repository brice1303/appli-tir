// Relève les empreintes des fichiers de app/js/vision/ au moment où les bancs du comptage sont lancés.
// La preuve de test (essais/ecrire_preuve.py) les compare aux fichiers livrés : elle dit ainsi, sans rejouer les bancs,
// s'ils ont bien tourné sur le code de vision qui est livré. Usage : node essais/relever-empreintes-vision.mjs
import { createHash } from 'node:crypto';
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
const racine = join(dirname(fileURLToPath(import.meta.url)), '..'), dossier = join(racine, 'app', 'js', 'vision');
const lignes = readdirSync(dossier).filter((f) => f.endsWith('.js')).sort()
  .map((f) => `${createHash('sha256').update(readFileSync(join(dossier, f))).digest('hex')}  app/js/vision/${f}`);
writeFileSync(join(racine, 'essais', 'bancs-empreintes-vision.txt'), lignes.join('\n') + '\n');
console.log(`${lignes.length} empreintes écrites dans essais/bancs-empreintes-vision.txt`);
