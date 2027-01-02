#!/bin/sh
# Contrôle négatif du testeur : la protection est retirée dans une COPIE de app/ (/tmp/ce6-neg/app, servie sur le port 8097),
# jamais dans le dossier du projet ; l'essai du testeur qui réussit sur la bêta 6 doit alors échouer.
ICI=/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
N=/tmp/ce6-neg
cd $ICI
remettre() { rm -rf $N/app && cp -r $N/ref $N/app; }
export CE_BASE=http://localhost:8097/app/
# NEG1 : l'écran du minuteur se dessine même si un autre écran a été demandé pendant le chargement du règlement.
remettre; sed -i '87s|.*|  // contrôle négatif du testeur : protection retirée|' $N/app/js/ecran-minuteur.js
diff $N/ref/js/ecran-minuteur.js $N/app/js/ecran-minuteur.js > NEG1-diff.txt
CE_SUFFIXE=-NEG1 python3 a4_autres_retards.py N > NEG1-minuteur.txt 2>&1
# NEG2 : le tir en direct continue même si l'écran a été quitté pendant l'ouverture de la caméra.
remettre; sed -i '537s|.*|  // contrôle négatif du testeur : protection retirée|; 540s|.*|  // contrôle négatif du testeur : protection retirée|' $N/app/js/app.js
diff $N/ref/js/app.js $N/app/js/app.js > NEG2-diff.txt
CE_SUFFIXE=-NEG2 python3 a3_camera.py K03,K06 > NEG2-camera.txt 2>&1
# NEG3 : l'écran Matériel se dessine même si un autre écran a été demandé pendant ses lectures.
remettre; sed -i '104s|.*|  // contrôle négatif du testeur : protection retirée|' $N/app/js/ecran-materiel.js
diff $N/ref/js/ecran-materiel.js $N/app/js/ecran-materiel.js > NEG3-diff.txt
CE_SUFFIXE=-NEG3 CE_PAIRES='Matériel>Choix de la cible;Matériel>Photo;Matériel>Progression' python3 a2_matrice.py 350 > NEG3-materiel.txt 2>&1
# Témoin : la copie remise à l'identique, les mêmes essais réussissent de nouveau.
remettre; diff -r $N/ref $N/app > NEG0-diff.txt && echo "copie identique au projet" >> NEG0-diff.txt
CE_SUFFIXE=-NEG0 python3 a4_autres_retards.py N > NEG0-temoin.txt 2>&1
echo "CONTROLE NEGATIF TERMINE" >> NEG0-temoin.txt
