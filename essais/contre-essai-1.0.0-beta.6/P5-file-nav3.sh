#!/bin/sh
# Cinquième contrôle, fin : V1 rejoué (mon premier passage touchait le clavier après la fin de l'enregistrement).
cd /home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
while ! grep -q "FILE NAV2 TERMINEE" P5-file-nav2.log 2>/dev/null; do sleep 2; done
echo "debut $(date -u +%H:%M:%S)" > P5-file-nav3.log
python3 P5-a18_serie_figee.py V1 V1bis > P5-A18-V1bis.txt 2>&1; echo "V1bis fini code $? : $(date -u +%H:%M:%S)" >> P5-file-nav3.log
echo "P5 FILE NAV3 TERMINEE $(date -u +%H:%M:%S)" >> P5-file-nav3.log
