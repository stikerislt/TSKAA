# -*- coding: utf-8 -*-
"""Laida nr. 7: „word“ / „generuok“ be juodraščio, pokalbyje parašytas TS, kainodaros klausimas raidėmis,
kelios kiekių lentelės, PA_FLOW_URL pranešimas. Naudojimas: test_r7.py app_v2.yml"""
import json, sys
import yaml

d = yaml.safe_load(open(sys.argv[1], encoding="utf-8"))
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


spr, valyti, isk_jd, val = fn("Būsena ir sprendimas"), fn("Sutvarkyti atsakymą"), fn("Išskirti: juodrastis"), fn("Validate Spec JSON")
ENV = dict(mazos_pp="58000", mazos_darbai="145000", tarpt_pp="216000", tarpt_darbai="5404000")
PILNA = {"pirkimo_objektas": "programinės įrangos licencijų nuoma", "pirkimo_rusis": "paslaugos", "kainodara_tipas": "fiksuoto_ikainio",
         "pirkimo_verte_eur": "90000", "uzsakymo_modelis": "vienkartinis", "vykdymo_vieta_tipas": "nuotolinis",
         "rezultato_reikalavimai": "licencijos aktyvuotos esamoje paskyroje", "skaidymas_i_dalis": "taip"}
BE_KAIN = {k: v for k, v in PILNA.items() if k != "kainodara_tipas"}


def S(q, an="kita", st=None, jd="", atn=None):
    raw = json.dumps({"ketinimas": an, "atnaujinimai": atn or {}}, ensure_ascii=False)
    return spr(raw=raw, busena_json=json.dumps(PILNA if st is None else st, ensure_ascii=False), juodrastis_yra="taip" if jd else "ne",
               naujas_dokumentas=False, dokumentas="", juodrastis=jd, q=q, patvirtinta=False, search_done=True, paieskos="",
               failas_neperskaitytas=False, vartotojo_tekstai="", **ENV)


# ---------- 1. Word prašymai be juodraščio: visada juodraštis, ne pokalbis ----------
for q in ("generuok", "word", "Word", "word formatu", "į word", "noriu word failo", "duok wordą", "docx", "WORD dokumentą"):
    for an in ("kita", "informacija", "generuoti", "klausimas"):
        for st, kain in ((PILNA, False), (BE_KAIN, True)):
            r = S(q, an, st)
            check(r["veiksmas"] == "juodrastis", "„%s“ (%s, be kainodaros=%s) be juodraščio -> juodrastis, gauta %s" % (q, an, kain, r["veiksmas"]))
            check(bool(r["word_truksta"]) == kain, "„%s“: kainodaros klausimas tik kai jos nėra" % q)
            if kain:
                check(json.loads(r["busena_nauja"]).get("_klausta") == "kainodara_tipas", "„%s“: pažymėta, kad klausta kainodaros" % q)
# su juodraščiu – Word generavimas (anksčiau „word“ su analize „informacija“ perrašydavo juodraštį)
for q in ("word", "word formatu", "noriu word failo", "docx"):
    for an in ("kita", "informacija", "taisyti"):
        r = S(q, an, jd="TECHNINĖ SPECIFIKACIJA ...")
        check(r["veiksmas"] == "generuoti", "„%s“ (%s) su juodraščiu -> generuoti, gauta %s" % (q, an, r["veiksmas"]))
# ne komandos: klausimas, neigimas, ilgas sakinys apie formatą
for q, an, lauk in [("ar galima word?", "klausimas", "pokalbis"), ("ne word, dar palauk", "kita", "pokalbis"),
                    ("Rezultatai pateikiami Word formatu ir santrauka PPT formatu.", "informacija", "taisyti")]:
    r = S(q, an, jd="TECHNINĖ SPECIFIKACIJA ...")
    check(r["veiksmas"] == lauk, "„%s“ -> %s, gauta %s" % (q, lauk, r["veiksmas"]))
# atsakymai ir faktai, kuriuose tik paminėtas Word (ne komanda): su juodraščiu – taisymas, be jo – pokalbis, ne Word ir ne juodraštis
for q in ("Word ir PDF", "ataskaita Word formatu", "word, excel", "pdf ir word", "rezultatai word formatu", "be word, tik pdf",
          "ataskaitą pateikti docx", "doc ir pdf", "4.9.4 punkte vietoj Word – PDF"):
    r = S(q, "taisyti", jd="TECHNINĖ SPECIFIKACIJA ...")
    check(r["veiksmas"] == "taisyti", "„%s“ su juodraščiu -> taisyti (faktas, ne komanda), gauta %s" % (q, r["veiksmas"]))
    r = S(q, "informacija", BE_KAIN, atn={"rezultato_reikalavimai": q})
    check(r["veiksmas"] == "pokalbis" and r["ketinimas"] == "informacija", "„%s“ be juodraščio -> pokalbis, gauta %s" % (q, r["veiksmas"]))
# nežinoma, ką perka – pokalbis (paklausti)
r = S("word", "generuoti", {})
check(r["veiksmas"] == "pokalbis" and "ką perka" in r["pastabos"], "Word be pirkimo objekto -> pokalbis su pastaba")

# ---------- 2. „rašyk / parenk juodraštį“ atpažįstama kodu ----------
for q in ("rašyk juodraštį", "parenk juodrašti", "paruosk TS", "parašyk specifikaciją", "rasyk juodrasti prasau", "parenkite juodraštį",
          "parašyk juodraštį iš to ką turi", "parenk TS dabar", "paruošk techninę specifikaciją", "rašyk juodraštį iš turimos informacijos"):
    r = S(q, "kita", BE_KAIN)
    check(r["ketinimas"] == "rasyti_juodrasti" and r["veiksmas"] == "juodrastis", "„%s“ -> juodrastis, gauta %s/%s" % (q, r["ketinimas"], r["veiksmas"]))
for q in ("juodraštis atrodo gerai", "ar galite parašyti juodraštį?", "nerašyk dar juodraščio",
          # užduoties aprašymas pokalbio pradžioje arba pataisymas – ne komanda „rašyk juodraštį“
          "Parašyk TS biuro kėdėms", "Paruošk specifikaciją kavos aparatui", "sukurk techninę specifikaciją renginiui",
          "Parenk juodraštį valymo paslaugoms", "pateik TS pavyzdį", "padaryk juodraštį trumpesnį"):
    r = S(q, "kita", BE_KAIN)
    check(r["ketinimas"] != "rasyti_juodrasti", "„%s“ nėra komanda (gauta %s)" % (q, r["ketinimas"]))
# pirmoji žinutė „Parašyk TS biuro kėdėms“: pradedami klausimai, juodraštis iš karto nerašomas
r = S("Parašyk TS biuro kėdėms", "informacija", {}, atn={"pirkimo_objektas": "biuro kėdės", "pirkimo_rusis": "prekes"})
check(r["veiksmas"] == "pokalbis" and "kainodaros būdas" in r["truksta_zmogui"], "pirma žinutė su užduotimi -> pokalbis (klausimai), gauta " + r["veiksmas"])

# ---------- 3. Atsakymas raide į kainodaros klausimą ----------
st = dict(BE_KAIN, _klausta="kainodara_tipas")
for q, kt in (("a", "fiksuoto_ikainio"), ("b.", "fiksuotos_kainos"), (" C ", "kintamo_ikainio"), ("d)", "islaidu_atlyginimo")):
    r = S(q, "kita", st, jd="TECHNINĖ SPECIFIKACIJA ...", atn={"vykdymo_vieta_tipas": "adresas"})
    b = json.loads(r["busena_nauja"])
    check(b.get("kainodara_tipas") == kt and r["veiksmas"] == "taisyti" and "Kainodaros būdas" in r["taisymo_nurodymas"]
          and b.get("vykdymo_vieta_tipas") == "nuotolinis" and not r["word_truksta"] and "_klausta" not in b,
          "kainodaros raidė „%s“ -> %s, taisyti, kiti laukai nepaliesti: %s %s" % (q, kt, b.get("kainodara_tipas"), r["veiksmas"]))
r = S("a", "kita", BE_KAIN, jd="TECHNINĖ SPECIFIKACIJA ...")
check("kainodara_tipas" not in json.loads(r["busena_nauja"]), "raidė be užduoto klausimo kainodaros nenustato")

# ---------- 4. Pranešto atvejo eiga (licencijos, 12 dalių) ----------
b0 = {"pirkimo_objektas": "programinės įrangos licencijų nuoma, 12 dalių", "pirkimo_rusis": "paslaugos", "uzsakymo_modelis": "vienkartinis",
      "vykdymo_vieta_tipas": "nuotolinis", "rezultato_reikalavimai": "licencijos aktyvuotos", "skaidymas_i_dalis": "taip"}
r1 = S("90 000 eur be PVM.", "informacija", b0, atn={"pirkimo_verte_eur": "90000"})
r2 = S("c\n3\na", "informacija", json.loads(r1["busena_nauja"]), atn={"sutarties_trukme": "36 mėn."})
check(r2["veiksmas"] == "pokalbis" and "kainodaros būdas" in r2["truksta_zmogui"], "trūksta kainodaros – pokalbis, žinoma, ko trūksta")
r3 = S("generuok", "generuoti", json.loads(r2["busena_nauja"]))
check(r3["veiksmas"] == "juodrastis" and r3["word_truksta"].startswith("Word failui dar reikia kainodaros"), "„generuok“ -> juodraštis + kainodaros klausimas")
check(r3["jd_ivadas"].startswith("ℹ️ Word failas kuriamas iš juodraščio") and "**generuok**" in r3["jd_ivadas"], "paaiškinama, kodėl vietoje Word rodomas juodraštis")
check(S("word", "kita", PILNA)["jd_ivadas"] and not S("rašyk juodraštį", "kita", PILNA)["jd_ivadas"]
      and not S("word", "kita", PILNA, jd="JD")["jd_ivadas"] and not S("pakeisk 5.1 punktą", "taisyti", PILNA, jd="JD")["jd_ivadas"],
      "paaiškinimas tik kai prašyta Word, o juodraščio nebuvo")
x = isk_jd(tekstas="<<<DOKUMENTAS>>>\nTECHNINĖ SPECIFIKACIJA\n1. SĄVOKOS\n1.1. Užsakovas – VšĮ Go Vilnius.", senas="", q="generuok",
           word_truksta=r3["word_truksta"], ivadas=r3["jd_ivadas"])
check(x["rodyti"].startswith("ℹ️ Word failas kuriamas iš juodraščio") and x["rodyti"].index("TECHNINĖ") > x["rodyti"].index("ℹ️")
      and not x["juodrastis"].startswith("ℹ️"), "paaiškinimas atsakymo pradžioje, į išsaugotą juodraštį nepatenka")
check(x["juodrastis"].startswith("TECHNINĖ") and "a. Fiksuoti įkainiai" in x["rodyti"] and "d. Išlaidų atlyginimas" in x["rodyti"]
      and "**tvirtinu**" not in x["rodyti"] and "**generuok**" in x["rodyti"], "juodraščio pabaigoje – kainodaros klausimas raidėmis")
r4 = S("a", "kita", json.loads(r3["busena_nauja"]), jd=x["juodrastis"])
check(json.loads(r4["busena_nauja"]).get("kainodara_tipas") == "fiksuoto_ikainio" and r4["veiksmas"] == "taisyti", "„a“ -> fiksuoti įkainiai")
r5 = S("word", "informacija", json.loads(r4["busena_nauja"]), jd=x["juodrastis"])
check(r5["veiksmas"] == "generuoti" and not r5["word_truksta"], "„word“ -> Word generavimas")
x2 = isk_jd(tekstas="TECHNINĖ SPECIFIKACIJA\n1. SĄVOKOS", senas="", q="", word_truksta="")
check("**tvirtinu**" in x2["rodyti"] and "kainodaros būdo" not in x2["rodyti"], "įprasta pabaiga, kai kainodara žinoma")

# ---------- 5. Pokalbio filtras ----------
TS = ("TECHNINĖ SPECIFIKACIJA\n\n1. Sąvokos ir sutrumpinimai\nUžsakovas – VšĮ Go Vilnius.\n\n2. Pirkimo objektas\n" + "Licencijų nuoma. " * 60 +
      "\n\n3. Pirkimo objekto apimtys\n| Produktas | Kiekis |\n|---|---|\n| Figma | 5 |\n\n4. Sutartinių įsipareigojimų vykdymo vieta\nNuotoliniu būdu.\n\n"
      "5. Reikalavimai pirkimo objektui\n" + "Tiekėjas turi pateikti licencijas. " * 40 + "\n\n6. Pristatymo tvarka ir terminai\nPer 3 d. d.\n\n"
      "Jei norite Word formato, pakanka parašyti: „Word“.")
v = valyti(tekstas=TS, priminti="ne", leisti="taip", turi_jd="ne", truksta="kainodaros būdas")
check(v["tekstas"].startswith("Techninės specifikacijos tekstą rengiu kaip juodraštį") and "rašyk juodraštį" in v["tekstas"], "pokalbyje parašytas TS pakeičiamas paaiškinimu")
v = valyti(tekstas="Parengta. Žemiau pateikiu tekstą.\n\n" + TS, priminti="ne", leisti="taip", turi_jd="ne", truksta="")
check(v["tekstas"].startswith("Techninės specifikacijos tekstą"), "TS po įžangos sakinio taip pat atpažįstamas")
v = valyti(tekstas=TS, priminti="ne", leisti="taip", turi_jd="taip", truksta="")
check(v["tekstas"].startswith("TECHNINĖ SPECIFIKACIJA"), "kai juodraštis yra, jo rodymas pokalbyje neliečiamas")
KL = ("Supratau: numatoma pirkimo vertė – 90 000 Eur be PVM.\n\nKad galėčiau suformuoti tikslų tekstą, dar reikia 3 dalykų:\n\n"
      "1. Koks licencijų nuomos laikotarpis?\na. 12 mėn.\nb. 24 mėn.\nc. 36 mėn.\n\n2. Koks pristatymo terminas nuo sutarties įsigaliojimo?\n"
      "Pvz.: 1, 3, 5 ar 10 darbo dienų.\n\n3. Kokias kiekio keitimo ribas numatyti sutarties vykdymo metu?\na. ±10 %\nb. ±20 %\n" + "Paaiškinimas. " * 150)
v = valyti(tekstas=KL, priminti="taip", leisti="ne", turi_jd="ne", truksta="kainodaros būdas")
check(v["tekstas"].startswith("Supratau: numatoma") and "Koks pristatymo terminas" in v["tekstas"], "ilgi klausimai nelaikomi TS tekstu")
check("Dar nežinoma: kainodaros būdas." in v["tekstas"] and v["tekstas"].endswith("pažymėsiu ⚠️."), "priminime nurodoma, ko trūksta")
# sakiniai su „generuok“ / „Word“ nešalinami (be juodraščio šios komandos parengia juodraštį); atsakymai į klausimus lieka sveiki
v = valyti(tekstas="Supratau: laikotarpis 36 mėn.\n\nGalite rašyti „generuok“.", priminti="ne", leisti="taip", turi_jd="ne", truksta="kainodaros būdas")
check(v["tekstas"].startswith("Supratau: laikotarpis 36 mėn.\n\nGalite rašyti „generuok“.\n\nDar nežinoma: kainodaros būdas."),
      "atsakymas be klausimo – kodas nurodo, ko trūksta ir ką rašyti: " + v["tekstas"])
v = valyti(tekstas="Koks kainodaros būdas?", priminti="ne", leisti="taip", turi_jd="ne", truksta="kainodaros būdas")
check(v["tekstas"] == "Koks kainodaros būdas?", "kai modelis klausia pats – nieko nepridedama")
for leisti in ("taip", "ne"):
    ats = "Pirmiausia parengsiu juodraštį. Kai jis bus parengtas, parašykite „generuok“ – gausite Word failo nuorodą."
    v = valyti(tekstas=ats, priminti="ne", leisti=leisti, turi_jd="ne", truksta="")
    check(v["tekstas"] == ats, "atsakymas į „kaip gauti Word?“ nesugadinamas (leisti=%s): %s" % (leisti, v["tekstas"]))
# kontrolinis sąrašas be klaustukų ir įkelto dokumento santrauka – ne TS tekstas
SAR = ("Supratau: perkate renginio organizavimo paslaugas.\n\nParašykite, ką tiksliai turi gauti Užsakovas:\n\n"
       "1. Pirkimo objekto apimtis ir kiekiai\n   Pvz.: kiek renginių.\n2. Reikalavimai dalyviams ir pranešėjams\n   Pvz.: kas kviečia.\n"
       "3. Vykdymo vieta ir techninis aprūpinimas\n   Pvz.: kas parenka salę.\n4. Terminai ir etapai\n   Pvz.: iki kada.\n"
       "5. Kokybės reikalavimai ir trūkumų šalinimas\n6. Apmokėjimo sąlygos\n\n" + "Paaiškinimas apie kainodaros variantus ir vertės skaičiavimą. " * 45)
v = valyti(tekstas=SAR, priminti="ne", leisti="ne", turi_jd="ne", truksta="")
check(v["tekstas"].startswith("Supratau: perkate") and "6. Apmokėjimo sąlygos" in v["tekstas"], "kontrolinis sąrašas nelaikomas TS tekstu")
DOK = "Jūsų pavyzdyje nurodyta:\n\nTechninė specifikacija\n\n" + "- Reikalavimas apie dalyvius ir vietą. " * 80
v = valyti(tekstas=DOK, priminti="ne", leisti="taip", turi_jd="ne", truksta="")
check(v["tekstas"].startswith("Jūsų pavyzdyje"), "įkelto dokumento santrauka nelaikoma TS tekstu")
v = valyti(tekstas="Pakeitimas įrašytas. Word failui parašykite „generuok“.", priminti="ne", leisti="taip", turi_jd="taip", truksta="")
check("„generuok“" in v["tekstas"], "su juodraščiu nuoroda į „generuok“ paliekama")
v = valyti(tekstas="Rezultatai pateikiami Word formatu – tai įrašysiu į 4 skyrių.", priminti="ne", leisti="taip", turi_jd="ne", truksta="")
check("Word formatu" in v["tekstas"], "paminėtas Word formatas (ne komanda) nepašalinamas")

# ---------- 6. Validate: kelios kiekių lentelės, papildomi stulpeliai, kainodaros klaida ----------
JD = """TECHNINĖ SPECIFIKACIJA
Licencijų nuoma

1. SĄVOKOS IR SUTRUMPINIMAI
1.1. Užsakovas – VšĮ Go Vilnius.
1.4. Pirkimo objektas – programinės įrangos licencijų nuoma (toliau – Paslaugos).

2. PIRKIMO OBJEKTO SKAIDYMAS Į DALIS
2.1. Pirkimo objektas skaidomas į 2 dalis: 1 dalis – Adobe; 2 dalis – ESET.

3. PIRKIMO OBJEKTAS IR KIEKIAI
3.1. Pirkimo objektą sudaro:
1 dalis. Adobe:
| Produktas | Leidimas / planas | Kiekis | Vienetas | Nuomos laikotarpis |
|---|---|---|---|---|
| Adobe Photoshop CC | Teams | 3 | vartotojas | 36 mėn. |
| Adobe Acrobat Pro | [ĮRAŠYTI] | 10 | vartotojas | 36 mėn. |
2 dalis. ESET:
| Produktas | Leidimas / planas | Kiekis | Vienetas | Nuomos laikotarpis |
|---|---|---|---|---|
| ESET Secure Business Cloud | | 40 | įrenginys | 36 mėn. |
Įkainių lentelė (pildo Tiekėjas):
| Pozicija | Vieneto kaina, Eur be PVM |
|---|---|
| Photoshop | |
Kainodara: Tiekėjas nurodo vieneto kainą per mėnesį.

4. PIRKIMO OBJEKTO APRAŠYMAS
4.1. Pirkimo tikslas – licencijų tęstinumas.

5. VYKDYMO VIETA
5.1. Nuotoliniu būdu.

6. VYKDYMO TVARKA IR TERMINAI
6.1. Sutarties galiojimo laikotarpis:
6.1.1. Sutartis įsigalioja nuo jos pasirašymo dienos ir galioja 36 (trisdešimt šešis) mėnesius. Sutartis nepratęsiama.
"""
rv = val(juodrastis=JD, busena=json.dumps(PILNA, ensure_ascii=False))
j = json.loads(rv["json_final"])
pav = [p["prek_pavadinimas"] for p in j["prekiu_eilutes"]]
check(pav == ["1 dalis. Adobe", "Adobe Photoshop CC (Leidimas / planas: Teams; Nuomos laikotarpis: 36 mėn.)",
              "Adobe Acrobat Pro (Leidimas / planas: [ĮRAŠYTI]; Nuomos laikotarpis: 36 mėn.)", "2 dalis. ESET",
              "ESET Secure Business Cloud (Nuomos laikotarpis: 36 mėn.)"], "visos dalių lentelės ir stulpeliai Word lentelėje: %s" % pav)
check([p["prek_eil"] for p in j["prekiu_eilutes"]] == [" ", "1.", "2.", " ", "3."] and j["prekiu_eilutes"][4]["prek_kiekis"] == "40",
      "eilučių numeracija be grupių eilučių")
check("– Photoshop" in j["kainodara_blokas"] and "Tiekėjas nurodo vieneto kainą" in j["kainodara_blokas"], "įkainių lentelė lieka kainodaros bloke")
rv = val(juodrastis=JD, busena=json.dumps(BE_KAIN, ensure_ascii=False))
check(not rv["valid"] and "a. Fiksuoti įkainiai" in rv["errors"], "be kainodaros – klaida su raidėmis")
rv = val(juodrastis=JD, busena=json.dumps(PILNA, ensure_ascii=False))
check("liko 1 nepatikslinta" in rv["pastabos"] and "[ĮRAŠYTI]" in rv["pastabos"], "[ĮRAŠYTI] vietos (ir lentelėje) suskaičiuojamos: " + rv["pastabos"])

# ---------- 7. Parse URL: tuščias PA_FLOW_URL ----------
ns = {}
exec(N["Parse URL + Reset"]["code"], ns)
r = ns["main"](http_body="", status_code=0, pa_flow_url="")
check("PA_FLOW_URL" in r["user_message"] and "neatsakė laiku" not in r["user_message"], "tuščias PA_FLOW_URL -> aiškus pranešimas: " + r["user_message"][:120])
r = ns["main"](http_body="", status_code=0, pa_flow_url="https://pa.invalid/x")
check("neatsakė laiku" in r["user_message"] and "PA_FLOW_URL" not in r["user_message"], "kai adresas yra – pranešimas apie neatsakiusį srautą")

for f in fails:
    print("FAIL:", f)
print("R7 OK checks:", ok, "FAILS:", len(fails))
sys.exit(1 if fails else 0)
