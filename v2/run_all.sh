#!/bin/bash
# Visi testai: DSL surinkimas, struktūra, kodo mazgai, scenarijai, vartotojo klaidos, v3 (perkėlimas + Word), atsitiktiniai duomenys
cd "$(dirname "$0")"
F=../fixtures/pa_flow_definition.json
python3 -I build.py ../pkg/app.yaml app_v2.yml . | tail -1
python3 -I verify.py app_v2.yml | tail -1
python3 -I pack.py app_v2.yml app_v2.ifpkg | tail -1 && python3 -I pack.py --check app_v2.ifpkg
python3 -I test_code.py app_v2.yml | tail -1
python3 -I test_edge.py app_v2.yml | tail -1
python3 -I test_user.py app_v2.yml | tail -1
python3 -I scenarios.py app_v2.yml | tail -1
python3 -I test_v3.py app_v2.yml ../tpl/out $F | tail -3
python3 -I test_r7.py app_v2.yml | tail -2
python3 -I test_r11.py app_v2.yml ../tpl/out $F | tail -2
for s in 21 22; do python3 -I fuzz.py app_v2.yml $s 200 | tail -1; done
for s in 5 6; do python3 -I fuzz_fmt.py app_v2.yml ../tpl/out $F $s 50 | tail -1; done

if command -v python3.11 >/dev/null; then python3.11 -I test_v3.py app_v2.yml ../tpl/out $F | tail -1; fi
