#!/bin/sh
# Cinquième contrôle : rejeux, l'un après l'autre (un seul navigateur à la fois).
cd /home/claude/clone-tir/essais/contre-essai-1.0.0-beta.6
echo "debut $(date -u +%H:%M:%S)" > P5-file-nav.log
python3 P5-a16_tir_pendant_enregistrement.py > P5-A16-tir-pendant-enregistrement.txt 2>&1; echo "a16 fini code $? : $(date -u +%H:%M:%S)" >> P5-file-nav.log
python3 P5-a17_photo_et_serie_interrompue.py > P5-A17-photo-et-serie-interrompue.txt 2>&1; echo "a17 fini code $? : $(date -u +%H:%M:%S)" >> P5-file-nav.log
python3 P5-a9_nouveaux.py C,F N > P5-A9-nouveaux.txt 2>&1; echo "a9 fini code $? : $(date -u +%H:%M:%S)" >> P5-file-nav.log
python3 P5-a11_troisieme.py S11 > P5-A11-troisieme.txt 2>&1; echo "a11 fini code $? : $(date -u +%H:%M:%S)" >> P5-file-nav.log
python3 P5-a15_un_seul_bloc.py > P5-A15-un-seul-bloc.txt 2>&1; echo "a15 fini code $? : $(date -u +%H:%M:%S)" >> P5-file-nav.log
python3 P5-a5_regression.py > P5-A5-regression.txt 2>&1; echo "a5 fini code $? : $(date -u +%H:%M:%S)" >> P5-file-nav.log
echo "P5 FILE NAV TERMINEE $(date -u +%H:%M:%S)" >> P5-file-nav.log
