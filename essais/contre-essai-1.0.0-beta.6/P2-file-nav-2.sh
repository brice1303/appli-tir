#!/bin/sh
# Second contrôle : suite de la file du navigateur. La suite de l'équipe est lancée depuis une copie hors du projet
# (/tmp/ce6-equipe) contre l'appli servie sur le port 8090 : ses captures et son rapport ne touchent pas au projet.
cd /home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
while ! grep -q "P2 FILE NAV TERMINEE" P2-file-nav.log; do sleep 4; done
python3 P2-a9_nouveaux.py E5 E5 > P2-A9-E5.txt 2>&1; echo "a9-E5 fini code $? : $(date -u +%H:%M:%S)" >> P2-file-nav.log
python3 /tmp/ce6-equipe/essais/navigateur/test_appli.py --seulement $(cat /tmp/ce6/ids-equipe.txt) --suffixe testeur > P2-V5-suite-equipe.txt 2>&1; echo "suite equipe fini code $? : $(date -u +%H:%M:%S)" >> P2-file-nav.log
echo "P2 FILE NAV 2 TERMINEE $(date -u +%H:%M:%S)" >> P2-file-nav.log
