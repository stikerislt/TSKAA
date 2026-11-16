#!/bin/bash
# Neutralūs šablonai v3: originalai -> neutralize -> layout_fix
set -e
cd "$(dirname "$0")"
U=originalai
mkdir -p out
python3 -I neutralize.py \
  $U/Fiksuoto_ikainio_kainodara_sablonas.docx out/Fiksuoto_ikainio_kainodara_sablonas.docx fiksuoto_ikainio \
  $U/Fiksuoto_kainos_kainodara_sablonas.docx out/Fiksuoto_kainos_kainodara_sablonas.docx fiksuotos_kainos \
  $U/Kintamo_ikainio_kainodara_sablonas.docx out/Kintamo_ikainio_kainodara_sablonas.docx kintamo_ikainio \
  $U/Islaidu_atlyginimo_kainodara_sablonas.docx out/Islaidu_atlyginimo_kainodara_sablonas.docx islaidu_atlyginimo | grep -E "=====|LIKO"
python3 -I layout_fix.py out/*.docx
