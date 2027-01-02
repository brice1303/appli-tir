#!/bin/sh
# Cinquième contrôle, suite : scénarios nouveaux, essais de l'équipe depuis une copie hors du projet, contrôles négatifs.
cd /home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
while ! grep -q "FILE NAV TERMINEE" P5-file-nav.log; do sleep 2; done
echo "debut $(date -u +%H:%M:%S)" > P5-file-nav2.log
python3 P5-a18_serie_figee.py > P5-A18-serie-figee.txt 2>&1; echo "a18 fini code $? : $(date -u +%H:%M:%S)" >> P5-file-nav2.log
python3 -m http.server 8097 --directory /tmp/ce6-neg5 > /tmp/ce6-neg5/serveur.log 2>&1 &
echo $! > /tmp/ce6-neg5/pid
sleep 1
./P5-controle-negatif.sh; echo "negatifs finis code $? : $(date -u +%H:%M:%S)" >> P5-file-nav2.log
kill "$(cat /tmp/ce6-neg5/pid)"; echo "serveur 8097 arrete (pid $(cat /tmp/ce6-neg5/pid)) : $(date -u +%H:%M:%S)" >> P5-file-nav2.log
(cd /tmp/ce6-equipe && python3 essais/navigateur/test_appli.py --seulement F05,F06,F10,F12,F13,F14,F16,F17,F26,F60,F61,F62,F63 --suffixe testeur-p5) > P5-V5-essais-equipe.txt 2>&1; echo "essais equipe finis code $? : $(date -u +%H:%M:%S)" >> P5-file-nav2.log
echo "P5 FILE NAV2 TERMINEE $(date -u +%H:%M:%S)" >> P5-file-nav2.log
