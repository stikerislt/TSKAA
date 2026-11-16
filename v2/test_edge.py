# -*- coding: utf-8 -*-
# "Sugriovimo" scenarijai – trečioji peržiūra
import json, sys, copy
sys.argv = sys.argv[:2]
src = open("test_code.py", encoding="utf-8").read()
pre = src.split("# Scenarijus pagal")[0]
exec(pre)
ok = 0
def check(c, m):
    global ok
    if not c:
        print("FAIL:", m); raise SystemExit(1)
    ok += 1
# --- Būsena ir sprendimas ---
def T(busena, an, q, **k):
    return turn(busena, an, q, **k)
full = json.loads(json.loads(json.dumps({"x":1})) and "{}")
# neperskaitytas failas
r = spr(raw='{"ketinimas":"informacija","atnaujinimai":{}}', busena_json="{}", juodrastis_yra="ne", naujas_dokumentas=True,
        dokumentas="", juodrastis="", q="štai TS", patvirtinta=False, search_done=False, paieskos="", failas_neperskaitytas=True, **ENV) \
    if "failas_neperskaitytas" in nodes["Būsena ir sprendimas"]["code"] else None
check(r and r["veiksmas"] == "pokalbis" and ("nuskaity" in r["pastabos"] or "perskaity" in r["pastabos"]), "neperskaitytas failas pranešamas")
# kontekstas aptinka
r = kont(naujas=["   "], esamas_dok="", busena="", juodrastis="")
check(r["failas_neperskaitytas"], "kontekstas: tuščias failas")

# LLM sako naujas_pirkimas be komandos
st = {"pirkimo_objektas":"apžvalgos","pirkimo_rusis":"paslaugos","kainodara_tipas":"fiksuoto_ikainio","pirkimo_verte_eur":"15000"}
b = json.dumps(st, ensure_ascii=False)
def S(an, q, jd="JD", dok="", naujas=False, rez=None):
    bb = dict(st); 
    if rez: bb["dokumento_rezimas"] = rez
    return spr(raw=json.dumps(an, ensure_ascii=False), busena_json=json.dumps(bb, ensure_ascii=False), juodrastis_yra="taip" if jd else "ne",
               naujas_dokumentas=naujas, dokumentas=dok, juodrastis=jd, q=q, patvirtinta=False, search_done=True, paieskos="",
               failas_neperskaitytas=False, **ENV)
r = S({"ketinimas":"naujas_pirkimas","atnaujinimai":{"pirkimo_objektas":"kavos aparatai"}}, "o dar reikės kavos aparatų")
check(r["juodrastis_out"] == "JD" and json.loads(r["busena_nauja"])["pirkimo_objektas"] == "apžvalgos" and r["veiksmas"] == "pokalbis", "LLM naujas_pirkimas be komandos neištrina")
r = S({"ketinimas":"naujas_pirkimas","atnaujinimai":{"pirkimo_objektas":"kavos aparatai"}}, "naujas pirkimas: kavos aparatai")
check(r["juodrastis_out"] == "" and json.loads(r["busena_nauja"]).get("pirkimo_objektas") == "kavos aparatai", "komanda naujas pirkimas veikia")
# doc „nera“ nekilpoja
r = S({"ketinimas":"informacija","atnaujinimai":{"dokumento_rezimas":"nera"}}, "nenaudok to dokumento", jd="", dok="senas TS tekstas", rez=None)
b2 = json.loads(r["busena_nauja"])
r2 = S({"ketinimas":"informacija","atnaujinimai":{}}, "gerai, tęsiam", jd="", dok="senas TS tekstas", rez=b2.get("dokumento_rezimas"))
check("kas yra įkeltas dokumentas" not in r2["truksta"], "doc nera – neklausia vėl")
# Labai ilga būsena
huge = dict(st, pirkimo_objektas="X"*200000, kainodaros_salygos="Y"*200000)
r = spr(raw='{"ketinimas":"informacija","atnaujinimai":{}}', busena_json=json.dumps(huge), juodrastis_yra="ne", naujas_dokumentas=False,
        dokumentas="", juodrastis="", q="?", patvirtinta=False, search_done=True, paieskos="", failas_neperskaitytas=False, **ENV)
check(len(r["busena_nauja"]) <= 80000, "būsenos dydis ribojamas")
# Sugedę tipai atnaujinimuose
r = S({"ketinimas":"informacija","atnaujinimai":["blogai"]}, "x"); check(r["veiksmas"], "atnaujinimai sąrašas nekrenta")
r = S({"ketinimas":"informacija","atnaujinimai":{"pirkimo_verte_eur":{"a":1},"pirkimo_rusis":None}}, "x"); check(r["veiksmas"], "dict reikšmė nekrenta")
r = S(None, "x"); check(r["veiksmas"], "null analizė")

# Išskirti – maži markeriai ir trumpinimo apsauga
f = fn("Išskirti: taisyti")
r = f(tekstas="<< pakeitimai >>\nP\n<<dokumentas>>\nTS NAUJA " + "a"*50, senas="", q="pakeisk")
check(r["juodrastis"].startswith("TS NAUJA"), "tolerantiški markeriai")
r = f(tekstas="<<<PAKEITIMAI>>>\nP\n<<<DOKUMENTAS>>>\nTRUMPA", senas="S"*5000, q="pakeisk 5.3 terminą")
check(r["juodrastis"] == "S"*5000, "netikėtas sutrumpinimas atmetamas")
r = f(tekstas="<<<PAKEITIMAI>>>\nP\n<<<DOKUMENTAS>>>\nTRUMPA", senas="S"*5000, q="išimk 4 skyrių")
check(r["juodrastis"] == "TRUMPA", "prašytas trumpinimas priimamas")
print("EDGE OK checks:", ok)
