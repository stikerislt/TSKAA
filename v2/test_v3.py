# -*- coding: utf-8 -*-
"""v3 testai: pažodinis juodraščio perkėlimas (Validate), Word formatavimas (Parse URL mazgo kodas) ir būsenos papildymai.
Naudojimas: test_v3.py app_v2.yml <šablonų aplankas> <PA flow definition.json>"""
import json, os, re, subprocess, sys, tempfile, zipfile
import yaml

APP, TPL, FLOW = sys.argv[1], sys.argv[2], sys.argv[3]
HERE = os.path.dirname(os.path.abspath(__file__))
d = yaml.safe_load(open(APP, encoding="utf-8"))
N = {n["data"]["title"]: n["data"] for n in d["workflow"]["graph"]["nodes"]}
ok, fails = 0, []


def check(c, m):
    global ok
    if c:
        ok += 1
    else:
        fails.append(m)


def fn(t):
    ns = {}
    exec(N[t]["code"], ns)
    decl = set(N[t]["outputs"])

    def run(**kw):
        r = ns["main"](**kw)
        assert set(r) == decl, set(r) ^ decl
        return r
    return run


val = fn("Validate Spec JSON")
check("LLM JSON" not in N, "LLM JSON mazgo nebėra")
check([v["variable"] for v in N["Validate Spec JSON"]["variables"]] == ["juodrastis", "busena"], "Validate įvestys")
ST = {"pirkimo_objektas": "apžvalgos", "pirkimo_rusis": "paslaugos", "kainodara_tipas": "fiksuoto_ikainio",
      "uzsakymo_modelis": "periodinis_pagal_uzsakymus", "skaidymas_i_dalis": "ne", "vykdymo_vieta_tipas": "nuotolinis",
      "pirkimo_verte_eur": "15000", "_pirkimo_budas": "mazos_vertes"}


def V(juod, **st):
    b = dict(ST)
    b.update(st)
    r = val(juodrastis=juod, busena=json.dumps(b, ensure_ascii=False))
    return r, (json.loads(r["json_final"]) if r["json_final"].startswith("{") else {})


# ---------- F1: naujos struktūros paslaugų juodraštis ----------
F1 = """TECHNINĖ SPECIFIKACIJA
Startuolių apžvalgos paslaugos

1. SĄVOKOS IR SUTRUMPINIMAI
1.1. Užsakovas – VšĮ Go Vilnius.
1.2. Tiekėjas – [Šablono standartinė sąvoka].
1.3. Sutartis – [Šablono standartinė sąvoka].
1.4. Pirkimo objektas – metinių Lietuvos startuolių ekosistemos apžvalgų parengimo ir licencijos paslaugos (toliau – Paslaugos).
1.5. Apžvalga – metinė Lietuvos startuolių ekosistemos apžvalga.

2. PIRKIMO OBJEKTO SKAIDYMAS Į DALIS
2.1. Pirkimo objektas į dalis neskaidomas.

3. PIRKIMO OBJEKTAS IR KIEKIAI
3.1. Pirkimo objektą sudaro:
| Eil. Nr. | Pavadinimas | Kiekis | Mato vnt. |
|---|---|---|---|
| 1 | Metinė apžvalga ir licencija | 3 | vnt. |
[Šablono standartinės kainodaros nuostatos]
Kainodara: Tiekėjas pasiūlyme nurodo kiekvienų metų paketo kainą be PVM:
- 2026 m. paketas;
- 2027 m. paketas.

4. PIRKIMO OBJEKTO APRAŠYMAS
4.1. Pirkimo tikslas – gauti kasmetinę Lietuvos startuolių ekosistemos apžvalgą.
4.2. Reikalavimai Apžvalgai:
4.2.1. Apžvalga parengiama anglų kalba ir pateikiama PPTX bei PDF formatais.
4.2.2. Apžvalgos apimtis:
4.2.2.1. ne mažiau kaip 1 (viena) skaidrė su Užsakovo atstovo įžanginiu žodžiu;
4.2.2.2. ne mažiau kaip 3 (trys) skaidrės apie Vilniaus startuolius.
4.3. Reikalavimai licencijai (papildo 4.2.1 punktą):
4.3.1. Trukmė – 12 (dvylika) mėnesių; naudotojų skaičius – 1 (vienas).
4.3.2. Kaina & sąlygos <pagal> sutartį ⚠️ [PATIKSLINTI: eksporto limitas].

5. VYKDYMO VIETA
5.1. Paslaugos teikiamos nuotoliniu būdu, rezultatus pateikiant el. paštu info@govilnius.lt.

6. VYKDYMO TVARKA IR TERMINAI
6.1. Sutarties galiojimo laikotarpis:
6.1.1. Sutartis įsigalioja nuo jos pasirašymo dienos ir galioja 12 (dvylika) mėnesių arba iki bus panaudota maksimali Sutarties vertė, priklausomai nuo to, kuris įvykis įvyks anksčiau. Jeigu likus 1 mėn. iki Sutarties galiojimo termino pabaigos nė viena iš Šalių raštu nepareiškia noro nutraukti Sutartį, Sutarties galiojimo terminas automatiškai pratęsiamas 12 mėn., nesudarant atskiro rašytinio Šalių susitarimo. Bendras Sutarties galiojimo terminas negali būti ilgesnis kaip 36 mėn.
6.2. Užsakymai teikiami el. paštu ne dažniau kaip 1 (vieną) kartą per kalendorinius metus.
6.3. Tiekėjas užsakymo gavimą patvirtina per 3 (tris) darbo dienas.
6.4. Paslaugos suteikiamos per 60 (šešiasdešimt) darbo dienų nuo užsakymo patvirtinimo dienos:
6.4.1. tarpinis rezultatas – per 30 (trisdešimt) darbo dienų;
6.4.2. galutinis rezultatas – iki termino pabaigos.
6.5. Trūkumai šalinami per 5 (penkias) darbo dienas nuo rašytinio pranešimo gavimo dienos.

7. APLINKOSAUGOS REIKALAVIMAI
7.1. [Šablono standartinis aplinkosaugos reikalavimas]

8. APMOKĖJIMO SĄLYGOS IR APMOKĖJIMO TERMINAI
8.1. [Šablono standartinė nuostata: apmokėjimas per 30 kalendorinių dienų, sąskaitos per SABIS]
8.2. Atsiskaitoma iš anksto, vienu mokėjimu už 12 (dvylikos) mėnesių laikotarpį."""
r, j = V(F1)
check(r["valid"], "F1 valid: " + r["errors"])
check(j.get("pirkimo_pavadinimas") == "Startuolių apžvalgos paslaugos", "F1 pavadinimas: " + str(j.get("pirkimo_pavadinimas")))
check(j["pirkimo_objekto_apibreztis"].startswith("metinių Lietuvos startuolių ekosistemos apžvalgų parengimo ir licencijos paslaugos (toliau – Paslaugos).")
      and "\n1.5. Apžvalga – metinė" in j["pirkimo_objekto_apibreztis"], "F1 sąvokos: " + j["pirkimo_objekto_apibreztis"])
check(j["skaidymas_blokas"] == "Pirkimo objektas į dalis neskaidomas.", "F1 skaidymas")
check(j["prekiu_eilutes"] == [{"prek_eil": "1.", "prek_pavadinimas": "Metinė apžvalga ir licencija", "prek_kiekis": "3", "prek_matas": "vnt."}], "F1 prekės")
check(j["kainodara_blokas"] == "Tiekėjas pasiūlyme nurodo kiekvienų metų paketo kainą be PVM:\n– 2026 m. paketas;\n– 2027 m. paketas.", "F1 kainodara: " + j["kainodara_blokas"])
apr_src = [l for l in F1.split("\n") if l.startswith("4.") and not l.startswith("4. ")]
check(j["bendrieji_reikalavimai"].split("\n") == apr_src, "F1 4 skyrius pažodžiui su ta pačia numeracija")
check(j["reikalavimu_rezimas"] == "tekstas" and len(j["reikalavimu_eilutes"]) == 1 and "atitinka visus šio skyriaus" in j["reikalavimu_eilutes"][0]["req_tema"], "F1 atitikties eilutė")
check(j["vykdymo_vieta"] == "Paslaugos teikiamos nuotoliniu būdu, rezultatus pateikiant el. paštu info@govilnius.lt.", "F1 vieta")
check(j["sutarties_trukme_menesiuose"].startswith("12 (dvylika) mėnesių arba iki bus panaudota") and j["sutarties_trukme_menesiuose"].endswith("negali būti ilgesnis kaip 36 mėn.")
      and j["sutarties_auto_pratesimo_menesiai"] == "", "F1 6.1.1: " + j["sutarties_trukme_menesiuose"])
pk = [p["punktas"] for p in j["vykdymo_punktai"]]
check(len(pk) == 4 and pk[0].startswith("Užsakymai teikiami el. paštu") and pk[2].endswith("dienos:\n6.4.1. tarpinis rezultatas – per 30 (trisdešimt) darbo dienų;\n6.4.2. galutinis rezultatas – iki termino pabaigos."), "F1 punktai: " + str(pk))
check(j["aplinkosaugos_reikalavimai"] == "" and j["papildomos_apmokejimo_salygos"] == "8.2. Atsiskaitoma iš anksto, vienu mokėjimu už 12 (dvylikos) mėnesių laikotarpį.", "F1 7 ir 8")
check(j["sutarties_verte"] == "15 000" and j["desimties_procentu_verte"] == "1 500", "F1 vertė iš būsenos")
check("neperkelt" not in r["pastabos"].lower() and "1 nepatikslinta" in r["pastabos"], "F1 pastabos: " + r["pastabos"])
J1 = j

# ---------- F2: prekės, dvi lentelės (dvi prekės) ----------
F2 = F1.split("4. PIRKIMO OBJEKTO APRAŠYMAS")[0].replace("paslaugos (toliau – Paslaugos)", "prekės (toliau – Prekės)") + """4. PIRKIMO OBJEKTO APRAŠYMAS
4.1. Prekės turi būti naujos ir nenaudotos.
Kuprinė:
| Eil. Nr. | Reikalavimas | Reikalaujama reikšmė |
|---|---|---|
| 1 | Talpa | ne mažiau kaip 20 l |
| 2 | Spalva | mėlyna |
Gertuvė:
| Eil. Nr. | Reikalavimas | Reikalaujama reikšmė |
|---|---|---|
| 1 | Talpa | 0,5 l |
4.2. Logotipas derinamas su Užsakovu.

5. VYKDYMO VIETA
5.1. Prekės pristatomos adresu Gynėjų g. 14, Vilnius.

6. VYKDYMO TVARKA IR TERMINAI
6.1. Sutarties galiojimo laikotarpis:
6.1.1. Sutartis įsigalioja nuo jos pasirašymo dienos ir galioja 3 (tris) mėnesius. Sutartis nepratęsiama.
6.2. Prekės pristatomos per 30 (trisdešimt) kalendorinių dienų nuo Sutarties įsigaliojimo dienos.
"""
r, j = V(F2, pirkimo_rusis="prekes", kainodara_tipas="fiksuotos_kainos", uzsakymo_modelis="vienkartinis", vykdymo_vieta_tipas="adresas")
check(r["valid"], "F2 valid: " + r["errors"])
rows = j["reikalavimu_eilutes"]
check(j["reikalavimu_rezimas"] == "lentele" and [x["req_tema"] for x in rows] == ["Kuprinė", "Talpa", "Spalva", "Gertuvė", "Talpa"]
      and [x["req_eil"] for x in rows] == [" ", "1.", "2.", " ", "3."] and rows[1]["req_reiksme"] == "ne mažiau kaip 20 l", "F2 lentelė: " + str(rows))
check(j["bendrieji_reikalavimai"] == "4.1. Prekės turi būti naujos ir nenaudotos.\n4.2. Logotipas derinamas su Užsakovu.\n4.3. Techniniai reikalavimai ir Tiekėjo siūlomos reikšmės nurodyti lentelėje:", "F2 bendrieji: " + j["bendrieji_reikalavimai"])
check(j["sutarties_trukme_menesiuose"] == "3 (tris) mėnesius. Sutartis nepratęsiama." and "(toliau – Prekės)" in j["pirkimo_objekto_apibreztis"], "F2 galiojimas ir sąvoka")
check(j["papildomos_apmokejimo_salygos"] == "8.2. Avansas nemokamas." and "Vykdymo tvarka" not in r["pastabos"], "F2 numatytasis avansas")
J2 = j

# ---------- F3: sena TS (7 skyriai, kita numeracija, šablono sakiniai) -> pernumeravimas, nuorodos, dublikatų filtras ----------
F3 = """PASLAUGŲ TECHNINĖ SPECIFIKACIJA

1. SĄVOKOS IR SUTRUMPINIMAI
1.1. Užsakovas – VšĮ Go Vilnius.
1.2. Teikėjas – ūkio subjektas – fizinis asmuo, privatusis juridinis asmuo, viešasis juridinis asmuo, kitos organizacijos ir jų padaliniai ar tokių asmenų grupė, su kuriuo Užsakovas sudaro Sutartį.
1.3. Sutartis – Sutartis, sudaroma tarp Teikėjo ir Užsakovo dėl Pirkimo objekto.
1.4. Pirkimo objektas – renginio organizavimo paslaugos.
2. PIRKIMO OBJEKTAS IR KIEKIAI
2.1. Perkamos šios Paslaugos:
| Eil. Nr. | Paslaugos pavadinimas | Paslaugų kiekis | Mato pavadinimas |
| 1. | Renginio organizavimas | 1 | vnt. |
2.2. Į sutarties fiksuotą kainą turi būti įskaičiuotos visos galimos Tiekėjo išlaidos, būtinos tinkamam ir visiškam Sutarties įvykdymui.
3. PIRKIMO OBJEKTO APRAŠYMAS
3.1. Renginys organizuojamas Vilniuje.
3.2. Dalyvių skaičius – 50–80.
3.3. Programa derinama pagal 3.2 punktą ir 5.3 punkte nustatytą terminą.
4. PASLAUGŲ VYKDYMO VIETA
4.1. Vietą parenka Tiekėjas ir suderina su Užsakovu.
5. VYKDYMO TVARKA IR TERMINAI
5.1. Sutartis įsigalioja jos pasirašymo dieną ir galioja 6 (šešis) mėnesius. Sutartis nepratęsiama.
5.2. Paslaugos suteikiamos iki 2027-03-31.
5.3. Programa pateikiama derinti per 10 (dešimt) darbo dienų.
6. APLINKOSAUGOS REIKALAVIMAI
6.1. Paslaugos teikiamos taikant Aplinkos apsaugos kriterijų, kuriuos perkančiosios organizacijos ir perkantieji subjektai turi taikyti pirkdamos prekes, paslaugas ar darbus, taikymo tvarkos aprašo 4.4.3. papunktyje nustatytą aplinkosauginį principą.
6.2. Renginyje nenaudojami vienkartiniai plastikiniai indai.
7. APMOKĖJIMO SĄLYGOS IR APMOKĖJIMO TERMINAI
7.1. Užsakovas Tiekėjui sumoka per 30 (trisdešimt) kalendorinių dienų nuo sąskaitos faktūros gavimo dienos. Sąskaita teikiama per SABIS.
7.2. Avansas – 20 procentų."""
r, j = V(F3, kainodara_tipas="fiksuotos_kainos", uzsakymo_modelis="vienkartinis", vykdymo_vieta_tipas="derinama")
check(r["valid"], "F3 valid: " + r["errors"])
check(j["bendrieji_reikalavimai"] == "4.1. Renginys organizuojamas Vilniuje.\n4.2. Dalyvių skaičius – 50–80.\n4.3. Programa derinama pagal 4.2 punktą ir 6.3 punkte nustatytą terminą.",
      "F3 pernumeravimas ir nuorodos: " + j["bendrieji_reikalavimai"])
check(j["vykdymo_vieta"] == "Vietą parenka Tiekėjas ir suderina su Užsakovu." and j["vykdymo_vieta_tipas"] == "derinama", "F3 vieta")
check(j["sutarties_trukme_menesiuose"] == "6 (šešis) mėnesius. Sutartis nepratęsiama." and [p["punktas"] for p in j["vykdymo_punktai"]] ==
      ["Paslaugos suteikiamos iki 2027-03-31.", "Programa pateikiama derinti per 10 (dešimt) darbo dienų."], "F3 tvarka: " + str(j["vykdymo_punktai"]))
check(j["aplinkosaugos_reikalavimai"] == "7.2. Renginyje nenaudojami vienkartiniai plastikiniai indai.", "F3 aplinkosauga: " + j["aplinkosaugos_reikalavimai"])
check(j["papildomos_apmokejimo_salygos"] == "8.2. Avansas – 20 procentų.", "F3 apmokėjimas: " + j["papildomos_apmokejimo_salygos"])
check(j["kainodara_blokas"].startswith("Tiekėjas pasiūlyme nurodo bendrą fiksuotą kainą") and "jau yra šablone" in r["pastabos"], "F3 šablono dublikatai nekartojami: " + r["pastabos"])
check(j["pirkimo_objekto_apibreztis"] == "renginio organizavimo paslaugos (toliau – Paslaugos).", "F3 sąvoka")
check(j["prekiu_eilutes"][0]["prek_pavadinimas"] == "Renginio organizavimas" and j["prekiu_eilutes"][0]["prek_kiekis"] == "1", "F3 lentelė be skirtuko eilutės")

# ---------- F4: markdown antraštės, mišrios raidės, pusjuodis, brūkšneliai ----------
F4 = """# Techninė specifikacija
**Biuro kėdės**

## 1. Sąvokos ir sutrumpinimai
**1.4. Pirkimo objektas** – biuro kėdžių pirkimas.
## 3. Pirkimo objektas ir kiekiai
| Pavadinimas | Kiekis | Mato vnt. |
|---|---|---|
| Biuro kėdė | 20 | vnt. |
**4. Pirkimo objekto aprašymas**
4.1. Reikalavimai kėdei:
- reguliuojamas aukštis;
- ratukai kietai dangai.
Garantija – ne trumpesnė kaip 24 mėn.
## 6. Vykdymo tvarka ir terminai
- Sutartis galioja 2 mėn. ir nepratęsiama.
- Prekės pristatomos per 30 kalendorinių dienų."""
r, j = V(F4, pirkimo_rusis="prekes", kainodara_tipas="fiksuotos_kainos")
check(r["valid"], "F4 valid: " + r["errors"])
check(j["pirkimo_pavadinimas"] == "Biuro kėdės" and j["pirkimo_objekto_apibreztis"].startswith("biuro kėdžių pirkimas (toliau – Prekės)"), "F4 pavadinimas, sąvoka: " + j["pirkimo_objekto_apibreztis"])
check(j["bendrieji_reikalavimai"] == "4.1. Reikalavimai kėdei:\n4.1.1. reguliuojamas aukštis;\n4.1.2. ratukai kietai dangai.\n4.2. Garantija – ne trumpesnė kaip 24 mėn.", "F4 brūkšneliai -> numeriai: " + j["bendrieji_reikalavimai"])
check(j["prekiu_eilutes"][0] == {"prek_eil": "1.", "prek_pavadinimas": "Biuro kėdė", "prek_kiekis": "20", "prek_matas": "vnt."}, "F4 lentelė be numerio stulpelio")
check(j["sutarties_trukme_menesiuose"] == "2 mėn. ir nepratęsiama." and [p["punktas"] for p in j["vykdymo_punktai"]] == ["Prekės pristatomos per 30 kalendorinių dienų."], "F4 galiojimas: " + j["sutarties_trukme_menesiuose"])
check("Vykdymo vieta" in r["pastabos"], "F4 pastaba apie vietą")

# ---------- F5: be antraščių – niekas nedingsta ----------
r, j = V("Reikia 20 kėdžių.\nKėdės turi būti su ratukais.\nPristatyti per mėnesį.", kainodara_tipas="fiksuotos_kainos")
check(r["valid"] and j["bendrieji_reikalavimai"].count("\n") == 2 and "nerasta skyrių antraščių" in r["pastabos"], "F5 be antraščių: " + r["errors"] + r["pastabos"])
# ---------- F6: klaidos ----------
r, j = V(F1, pirkimo_verte_eur="300000", _pirkimo_budas="tarptautinis")
check(not r["valid"] and "28 str" in r["errors"], "F6a tarptautinis tik su sakiniu „neskaidomas“ – reikia pagrindimo")
r, j = V(F1.replace("2.1. Pirkimo objektas į dalis neskaidomas.", "2.1. Pirkimo objektas į dalis neskaidomas, nes dalys glaudžiai susijusios ir jas turi koordinuoti vienas tiekėjas."), _pirkimo_budas="tarptautinis")
check(r["valid"] and "glaudžiai susijusios" in j["skaidymas_blokas"], "F6a2 tarptautinis su pagrindimu")
r, j = V(F1.replace("2.1. Pirkimo objektas į dalis neskaidomas.\n", ""), _pirkimo_budas="tarptautinis")
check(not r["valid"] and "28 str" in r["errors"], "F6b tarptautinis be pagrindimo: " + r["errors"])
r, j = V(F1, kainodara_tipas="")
check(not r["valid"] and "kainodaros būd" in r["errors"], "F6c be kainodaros")
r, j = V("", kainodara_tipas="fiksuotos_kainos")
check(not r["valid"] and "nerasta" in r["errors"], "F6d tuščias juodraštis: " + r["errors"])
r, j = V(F1.replace("4.3.1. Trukmė", "4.3.1. " + "Labai ilgas reikalavimas. " * 4000 + "Trukmė"))
check(not r["valid"] and "per ilga" in r["errors"] and len(r["json_final"]) < 100, "F6e per ilgas")
# ---------- F7: netvarkinga LLM numeracija sutvarkoma ----------
r, j = V(F1.replace("4.2.2.1.", "4.2.2.5.").replace("4.3. Reikalavimai licencijai", "4.7. Reikalavimai licencijai").replace("4.3.1.", "4.7.1.").replace("4.3.2.", "4.7.4."))
nums = [l.split(" ")[0] for l in j["bendrieji_reikalavimai"].split("\n")]
check(nums == ["4.1.", "4.2.", "4.2.1.", "4.2.2.", "4.2.2.1.", "4.2.2.2.", "4.3.", "4.3.1.", "4.3.2."], "F7 numeracija: " + str(nums))
# ---------- F7b: didžiųjų raidžių eilutė ir poskyrio antraštės nepameta teksto ----------
F7b = """4. PIRKIMO OBJEKTO APRAŠYMAS
1. Reikalavimai apžvalgai:
1.1. Anglų kalba.
3. Reikalavimai licencijai
3.1. Vienas naudotojas.
9. KONFIDENCIALUMAS
9.1. Informacija neatskleidžiama.
6. VYKDYMO TVARKA IR TERMINAI
6.1. Sutartis galioja 3 mėn.
SVARBU
6.2. Terminas nepratęsiamas be Užsakovo sutikimo."""
r, j = V(F7b, kainodara_tipas="fiksuotos_kainos")
check(j["bendrieji_reikalavimai"] == "4.1. Reikalavimai apžvalgai:\n4.1.1. Anglų kalba.\n4.2. Reikalavimai licencijai:\n4.2.1. Vienas naudotojas.\n"
      "4.3. Konfidencialumas:\n4.3.1. Informacija neatskleidžiama.", "F7b poskyriai: " + j["bendrieji_reikalavimai"])
check([p["punktas"] for p in j["vykdymo_punktai"]] == ["SVARBU", "Terminas nepratęsiamas be Užsakovo sutikimo."], "F7b SVARBU lieka 6 skyriuje: " + str(j["vykdymo_punktai"]))
# ---------- F8: fiksuotos kainos be vertės, išlaidų atlyginimas be vertės ----------
r, j = V(F1, kainodara_tipas="islaidu_atlyginimo", pirkimo_verte_eur="")
check(r["valid"] and j["sutarties_verte"] == "___" and "maksimali sutarties vertė" in r["pastabos"], "F8 vertė nenurodyta – neblokuoja")
# ---------- F9: 2026-11-10 atvejis (senos struktūros juodraštis, du aprašymo skyriai, 9 skyriai) ----------
ad = os.path.join(HERE, "..", "r5", "approved_draft.txt")
if os.path.exists(ad):
    D = open(ad, encoding="utf-8").read()
    r, j = V(D, kainodara_tipas="fiksuotos_kainos", uzsakymo_modelis="vienkartinis", vykdymo_vieta_tipas="uzsakovo_patalpos", _pirkimo_budas="nezinomas", pirkimo_verte_eur="")
    blob = re.sub(r"\s+", " ", json.dumps(j, ensure_ascii=False).replace("\\n", " "))
    _kns = {}
    exec(N["Validate Spec JSON"]["code"], _kns)  # pavadinimai perkeliami su kabutėmis („Word“ formatu) – lyginama su taip sutvarkytu juodraščiu
    turinys = [re.sub(r"^\d+(\.\d+)*\.?\s*", "", l.strip()) for l in _kns["_kabutes"](D).split("\n") if re.match(r"^\s*[3-7]\.\d", l)]
    nerasta = [t for t in turinys if re.sub(r"\s+", " ", t).replace('"', '\\"') not in blob and not t.startswith("Sutarties trukmė")]
    check(r["valid"] and len(turinys) >= 60 and not nerasta, "F9 visos 3–7 skyrių eilutės Word duomenyse pažodžiui: %d, nerasta %s" % (len(turinys), nerasta[:3]))
    check(j["bendrieji_reikalavimai"].startswith("4.1. Pirkimo tikslas") and "\n4.3. Turi būti suorganizuotos" in j["bendrieji_reikalavimai"]
          and "\n4.14.2. santrauka PPT formatu." in j["bendrieji_reikalavimai"], "F9 4 skyrius ištisinis")
    check("per 4 darbo dienas" in json.dumps(j["vykdymo_punktai"], ensure_ascii=False) and j["sutarties_trukme_menesiuose"] == "4 mėn. Sutartis nepratęsiama.", "F9 6 skyrius")
    check(j["pirkimo_objekto_apibreztis"].count("\n") == 4 and "TRŪKSTA PAVYZDŽIO" in r["pastabos"], "F9 sąvokos ir neperkeltų sąrašas")
    J9 = j

# ---------- Word formatavimas: tikras Parse URL mazgo kodas su PA imitacija ----------
PA = os.path.join(HERE, "..", "tpl", "pa_sim.py")
ns = {}
exec(N["Parse URL + Reset"]["code"], ns)
tmp = tempfile.mkdtemp()
T = {"fiksuoto_ikainio": "Fiksuoto_ikainio", "fiksuotos_kainos": "Fiksuoto_kainos", "kintamo_ikainio": "Kintamo_ikainio", "islaidu_atlyginimo": "Islaidu_atlyginimo"}


def word(j, kt, br=False, name="x"):
    jf = os.path.join(tmp, name + ".json")
    json.dump(dict(j, kainodara_tipas=kt), open(jf, "w", encoding="utf-8"), ensure_ascii=False)
    raw = os.path.join(tmp, name + "_pa.docx")
    out = os.path.join(tmp, name + ".docx")
    a = ["python3", "-I", PA, os.path.join(TPL, T[kt] + "_kainodara_sablonas.docx"), raw, jf, FLOW, kt] + (["br"] if br else [])
    subprocess.run(a, check=True, capture_output=True)
    open(out, "wb").write(ns["flatten_docx_bytes"](open(raw, "rb").read()))
    x = zipfile.ZipFile(out).read("word/document.xml").decode("utf-8")
    # papildoma .docx schemos patikra – tik jei aplinkoje yra validatorius (DOCX_VALIDATOR), kitaip tikrinamas XML
    val = os.environ.get("DOCX_VALIDATOR", "/mnt/skills/public/docx/scripts/office/validate.py")
    if os.path.exists(val):
        v = subprocess.run(["python3", val, out], capture_output=True, text=True)
        return x, "PASSED" in v.stdout, out
    import xml.etree.ElementTree as ET
    ET.fromstring(x.encode("utf-8"))
    return x, True, out


def pastraipos(x):
    out = []
    for p in re.findall(r"<w:p(?:\s[^>]*)?>.*?</w:p>", x, re.S):
        t = re.sub(r"<[^>]+>", "", p)
        il = re.search(r'<w:ilvl w:val="(\d)"', p)
        out.append((int(il.group(1)) if il else None, t))
    return out


for kt in T:
    for br in (False, True):
        x, valid, out = word(J1, kt, br, "f1_" + kt + ("_br" if br else ""))
        ps = pastraipos(x)
        d_ = {t: il for il, t in ps}
        nm = "F1/%s/%s" % (kt, "br" if br else "nl")
        check(valid, nm + " OOXML validus")
        check("<w:sdt" not in x and not re.search(r"[-]", x) and "\n1.5." not in x, nm + " be laukelių ir žymų")
        check(d_.get("Pirkimo tikslas – gauti kasmetinę Lietuvos startuolių ekosistemos apžvalgą.") == 1
              and d_.get("Apžvalga parengiama anglų kalba ir pateikiama PPTX bei PDF formatais.") == 2
              and d_.get("ne mažiau kaip 1 (viena) skaidrė su Užsakovo atstovo įžanginiu žodžiu;") == 3, nm + " 4 skyriaus lygiai (auto numeracija, be rankinių numerių)")
        check(d_.get("tarpinis rezultatas – per 30 (trisdešimt) darbo dienų;") == 2 and d_.get("Atsiskaitoma iš anksto, vienu mokėjimu už 12 (dvylikos) mėnesių laikotarpį.") == 1
              and d_.get("Apžvalga – metinė Lietuvos startuolių ekosistemos apžvalga.") == 1, nm + " 6, 8 ir 1 skyrių papunkčiai")
        check("atitinka visus šio skyriaus" not in x and "Tiekėjo siūloma specifikacija" not in x, nm + " paslaugoms lentelės nėra")
        check("Kaina &amp; sąlygos &lt;pagal&gt; sutartį" in x, nm + " specialūs simboliai")
        check(any(t.startswith("– 2026 m. paketas;") and il is None for il, t in ps), nm + " kainodaros sąrašas atskiromis pastraipomis")
x, valid, out = word(J2, "fiksuotos_kainos", False, "f2")
ps = pastraipos(x)
check(valid and "Tiekėjo siūloma specifikacija" in x and x.count("ne mažiau kaip 20 l") == 1 and "Gertuvė" in x, "F2 prekėms lentelė lieka")
check(dict((t, il) for il, t in ps).get("Techniniai reikalavimai ir Tiekėjo siūlomos reikšmės nurodyti lentelėje:") == 1, "F2 lentelės įvadinis punktas numeruotas")
# formatavimo klaida -> saugus grįžimas prie paprasto laukelių pašalinimo
ns2 = dict(ns)
exec("def formatuoti_dokumenta(xml):\n    raise RuntimeError('x')", ns2)
ns2["flatten_docx_bytes"] = type(ns["flatten_docx_bytes"])(ns["flatten_docx_bytes"].__code__, ns2)
raw = os.path.join(tmp, "f2_pa.docx")
y = zipfile.ZipFile(__import__("io").BytesIO(ns2["flatten_docx_bytes"](open(raw, "rb").read()))).read("word/document.xml").decode()
check("<w:sdt" not in y and "ne mažiau kaip 20 l" in y, "formatavimo klaida nesugadina dokumento (lieka paprastas laukelių pašalinimas)")
# dokumentas be laukelių (jau sutvarkytas) nekeičiamas
z1 = ns["formatuoti_dokumenta"](x)
check(z1 == x, "pakartotinis formatavimas nieko nekeičia")

# ---------- Būsena ir sprendimas: papildymai ----------
spr = fn("Būsena ir sprendimas")
ENV = dict(mazos_pp="58000", mazos_darbai="145000", tarpt_pp="216000", tarpt_darbai="5404000")
FULL = {"pirkimo_objektas": "apžvalgos", "pirkimo_rusis": "paslaugos", "kainodara_tipas": "fiksuoto_ikainio", "pirkimo_verte_eur": "15000",
        "uzsakymo_modelis": "vienkartinis", "vykdymo_vieta_tipas": "nuotolinis", "rezultato_reikalavimai": "x"}


def S(q, an=None, jd="JD", st=None, vt="", sugedusi=False):
    raw = "nesąmonė" if sugedusi else json.dumps(an or {"ketinimas": "kita", "atnaujinimai": {}}, ensure_ascii=False)
    return spr(raw=raw, busena_json=json.dumps(FULL if st is None else st, ensure_ascii=False), juodrastis_yra="taip" if jd else "ne",
               naujas_dokumentas=False, dokumentas="", juodrastis=jd, q=q, patvirtinta=False, search_done=True, paieskos="",
               failas_neperskaitytas=False, vartotojo_tekstai=vt, **ENV)


r = S("5 - nenuspręsta, arba a arba b", {"ketinimas": "informacija", "atnaujinimai": {"vykdymo_vieta_tipas": "NEŽINOMA"}}, jd="", st={"pirkimo_objektas": "x"})
check(json.loads(r["busena_nauja"]).get("vykdymo_vieta_tipas") == "derinama" and "vykdymo ar pristatymo vieta" not in r["truksta"], "vieta „nenuspręsta“ -> derinama, nebeklausiama")
r = S("generuol", sugedusi=True)
check(r["veiksmas"] == "generuoti", "„generuol“ -> generuoti")
r = S("nereikia. as noriu parsisiusti word formatu", {"ketinimas": "generuoti", "atnaujinimai": {}})
check(r["veiksmas"] == "generuoti", "„nereikia. aš noriu parsisiųsti word“ -> generuoti (buvo: " + r["veiksmas"] + ")")
for q, lauk in [("ne, generuok", "generuoti"), ("ne generuok", "pokalbis"), ("dar negeneruok", "pokalbis"), ("nereikia dar generuoti", "pokalbis"),
                ("palauk, dar ne", "pokalbis")]:
    r = S(q, {"ketinimas": "generuoti", "atnaujinimai": {}})
    check(r["veiksmas"] == lauk, "neigimas „%s“ -> %s (gauta %s)" % (q, lauk, r["veiksmas"]))
ilga = "Dalis klausimų (nebaigtinis sąrašas):\nStrateginė paskirtis:\nKokią problemą sprendžia?"
r = S(ilga, {"ketinimas": "informacija", "atnaujinimai": {}}, jd="", st={})
check(r["vartotojo_tekstai_out"] == "[1] " + ilga, "vartotojo tekstas išsaugomas pažodžiui")
r2 = S("tinka", {"ketinimas": "informacija", "atnaujinimai": {}}, jd="", st={}, vt=r["vartotojo_tekstai_out"])
check(r2["vartotojo_tekstai_out"] == r["vartotojo_tekstai_out"], "trumpas atsakymas neįtraukiamas")
r3 = S("Svarbiausia, kad rezultatas būtų ne tik diskusijų apibendrinimas", {"ketinimas": "informacija", "atnaujinimai": {}}, jd="", st={}, vt=r["vartotojo_tekstai_out"])
check(r3["vartotojo_tekstai_out"].endswith("\n\n[2] Svarbiausia, kad rezultatas būtų ne tik diskusijų apibendrinimas"), "antra žinutė pridedama")
r4 = S("generuok", sugedusi=True, vt=r3["vartotojo_tekstai_out"])
check(r4["vartotojo_tekstai_out"] == r3["vartotojo_tekstai_out"], "komanda neįtraukiama")
r5 = S("naujas pirkimas: 20 biuro kėdžių su ratukais", sugedusi=True, vt=r3["vartotojo_tekstai_out"])
check(r5["vartotojo_tekstai_out"] == "[1] naujas pirkimas: 20 biuro kėdžių su ratukais", "naujas pirkimas išvalo tekstus")
r6 = S("x" * 5000 + " pabaiga", {"ketinimas": "informacija", "atnaujinimai": {}}, jd="", st={}, vt="[1] " + "PIRMA " * 1500 + "\n\n[2] " + "y" * 25000)
check(len(r6["vartotojo_tekstai_out"]) <= 30100 and r6["vartotojo_tekstai_out"].startswith("[1] PIRMA") and r6["vartotojo_tekstai_out"].endswith("pabaiga"), "tekstų riba, pirma žinutė išlieka")
# ---------- pirmas atsakymas: be klaidinančio „rašyk juodraštį“, be pakartotinio klausimo apie įkeltą pavyzdį ----------
def S2(q, an, st, naujas=False, dok=""):
    return spr(raw=json.dumps(an, ensure_ascii=False), busena_json=json.dumps(st, ensure_ascii=False), juodrastis_yra="ne",
               naujas_dokumentas=naujas, dokumentas=dok, juodrastis="", q=q, patvirtinta=False, search_done=False, paieskos="",
               failas_neperskaitytas=False, vartotojo_tekstai="", **ENV)
PIRMA = "Padėk parengti techninę specifikaciją. Įkeliu panašios temos pirkimo pavyzdį. Dabar noriu įsigyti šias paslaugas: moderuojamos fokus grupių diskusijos (4)"
r = S2(PIRMA, {"ketinimas": "naujas_pirkimas", "atnaujinimai": {"pirkimo_objektas": "fokus grupių diskusijos", "pirkimo_rusis": "paslaugos"}}, {}, naujas=True, dok="TS pavyzdys")
b1 = json.loads(r["busena_nauja"])
check(b1.get("dokumento_rezimas") == "precedentas" and "kas yra įkeltas dokumentas" not in r["truksta"], "pavyzdys atpažintas iš žinutės, apie dokumentą nebeklausiama: " + r["truksta"])
check(r["priminti_juodrasti"] == "ne" and "uždarytas" not in r["pastabos"] and r["ketinimas"] == "informacija", "pirmame atsakyme nėra priminimo ir „naujo pirkimo“: " + r["pastabos"])
check(r["vartotojo_tekstai_out"].startswith("[1] Padėk parengti") and b1.get("pirkimo_objektas") == "fokus grupių diskusijos", "pirma žinutė išsaugota")
r2 = S2("fiksuota kaina, apie 20 tūkst.", {"ketinimas": "informacija", "atnaujinimai": {"kainodara_tipas": "fiksuotos_kainos", "pirkimo_verte_eur": "20000"}}, b1, dok="TS pavyzdys")
check(r2["priminti_juodrasti"] == "ne" and r2["truksta"].count("\n") == 2, "antras atsakymas: trūksta 3 – dar nepriminama: " + r2["truksta"])
r3 = S2("vienkartinis", {"ketinimas": "informacija", "atnaujinimai": {"uzsakymo_modelis": "vienkartinis"}}, json.loads(r2["busena_nauja"]), dok="TS pavyzdys")
check(r3["priminti_juodrasti"] == "taip", "kai lieka 2 dalykai – priminama vieną kartą")
r4 = S2("dar pagalvosiu", {"ketinimas": "kita", "atnaujinimai": {}}, json.loads(r3["busena_nauja"]), dok="TS pavyzdys")
check(r4["priminti_juodrasti"] == "ne", "priminimas nekartojamas")
r = S2("atnaujink pernykštę TS", {"ketinimas": "informacija", "atnaujinimai": {"pirkimo_objektas": "x"}}, {}, naujas=True, dok="TS")
check(json.loads(r["busena_nauja"]).get("dokumento_rezimas") == "atnaujinti" and r["veiksmas"] == "atnaujinti", "„atnaujink pernykštę TS“ -> atnaujinti")
r = S2("štai failas", {"ketinimas": "informacija", "atnaujinimai": {"pirkimo_objektas": "x"}}, {}, naujas=True, dok="TS")
check("kas yra įkeltas dokumentas" in r["truksta"], "neaiški paskirtis – klausiama")
r = S("naujas pirkimas: kėdės", sugedusi=True)
check("uždarytas" in r["pastabos"], "tikras naujas pirkimas – pasakoma, kad ankstesnis uždarytas")
PK = N["LLM Pokalbis"]["prompt_template"][0]["text"]
check("pirmasis tavo atsakymas pokalbyje arba trūksta 3" not in PK and "priminti_juodrasti" not in PK and "sistema pati pridės priminimą" in PK, "pokalbio promptas: priminimą valdo kodas")
rk = S2("o kada bus juodraštis?", {"ketinimas": "klausimas", "atnaujinimai": {}}, b1, dok="TS pavyzdys")
check(rk["leisti_juodrascio_uzuominas"] == "taip" and r2["leisti_juodrascio_uzuominas"] == "ne" and r3["leisti_juodrascio_uzuominas"] == "ne",
      "užuominos apie juodraštį leidžiamos tik kai vartotojas klausia arba duomenys surinkti")
# ---------- pokalbio atsakymo sutvarkymas: vartotojo cituoti sakiniai pašalinami kodu ----------
valyti = fn("Sutvarkyti atsakymą")
KUNAS = "Supratau, perkate fokus grupių diskusijas.\n\n1. Kokia numatoma pirkimo vertė Eur be PVM?\n2. Kainodara – kurį variantą taikysite?\na. Fiksuota kaina\nb. Fiksuoti įkainiai"
for uodega in ["Galite atsakyti laisvai ir bet kokia tvarka, o parašius „rašyk juodraštį“ – parengsiu iš karto, trūkstamas vietas pažymėsiu ⚠️.",
               "Galite atsakyti laisvai ir bet kokia tvarka, o parašius „rašyk juodraštį“ – juodraštį parengsiu iš karto, trūkstamas vietas pažymėsiu ⚠️",
               "Jei norite, po jūsų atsakymo iš karto parengsiu TS juodraštį.",
               "Galite rašyti „rašyk juodraštį“ – parengsiu techninės specifikacijos juodraštį.",
               "Jei norite, po jūsų atsakymo iš karto parengsiu TS juodraštį.\nGalite rašyti „rašyk juodraštį“ – parengsiu techninės specifikacijos juodraštį.",
               "---\nJei norite, galiu jau dabar parengti techninės specifikacijos projektą.",
               "Ačiū! Kai atsakysite, parengsiu juodraštį."]:
    out = valyti(tekstas=KUNAS + "\n\n" + uodega, priminti="ne", leisti="ne")["tekstas"]
    check(out in (KUNAS, KUNAS + "\n\nAčiū!"), "pabaigos pasiūlymas pašalintas: %r -> %r" % (uodega[:50], out[-70:]))
out = valyti(tekstas=KUNAS + "\n\nJei norite, parengsiu juodraštį.", priminti="ne", leisti="taip")["tekstas"]
check(out.endswith("Jei norite, parengsiu juodraštį."), "kai pagrįsta – paliekama")
out = valyti(tekstas=KUNAS + "\n\nGalite rašyti „rašyk juodraštį“.", priminti="taip", leisti="ne")["tekstas"]
check(out == KUNAS + "\n\nJei likusių dalykų dabar nežinote, parašykite „rašyk juodraštį“ – parengsiu juodraštį iš turimos informacijos, o trūkstamas vietas pažymėsiu ⚠️.", "priminimas pridedamas kodu, vienu tekstu: " + out[-120:])
out = valyti(tekstas="Ar juodraštį rengti lentele?", priminti="ne", leisti="ne")["tekstas"]
check(out == "Ar juodraštį rengti lentele?", "klausimas apie juodraštį nepašalinamas")
out = valyti(tekstas="Kad galėčiau parengti TS, reikia:\n1. Vertės\n2. Kainodaros", priminti="ne", leisti="ne")["tekstas"]
check(out.endswith("2. Kainodaros") and "parengti TS" in out, "įžanginis sakinys nepašalinamas")
out = valyti(tekstas="3. Kaip užsakysite? (viduje: uzsakymo_modelis; vartotojui NESAKYK žodžio „modelis“)\na. Vienkartinis (vienas užsakymas)\nԵթե norite, pataisykite.", priminti="ne", leisti="ne")["tekstas"]
check(out == "3. Kaip užsakysite?\na. Vienkartinis (vienas užsakymas)\nnorite, pataisykite.", "vidiniai laukai ir svetimi rašmenys pašalinami: " + out)
out = valyti(tekstas="Parengsiu juodraštį.", priminti="ne", leisti="ne")["tekstas"]
check(out == "Parengsiu juodraštį.", "atsakymas netampa tuščias")
isk = fn("Išskirti: juodrastis")
r = isk(tekstas="<<<DOKUMENTAS>>>\n" + F1, senas="", q="rašyk")
check("Eilutės „[Šablono …]“ žymi standartinį" in r["rodyti"] and r["juodrastis"] == F1, "juodraščio paaiškinimas apie šablono eilutes")
kont = fn("Paruošti kontekstą")
r = kont(naujas=["DOK " * 10000], esamas_dok="", busena="", juodrastis="", q="")
check(len(r["dokumentas_pokalbiui"]) == 24000, "dokumento ištrauka pokalbiui")

print("V3 OK checks:", ok, "FAILS:", len(fails))
for f_ in fails:
    print("  FAIL", f_[:600])
sys.exit(1 if fails else 0)
