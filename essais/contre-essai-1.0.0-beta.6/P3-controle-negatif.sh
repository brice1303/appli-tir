#!/bin/sh
# Troisième contrôle, contrôle négatif du testeur : une correction est retirée dans une COPIE de app/ (/tmp/ce6-neg3/app, port 8097),
# jamais dans le projet ; l'essai du testeur qui réussit sur le code remis doit alors échouer.
ICI=/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
N=/tmp/ce6-neg3
cd $ICI
remettre() { cp -r $N/ref/. $N/app/; }
export CE_BASE=http://localhost:8097/app/
# A : l'accueil présente de nouveau comme « interrompue » une série en cours d'enregistrement (N2).
remettre; sed -i 's|  const brouillon = attente \&\& attente.id \&\& gardes.has(attente.id) ? null : attente;|  const brouillon = attente;   // contrôle négatif du testeur|' $N/app/js/app.js
diff $N/ref/js/app.js $N/app/js/app.js > P3-NEGA-diff.txt
CE_SUFFIXE=-NEGA python3 P3-a11_troisieme.py S11 > P3-NEGA-accueil.txt 2>&1
# B : une série enregistrée de nouveau oublie la sortie de cartouches déjà notée (N2, seconde défense).
remettre; sed -i 's|^const dejaSorti = (ancienne) => (ancienne \&\& ancienne.munition ? { munition: ancienne.munition } : {});|const dejaSorti = (ancienne) => ({});   // contrôle négatif du testeur|' $N/app/js/base.js
diff $N/ref/js/base.js $N/app/js/base.js > P3-NEGB-diff.txt
CE_SUFFIXE=-NEGB CE_POINT=2 python3 P3-a12_camera_recharge.py > P3-NEGB-serie.txt 2>&1
# C : en essai sans caméra, la taille de trou attendue vient de nouveau de l'arme par défaut (N1).
remettre; sed -i "s|    calibreMm: mode === 'essai' ? source.sim.o.calibreMm : (arme \&\& arme.calibreMm > 0 ? arme.calibreMm : 5.6),|    calibreMm: (arme \&\& arme.calibreMm > 0 ? arme.calibreMm : 5.6),   // contrôle négatif du testeur|" $N/app/js/app.js
diff $N/ref/js/app.js $N/app/js/app.js > P3-NEGC-diff.txt
CE_SUFFIXE=-NEGC python3 P3-a11_troisieme.py S8 > P3-NEGC-trou.txt 2>&1
# D : une phrase de confirmation est montrée par le premier écran venu (N4).
remettre; sed -i "s|  const cle = annonces.has(ecran) ? ecran : '', texte = annonces.get(cle) \|\| null;|  const cle = [...annonces.keys()][0] ?? '', texte = annonces.get(cle) \|\| null;   // contrôle négatif du testeur|" $N/app/js/app.js
diff $N/ref/js/app.js $N/app/js/app.js > P3-NEGD-diff.txt
CE_SUFFIXE=-NEGD python3 P3-a9_nouveaux.py C NEGD > P3-NEGD-annonce.txt 2>&1
# E : le verrou d'écran accordé après que le minuteur a été quitté n'est pas rendu.
remettre; sed -i 's|    if (C === moi) moi.verrou = verrou; else { try { verrou.release(); } catch { /\* déjà rendu \*/ } }|    moi.verrou = verrou;   // contrôle négatif du testeur|' $N/app/js/ecran-minuteur.js
diff $N/ref/js/ecran-minuteur.js $N/app/js/ecran-minuteur.js > P3-NEGE-diff.txt
CE_SUFFIXE=-NEGE python3 P3-a11_troisieme.py S10 > P3-NEGE-verrou.txt 2>&1
remettre; diff -r $N/ref $N/app > P3-NEG0-diff.txt && echo "copie identique au code remis" >> P3-NEG0-diff.txt
echo "P3 CONTROLE NEGATIF TERMINE $(date -u +%H:%M:%S)" >> P3-NEG0-diff.txt
