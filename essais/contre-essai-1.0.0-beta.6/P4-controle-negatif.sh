#!/bin/sh
# Quatrième contrôle, contrôle négatif du testeur : une correction est retirée dans une COPIE de app/ (/tmp/ce6-neg4/app, port 8097),
# jamais dans le projet ; l'essai du testeur qui réussit sur le code remis doit alors échouer.
ICI=/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
N=/tmp/ce6-neg4
cd $ICI
remettre() { cp -r $N/ref/. $N/app/; }
export CE_BASE=http://localhost:8097/app/
# A : la série interrompue n'est plus effacée dans le bloc de la série.
remettre; sed -i 's|cartouches: infos.coups > 0 ? infos.coups : impacts.length, brouillon: true });|cartouches: infos.coups > 0 ? infos.coups : impacts.length, brouillon: false });   // contrôle négatif du testeur|' $N/app/js/app.js
diff $N/ref/js/app.js $N/app/js/app.js > P4-NEGA-diff.txt
CE_SUFFIXE=-NEGA python3 P4-a11_troisieme.py S11 > P4-NEGA-accueil.txt 2>&1
# B : la sortie des cartouches n'est plus faite dans le bloc de la série.
remettre; sed -i 's|^  if (suite.stock) ligne = await reglerMunitions(ligne, suite.lot \|\| null, suite.cartouches, {}, (i) => reponse(lots.get(i)), (l) => lots.put(l));|  if (false) ligne = null;   // contrôle négatif du testeur|' $N/app/js/base.js
diff $N/ref/js/base.js $N/app/js/base.js > P4-NEGB-diff.txt
CE_SUFFIXE=-NEGB python3 P4-a15_un_seul_bloc.py Q1 > P4-NEGB-photo.txt 2>&1
# C : une série enregistrée de nouveau oublie la sortie de cartouches déjà notée.
remettre; sed -i 's|^const dejaSorti = (ancienne) => (ancienne \&\& ancienne.munition ? { munition: ancienne.munition } : {});|const dejaSorti = (ancienne) => ({});   // contrôle négatif du testeur|' $N/app/js/base.js
diff $N/ref/js/base.js $N/app/js/base.js > P4-NEGC-diff.txt
CE_SUFFIXE=-NEGC python3 P4-a15_un_seul_bloc.py Q4 > P4-NEGC-deux-fenetres.txt 2>&1
# D : n'importe quelle série enregistrée efface la série interrompue, même celle d'un autre tir.
remettre; sed -i 's|  const laSienne = (attente, id) => !!attente \&\& (!attente.id \|\| attente.id === id);|  const laSienne = (attente, id) => !!attente;   // contrôle négatif du testeur|' $N/app/js/base.js
diff $N/ref/js/base.js $N/app/js/base.js > P4-NEGD-diff.txt
CE_SUFFIXE=-NEGD python3 P4-a9_nouveaux.py E1 NEGD > P4-NEGD-photo-et-serie.txt 2>&1
remettre; diff -r $N/ref $N/app > P4-NEG0-diff.txt && echo "copie identique au code remis" >> P4-NEG0-diff.txt
echo "P4 CONTROLE NEGATIF TERMINE $(date -u +%H:%M:%S)" >> P4-NEG0-diff.txt
