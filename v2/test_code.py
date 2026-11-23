# -*- coding: utf-8 -*-
import json
import sys

import yaml

d = yaml.safe_load(open(sys.argv[1], encoding="utf-8"))
nodes = {n["data"]["title"]: n["data"] for n in d["workflow"]["graph"]["nodes"]}
ENV = dict(mazos_pp="58000", mazos_darbai="145000", tarpt_pp="216000", tarpt_darbai="5404000")


def fn(title):
    ns = {}
    exec(nodes[title]["code"], ns)
    declared = set(nodes[title]["outputs"])

    def run(**kw):
        r = ns["main"](**kw)
        assert set(r) == declared, (title, set(r) ^ declared)
        return r
    return run


ok = 0
def check(cond, msg):
    global ok
    assert cond, msg
    ok += 1


kont = fn("Paruošti kontekstą")
r = kont(naujas=[], esamas_dok="", busena="", juodrastis="")
check(r["busena_json"] == "{}" and r["juodrastis_yra"] == "ne" and not r["naujas_dokumentas"], "kontekstas tuščias")
r = kont(naujas=["TS tekstas"], esamas_dok="senas", busena="{bad", juodrastis="x")
check(r["dokumentas"] == "TS tekstas" and r["naujas_dokumentas"] and r["busena_json"] == "{}", "kontekstas naujas dok")

spr = fn("Būsena ir sprendimas")


def turn(busena, analize, q, jd="", dok="", naujas=False, patv=False, sd=False):
    raw = analize if isinstance(analize, str) else json.dumps(analize, ensure_ascii=False)
    return spr(raw=raw, busena_json=busena, juodrastis_yra="taip" if jd else "ne", naujas_dokumentas=naujas,
               dokumentas=dok, juodrastis=jd, q=q, patvirtinta=patv, search_done=sd, paieskos="", **ENV)


# Scenarijus pagal 2026-10-16 pokalbį
r1 = turn("", {"ketinimas": "informacija", "atnaujinimai": {
    "pirkimo_objektas": "3 metinės Lietuvos startuolių ekosistemos apžvalgos ir Premium licencija 1 naudotojui 12 mėn.",
    "kiekiai": "3 metiniai paketai", "kainodaros_salygos": "2026 m. kaina 4400 Eur be PVM; teikėjas indeksuoja kasmet"}},
    "planuoju pirkti 3 atskiras metines apžvalgas ...")
check(r1["veiksmas"] == "pokalbis" and r1["reikia_paieskos"], "T1 pokalbis + paieška")
check("pirkimo_rusis" in r1["truksta"] and "pirkimo_verte_eur" in r1["truksta"], "T1 trūksta rūšies ir vertės")

r2 = turn(r1["busena_nauja"], {"ketinimas": "informacija", "atnaujinimai": {"pirkimo_rusis": "paslaugos",
          "kainodara_tipas": "fiksuoto_ikainio"}}, "1 b; 2 a", sd=True)
check(r2["veiksmas"] == "pokalbis" and not r2["reikia_paieskos"], "T2")
check("pirkimo_rusis" not in r2["truksta"], "T2 rūšis neklausiama")

r3 = turn(r2["busena_nauja"], {"ketinimas": "informacija", "atnaujinimai": {
    "pirkimo_verte_eur": "15 000", "uzsakymo_modelis": "periodinis_pagal_uzsakymus", "vykdymo_vieta_tipas": "nuotolinis",
    "rezultato_reikalavimai": "Apžvalga anglų kalba PPTX ir PDF; 1 skaidrė su atstovo įžanginiu žodžiu; ≥3 skaidrės apie Vilniaus startuolius",
    "etapai_ir_terminai": "Pirmas variantas – lapkričio pabaiga; galutinis – gruodžio pabaiga"}}, "...", sd=True)
b3 = json.loads(r3["busena_nauja"])
check(r3["pirkimo_budas"] == "mazos_vertes" and b3["skaidymas_i_dalis"] == "ne", "T3 mažos vertės, skaidymas=ne automatiškai")
check(r3["veiksmas"] == "pokalbis" and r3["siulyti_numatytuosius"] == "taip", "T3 siūlomi numatytieji")

r4 = turn(r3["busena_nauja"], {"ketinimas": "informacija", "atnaujinimai": {"sutarties_trukme": "12 mėn. + 12, maks. 36 mėn."}},
          "tinka, tik priėmimas el. paštu", sd=True)
check(r4["veiksmas"] == "juodrastis" and r4["siulyti_numatytuosius"] == "ne", "T4 juodraštis po vieno pasiūlymo, nekartoja")

jd = "TECHNINĖ SPECIFIKACIJA\n1. SĄVOKOS ..."
r5 = turn(r4["busena_nauja"], {"ketinimas": "informacija", "atnaujinimai": {"pirkimo_verte_eur": "40000"},
          "taisymo_nurodymas": "pakeisti vertę į 40 000 Eur"}, "vis dėlto vertė 40 000", jd=jd, sd=True)
check(r5["veiksmas"] == "taisyti" and json.loads(r5["busena_nauja"])["pirkimo_verte_eur"] == "40000", "T5 keičiama vertė → taisyti")
check(r5["juodrastis_out"] == jd and not r5["patvirtinta_out"], "T5 juodraštis išlieka")

r6 = turn(r5["busena_nauja"], "", "tvirtinu", jd=jd, sd=True)
check(r6["veiksmas"] == "patvirtinti" and r6["patvirtinta_out"], "T6 tvirtinu be analizės")
r6b = turn(r5["busena_nauja"], "", "tvirtinu", jd="", sd=True)
check(r6b["veiksmas"] != "patvirtinti", "T6b tvirtinu be juodraščio nepatvirtina")

r7 = turn(r6["busena_nauja"], {"ketinimas": "generuoti"}, "generuok", jd=jd, patv=True, sd=True)
check(r7["veiksmas"] == "generuoti" and not r7["ignoruoti_patikra"], "T7 generuok")
r8 = turn(r6["busena_nauja"], "{}", "generuok vis tiek", jd=jd, patv=True, sd=True)
check(r8["veiksmas"] == "generuoti" and r8["ignoruoti_patikra"], "T8 generuok vis tiek")
r8b = turn(r3["busena_nauja"], "{}", "generuok", jd="", sd=True)
check(r8b["veiksmas"] in ("pokalbis", "juodrastis"), "T8b generuok be juodraščio")

r9 = turn(r6["busena_nauja"], {"ketinimas": "naujas_pirkimas", "atnaujinimai": {"pirkimo_objektas": "biuro kėdės 20 vnt."}},
          "naujas pirkimas: biuro kėdės 20 vnt.", jd=jd, patv=True, sd=True)
b9 = json.loads(r9["busena_nauja"])
check(r9["juodrastis_out"] == "" and not r9["search_done_out"] and b9.get("pirkimo_objektas", "").startswith("biuro") and "pirkimo_rusis" not in b9,
      "T9 naujas pirkimas išvalo būseną")
check(r9["veiksmas"] == "pokalbis" and r9["reikia_paieskos"], "T9 nauja paieška")

r10 = turn("", {"ketinimas": "informacija", "atnaujinimai": {"pirkimo_objektas": "startuolių apžvalga"},
           "dokumento_faktai": {"pirkimo_rusis": "paslaugos"}}, "štai dokumentas", dok="ankstesnė TS", naujas=True)
check(r10["veiksmas"] == "pokalbis" and r10["truksta"].startswith("- kas yra įkeltas dokumentas"), "T10 klausia dokumento paskirties pirmiausia")
r11 = turn(r10["busena_nauja"], {"ketinimas": "informacija", "atnaujinimai": {"dokumento_rezimas": "atnaujinti"}}, "a", dok="ankstesnė TS")
check(r11["veiksmas"] == "atnaujinti" and not r11["reikia_paieskos"], "T11 atnaujinimo režimas")

r12 = turn(r2["busena_nauja"], {"ketinimas": "informacija", "atnaujinimai": {"pirkimo_verte_eur": "300 000 Eur"}}, "300 tūkst.", sd=True)
check(r12["pirkimo_budas"] == "tarptautinis" and "skaidymas_i_dalis" in r12["truksta"], "T12 tarptautinis → skaidymas privalomas")

r13 = turn(r2["busena_nauja"], "nesąmonė be JSON", "kas yra fiksuotas įkainis?", sd=True)
check(r13["veiksmas"] == "pokalbis" and "nenuskaitytas" in r13["pastabos"], "T13 sugedusi analizė nekrenta")

r14 = turn(r2["busena_nauja"], {"ketinimas": "informacija", "atnaujinimai": {"pirkimo_rusis": "kažkas", "uzsakymo_modelis": "PAGAL POREIKĮ", "kainodara_tipas": "Fiksuoto_ikainio"}}, "x", sd=True)
check("pirkimo_rusis: neatpažinta" in r14["pastabos"] and json.loads(r14["busena_nauja"])["kainodara_tipas"] == "fiksuoto_ikainio" and json.loads(r14["busena_nauja"])["uzsakymo_modelis"] == "periodinis_pagal_uzsakymus", "T14 enum normalizavimas")

r15 = turn(r3["busena_nauja"], {"ketinimas": "rasyti_juodrasti"}, "rašyk juodraštį", sd=True)
check(r15["veiksmas"] == "juodrastis", "T15 rašyk juodraštį su trūkstamais numatytaisiais")
r16 = turn(r1["busena_nauja"], {"ketinimas": "rasyti_juodrasti"}, "rašyk juodraštį dabar", sd=True)
check(r16["veiksmas"] == "juodrastis", "T16 juodraštis anksčiau laiko")
r17 = turn(r4["busena_nauja"], {"ketinimas": "klausimas"}, "ką reiškia 5.3?", jd=jd, sd=True)
check(r17["veiksmas"] == "pokalbis" and r17["juodrastis_out"] == jd, "T17 klausimas nekeičia juodraščio")

# Išskyrimas
for rez in ("juodrastis", "taisyti", "atnaujinti"):
    f = fn("Išskirti: " + rez)
    r = f(tekstas="<<<PAKEITIMAI>>>\n**Punktas 5.3** nauja\n<<<DOKUMENTAS>>>\nTS NAUJA\n\n---\n✅ Ar tvirtinate\n<<<PASTABOS>>>\n- pastaba", senas="TS SENA")
    check(r["juodrastis"] == "TS NAUJA", rez + " markeriai")
    check(r["rodyti"].endswith("Pakeitimus galite rašyti laisva forma, pvz. „5.3 punkte vietoj 5 d.d. – 3 d.d.“."), rez + " pabaiga")
    r = f(tekstas="Atsiprašau, nesupratau, ką keisti.", senas="TS SENA")
    check(r["juodrastis"] == ("Atsiprašau, nesupratau, ką keisti." if rez == "juodrastis" else "TS SENA"), rez + " be markerių")
f = fn("Išskirti: taisyti")
r = f(tekstas="<<<PAKEITIMAI>>>\nP\n<<<DOKUMENTAS>>>\nVISA TS\n<<<RODYTI_VISA>>>", senas="")
check("VISA TS" in r["rodyti"], "rodyti visą")

# Patikra
pk = fn("Patikros rezultatas")
r = pk(raw='{"kritines":["x: angliškai"],"pastabos":[]}', ignoruoti=False)
check(not r["blokuoti"] and "angliškai" in r["kritines"] and "Kokybės patikra rado" in r["pastabos"] and "angliškai" in r["pastabos"],
      "patikra neblokuoja – kritinės pastabos rodomos šalia Word nuorodos")
r = pk(raw='{"kritines":["x: angliškai"],"pastabos":["y"]}', ignoruoti=True)
check(not r["blokuoti"] and "angliškai" in r["pastabos"] and "Smulkesnės pastabos" in r["pastabos"], "kritinės ir smulkesnės pastabos kartu")
r = pk(raw='{"kritines":[],"pastabos":[]}', ignoruoti=False)
check(r["pastabos"] == "", "be pastabų – tuščia")
r = pk(raw="sugedęs", ignoruoti=False)
check(not r["blokuoti"], "sugedusi patikra neblokuoja")

# Parse URL (be Graph)
pu = fn("Parse URL + Reset")
r = pu(http_body='{"fileUrl":"https://example.sharepoint.com/a.docx"}', status_code=200)
check(r["file_url"].endswith("a.docx") and "sugeneruotas" in r["user_message"], "parse URL")
print("OK checks:", ok)
