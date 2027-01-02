#!/bin/sh
# Quatrième contrôle, suite : un tir compté pendant l'enregistrement (C1 décliné), sur le code remis puis sur le code du troisième contrôle.
cd /home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
while ! grep -q "FILE NAV2 TERMINEE" P4-file-nav2.log 2>/dev/null; do sleep 2; done
echo "debut $(date -u +%H:%M:%S)" > P4-file-nav3.log
python3 P4-a16_tir_pendant_enregistrement.py > P4-A16-tir-pendant-enregistrement.txt 2>&1; echo "a16 fini code $? : $(date -u +%H:%M:%S)" >> P4-file-nav3.log
echo "P4 FILE NAV3 TERMINEE $(date -u +%H:%M:%S)" >> P4-file-nav3.log
