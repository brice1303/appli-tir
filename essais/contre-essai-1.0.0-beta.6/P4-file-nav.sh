#!/bin/sh
# Quatrième contrôle : rejeux, l'un après l'autre (un seul navigateur à la fois).
cd /home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
echo "debut $(date -u +%H:%M:%S)" > P4-file-nav.log
python3 P4-a11_troisieme.py S4,S6,S7,S11 > P4-A11-troisieme.txt 2>&1; echo "a11 fini code $? : $(date -u +%H:%M:%S)" >> P4-file-nav.log
python3 P4-a9_nouveaux.py E1,C,F N > P4-A9-nouveaux.txt 2>&1; echo "a9 fini code $? : $(date -u +%H:%M:%S)" >> P4-file-nav.log
python3 P4-a5_regression.py > P4-A5-regression.txt 2>&1; echo "a5 fini code $? : $(date -u +%H:%M:%S)" >> P4-file-nav.log
echo "P4 FILE NAV TERMINEE $(date -u +%H:%M:%S)" >> P4-file-nav.log
