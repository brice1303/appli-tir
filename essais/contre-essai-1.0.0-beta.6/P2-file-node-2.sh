#!/bin/sh
# Second contrôle, seconde file Node : attend la fin de « paires », arrête la première file (lancée par le testeur) et enchaîne dans un ordre revu.
cd /home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
PREMIERE=$(cat /tmp/ce6/p2-file-pid)
while ! grep -q "paires fini" P2-file-node.log; do sleep 3; done
ENFANT=$(pgrep -P $PREMIERE)
kill $PREMIERE 2>/dev/null; [ -n "$ENFANT" ] && kill $ENFANT 2>/dev/null
rm -f P2-E3-graines-cal9.txt
echo "premiere file arretee apres paires (sh $PREMIERE, enfant $ENFANT) : $(date -u +%H:%M:%S)" >> P2-file-node.log
fin() { echo "$1 fini code $? : $(date -u +%H:%M:%S)" >> P2-file-node.log; }
(cd /home/claude/clone-tir && npm test) > P2-V1-npm-test.txt 2>&1; fin npm-test
node P2-E3-graines.mjs 9 > P2-E3-graines-cal9.txt 2>&1; fin E3-cal9
(cd /home/claude/clone-tir && node essais/banc-instants.mjs --cible pistolet-vitesse-25m --graines 30) > P2-V2-banc-instants-pv25.txt 2>&1; fin banc-pv25
(cd /home/claude/clone-tir && node essais/banc-instants.mjs --cible c50 --graines 20 --depuis 2000) > P2-V2-banc-instants-c50-2000.txt 2>&1; fin banc-c50
node P2-E1-sur-trait.mjs 2 > P2-E1-sur-trait.md 2>&1; fin E1
node P2-E2-series.mjs aleatoire 10 > P2-E2-aleatoire.txt 2>&1; fin aleatoire
node P2-E2-series.mjs irregulier 6 > P2-E2-irregulier.txt 2>&1; fin irregulier
node P2-E2-series.mjs groupes 8 > P2-E2-groupes.txt 2>&1; fin groupes
node P2-E2-series.mjs annuler 3 > P2-E2-annuler.txt 2>&1; fin annuler
node P2-E2-series.mjs recadrer 2 > P2-E2-recadrer.txt 2>&1; fin recadrer
node P2-E2-series.mjs longues 3 > P2-E2-longues.txt 2>&1; fin longues
node P2-E2-series.mjs durs 6 > P2-E2-durs.txt 2>&1; fin durs
node P2-E2-series.mjs cadence125 6 > P2-E2-cadence125.txt 2>&1; fin cadence125
node P2-E2-series.mjs repos 1 > P2-E2-repos.txt 2>&1; fin repos
echo "P2 FILE 2 TERMINEE $(date -u +%H:%M:%S)" >> P2-file-node.log
