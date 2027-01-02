#!/bin/sh
# Cinquième contrôle, fin : V6 (clavier après un refus) rejoué sur le code de mon quatrième contrôle, copie hors du projet, port 8098,
# pour savoir si le curseur perdu vient de cette correction ou existait avant.
cd /home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
while ! grep -q "FILE NAV3 TERMINEE" P5-file-nav3.log 2>/dev/null; do sleep 2; done
echo "debut $(date -u +%H:%M:%S)" > P5-file-nav4.log
python3 -m http.server 8098 --directory /tmp/ce6-p4app > /tmp/ce6-p4app/serveur.log 2>&1 &
echo $! > /tmp/ce6-p4app/pid
sleep 1
CE_BASE=http://localhost:8098/app/ CE_SUFFIXE=-code-du-4e-controle python3 P5-a18_serie_figee.py V6 > P5-A18-V6-code-du-4e-controle.txt 2>&1; echo "V6 ancien code fini code $? : $(date -u +%H:%M:%S)" >> P5-file-nav4.log
kill "$(cat /tmp/ce6-p4app/pid)"; echo "serveur 8098 arrete (pid $(cat /tmp/ce6-p4app/pid)) : $(date -u +%H:%M:%S)" >> P5-file-nav4.log
echo "P5 FILE NAV4 TERMINEE $(date -u +%H:%M:%S)" >> P5-file-nav4.log
