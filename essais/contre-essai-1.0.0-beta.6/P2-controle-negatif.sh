#!/bin/sh
# Second contrôle, contrôle négatif du testeur : une protection est retirée dans une COPIE de app/ (/tmp/ce6-neg2/app, port 8097),
# jamais dans le projet ; l'essai du testeur qui réussit sur le code remis doit alors échouer.
ICI=/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
N=/tmp/ce6-neg2
cd $ICI
remettre() { rm -rf $N/app && cp -r $N/ref $N/app; }
export CE_BASE=http://localhost:8097/app/
# A : le résultat d'une série se dessine même si un autre écran a été demandé pendant la lecture du lot.
remettre; sed -i 's|    if (moi !== tour) return;   // un autre écran a été demandé pendant la lecture du lot|    // contrôle négatif du testeur : protection retirée|' $N/app/js/app.js
diff $N/ref/js/app.js $N/app/js/app.js > P2-NEGA-diff.txt
CE_SUFFIXE=-NEGA python3 P2-a1_ecran_en_retard.py R01 > P2-NEGA-serie.txt 2>&1
# B : le minuteur démarre même si un autre écran a été demandé pendant la lecture des sons.
remettre; sed -i 's|  if (!ici()) { lancement = false; return; }   // un autre écran|  // contrôle négatif du testeur : protection retirée // un autre écran|; s|  if (!ici()) return;   // un autre écran a été demandé pendant la préparation des sons|  // contrôle négatif du testeur : protection retirée|' $N/app/js/ecran-minuteur.js
diff $N/ref/js/ecran-minuteur.js $N/app/js/ecran-minuteur.js > P2-NEGB-diff.txt
CE_SUFFIXE=-NEGB python3 P2-a1_ecran_en_retard.py R05 > P2-NEGB-minuteur.txt 2>&1
# C : la série interrompue est effacée par n'importe quel enregistrement de série.
remettre; sed -i "s#  if (attente \&\& (!attente.id || attente.id === id)) await base.ecrireReglage('brouillon', null);#  await base.ecrireReglage('brouillon', null);   // contrôle négatif du testeur#" $N/app/js/app.js
diff $N/ref/js/app.js $N/app/js/app.js > P2-NEGC-diff.txt
CE_SUFFIXE=-NEGC python3 P2-a9_nouveaux.py E1 > P2-NEGC-photo.txt 2>&1
# D : la fin d'un enregistrement de match arrête le minuteur en cours, quel qu'il soit.
remettre; sed -i "s#  if (moi !== C) { if (annonce \&\& !o.etat.annonce) o.etat.annonce = annonce; return; }#  // contrôle négatif du testeur : protection retirée#" $N/app/js/ecran-minuteur.js
diff $N/ref/js/ecran-minuteur.js $N/app/js/ecran-minuteur.js > P2-NEGD-diff.txt
CE_SUFFIXE=-NEGD python3 P2-a9_nouveaux.py E2 > P2-NEGD-match.txt 2>&1
remettre; diff -r $N/ref $N/app > P2-NEG0-diff.txt && echo "copie identique au code remis" >> P2-NEG0-diff.txt
echo "P2 CONTROLE NEGATIF TERMINE $(date -u +%H:%M:%S)" >> P2-NEG0-diff.txt
