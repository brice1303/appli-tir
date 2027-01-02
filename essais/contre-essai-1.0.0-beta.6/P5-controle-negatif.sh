#!/bin/sh
# Cinquième contrôle, contrôle négatif du testeur : une ligne de la correction de N9 est retirée dans une COPIE de app/
# (/tmp/ce6-neg5/app, port 8097), jamais dans le projet ; mon essai qui réussit sur le code remis doit alors échouer.
ICI=/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
N=/tmp/ce6-neg5
cd $ICI
remettre() { cp -r $N/ref/. $N/app/; }
export CE_BASE=http://localhost:8097/app/
# A : la boucle continue de compter pendant l'enregistrement.
remettre; sed -i "s|^  if (T.fin) return;   // série en cours d'enregistrement : plus rien n'est compté, ce qui est à l'écran est ce qui est gardé|  // contrôle négatif du testeur : la boucle compte encore|" $N/app/js/app.js
diff $N/ref/js/app.js $N/app/js/app.js > P5-NEGA-diff.txt
CE_SUFFIXE=-NEGA python3 P5-a16_tir_pendant_enregistrement.py > P5-NEGA-tir.txt 2>&1
# B : l'écran de tir obéit encore pendant l'enregistrement.
remettre; sed -i "s|^  if (ecran) ecran.inert = true;|  // contrôle négatif du testeur : l'écran obéit encore|" $N/app/js/app.js
diff $N/ref/js/app.js $N/app/js/app.js > P5-NEGB-diff.txt
CE_SUFFIXE=-NEGB python3 P5-a18_serie_figee.py V1 > P5-NEGB-touchers.txt 2>&1
# C : après un enregistrement refusé, l'écran reste figé.
remettre; sed -i "s|^    if (ecran) ecran.inert = false;|    // contrôle négatif du testeur : l'écran reste inerte|" $N/app/js/app.js
diff $N/ref/js/app.js $N/app/js/app.js > P5-NEGC-diff.txt
CE_SUFFIXE=-NEGC python3 P5-a18_serie_figee.py V3 > P5-NEGC-refus.txt 2>&1
remettre; diff -r $N/ref $N/app > P5-NEG0-diff.txt && echo "copie identique au code remis" >> P5-NEG0-diff.txt
echo "P5 CONTROLE NEGATIF TERMINE $(date -u +%H:%M:%S)" >> P5-NEG0-diff.txt
