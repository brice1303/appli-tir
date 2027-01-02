#!/bin/sh
# Troisième contrôle, fin : passage de la bêta 5 (copie hors du projet, lue seulement) au code remis, rejoué depuis ma copie de la suite de l'équipe.
cd /home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
while ! grep -q "FILE NAV4 TERMINEE" P3-file-nav4.log 2>/dev/null; do sleep 2; done
echo "debut $(date -u +%H:%M:%S)" > P3-file-nav5.log
(cd /tmp/ce6-equipe && python3 essais/navigateur/test_passage.py /tmp/beta5/app --port 8093) > P3-V6-passage-b5.txt 2>&1; echo "passage fini code $? : $(date -u +%H:%M:%S)" >> P3-file-nav5.log
echo "P3 FILE NAV5 TERMINEE $(date -u +%H:%M:%S)" >> P3-file-nav5.log
