# -*- coding: utf-8 -*-
import json
import sys

import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = [sys.argv[0], sys.argv[1]]
from sim import Conversation  # noqa: E402

DRAFT = ("TECHNINĖ SPECIFIKACIJA\nStartuolių apžvalgos paslaugos\n\n1. SĄVOKOS IR SUTRUMPINIMAI\n1.1. Užsakovas – VšĮ Go Vilnius.\n"
         "1.2. Tiekėjas – [Šablono standartinė sąvoka].\n1.4. Pirkimo objektas – metinių startuolių ekosistemos apžvalgų paslaugos (toliau – Paslaugos).\n"
         "2. PIRKIMO OBJEKTO SKAIDYMAS Į DALIS\n2.1. Pirkimo objektas į dalis neskaidomas.\n"
         "3. PIRKIMO OBJEKTAS IR KIEKIAI\n3.1. Pirkimo objektą sudaro:\n| Eil. Nr. | Pavadinimas | Kiekis | Mato vnt. |\n|---|---|---|---|\n"
         "| 1 | Metinė apžvalga ir licencija | 3 | vnt. |\n[Šablono standartinės kainodaros nuostatos]\nKainodara: Tiekėjas nurodo metines kainas.\n"
         "4. PIRKIMO OBJEKTO APRAŠYMAS\n" + "".join("4.%d. Apžvalga parengiama lietuvių ir anglų kalba (%d reikalavimas).\n" % (i, i) for i in range(1, 41))
         + "5. VYKDYMO VIETA\n5.1. Paslaugos teikiamos nuotoliniu būdu.\n"
         "6. VYKDYMO TVARKA IR TERMINAI\n6.1. Sutarties galiojimo laikotarpis:\n"
         "6.1.1. Sutartis įsigalioja nuo jos pasirašymo dienos ir galioja 12 (dvylika) mėnesių. Sutartis nepratęsiama.\n"
         "6.2. Paslaugos suteikiamos per 60 (šešiasdešimt) darbo dienų nuo užsakymo patvirtinimo dienos.\n"
         "6.3. Trūkumai šalinami per 5 (penkias) darbo dienas.\n"
         "7. APLINKOSAUGOS REIKALAVIMAI\n7.1. [Šablono standartinis aplinkosaugos reikalavimas]\n"
         "8. APMOKĖJIMO SĄLYGOS IR APMOKĖJIMO TERMINAI\n8.1. [Šablono standartinė nuostata: apmokėjimas per 30 kalendorinių dienų, sąskaitos per SABIS]\n"
         "8.2. Avansas nemokamas.\n")

script = {}
calls = []


def mocks(title, prompts, conv):
    calls.append(title)
    if title in ("MCP: specifikacijų paieška", "MCP: bendra dokumentų paieška", "MCP: pirkimų paieška"):
        return "", 200
    if title.startswith("HTTP Request"):
        assert prompts[0] == "https://pa.example/flow", prompts[0]
        json.loads(prompts[1])
        return json.dumps({"fileUrl": "https://govilniuslt.sharepoint.com/sites/X/TS/a.docx", "status": "ok"}), 200
    if title == "Google Search (SerpAPI)":
        return ""
    if title == "LLM Keywords":
        assert prompts[1].strip(), "tuščias objektas raktažodžiams"
        return "startuolių ekosistemos apžvalga"
    r = script.get(title)
    assert r is not None, "nenumatytas LLM iškvietimas: " + title
    return r(prompts) if callable(r) else r


def step(c, q, analize, expect, files=(), **llm):
    script.clear()
    script["LLM Analizė"] = analize if isinstance(analize, str) else json.dumps(analize, ensure_ascii=False)
    script.update(llm)
    calls.clear()
    ans, path = c.turn(q, files)
    got = [p for p in path if p.startswith(("Atsakymas", "Answer", "Validacijos klaida"))]
    assert got == [expect], (q, got, path)
    return ans, path


# ---------------- A: startuolių apžvalga, dinaminė eiga ----------------
c = Conversation(mocks)
ans, path = step(c, "planuoju pirkti 3 metines apžvalgas + licenciją; 2026 m. kaina 4400 Eur",
                 {"ketinimas": "informacija", "atnaujinimai": {"pirkimo_objektas": "3 metinės startuolių apžvalgos ir licencija",
                  "kainodaros_salygos": "2026 m. 4400 Eur be PVM; indeksuojama"}},
                 "Atsakymas: pokalbis", **{"LLM Pokalbis": "Kokia pirkimo rūšis? ..."})
assert "LLM Keywords" in path and c.conv["search_done"] is True, "A1 paieška"
step(c, "1 b; 2 a; apie 15.000 Eur; kartą per metus; nuotoliu",
     {"ketinimas": "informacija", "atnaujinimai": {"pirkimo_rusis": "paslaugos", "kainodara_tipas": "fiksuoto_ikainio",
      "pirkimo_verte_eur": "15.000", "uzsakymo_modelis": "periodinis_pagal_uzsakymus", "vykdymo_vieta_tipas": "nuotolinis"}},
     "Atsakymas: pokalbis", **{"LLM Pokalbis": lambda p: "Ką turi apimti apžvalga?" if "rezultato_reikalavimai" in p[0] else 1 / 0})
b = json.loads(c.conv["ts_busena"])
assert b["_pirkimo_budas"] == "mazos_vertes" and b["skaidymas_i_dalis"] == "ne", b
assert "LLM Keywords" not in c.last_path, "A2 paieška nekartojama"
step(c, "PPTX ir PDF, 1 skaidrė su atstovo žodžiu, 3 skaidrės apie Vilnių",
     {"ketinimas": "informacija", "atnaujinimai": {"rezultato_reikalavimai": "PPTX ir PDF; 1 skaidrė; 3 skaidrės apie Vilnių"}},
     "Atsakymas: pokalbis", **{"LLM Pokalbis": lambda p: "Siūlomos standartinės sąlygos ..." if "standartines sąlygas šiame atsakyme: taip" in p[0] else 1 / 0})
assert "Informacijos turiu pakankamai" in c.history[-1][1] and "**taip**" in c.history[-1][1] and "„taip, bet trukmė" in c.history[-1][1], c.history[-1][1]
# papildoma informacija neatsakius į klausimą – juodraštis savaime nerašomas, klausimas pakartojamas
step(c, "trukmė 12+12, maks. 36 mėn.", {"ketinimas": "informacija", "atnaujinimai": {"sutarties_trukme": "12+12, maks. 36 mėn."}},
     "Atsakymas: pokalbis", **{"LLM Pokalbis": "Supratau: trukmė 12+12 mėn."})
assert c.history[-1][1].startswith("Supratau: trukmė 12+12 mėn.") and "Informacijos turiu pakankamai" in c.history[-1][1] \
    and "„taip, bet trukmė" not in c.history[-1][1], c.history[-1][1]
# „ne“ – juodraštis pokalbyje (ankstesnė eiga)
ans, _ = step(c, "ne", {"ketinimas": "kita", "atnaujinimai": {}},
              "Atsakymas: juodrastis", **{"LLM Juodraštis": lambda p: ("KB: " in p[0] and "[1] planuoju pirkti 3 metines apžvalgas + licenciją; 2026 m. kaina 4400 Eur" in p[0]
                                               and "[3] PPTX ir PDF, 1 skaidrė su atstovo žodžiu, 3 skaidrės apie Vilnių" in p[0] or 1 / 0) and "<<<DOKUMENTAS>>>\n" + DRAFT + "\n<<<PASTABOS>>>\n- Kainos dydis neįtrauktas."})
assert c.conv["juodrastis"].startswith("TECHNINĖ") and "Kainos dydis" in ans and "**tvirtinu**" in ans
step(c, "6.3 punkte – per 3 darbo dienas", {"ketinimas": "taisyti", "atnaujinimai": {"trukumu_salinimas": "3 darbo dienos"},
     "taisymo_nurodymas": "6.3 → 3 d.d."}, "Atsakymas: taisyti",
     **{"LLM Taisymas": lambda p: (DRAFT[:100] in p[0] or 1 / 0) and "<<<PAKEITIMAI>>>\n**Punktas 6.3** ... 3 (tris) darbo dienas\n<<<DOKUMENTAS>>>\n" + DRAFT.replace("5 (penkias)", "3 (tris)")})
assert "3 (tris) darbo dienas" in c.conv["juodrastis"]
saved = c.conv["juodrastis"]
step(c, "kas yra fiksuotas įkainis?", {"ketinimas": "klausimas"}, "Atsakymas: pokalbis", **{"LLM Pokalbis": "Tai ..."})
assert c.conv["juodrastis"] == saved
# nukirstas taisymo atsakymas
ans, _ = step(c, "3.1.1 papildyk", {"ketinimas": "taisyti"}, "Atsakymas: taisyti",
              **{"LLM Taisymas": "<<<PAKEITIMAI>>>\nx\n<<<DOKUMENTAS>>>\nTECHNINĖ SPECIFIKACIJA\n1. SĄV"})
assert c.conv["juodrastis"] == saved and "nepilnas" in ans, "nukirpto atsakymo apsauga"
step(c, "tvirtinu", "sugedęs atsakymas", "Atsakymas: patvirtinta")
assert c.conv["patvirtinta"] is True
# kokybės patikra Word generavimo nestabdo: nuoroda pateikiama iš karto, pastabos – šalia jos
ans, path = step(c, "generuok", {"ketinimas": "generuoti"}, "Answer",
                 **{"LLM Kokybės patikra": lambda p: ("3 (tris) darbo dienas" in p[1] or 1 / 0) and '{"kritines":["x: angliškai"],"pastabos":["y: nematuojama"]}'})
assert "LLM JSON" not in calls, "LLM JSON nebekviečiamas"
assert "sugeneruotas" in ans and "sharepoint.com" in ans and "Kokybės patikra rado" in ans and "x: angliškai" in ans and "y: nematuojama" in ans \
    and "rodyk juodraštį" in ans, ans
fj = json.loads(c.pool[("1779200000001", "json_final")])
assert fj["papildomos_apmokejimo_salygos"] == "8.2. Avansas nemokamas." and fj["reikalavimu_rezimas"] == "tekstas"
assert fj["bendrieji_reikalavimai"].count("\n") == 39 and fj["pirkimo_pavadinimas"] == "Startuolių apžvalgos paslaugos"
assert [p["punktas"] for p in fj["vykdymo_punktai"]][-1] == "Trūkumai šalinami per 3 (tris) darbo dienas.", fj["vykdymo_punktai"]
assert c.conv["juodrastis"] == saved, "po generavimo būsena išlieka"
# vertė padidėja iki tarptautinės – be neskaidymo pagrindimo Word negeneruojamas
step(c, "vertė bus 300 tūkst. Eur", {"ketinimas": "informacija", "atnaujinimai": {"pirkimo_verte_eur": "300 tūkst."}}, "Atsakymas: taisyti",
     **{"LLM Taisymas": "<<<PAKEITIMAI>>>\nVertė pakeista.\n<<<DOKUMENTAS>>>\n" + saved})
step(c, "generuok", "", "Validacijos klaida")
assert "28 str" in c.history[-1][1], c.history[-1][1]
step(c, "naujas pirkimas", "{}", "Atsakymas: pokalbis", **{"LLM Pokalbis": "Ankstesnis pirkimas uždarytas. Ką perkate?"})
assert c.conv["juodrastis"] == "" and not [k for k in json.loads(c.conv["ts_busena"]) if not k.startswith("_")], c.conv["ts_busena"]
print("A OK:", len(c.history), "ėjimai")

# ---------------- B: įkelta ankstesnė TS ----------------
OLD_TS = "TECHNINĖ SPECIFIKACIJA (2025)\n1. SĄVOKOS\n1.2. Teikėjas – ...\n" + "3.1. Reikalavimas.\n" * 120
c = Conversation(mocks)
step(c, "atnaujink šią TS 2027 metams", {"ketinimas": "informacija", "atnaujinimai": {"pirkimo_objektas": "startuolių apžvalga 2027",
     "dokumento_rezimas": "atnaujinti"}}, "Atsakymas: atnaujinti", files=[OLD_TS],
     **{"LLM TS atnaujinimas": lambda p: ("TECHNINĖ SPECIFIKACIJA (2025)" in p[0] or 1 / 0) and "<<<PAKEITIMAI>>>\n**Punktas 3.1** ...\n**Klausimai**\n1. Kontaktas?\n<<<DOKUMENTAS>>>\n" + OLD_TS.replace("2025", "2027")})
assert "(2027)" in c.conv["juodrastis"] and "LLM Keywords" not in c.last_path
step(c, "kontaktas – info@govilnius.lt", {"ketinimas": "informacija", "atnaujinimai": {"kontaktai": "info@govilnius.lt"}},
     "Atsakymas: taisyti", **{"LLM Taisymas": "<<<PAKEITIMAI>>>\nP\n<<<DOKUMENTAS>>>\n" + OLD_TS.replace("2025", "2027") + "\n4.1. info@govilnius.lt"})
assert "info@govilnius.lt" in c.conv["juodrastis"]
# naujas failas vėliau, paskirtis nežinoma -> klausia
step(c, "štai dar pasiūlymas", {"ketinimas": "informacija"}, "Atsakymas: pokalbis", files=["Komercinis pasiūlymas ..."],
     **{"LLM Pokalbis": lambda p: ("ką konkrečiai iš jo įtraukti" in p[0] and "Komercinis pasiūlymas ..." in p[0] or 1 / 0) and "Ką iš pasiūlymo įtraukti?"})
assert json.loads(c.conv["ts_busena"])["dokumento_rezimas"] == "medziaga"
# generavimas iš atnaujintos senos TS, kurios struktūra neatitinka šablono: niekas nedingsta
step(c, "tai tik medžiaga", {"ketinimas": "informacija", "atnaujinimai": {"dokumento_rezimas": "medziaga", "kainodara_tipas": "fiksuotos_kainos"}},
     "Atsakymas: taisyti", **{"LLM Taisymas": "<<<PAKEITIMAI>>>\nNieko.\n<<<DOKUMENTAS>>>\n" + c.conv["juodrastis"]})
ans, _ = step(c, "generuok", "", "Answer", **{"LLM Kokybės patikra": ""})
fj = json.loads(c.pool[("1779200000001", "json_final")])
assert fj["bendrieji_reikalavimai"].count("Reikalavimas.") == 120 and "info@govilnius.lt" in fj["bendrieji_reikalavimai"], fj["bendrieji_reikalavimai"][:300]
print("B OK")

# ---------------- C: atnaujinimas be markerių, kai dokumentas didelis ----------------
c = Conversation(mocks)
step(c, "atnaujink", {"ketinimas": "informacija", "atnaujinimai": {"dokumento_rezimas": "atnaujinti"}}, "Atsakymas: atnaujinti",
     files=[OLD_TS], **{"LLM TS atnaujinimas": "Atsiprašau, trumpai: siūlau pakeisti 3.1."})
assert c.conv["juodrastis"].startswith("TECHNINĖ SPECIFIKACIJA (2025)"), "be markerių – pagrindas lieka įkeltas dokumentas"
print("C OK")

# ---------------- D: tarptautinis pirkimas ----------------
c = Conversation(mocks)
step(c, "nešiojamų kompiuterių nuoma, 300 tūkst. Eur", {"ketinimas": "informacija", "atnaujinimai": {"pirkimo_objektas": "nešiojamų kompiuterių nuoma",
     "pirkimo_verte_eur": "300 tūkst."}}, "Atsakymas: pokalbis",
     **{"LLM Pokalbis": lambda p: ("tarptautinis" in p[0] and "skaidymas_i_dalis" in p[0] or 1 / 0) and "Ar skaidote?"})
print("D OK")
# ---------------- E: vartotojo klaidos + neveikiantis analizės LLM ----------------
c = Conversation(mocks)
step(c, "planuojam pirkt apzvalgas, paslaugso, 15k eur, fiksuotas ikainis, kart per metus, nuotoliu, PPTX formatas",
     {"ketinimas": "informacija", "atnaujinimai": {"pirkimo_objektas": "startuolių apžvalgos", "pirkimo_rusis": "Paslaugos ",
      "pirkimo_verte_eur": "15k", "kainodara_tipas": "Fiksuotas įkainis", "uzsakymo_modelis": "pagal poreiki",
      "vykdymo_vieta_tipas": "nuotoliniu budu", "rezultato_reikalavimai": "PPTX"}},
     "Atsakymas: pokalbis", **{"LLM Pokalbis": "Siūlomos standartinės sąlygos ..."})
b = json.loads(c.conv["ts_busena"])
assert b["pirkimo_rusis"] == "paslaugos" and b["kainodara_tipas"] == "fiksuoto_ikainio" and b["_pirkimo_budas"] == "mazos_vertes", b
step(c, "rasyk juodrasti", {"ketinimas": "rasyti_juodrasti"}, "Atsakymas: juodrastis",
     **{"LLM Juodraštis": "<<dokumentas>>\n" + DRAFT})
step(c, "kaip generuoti?", "", "Atsakymas: pokalbis", **{"LLM Pokalbis": "Parašykite generuok."})
step(c, "tvirtnu", "", "Atsakymas: patvirtinta")          # analizės LLM neveikia -> numatytoji reikšmė ""
step(c, "dar netvirtinu", {"ketinimas": "patvirtinti"}, "Atsakymas: pokalbis", **{"LLM Pokalbis": "Gerai."})
step(c, "GENERUK", "", "Answer", **{"LLM Kokybės patikra": ""})
assert c.conv["juodrastis"].startswith("TECHNINĖ")
step(c, "Kita, pirkimo vertė 20000", {"ketinimas": "informacija", "atnaujinimai": {"pirkimo_verte_eur": "20000"}},
     "Atsakymas: taisyti", **{"LLM Taisymas": "<<<PAKEITIMAI>>>\nVertė\n<<<DOKUMENTAS>>>\n" + DRAFT})
assert c.conv["juodrastis"].startswith("TECHNINĖ"), "„Kita, pirkimo...“ neištrina pirkimo"
print("E OK")

INFO = {"pirkimo_objektas": "startuolių apžvalgos", "pirkimo_rusis": "paslaugos", "pirkimo_verte_eur": "15000",
        "uzsakymo_modelis": "vienkartinis", "vykdymo_vieta_tipas": "nuotolinis", "rezultato_reikalavimai": "PPTX"}
JD = lambda p: "<<<DOKUMENTAS>>>\n" + DRAFT  # noqa: E731
# ---------------- F: informacijos pakanka -> klausimas -> „taip“ -> juodraštis ir Word tame pačiame žingsnyje ----------------
c = Conversation(mocks)
step(c, "perkam startuolių apžvalgas, paslaugos, 15000 eur, fiksuoti įkainiai, vienkartinis, nuotoliu, PPTX formatas",
     {"ketinimas": "informacija", "atnaujinimai": dict(INFO, kainodara_tipas="fiksuoto_ikainio")},
     "Atsakymas: pokalbis", **{"LLM Pokalbis": "Siūlomos standartinės sąlygos ..."})
assert "Ar norite pirminį juodraštį gauti Word formatu?" in c.history[-1][1]
assert "numatoma vertė – **15 000 Eur be PVM** (mažos vertės pirkimas)" in c.history[-1][1], c.history[-1][1]
ans, path = step(c, "taip", "sugedęs atsakymas", "Answer (po juodraščio)",
                 **{"LLM Juodraštis": lambda p: JD(p) + "\n<<<PASTABOS>>>\n- Reikia pagrindimo pirkimo specialistui.",
                    "LLM Kokybės patikra (po juodraščio)": '{"kritines":[],"pastabos":[]}'})
assert "Rengėjo pastabos" in ans and "Reikia pagrindimo pirkimo specialistui" in ans and "įrašyta maksimali Sutarties vertė – 15 000 Eur" in ans, ans
assert "LLM Pokalbis" not in path and "Atsakymas: juodrastis" not in path and "HTTP Request (po juodraščio)" in path, path
assert "sugeneruotas" in ans and "sharepoint.com" in ans and "Juodraštis parengtas ir išsaugotas" in ans and "rodyk juodraštį" in ans, ans
assert "TECHNINĖ SPECIFIKACIJA" not in ans, "juodraščio tekstas pokalbyje nerodomas, kai prašyta Word"
assert c.conv["juodrastis"].startswith("TECHNINĖ"), "juodraštis išsaugotas"
fj = json.loads(c.pool[("2002000000001", "json_final")])
assert fj["bendrieji_reikalavimai"].count("\n") == 39 and fj["kainodara_tipas"] == "fiksuoto_ikainio", "Word duomenys – iš ką tik parengto juodraščio"
ans, path = step(c, "rodyk juodraštį", "", "Atsakymas: rodyti juodraštį")
assert ans.startswith("TECHNINĖ SPECIFIKACIJA") and "dabartinis išsaugotas juodraštis" in ans and "LLM Pokalbis" not in path
ans, _ = step(c, "6.3 punkte – per 3 darbo dienas", {"ketinimas": "taisyti", "taisymo_nurodymas": "6.3"}, "Atsakymas: taisyti",
              **{"LLM Taisymas": "<<<PAKEITIMAI>>>\n6.3\n<<<DOKUMENTAS>>>\n" + DRAFT.replace("5 (penkias)", "3 (tris)")})
ans, _ = step(c, "word", "", "Answer", **{"LLM Kokybės patikra": ""})
assert "sharepoint.com" in ans and "3 (tris)" in c.pool[("1779200000001", "json_final")]
# „taip, bet …“ – pakeitimas pritaikomas ir Word sugeneruojamas
c = Conversation(mocks)
step(c, "perkam apžvalgas", {"ketinimas": "informacija", "atnaujinimai": dict(INFO, kainodara_tipas="fiksuotos_kainos")},
     "Atsakymas: pokalbis", **{"LLM Pokalbis": "Siūlomos standartinės sąlygos ..."})
ans, path = step(c, "taip, bet trukmė 24 mėn.", {"ketinimas": "informacija", "atnaujinimai": {"sutarties_trukme": "24 mėn."}},
                 "Answer (po juodraščio)", **{"LLM Juodraštis": lambda p: ("24 mėn." in p[0] or 1 / 0) and JD(p),
                                               "LLM Kokybės patikra (po juodraščio)": ""})
assert "sharepoint.com" in ans
print("F OK")

# ---------------- G: „generuok“ be kainodaros – kodas paklausia raidėmis, po atsakymo iš karto Word ----------------
c = Conversation(mocks)
step(c, "perkam apžvalgas", {"ketinimas": "informacija", "atnaujinimai": INFO}, "Atsakymas: pokalbis", **{"LLM Pokalbis": "Koks kainodaros būdas?"})
ans, path = step(c, "generuok", "", "Atsakymas: klausimas")
assert ans.startswith("Word failui dar reikia kainodaros būdo") and "a. Fiksuoti įkainiai" in ans and "iš karto sugeneruosiu Word" in ans, ans
assert not [p for p in path if p.startswith("LLM") and p != "LLM Analizė"], path
ans, path = step(c, "a", "", "Answer (po juodraščio)", **{"LLM Juodraštis": JD, "LLM Kokybės patikra (po juodraščio)": ""})
assert "sharepoint.com" in ans and json.loads(c.conv["ts_busena"])["kainodara_tipas"] == "fiksuoto_ikainio"
# tas pats, kai juodraštis jau yra (parengtas pokalbyje be kainodaros): po raidės – Word be papildomo žingsnio
c = Conversation(mocks)
step(c, "perkam apžvalgas", {"ketinimas": "informacija", "atnaujinimai": INFO}, "Atsakymas: pokalbis", **{"LLM Pokalbis": "Koks kainodaros būdas?"})
ans, _ = step(c, "rašyk juodraštį", "", "Atsakymas: juodrastis", **{"LLM Juodraštis": JD})
assert "Word failui dar reikia kainodaros būdo" in ans
ans, _ = step(c, "word", "", "Atsakymas: klausimas")
ans, path = step(c, "fiksuota kaina", {"ketinimas": "informacija", "atnaujinimai": {"kainodara_tipas": "fiksuotos_kainos"}}, "Answer",
                 **{"LLM Kokybės patikra": ""})
assert "sharepoint.com" in ans and "LLM Taisymas" not in path, path
print("G OK")

# ---------------- H: Word iš karto, bet juodraštis nepraeina patikros – klaida ir juodraštis rodomi kartu ----------------
c = Conversation(mocks)
step(c, "kompiuterių nuoma, 300 tūkst.", {"ketinimas": "informacija", "atnaujinimai": dict(INFO, pirkimo_verte_eur="300000",
     kainodara_tipas="fiksuoto_ikainio", skaidymas_i_dalis="ne")}, "Atsakymas: pokalbis", **{"LLM Pokalbis": "Siūlomos standartinės sąlygos ..."})
ans, path = step(c, "taip", "", "Validacijos klaida (po juodraščio)", **{"LLM Juodraštis": JD})
assert "Juodraštį parengiau ir išsaugojau" in ans and "28 str" in ans and "TECHNINĖ SPECIFIKACIJA" in ans and c.conv["juodrastis"].startswith("TECHNINĖ"), ans[:300]
print("H OK")
print("VISI SCENARIJAI OK")
