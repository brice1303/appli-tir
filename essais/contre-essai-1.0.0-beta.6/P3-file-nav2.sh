#!/bin/sh
# Troisième contrôle : scénarios nouveaux, l'un après l'autre (un seul navigateur à la fois).
cd /home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
echo "debut $(date -u +%H:%M:%S)" > P3-file-nav2.log
python3 P3-a11_troisieme.py > P3-A11-troisieme.txt 2>&1; echo "a11 fini code $? : $(date -u +%H:%M:%S)" >> P3-file-nav2.log
CE_POINT=1 python3 P3-a12_camera_recharge.py > P3-A12-camera-recharge-1.txt 2>&1; echo "a12-1 fini code $? : $(date -u +%H:%M:%S)" >> P3-file-nav2.log
CE_POINT=2 python3 P3-a12_camera_recharge.py > P3-A12-camera-recharge-2.txt 2>&1; echo "a12-2 fini code $? : $(date -u +%H:%M:%S)" >> P3-file-nav2.log
echo "P3 FILE NAV2 TERMINEE $(date -u +%H:%M:%S)" >> P3-file-nav2.log
