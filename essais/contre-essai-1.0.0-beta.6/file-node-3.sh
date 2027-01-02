#!/bin/sh
cd /home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
while ! grep -q "FILE 2 TERMINEE" file-node.log; do sleep 5; done
(cd /home/claude/clone-tir && node essais/mesure-second-tir.mjs) > V6-mesure-second-tir.txt 2>&1
echo "V6 fini $(date -u +%H:%M:%S)" >> file-node.log
echo "FILE 3 TERMINEE $(date -u +%H:%M:%S)" >> file-node.log
