#!/bin/sh
# File d'attente des calculs Node du contre-essai : un seul à la fois.
cd /home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
echo "debut $(date -u +%H:%M:%S)" > file-node.log
run() { echo "== $* : $(date -u +%H:%M:%S)" >> file-node.log; "$@" >> file-node.log 2>&1; echo "   fin code $? : $(date -u +%H:%M:%S)" >> file-node.log; }
node E1-sur-trait.mjs 2 > E1-sur-trait.md 2>&1; echo "E1 fini $(date -u +%H:%M:%S)" >> file-node.log
(cd /home/claude/clone-tir && node essais/mesure-cadence.mjs 5) > V3-mesure-cadence-5.txt 2>&1; echo "V3 fini $(date -u +%H:%M:%S)" >> file-node.log
run node E2-series.mjs aleatoire 10
run node E2-series.mjs paires 1
run node E2-series.mjs repos 1
run node E2-series.mjs repos-durs 1
run node E2-series.mjs durs 6
run node E2-series.mjs groupes 8
run node E2-series.mjs cadence125 6
run node E2-series.mjs irregulier 6
run node E2-series.mjs longues 3
run node E2-series.mjs rapides 4
run node E2-series.mjs annuler 3
run node E2-series.mjs recadrer 2
echo "FILE TERMINEE $(date -u +%H:%M:%S)" >> file-node.log
