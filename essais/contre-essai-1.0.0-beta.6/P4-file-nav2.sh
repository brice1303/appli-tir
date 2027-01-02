#!/bin/sh
# Quatrième contrôle, suite : scénarios nouveaux, essais F59 à F64 de l'équipe depuis une copie hors du projet, contrôles négatifs.
cd /home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
while ! grep -q "FILE NAV TERMINEE" P4-file-nav.log; do sleep 2; done
echo "debut $(date -u +%H:%M:%S)" > P4-file-nav2.log
python3 P4-a15_un_seul_bloc.py > P4-A15-un-seul-bloc.txt 2>&1; echo "a15 fini code $? : $(date -u +%H:%M:%S)" >> P4-file-nav2.log
(cd /tmp/ce6-equipe && python3 essais/navigateur/test_appli.py --seulement F10,F14,F26,F59,F60,F61,F62,F63,F64 --suffixe testeur-p4) > P4-V5-essais-equipe.txt 2>&1; echo "essais equipe finis code $? : $(date -u +%H:%M:%S)" >> P4-file-nav2.log
python3 -m http.server 8097 --directory /tmp/ce6-neg4 > /tmp/ce6-neg4/serveur.log 2>&1 &
echo $! > /tmp/ce6-neg4/pid
sleep 1
./P4-controle-negatif.sh; echo "negatifs finis code $? : $(date -u +%H:%M:%S)" >> P4-file-nav2.log
kill "$(cat /tmp/ce6-neg4/pid)"; echo "serveur 8097 arrete (pid $(cat /tmp/ce6-neg4/pid)) : $(date -u +%H:%M:%S)" >> P4-file-nav2.log
echo "P4 FILE NAV2 TERMINEE $(date -u +%H:%M:%S)" >> P4-file-nav2.log
