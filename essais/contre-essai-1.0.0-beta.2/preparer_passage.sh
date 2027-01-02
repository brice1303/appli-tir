#!/bin/sh
# Reconstruit les dossiers servis par serveur.py pour lot3_passage.py (commandes git en lecture seule).
# Je les ai supprimés après l'essai pour ne garder ici que scripts, résultats et 12 captures.
set -e
D=/home/claude/clone-tir/essais/contre-essai-1.0.0-beta.2/passage
R=/home/claude/depot/appli-tir
mkdir -p $D/v022 $D/vb1 $D/vb2 $D/vb2_sw_b1 $D/vb2_sw_b1_renomme
git -C $R archive ac8db6d index.html sw.js manifest.webmanifest css js icons | tar -x -C $D/v022        # (a) ancienne appli 0.2.2
git -C $R archive 753452e app | tar -x --strip-components=1 -C $D/vb1                                  # (b) bêta 1
git -C $R archive 8a6c34f app | tar -x --strip-components=1 -C $D/vb2                                  # bêta 2 (identique à l'appli en ligne, lot 0)
cp -r $D/vb2/. $D/vb2_sw_b1/ && cp $D/vb1/sw.js $D/vb2_sw_b1/sw.js                                     # contrôle inverse : sw.js de la bêta 1 tel quel
cp -r $D/vb2/. $D/vb2_sw_b1_renomme/ && sed "s/mouche-1.0.0-beta.1/mouche-1.0.0-beta.2/" $D/vb1/sw.js > $D/vb2_sw_b1_renomme/sw.js   # variante : seul le nom du cache change
