#!/bin/sh
# Seconde file : attend la fin de l'expérience « paires » de la première file, arrête cette première file (lancée par le testeur,
# numéro de processus 18962) et enchaîne dans un ordre de priorité revu. Un seul calcul à la fois.
cd /home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
while ! grep -q "== node E2-series.mjs repos 1" file-node.log; do sleep 5; done
ENFANT=$(pgrep -P 18962)
kill 18962 2>/dev/null
[ -n "$ENFANT" ] && kill $ENFANT 2>/dev/null
echo "premiere file arretee apres paires (sh 18962, enfant $ENFANT) : $(date -u +%H:%M:%S)" >> file-node.log
run() { echo "== $* : $(date -u +%H:%M:%S)" >> file-node.log; "$@" >> file-node.log 2>&1; echo "   fin code $? : $(date -u +%H:%M:%S)" >> file-node.log; }
node E3-recherche-graines.mjs pistolet-vitesse-25m 300 0.45 > E3-recherche-graines-pistolet-vitesse-25m.txt 2>&1; echo "E3 pv25 fini $(date -u +%H:%M:%S)" >> file-node.log
run node E2-series.mjs repos 1
run node E2-series.mjs longues 3
run node E2-series.mjs rapides 4
run node E2-series.mjs durs 6
run node E2-series.mjs annuler 3
run node E2-series.mjs recadrer 2
node E3-recherche-graines.mjs carabine-300m 200 0.45 > E3-recherche-graines-carabine-300m.txt 2>&1; echo "E3 c300 fini $(date -u +%H:%M:%S)" >> file-node.log
run node E2-series.mjs repos-durs 1
run node E2-series.mjs groupes 8
run node E2-series.mjs cadence125 6
run node E2-series.mjs irregulier 6
echo "FILE 2 TERMINEE $(date -u +%H:%M:%S)" >> file-node.log
