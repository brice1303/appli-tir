#!/bin/sh
# Troisième contrôle, fin : verrou d'écran du tir (doublure), après la suite de l'équipe.
cd /home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
while ! grep -q "FILE NAV3 TERMINEE" P3-file-nav3.log; do sleep 2; done
echo "debut $(date -u +%H:%M:%S)" > P3-file-nav4.log
python3 P3-a14_verrou_tir.py > P3-A14-verrou-tir.txt 2>&1; echo "a14 fini code $? : $(date -u +%H:%M:%S)" >> P3-file-nav4.log
echo "P3 FILE NAV4 TERMINEE $(date -u +%H:%M:%S)" >> P3-file-nav4.log
