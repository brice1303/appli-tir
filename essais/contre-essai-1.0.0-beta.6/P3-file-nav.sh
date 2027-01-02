#!/bin/sh
# Troisième contrôle : file des essais dans le navigateur, un seul navigateur à la fois.
cd /home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
echo "debut $(date -u +%H:%M:%S)" > P3-file-nav.log
fin() { echo "$1 fini code $? : $(date -u +%H:%M:%S)" >> P3-file-nav.log; }
CE_VARIANTE=-tard python3 P3-a10_camera_stock.py > P3-A10-camera-stock-tard.txt 2>&1; fin a10-tard
CE_VARIANTE=-onglet-tard python3 P3-a10_camera_stock.py > P3-A10-camera-stock-onglet-tard.txt 2>&1; fin a10-onglet
python3 P3-a9_nouveaux.py E2,E5,C,F N > P3-A9-nouveaux.txt 2>&1; fin a9
python3 P3-a1_ecran_en_retard.py R01,R04,R05,R06 > P3-A1-ecran-en-retard.txt 2>&1; fin a1
python3 P3-a4_autres_retards.py > P3-A4-autres-retards.txt 2>&1; fin a4
python3 P3-a5_regression.py > P3-A5-regression.txt 2>&1; fin a5
echo "P3 FILE NAV TERMINEE $(date -u +%H:%M:%S)" >> P3-file-nav.log
