#!/bin/sh
# Second contrôle : file des calculs Node, un seul à la fois.
cd /home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
echo "debut $(date -u +%H:%M:%S)" > P2-file-node.log
fin() { echo "$1 fini code $? : $(date -u +%H:%M:%S)" >> P2-file-node.log; }
node P2-E1b-rejeu-manques.mjs > P2-E1b-rejeu-manques.txt 2>&1; fin E1b
node P2-E3b-graine-detail.mjs pistolet-vitesse-25m 9 1 > P2-E3b-pv25-9.txt 2>&1; fin E3b
node P2-E4-rejeu-en-trop.mjs > P2-E4-rejeu-en-trop.txt 2>&1; fin E4
node P2-E2-series.mjs rapides 4 > P2-E2-rapides.txt 2>&1; fin rapides
node P2-E3-graines.mjs > P2-E3-graines.txt 2>&1; fin E3
node P2-E5-seuil.mjs 2 > P2-E5-seuil.txt 2>&1; fin E5
node P2-E2-series.mjs paires 1 > P2-E2-paires.txt 2>&1; fin paires
node P2-E3-graines.mjs 9 > P2-E3-graines-cal9.txt 2>&1; fin E3-cal9
node P2-E1-sur-trait.mjs 2 > P2-E1-sur-trait.md 2>&1; fin E1
node P2-E2-series.mjs aleatoire 10 > P2-E2-aleatoire.txt 2>&1; fin aleatoire
node P2-E2-series.mjs irregulier 6 > P2-E2-irregulier.txt 2>&1; fin irregulier
node P2-E2-series.mjs groupes 8 > P2-E2-groupes.txt 2>&1; fin groupes
node P2-E2-series.mjs longues 3 > P2-E2-longues.txt 2>&1; fin longues
node P2-E2-series.mjs durs 6 > P2-E2-durs.txt 2>&1; fin durs
node P2-E2-series.mjs annuler 3 > P2-E2-annuler.txt 2>&1; fin annuler
node P2-E2-series.mjs recadrer 2 > P2-E2-recadrer.txt 2>&1; fin recadrer
node P2-E2-series.mjs cadence125 6 > P2-E2-cadence125.txt 2>&1; fin cadence125
node P2-E2-series.mjs repos 1 > P2-E2-repos.txt 2>&1; fin repos
(cd /home/claude/clone-tir && npm test) > P2-V1-npm-test.txt 2>&1; fin npm-test
echo "P2 FILE TERMINEE $(date -u +%H:%M:%S)" >> P2-file-node.log
