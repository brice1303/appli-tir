#!/bin/sh
# Troisième contrôle, suite : S6 rejoué (erreur de mon script corrigée), taille de trou à la caméra, contrôles négatifs sur une copie
# hors du projet (port 8097), puis la suite de l'équipe rejouée depuis une copie hors du projet contre l'appli servie (port 8090).
cd /home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
while ! grep -q "FILE NAV2 TERMINEE" P3-file-nav2.log; do sleep 2; done
echo "debut $(date -u +%H:%M:%S)" > P3-file-nav3.log
python3 P3-a11_troisieme.py S6 S6bis > P3-A11-S6bis.txt 2>&1; echo "S6bis fini code $? : $(date -u +%H:%M:%S)" >> P3-file-nav3.log
python3 P3-a13_camera_trou.py > P3-A13-camera-trou.txt 2>&1; echo "a13 fini code $? : $(date -u +%H:%M:%S)" >> P3-file-nav3.log
python3 -m http.server 8097 --directory /tmp/ce6-neg3 > /tmp/ce6-neg3/serveur.log 2>&1 &
echo $! > /tmp/ce6-neg3/pid
sleep 1
./P3-controle-negatif.sh; echo "negatifs finis code $? : $(date -u +%H:%M:%S)" >> P3-file-nav3.log
kill "$(cat /tmp/ce6-neg3/pid)"; echo "serveur 8097 arrete (pid $(cat /tmp/ce6-neg3/pid)) : $(date -u +%H:%M:%S)" >> P3-file-nav3.log
cd /tmp/ce6-equipe && python3 essais/navigateur/test_appli.py --seulement F01,F02,F03,F04,F05,F06,F07,F08,F09,F10,F11,F12,F13,F14,F15,F16,F17,F18,F19,F20,F21,F22,F23,F24,F25,F26,F27,F28,F29,F30,F31,F32,F33,F34,F35,F36,F37,F38,F39,F40,F41,F42,F43,F44,F45,F46,F47,F48,F49,F50,F51,F52,F53,F54,F55,F56,F57,F58,F59,F60,F61,F62,F63,F64 --suffixe testeur-p3 > /home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6/P3-V5-suite-equipe.txt 2>&1
cd /home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
echo "suite equipe finie code $? : $(date -u +%H:%M:%S)" >> P3-file-nav3.log
echo "P3 FILE NAV3 TERMINEE $(date -u +%H:%M:%S)" >> P3-file-nav3.log
