#!/bin/sh
# Second contrôle : file des essais dans le navigateur, un seul navigateur à la fois.
cd /home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
echo "debut $(date -u +%H:%M:%S)" > P2-file-nav.log
fin() { echo "$1 fini code $? : $(date -u +%H:%M:%S)" >> P2-file-nav.log; }
python3 P2-a4_autres_retards.py > P2-A4-autres-retards.txt 2>&1; fin a4
python3 P2-a5_regression.py > P2-A5-regression.txt 2>&1; fin a5
python3 P2-a3_camera.py > P2-A3-camera.txt 2>&1; fin a3
python3 P2-a8_placement_main.py > P2-A8-placement-main.txt 2>&1; fin a8
./P2-controle-negatif.sh > P2-controle-negatif.log 2>&1; fin negatif
python3 /tmp/ce6-equipe/essais/navigateur/test_appli.py --seulement F59,F60,F61,F62 --suffixe testeur > P2-V4-F59-F62-equipe.txt 2>&1; fin equipe
python3 P2-a6_comptage_navigateur.py 11,23,37 > P2-A6-comptage-navigateur.txt 2>&1; fin a6
echo "P2 FILE NAV TERMINEE $(date -u +%H:%M:%S)" >> P2-file-nav.log
