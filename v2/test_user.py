# -*- coding: utf-8 -*-
# Vartotojo klaidos: rašybos klaidos, be diakritikų, neigimai, neaiškios reikšmės
import json, sys
import yaml
d = yaml.safe_load(open(sys.argv[1], encoding="utf-8"))
N = {n["data"]["title"]: n["data"] for n in d["workflow"]["graph"]["nodes"]}
def fn(t):
    ns = {}; exec(N[t]["code"], ns); decl = set(N[t]["outputs"])
    def run(**kw):
        r = ns["main"](**kw); assert set(r) == decl, set(r) ^ decl; return r
    return run
ok = 0; fails = []
def check(c, m):
    global ok
    if c: ok += 1
    else: fails.append(m)
ENV = dict(mazos_pp="58000", mazos_darbai="145000", tarpt_pp="216000", tarpt_darbai="5404000")
spr = fn("Būsena ir sprendimas")
ST = {"pirkimo_objektas": "apžvalgos", "pirkimo_rusis": "paslaugos", "kainodara_tipas": "fiksuoto_ikainio",
      "pirkimo_verte_eur": "15000", "uzsakymo_modelis": "vienkartinis", "vykdymo_vieta_tipas": "nuotolinis",
      "rezultato_reikalavimai": "x"}
def S(q, an=None, jd="JD", st=None, sugedusi=False):
    raw = "nesąmonė" if sugedusi else json.dumps(an or {"ketinimas": "kita", "atnaujinimai": {}}, ensure_ascii=False)
    return spr(raw=raw, busena_json=json.dumps(st if st is not None else ST, ensure_ascii=False), juodrastis_yra="taip" if jd else "ne",
               naujas_dokumentas=False, dokumentas="", juodrastis=jd, q=q, patvirtinta=False, search_done=True, paieskos="",
               failas_neperskaitytas=False, **ENV)
# Komandos su klaidomis (analizė sugedusi -> veikia tik deterministinė dalis)
for q in ["generuok", "Generuok!", "GENERUOK", "generuk", "generuot", "generok", "sugeneruok", "generuok dar kartą",
          "generuok vis tiek", "ok, generuok word", "generuoti"]:
    check(S(q, sugedusi=True)["veiksmas"] == "generuoti", "generuoti: " + q)
for q in ["tvirtinu", "Tvirtinu.", "tvirtnu", "tvirinu", "patvirtinu", "taip, tvirtinu", "ok tvirtinu", "tvirtinam"]:
    check(S(q, sugedusi=True)["veiksmas"] == "patvirtinti", "tvirtinti: " + q)
for q in ["netvirtinu", "ne, netvirtinu", "dar netvirtinu", "negeneruok", "ne, negeneruok dar", "kaip generuoti?",
          "ar jau galima tvirtinti?"]:
    r = S(q, {"ketinimas": "patvirtinti" if "tvirt" in q else "generuoti", "atnaujinimai": {}})
    check(r["veiksmas"] not in ("generuoti", "patvirtinti"), "neigimas/klausimas: " + q + " -> " + r["veiksmas"])
for q in ["direktorius tvirtina aktą", "sistema generuoja ataskaitas", "reikia generuoti ataskaitas", "vadovas patvirtina"]:
    r = S(q, {"ketinimas": "patvirtinti" if "tvirt" in q else "informacija" if "generuoti" in q else "generuoti", "atnaujinimai": {}})
    check(r["veiksmas"] == "taisyti", "faktas, ne komanda: " + q + " -> " + r["veiksmas"])
r = S("generuok vistiek", sugedusi=True); check(r["ignoruoti_patikra"], "vistiek")
r = S("generuok vis tik", sugedusi=True); check(r["ignoruoti_patikra"], "vis tik")
r = S("generuok", sugedusi=True); check(not r["ignoruoti_patikra"], "be vis tiek")
for q in ["naujas pirkimas", "Naujas pirkimas: kėdės", "nauja pirkima", "naujas pirkims", "pradek is naujo", "pradėk iš naujo"]:
    r = S(q, sugedusi=True); check(r["juodrastis_out"] == "" and r["busena_nauja"] in ("{}",) or json.loads(r["busena_nauja"]).get("pirkimo_objektas") is None, "naujas: " + q)
for q in ["tai ne naujas pirkimas", "ar čia naujas pirkimas?", "Kita, pirkimo vertė 15000", "nauja pirkimo vertė 20000",
          "naujo pirkimo terminas 5 d.d.", "kitas pirkimas bus vėliau, dabar tęsiam"]:
    r = S(q, {"ketinimas": "informacija", "atnaujinimai": {}}); check(r["juodrastis_out"] == "JD", "ne naujas: " + q)
# Enum klaidos
r = S("paslauga", {"ketinimas": "informacija", "atnaujinimai": {"pirkimo_rusis": "paslauga", "vykdymo_vieta_tipas": "pas mus biure (užsakovo patalpose)",
      "uzsakymo_modelis": "pagal poreiki", "kainodara_tipas": "Fiksuota kaina"}}, jd="", st={})
b = json.loads(r["busena_nauja"])
check(b.get("pirkimo_rusis") == "paslaugos" and b.get("vykdymo_vieta_tipas") == "uzsakovo_patalpos" and
      b.get("uzsakymo_modelis") == "periodinis_pagal_uzsakymus" and b.get("kainodara_tipas") == "fiksuotos_kainos", "enum klaidos: " + str(b))
r = S("nezinau", {"ketinimas": "informacija", "atnaujinimai": {"kainodara_tipas": "NEŽINOMA"}}, jd="", st={"pirkimo_objektas": "x"})
check("NEKARTOK" in r["pastabos"], "nežinoma kainodara -> paaiškinti, ne kartoti")
# Vertės
for v, budas in [("15k", "mazos_vertes"), ("15 tūkst. Eur", "mazos_vertes"), ("250 000", "tarptautinis"), ("10-15 tūkst.", "mazos_vertes"),
                 ("60 000 Eur be PVM (72 600 su PVM)", "supaprastintas"), ("0,25 mln.", "tarptautinis"), ("4400 x 3 = 13200", "mazos_vertes")]:
    r = S("x", {"ketinimas": "informacija", "atnaujinimai": {"pirkimo_verte_eur": v}}, jd="", st={"pirkimo_rusis": "paslaugos"})
    check(r["pirkimo_budas"] == budas, "vertė " + v + " -> " + r["pirkimo_budas"])
r = S("x", {"ketinimas": "informacija", "atnaujinimai": {"pirkimo_verte_eur": "4400 per metus, 3 metai"}}, jd="", st={"pirkimo_rusis": "paslaugos"})
check("vienu skaičiumi" in r["truksta"], "neaiški vertė -> klausti dar kartą")
r = S("x", {"ketinimas": "informacija", "atnaujinimai": {"pirkimo_verte_eur": "NEŽINOMA"}}, jd="", st={"pirkimo_rusis": "paslaugos"})
check("vienu skaičiumi" not in r["truksta"], "NEŽINOMA vertė nekartojama")
# Kontekstas: įklijuotas ilgas tekstas
kont = fn("Paruošti kontekstą")
r = kont(naujas=[], esamas_dok="", busena="", juodrastis="", q="TS tekstas " * 700)
check(r["naujas_dokumentas"] and r["dokumentas"].startswith("TS tekstas"), "įklijuotas tekstas = dokumentas")
r = kont(naujas=[], esamas_dok="", busena="", juodrastis="", q="trumpas klausimas")
check(not r["naujas_dokumentas"], "trumpas tekstas ne dokumentas")
# Išskirti: trumpinimas be diakritikų
f = fn("Išskirti: taisyti")
r = f(tekstas="<<<PAKEITIMAI>>>\nP\n<<<DOKUMENTAS>>>\nTRUMPA", senas="S" * 5000, q="ismesk 4 skyriu")
check(r["juodrastis"] == "TRUMPA", "ismesk be diakritikų")
print("USER OK checks:", ok, "FAILS:", len(fails))
for f_ in fails: print("  FAIL", f_)
