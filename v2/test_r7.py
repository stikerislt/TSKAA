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


# ---------- 1. Word prašymai: visada baigiasi Word failu tame pačiame žingsnyje (arba kodo klausimu apie kainodarą) ----------
for q in ("generuok", "word", "Word", "word formatu", "į word", "noriu word failo", "duok wordą", "docx", "WORD dokumentą"):
    for an in ("kita", "informacija", "generuoti", "klausimas"):
        r = S(q, an, PILNA)
        check(r["veiksmas"] == "juodrastis" and r["testi_word"] == "taip" and not r["jd_ivadas"] and not r["word_truksta"],
              "„%s“ (%s) be juodraščio -> juodraštis ir Word iš karto, gauta %s/%s" % (q, an, r["veiksmas"], r["testi_word"]))
        for jd in ("", "TECHNINĖ SPECIFIKACIJA ..."):
            r = S(q, an, BE_KAIN, jd=jd)
            b = json.loads(r["busena_nauja"])
            check(r["veiksmas"] == "klausti" and r["kodo_atsakymas"].startswith("Word failui dar reikia kainodaros būdo")
                  and "d. Išlaidų atlyginimas" in r["kodo_atsakymas"] and b.get("_klausta") == "kainodara_tipas" and b.get("_nori_word") is True
                  and r["testi_word"] == "ne", "„%s“ (%s, juodraštis=%s) be kainodaros -> kodo klausimas raidėmis, gauta %s" % (q, an, bool(jd), r["veiksmas"]))
# su juodraščiu – Word generavimas (anksčiau „word“ su analize „informacija“ perrašydavo juodraštį)
for q in ("word", "word formatu", "noriu word failo", "docx"):
    for an in ("kita", "informacija", "taisyti"):
        r = S(q, an, jd="TECHNINĖ SPECIFIKACIJA ...")
        check(r["veiksmas"] == "generuoti" and r["testi_word"] == "ne", "„%s“ (%s) su juodraščiu -> generuoti, gauta %s" % (q, an, r["veiksmas"]))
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
# įkelta ankstesnė TS atnaujinimui: pirmiausia siūlomi pakeitimai, su paaiškinimu
r = spr(raw='{"ketinimas":"kita"}', busena_json=json.dumps(dict(PILNA, dokumento_rezimas="atnaujinti"), ensure_ascii=False), juodrastis_yra="ne",
        naujas_dokumentas=False, dokumentas="SENA TS", juodrastis="", q="generuok", patvirtinta=False, search_done=True, paieskos="",
        failas_neperskaitytas=False, vartotojo_tekstai="", **ENV)
check(r["veiksmas"] == "atnaujinti" and r["jd_ivadas"].startswith("ℹ️ Word failą generuosiu iš atnaujintos") and r["testi_word"] == "ne",
      "„generuok“ su atnaujinama TS -> pakeitimų peržiūra su paaiškinimu")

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

# ---------- 4. Pranešto atvejo eiga (licencijos, 12 dalių): „generuok“ nebegrąžina teksto ----------
b0 = {"pirkimo_objektas": "programinės įrangos licencijų nuoma, 12 dalių", "pirkimo_rusis": "paslaugos", "uzsakymo_modelis": "vienkartinis",
      "vykdymo_vieta_tipas": "nuotolinis", "rezultato_reikalavimai": "licencijos aktyvuotos", "skaidymas_i_dalis": "taip"}
r1 = S("90 000 eur be PVM.", "informacija", b0, atn={"pirkimo_verte_eur": "90000"})
r2 = S("c\n3\na", "informacija", json.loads(r1["busena_nauja"]), atn={"sutarties_trukme": "36 mėn."})
check(r2["veiksmas"] == "pokalbis" and "kainodaros būdas" in r2["truksta_zmogui"] and not r2["word_klausimas"], "trūksta kainodaros – pokalbis, žinoma, ko trūksta")
r3 = S("generuok", "generuoti", json.loads(r2["busena_nauja"]))
check(r3["veiksmas"] == "klausti" and "a. Fiksuoti įkainiai" in r3["kodo_atsakymas"], "„generuok“ be kainodaros -> kodo klausimas, ne pokalbio tekstas")
r4 = S("a", "kita", json.loads(r3["busena_nauja"]))
b4 = json.loads(r4["busena_nauja"])
check(b4.get("kainodara_tipas") == "fiksuoto_ikainio" and r4["veiksmas"] == "juodrastis" and r4["testi_word"] == "taip" and "_nori_word" not in b4,
      "„a“ -> juodraštis ir Word tame pačiame žingsnyje, gauta %s/%s" % (r4["veiksmas"], r4["testi_word"]))
r4b = S("fiksuoti įkainiai", "informacija", json.loads(r3["busena_nauja"]), atn={"kainodara_tipas": "fiksuoto_ikainio"})
check(r4b["veiksmas"] == "juodrastis" and r4b["testi_word"] == "taip", "atsakymas žodžiais (per analizę) -> taip pat Word")
r4c = S("o kas yra fiksuotas įkainis?", "klausimas", json.loads(r3["busena_nauja"]))
check(r4c["veiksmas"] == "pokalbis" and r4c["testi_word"] == "ne", "klausimas vietoje atsakymo -> pokalbis")
r5 = S("word", "informacija", b4, jd="TECHNINĖ SPECIFIKACIJA ...")
check(r5["veiksmas"] == "generuoti" and not r5["word_truksta"], "vėliau „word“ su juodraščiu -> Word generavimas")
# juodraštis pokalbyje be kainodaros („rašyk juodraštį“): pabaigoje kainodaros klausimas, atsakymas raide pataiso juodraštį
r6 = S("rašyk juodraštį", "kita", json.loads(r2["busena_nauja"]))
check(r6["veiksmas"] == "juodrastis" and r6["testi_word"] == "ne" and r6["word_truksta"].startswith("Word failui dar reikia kainodaros"),
      "„rašyk juodraštį“ -> juodraštis pokalbyje + kainodaros klausimas")
x = isk_jd(tekstas="<<<DOKUMENTAS>>>\nTECHNINĖ SPECIFIKACIJA\n1. SĄVOKOS\n1.1. Užsakovas – VšĮ Go Vilnius.", senas="", q="rašyk juodraštį",
           word_truksta=r6["word_truksta"], ivadas="")
check(x["juodrastis"].startswith("TECHNINĖ") and "a. Fiksuoti įkainiai" in x["rodyti"] and "d. Išlaidų atlyginimas" in x["rodyti"]
      and "**tvirtinu**" not in x["rodyti"] and "**generuok**" in x["rodyti"], "juodraščio pabaigoje – kainodaros klausimas raidėmis")
r7 = S("a", "kita", json.loads(r6["busena_nauja"]), jd=x["juodrastis"])
check(json.loads(r7["busena_nauja"]).get("kainodara_tipas") == "fiksuoto_ikainio" and r7["veiksmas"] == "taisyti", "„a“ po juodraščio -> pataisomas juodraštis")
x2 = isk_jd(tekstas="TECHNINĖ SPECIFIKACIJA\n1. SĄVOKOS", senas="", q="", word_truksta="", ivadas="ℹ️ Paaiškinimas.")
check("**tvirtinu**" in x2["rodyti"] and "kainodaros būdo" not in x2["rodyti"] and x2["rodyti"].startswith("ℹ️ Paaiškinimas.")
      and not x2["juodrastis"].startswith("ℹ️"), "įprasta pabaiga; įvadas rodomas, bet į juodraštį nepatenka")

# ---------- 4a. Kai informacijos pakanka: kodas klausia, ar juodraštį pateikti Word formatu ----------
k1 = S("PPTX ir PDF formatu", "informacija", {k: v for k, v in PILNA.items() if k != "rezultato_reikalavimai"}, atn={"rezultato_reikalavimai": "PPTX ir PDF"})
bk = json.loads(k1["busena_nauja"])
check(k1["veiksmas"] == "pokalbis" and k1["siulyti_numatytuosius"] == "taip" and k1["word_klausimas"].startswith("**Informacijos turiu pakankamai.**")
      and "„taip, bet trukmė" in k1["word_klausimas"] and bk.get("_klausta") == "word", "informacijos pakanka -> standartinės sąlygos + Word klausimas")
for q, an, veiksmas, testi in [("taip", "kita", "juodrastis", "taip"), ("Taip.", "informacija", "juodrastis", "taip"), ("tinka", "patvirtinti", "juodrastis", "taip"),
                               ("gerai", "kita", "juodrastis", "taip"), ("tvirtinu", "patvirtinti", "juodrastis", "taip"), ("noriu", "kita", "juodrastis", "taip"),
                               ("taip, bet trukmė 24 mėn.", "informacija", "juodrastis", "taip"), ("word", "kita", "juodrastis", "taip"),
                               ("ne", "kita", "juodrastis", "ne"), ("ne, parodyk čia", "kita", "juodrastis", "ne"), ("čia", "kita", "juodrastis", "ne"),
                               ("rašyk juodraštį", "kita", "juodrastis", "ne"),
                               ("noriu pakeisti trukmę į 24 mėn.", "informacija", "pokalbis", "ne"), ("gerai, o kiek tai kainuos?", "klausimas", "pokalbis", "ne"),
                               ("ne, dar noriu papildyti reikalavimus dėl ataskaitos formato", "informacija", "pokalbis", "ne"),
                               ("avansas 20 proc.", "informacija", "pokalbis", "ne")]:
    r = S(q, an, bk)
    check(r["veiksmas"] == veiksmas and r["testi_word"] == testi, "po Word klausimo „%s“ -> %s/%s, gauta %s/%s" % (q, veiksmas, testi, r["veiksmas"], r["testi_word"]))
    if veiksmas == "pokalbis":
        check(r["word_klausimas"].startswith("**Informacijos turiu pakankamai.**") and "„taip, bet trukmė" not in r["word_klausimas"]
              and json.loads(r["busena_nauja"]).get("_klausta") == "word", "„%s“: klausimas pakartojamas, juodraštis savaime nerašomas" % q)
r = S("taip", "kita", {k: v for k, v in bk.items() if k != "_klausta"})
check(r["veiksmas"] == "pokalbis" and r["word_klausimas"], "„taip“ be užduoto klausimo nėra komanda")
r = S("taip", "kita", dict(BE_KAIN, _klausta="word"))
check(r["veiksmas"] == "klausti", "„taip“, bet nėra kainodaros -> pirma kodo klausimas")
check(not S("kas yra fiksuotas įkainis?", "klausimas", PILNA, jd="JD")["word_klausimas"] and not S("x", "informacija", BE_KAIN)["word_klausimas"],
      "Word klausimo nėra, kai juodraštis jau yra arba dar trūksta informacijos")
# „rodyk juodraštį“ – išsaugotas juodraštis parodomas kodu
for q in ("rodyk juodraštį", "parodyk TS", "rodyk juodrasti cia", "pateik juodraštį", "rašyk juodraštį", "parodyk visą juodraštį"):
    r = S(q, "kita", PILNA, jd="TECHNINĖ SPECIFIKACIJA ...")
    check(r["veiksmas"] == "rodyti" and r["juodrastis_out"].startswith("TECHNINĖ"), "„%s“ su juodraščiu -> rodyti, gauta %s" % (q, r["veiksmas"]))
r = S("rodyk juodraštį", "kita", BE_KAIN)
check(r["veiksmas"] == "juodrastis" and r["testi_word"] == "ne", "„rodyk juodraštį“ be juodraščio -> parengiamas pokalbyje")
r = S("parodyk 5 skyrių", "klausimas", PILNA, jd="JD")
check(r["veiksmas"] == "pokalbis", "„parodyk 5 skyrių“ – ne visa komanda, atsako pokalbio modelis")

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

# Word klausimas pridedamas kodu po pokalbio atsakymo
WK = "**Informacijos turiu pakankamai.** Ar norite pirminį juodraštį gauti Word formatu?"
v = valyti(tekstas="Siūlomos standartinės sąlygos (patvirtinkite arba pakeiskite):\n1) …", priminti="ne", leisti="taip", turi_jd="ne", truksta="", word_klausimas=WK)
check(v["tekstas"].startswith("Siūlomos standartinės") and v["tekstas"].endswith("---\n" + WK), "Word klausimas atsakymo pabaigoje")
v = valyti(tekstas=TS, priminti="ne", leisti="taip", turi_jd="ne", truksta="", word_klausimas=WK)
check(v["tekstas"].startswith("Techninės specifikacijos tekstą rengiu kaip juodraštį") and v["tekstas"].endswith(WK) and "1. Sąvokos" not in v["tekstas"],
      "TS tekstas pokalbyje + Word klausimas: tekstas pakeičiamas, klausimas lieka")
v = valyti(tekstas="Atsakymas.", priminti="ne", leisti="taip", turi_jd="taip", truksta="", word_klausimas="")
check(v["tekstas"] == "Atsakymas.", "be Word klausimo nieko nepridedama")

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
