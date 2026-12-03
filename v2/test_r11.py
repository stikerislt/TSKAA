# -*- coding: utf-8 -*-
"""Laida nr. 11 (2026-12-03): kabutės prie pavadinimų, automatinės numeracijos patikra ir pranešimai, kelių grupių reikalavimų
lentelė, nuorodos į lentelės punktą ir numerių intervalus, įkainių šablono ir įsipareigojimo prieštaravimas, promptų taisyklės.
Naudojimas: test_r11.py app_v2.yml <šablonų aplankas> <PA flow definition.json>"""
import json, os, random, re, subprocess, sys, tempfile, zipfile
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


def ns_of(t):
    ns = {}
    exec(N[t]["code"], ns)
    return ns


VAL, ISK, ISK_T, PARSE = ns_of("Validate Spec JSON"), ns_of("Išskirti: juodrastis"), ns_of("Išskirti: taisyti"), ns_of("Parse URL + Reset")
BUS = {"pirkimo_objektas": "nešiojamieji kompiuteriai", "pirkimo_rusis": "prekes", "kainodara_tipas": "fiksuoto_ikainio",
       "pirkimo_verte_eur": "20000", "uzsakymo_modelis": "vienkartinis", "vykdymo_vieta_tipas": "adresas", "skaidymas_i_dalis": "ne",
       "_pirkimo_budas": "mazos_vertes"}


def V(jd, **kw):
    r = VAL["main"](juodrastis=jd, busena=json.dumps(dict(BUS, **kw), ensure_ascii=False))
    return r, json.loads(r["json_final"])


# ---------- 1. Kabutės: tikslus Viešųjų pirkimų vadovo pataisytas tekstas (2026-12-02 „Priedas Nr. 1“) ----------
VP = [
    ("macOS arba lygiavertė. Lygiaverte laikoma sistema, kuri leidžia įrenginį registruoti ir valdyti Užsakovo Microsoft Intune aplinkoje, "
     "taikyti atitikties ir konfigūravimo politikas, centralizuotai diegti programas, šifruoti diską naudojant FileVault arba lygiavertį "
     "sprendimą ir naudoti Užsakovo Microsoft Office 365 bei FortiClient VPN programas.",
     "„macOS“ arba lygiavertė. Lygiaverte laikoma sistema, kuri leidžia įrenginį registruoti ir valdyti Užsakovo „Microsoft Intune“ aplinkoje, "
     "taikyti atitikties ir konfigūravimo politikas, centralizuotai diegti programas, šifruoti diską naudojant „FileVault“ arba lygiavertį "
     "sprendimą ir naudoti Užsakovo „Microsoft Office 365“ bei „FortiClient VPN“ programas."),
    ("Windows 11 Pro arba lygiavertė. Lygiavertė sistema turi užtikrinti įrenginio prijungimą prie Užsakovo Microsoft Entra ID, registravimą "
     "ir valdymą per Microsoft Intune, viso disko šifravimą naudojant BitLocker arba lygiavertį sprendimą ir suderinamumą su Užsakovo "
     "Microsoft Office 365 bei FortiClient VPN programomis.",
     "„Windows 11 Pro“ arba lygiavertė. Lygiavertė sistema turi užtikrinti įrenginio prijungimą prie Užsakovo „Microsoft Entra ID“, registravimą "
     "ir valdymą per „Microsoft Intune“, viso disko šifravimą naudojant „BitLocker“ arba lygiavertį sprendimą ir suderinamumą su Užsakovo "
     "„Microsoft Office 365“ bei „FortiClient VPN“ programomis."),
    ("Etaloninis procesorius – Apple M5. Siūlomas procesorius laikomas lygiaverčiu, jeigu jo Geekbench 6 CPU testo vieno branduolio "
     "(Single-Core) ir kelių branduolių (Multi-Core) rezultatai nėra mažesni. Naudojama ta pati Geekbench 6 versija.",
     "Etaloninis procesorius – „Apple M5“. Siūlomas procesorius laikomas lygiaverčiu, jeigu jo „Geekbench 6 CPU“ testo vieno branduolio "
     "(„Single-Core“) ir kelių branduolių („Multi-Core“) rezultatai nėra mažesni. Naudojama ta pati „Geekbench 6“ versija."),
    ("Etaloninis procesorius – Intel Core Ultra 5 225U.", "Etaloninis procesorius – „Intel Core Ultra 5 225U“."),
    # tai, ko VP vadovas kabutėmis nežymėjo, lieka be kabučių
    ("Kompiuteris turi turėti belaidį tinklo ryšį ir Bluetooth arba lygiavertį ryšį. USB C tipo lizdas pagal IEC 62680-1-3:2018, "
     "LST EN 61960-3:2017. Sąskaitos per SABIS. Baterijos būklė (angl. State of Health, SOH).", None),
    ("Užsakovas – VšĮ Go Vilnius. Sutartis įsigalioja. 14\" ekranas arba 15\" ekranas. Komisijos reglamento (ES) Nr. 617/2013.", None),
]
KITI = [
    ("Licencijos: Microsoft 365, ClickUp, Adobe Creative Cloud, Doclogix, Cloudflare; ~54 darbuotojai.",
     "Licencijos: „Microsoft 365“, „ClickUp“, „Adobe Creative Cloud“, „Doclogix“, „Cloudflare“; ~54 darbuotojai."),
    ("| 1 | Adobe Creative Cloud All Apps licencija | 3 | vnt. |", "| 1 | „Adobe Creative Cloud All Apps“ licencija | 3 | vnt. |"),
    ("Adobe Creative Cloud 12 mėn. laikotarpiui; Windows 11 Pro 64 bit; Apple M5 16GB; Canva Pro (5 naudotojai)",
     "„Adobe Creative Cloud“ 12 mėn. laikotarpiui; „Windows 11 Pro“ 64 bit; „Apple M5“ 16GB; „Canva Pro“ (5 naudotojai)"),
    ("Windows/macOS nešiojamieji per Microsoft Intune Company Portal; rašykite info@microsoft.com arba https://www.Microsoft.com/Windows",
     "„Windows“/„macOS“ nešiojamieji per „Microsoft Intune Company Portal“; rašykite info@microsoft.com arba https://www.Microsoft.com/Windows"),
    ("Jau „Microsoft Intune“ ir „Windows 11 Pro” bei \"Adobe Acrobat Pro\" ir “Zoom Workplace”.",
     "Jau „Microsoft Intune“ ir „Windows 11 Pro“ bei „Adobe Acrobat Pro“ ir „Zoom Workplace“."),
    ("**Microsoft Intune** valdymas; Power BI ataskaitos; Adobe Sutartis nutraukiama; Windows Prekes pristato Tiekėjas",
     "**„Microsoft Intune“** valdymas; „Power BI“ ataskaitos; „Adobe“ Sutartis nutraukiama; „Windows“ Prekes pristato Tiekėjas"),
    # pavadinimas, kurį modelis kartą parašė kabutėse, sutvarkomas visur; paprastas žodis kabutėse („Atitinka“) neplatinamas
    ("Platforma „Brandwatch Consumer Research“ arba lygiavertė. Brandwatch Consumer Research prieiga – 5 naudotojams. Tiekėjas nurodo „Atitinka“. "
     "Atitinka visus reikalavimus.",
     "Platforma „Brandwatch Consumer Research“ arba lygiavertė. „Brandwatch Consumer Research“ prieiga – 5 naudotojams. Tiekėjas nurodo „Atitinka“. "
     "Atitinka visus reikalavimus."),
    ("Intel Core i5-1335U arba AMD Ryzen 5 7530U; ESET Protect Cloud; Geekbench 6.", "„Intel Core i5-1335U“ arba „AMD Ryzen 5 7530U“; „ESET Protect Cloud“; „Geekbench 6“."),
    ("Sąvokos „Prekės“, „Sutartis“ ir „Paslaugos“. Prekės pristatomos, Sutartis galioja, Paslaugos teikiamos.", None),
    ("[Šablono standartinė nuostata: apmokėjimas per 30 kalendorinių dienų, sąskaitos per SABIS]", None),
]
for vardas, ns in (("Validate", VAL), ("Išskirti", ISK)):
    K = ns["_kabutes"]
    for src, exp in VP + KITI:
        got = K(src, True)
        check(got == (src if exp is None else exp), "%s kabutės: %s" % (vardas, got))
        check(K(got, True) == got, "%s kabutės – pakartotinai nieko nekeičia: %s" % (vardas, got[:80]))
K = VAL["_kabutes"]
DOK = "TECHNINĖ SPECIFIKACIJA\nAdobe licencijų nuoma\n\n1. SĄVOKOS IR SUTRUMPINIMAI\n1.4. Pirkimo objektas – Adobe Creative Cloud licencijų nuoma (toliau – Paslaugos)."
check(K(DOK) == DOK.replace("Adobe Creative Cloud", "„Adobe Creative Cloud“") and "\nAdobe licencijų nuoma\n" in K(DOK),
      "pavadinimo eilutė (Word failo vardas) neliečiama, tekstas – sutvarkomas")
check(K("") == "" and K(None) is None and K("be skyrių Microsoft Intune") == "be skyrių Microsoft Intune", "tuščias ir be skyrių tekstas")
# atsitiktiniai tekstai: funkcija tik prideda ar pakeičia kabučių ženklus – jokio kito teksto nekeičia, nelūžta, yra idempotentiška
rnd = random.Random(11)
ZOD = ["Microsoft", "Windows", "11", "Pro", "macOS", "ir", "arba", "Intune,", "(Single-Core)", "Sutartis", "Prekės", "365", "Office", "„Adobe", "Acrobat“",
       "\"Zoom\"", "15\"", "USB", "GB", "16GB", "|", "/", "Go", "Vilnius.", "Apple", "M5", "https://x.lt/Windows", "a@b.lt", "Geekbench", "6", "CPU", "–",
       "Power", "BI", "Cloud", "Creative", "**Teams**", "[ĮRAŠYTI]", "⚠️", "„", "“", "”", "", "ID", "Entra", "\t", "5", "225U", "i5-1335U", "Ultra", "Core", "Intel"]
blogi = 0
for _ in range(3000):
    t = " ".join(rnd.choice(ZOD) for _ in range(rnd.randint(0, 14)))
    if rnd.random() < 0.2:
        t = t.replace(" ", "/", 1)
    try:
        g = K(t, True)
        be = lambda x: re.sub("[„“”\"«»]", "", x)
        if be(g) != be(t) or K(g, True) != g:
            blogi += 1
    except Exception:
        blogi += 1
check(blogi == 0, "kabutės – atsitiktiniai tekstai (keičiami tik kabučių ženklai, idempotentiška): klaidų %d" % blogi)

# ---------- 2. Išskyrimo mazgas: išsaugomas ir rodomas tas pats tekstas su kabutėmis ----------
JD = """TECHNINĖ SPECIFIKACIJA
Nešiojamųjų kompiuterių pirkimas

1. SĄVOKOS IR SUTRUMPINIMAI
1.1. Užsakovas – VšĮ Go Vilnius.
1.2. Tiekėjas – [Šablono standartinė sąvoka].
1.3. Sutartis – [Šablono standartinė sąvoka].
1.4. Pirkimo objektas – nešiojamųjų kompiuterių pirkimas.
1.5. Prekės – šioje techninėje specifikacijoje nurodyti nešiojamieji kompiuteriai su Windows 11 Pro arba macOS.
1.6. Šalys – Užsakovas ir Tiekėjas kartu, kiekvienas atskirai – Šalis.

2. PIRKIMO OBJEKTO SKAIDYMAS Į DALIS
2.1. Pirkimo objektas į dalis neskaidomas.

3. PIRKIMO OBJEKTAS IR KIEKIAI
3.1. Pirkimo objektą sudaro:
| Eil. Nr. | Pavadinimas | Kiekis | Mato vnt. |
|---|---|---|---|
| 1 | I grupės nešiojamasis kompiuteris | 7 | vnt. |
| 2 | II grupės nešiojamasis kompiuteris | 4 | vnt. |
[Šablono standartinės kainodaros nuostatos]
Kainodara: Prekės perkamos pagal Tiekėjo pasiūlyme nurodytus fiksuotus įkainius (Eur be PVM už 1 vnt.). Užsakovas įsipareigoja vienu užsakymu užsakyti ir nupirkti visą 3.1 punkto 1 lentelėje nurodytą kiekį.

4. PIRKIMO OBJEKTO APRAŠYMAS
4.1. Prekės turi būti naujos ir nenaudotos.
4.2. I ir II grupių techniniai reikalavimai:
| Reikalavimas | I grupė | II grupė |
|---|---|---|
| Operacinė sistema | macOS arba lygiavertė. | Windows 11 Pro arba lygiavertė. |
| Procesorius | Apple M5 arba lygiavertis pagal Geekbench 6 CPU testą. | Intel Core Ultra 5 225U arba lygiavertis. |
| Operatyvioji atmintis | Ne mažesnė kaip 16 GB. | Ne mažesnė kaip 16 GB. |
| Vaizdo posistemė | Integruota. | |
4.3. Operacinės sistemos. Prekės tiekiamos su įdiegta operacine sistema.
4.4. Suderinamumas. Lygiavertis sprendimas turi įvykdyti 4.2 punkte nustatytas funkcijas; įrodymai – pagal 7.2–7.3 papunkčius ir punkte 4.3.
4.5. Garantija. Prekėms taikoma ne trumpesnė kaip 24 (dvidešimt keturių) mėnesių garantija.

5. VYKDYMO VIETA
5.1. Prekės pristatomos adresu Gynėjų g. 16, Vilnius.

6. VYKDYMO TVARKA IR TERMINAI
6.1. Sutarties galiojimo laikotarpis:
6.1.1. Sutartis įsigalioja nuo jos pasirašymo dienos ir galioja 3 (tris) mėnesius. Sutartis nepratęsiama.
6.2. Užsakovas visoms Prekėms pateikia vieną užsakymą el. paštu.
6.3. Visos Prekės pristatomos per 10 (dešimt) darbo dienų nuo užsakymo pateikimo dienos.

7. APLINKOSAUGOS REIKALAVIMAI
7.1. [Šablono standartinis aplinkosaugos reikalavimas]
7.2. USB-C prievadas. Kiekvienas kompiuteris turi turėti USB C tipo lizdą pagal IEC 62680-1-3:2018 arba lygiavertį standartą.
7.3. Baterijos ilgaamžiškumas. Bandymas atliekamas pagal LST EN 61960-3:2017 arba lygiavertį standartą.

8. APMOKĖJIMO SĄLYGOS IR APMOKĖJIMO TERMINAI
8.1. [Šablono standartinė nuostata: apmokėjimas per 30 kalendorinių dienų, sąskaitos per SABIS]
8.2. Avansas nemokamas.
"""
r = ISK["main"](tekstas="<<<DOKUMENTAS>>>\n" + JD + "\n<<<PASTABOS>>>\n1. Patikslinkite garantiją.")
check("| Operacinė sistema | „macOS“ arba lygiavertė. | „Windows 11 Pro“ arba lygiavertė. |" in r["juodrastis"]
      and "„Apple M5“ arba lygiavertis pagal „Geekbench 6 CPU“ testą." in r["juodrastis"], "išsaugotame juodraštyje pavadinimai kabutėse")
check("„Windows 11 Pro“" in r["rodyti"] and r["rodyti"].startswith(r["juodrastis"][:200]), "pokalbyje rodomas tas pats tekstas, kuris išsaugomas")
check("USB C tipo" in r["juodrastis"] and "„USB" not in r["juodrastis"] and "„IEC" not in r["juodrastis"] and "„LST" not in r["juodrastis"]
      and "VšĮ Go Vilnius" in r["juodrastis"], "standartai, sąsajos ir Užsakovo pavadinimas – be kabučių")
r2 = ISK_T["main"](tekstas="<<<PAKEITIMAI>>>\n**Punktas 4.3** – Windows 11 Pro licencija įskaičiuota.\n<<<DOKUMENTAS>>>\n" + r["juodrastis"], senas=r["juodrastis"], q="papildyk 4.3")
check(r2["juodrastis"] == r["juodrastis"] and "Windows 11 Pro licencija įskaičiuota" in r2["rodyti"], "taisymo žingsnis: juodraštis antrą kartą nesikeičia, pakeitimų sąrašas rodomas kaip parašytas")
r3 = ISK_T["main"](tekstas="<<<PAKEITIMAI>>>\n**Punktas 4.6** – pridėta.\n<<<DOKUMENTAS>>>\n" + r["juodrastis"].replace("4.5. Garantija.", "4.5. Garantija. Įdiegta Microsoft Office 365 programa.\n4.6. Papildoma:"),
                   senas=r["juodrastis"], q="pridėk")
check("Įdiegta „Microsoft Office 365“ programa." in r3["juodrastis"], "taisymo žingsnis: naujai įrašytas pavadinimas išsaugomas su kabutėmis")

# ---------- 3. Validate: kelių grupių lentelė, nuorodos, kainodaros pastaba ----------
rv, j = V(JD)
eil = [(x["req_eil"].strip(), x["req_tema"], x["req_reiksme"].strip()) for x in j["reikalavimu_eilutes"]]
check(rv["valid"] and eil == [
    ("", "I grupė", ""), ("1.", "Operacinė sistema", "„macOS“ arba lygiavertė."),
    ("2.", "Procesorius", "„Apple M5“ arba lygiavertis pagal „Geekbench 6 CPU“ testą."), ("3.", "Operatyvioji atmintis", "Ne mažesnė kaip 16 GB."),
    ("4.", "Vaizdo posistemė", "Integruota."),
    ("", "II grupė", ""), ("5.", "Operacinė sistema", "„Windows 11 Pro“ arba lygiavertė."),
    ("6.", "Procesorius", "„Intel Core Ultra 5 225U“ arba lygiavertis."), ("7.", "Operatyvioji atmintis", "Ne mažesnė kaip 16 GB.")],
    "lentelė su stulpeliu kiekvienai grupei -> atskiros dalys su grupės antrašte: %s" % eil)
check("4 skyriaus lentelė su atskirais stulpeliais (I grupė, II grupė)" in rv["pastabos"], "apie lentelės išdėstymą pranešama")
# sąvokos: atskira „Prekės – …“ sąvoka neprarandama (VP vadovo pataisytame dokumente ji palikta), „(toliau – Prekės)“ nedubliuojama
check(j["pirkimo_objekto_apibreztis"] == "nešiojamųjų kompiuterių pirkimas.\n1.5. Prekės – šioje techninėje specifikacijoje nurodyti nešiojamieji "
      "kompiuteriai su „Windows 11 Pro“ arba „macOS“.\n1.6. Šalys – Užsakovas ir Tiekėjas kartu, kiekvienas atskirai – Šalis.",
      "sąvokos „Prekės“ ir „Šalys“ perkeltos: %r" % j["pirkimo_objekto_apibreztis"])
_, j_s = V(JD.replace("1.4. Pirkimo objektas – nešiojamųjų kompiuterių pirkimas.\n", ""))
check(j_s["pirkimo_objekto_apibreztis"].startswith("šioje techninėje specifikacijoje nurodyti nešiojamieji kompiuteriai su „Windows 11 Pro“ arba „macOS“ (toliau – Prekės).")
      and "Prekės –" not in j_s["pirkimo_objekto_apibreztis"], "be „Pirkimo objektas“ sąvokos – „Prekės“ apibrėžtis naudojama kaip objekto: %r" % j_s["pirkimo_objekto_apibreztis"][:120])
_, j_p = V(JD.replace("1.5. Prekės – šioje techninėje specifikacijoje nurodyti nešiojamieji kompiuteriai su Windows 11 Pro arba macOS.\n", ""))
check(j_p["pirkimo_objekto_apibreztis"].startswith("nešiojamųjų kompiuterių pirkimas (toliau – Prekės).\n1.5. Šalys"), "be atskiros sąvokos – „(toliau – Prekės)“ lieka")
b = j["bendrieji_reikalavimai"].split("\n")
check(b[-1] == "4.5. Techniniai reikalavimai ir Tiekėjo siūlomos reikšmės nurodyti lentelėje:" and b[1].startswith("4.2. Operacinės sistemos."),
      "lentelės įžangos punktas – skyriaus gale: %s" % b[-1])
check("turi įvykdyti 4.5 punkte nustatytas funkcijas; įrodymai – pagal 7.2–7.3 papunkčius ir punkte 4.2." in j["bendrieji_reikalavimai"],
      "nuoroda į lentelės punktą ir numeris po žodžio atnaujinti: %s" % b[2])
check("Juodraštyje Užsakovas įsipareigoja nupirkti visą kiekį" in rv["pastabos"], "įkainių šablono ir įsipareigojimo prieštaravimas – pastaba")
rv_b, _ = V(JD, kainodara_tipas="fiksuotos_kainos")
check("įsipareigoja nupirkti visą kiekį" not in rv_b["pastabos"], "fiksuotos kainos šablonui tokios pastabos nėra")
rv_c, _ = V(JD.replace("Užsakovas įsipareigoja vienu užsakymu užsakyti ir nupirkti visą", "Užsakovas neįsipareigoja nupirkti viso"))
check("įsipareigoja nupirkti visą kiekį" not in rv_c["pastabos"], "„neįsipareigoja“ – pastabos nėra")
# 7 skyrių juodraštis (be skaidymo skyriaus): numeriai pasislenka, intervalas atnaujinamas abiejuose galuose
JD7 = re.sub(r"\n2\. PIRKIMO OBJEKTO SKAIDYMAS Į DALIS\n2\.1\.[^\n]*\n", "\n", JD)
for sen, nau in ((3, 2), (4, 3), (5, 4), (6, 5), (7, 6), (8, 7)):
    JD7 = re.sub(r"(?m)^%d\.(\d|\s)" % sen, lambda m: "%d.%s" % (nau, m.group(1)), JD7)
JD7 = JD7.replace("4.2 punkte nustatytas funkcijas; įrodymai – pagal 7.2–7.3 papunkčius ir punkte 4.3", "3.2 punkte nustatytas funkcijas; įrodymai – pagal 6.2–6.3 papunkčius")
JD7 = JD7.replace("visą 3.1 punkto 1 lentelėje", "visą 2.1 punkto 1 lentelėje")
rv7, j7 = V(JD7)
check(rv7["valid"] and "turi įvykdyti 4.5 punkte nustatytas funkcijas; įrodymai – pagal 7.2–7.3 papunkčius." in j7["bendrieji_reikalavimai"],
      "7 skyrių juodraštis: nuorodos ir intervalas pernumeruoti: %s" % j7["bendrieji_reikalavimai"].split("\n")[2])
check("visą 3.1 punkto 1 lentelėje" in j7["kainodara_blokas"] and j7["skaidymas_blokas"] == "Pirkimo objektas į dalis neskaidomas.",
      "7 skyrių juodraštis: kainodaros nuoroda ir skaidymo skyrius: %s" % j7["kainodara_blokas"][-90:])
# nuorodos į skyrius, kai juodraščio skyrių numeriai kitokie nei Word šablono (7 skyrių juodraštis: aprašymas – 3, aplinkosauga – 6)
JD7s = JD7.replace("| 1 | I grupės nešiojamasis kompiuteris |", "| 1 | I grupės nešiojamasis kompiuteris (reikalavimai nurodyti 3 skyriuje) |") \
          .replace("| Vaizdo posistemė | Integruota. | |", "| Vaizdo posistemė | Integruota. Baterijai taikomi 6 skyriaus reikalavimai. | Ataskaitą sudaro 3 skyriai. |") \
          .replace("3.1. Prekės turi būti naujos ir nenaudotos.", "3.1. Prekės turi būti naujos ir nenaudotos. Pristatoma 4 ir 5 skyriuose nustatyta tvarka.")
rv7s, j7s = V(JD7s)
blob7 = json.dumps(j7s, ensure_ascii=False)
check("(reikalavimai nurodyti 4 skyriuje)" in blob7 and "taikomi 7 skyriaus reikalavimai" in blob7 and "Pristatoma 5 ir 6 skyriuose nustatyta tvarka" in blob7
      and "Ataskaitą sudaro 3 skyriai." in blob7, "nuorodos į skyrius pernumeruotos, skaičius „3 skyriai“ nepaliestas")
rv8s, j8s = V(JD.replace("| 1 | I grupės nešiojamasis kompiuteris |", "| 1 | I grupės nešiojamasis kompiuteris (reikalavimai nurodyti 4 skyriuje) |"))
check("(reikalavimai nurodyti 4 skyriuje)" in json.dumps(j8s, ensure_ascii=False), "8 skyrių juodraštis: nuorodos į skyrius nekeičiamos")
# įprasta lentelė (vienas reikšmės stulpelis) ir Tiekėjo pildomas stulpelis – kaip anksčiau
JD1 = JD.replace("| Reikalavimas | I grupė | II grupė |", "| Eil. Nr. | Reikalavimas | Reikalaujama reikšmė | Tiekėjo siūloma reikšmė |").replace("|---|---|---|\n| Operacinė", "|---|---|---|---|\n| Operacinė")
JD1 = re.sub(r"(?m)^\| (Operacinė sistema|Procesorius|Operatyvioji atmintis|Vaizdo posistemė) \| ([^|]*)\|[^\n]*$", lambda m: "| 1 | %s | %s| |" % (m.group(1), m.group(2)), JD1)
rv1, j1 = V(JD1)
e1 = [(x["req_eil"].strip(), x["req_tema"], x["req_reiksme"].strip()) for x in j1["reikalavimu_eilutes"]]
check(e1 == [("1.", "Operacinė sistema", "„macOS“ arba lygiavertė."), ("2.", "Procesorius", "„Apple M5“ arba lygiavertis pagal „Geekbench 6 CPU“ testą."),
             ("3.", "Operatyvioji atmintis", "Ne mažesnė kaip 16 GB."), ("4.", "Vaizdo posistemė", "Integruota.")]
      and "atskirais stulpeliais" not in rv1["pastabos"], "įprasta reikalavimų lentelė nepakito: %s" % e1)
N_ = VAL["_nuorodos"]
ZEM = {"4.2": "4.5", "4.3": "4.2", "4.5": "4.4", "§3": "4", "§6": "7"}
check(N_("pagal 4.2 punktą ir punkte 4.3; žr. 4.3, 4.5 ir 4.2 punktus, 4.2–4.5 papunkčiuose; punktuose 4.3 ir 4.5.", ZEM)
      == "pagal 4.5 punktą ir punkte 4.2; žr. 4.2, 4.4 ir 4.5 punktus, 4.5–4.4 papunkčiuose; punktuose 4.2 ir 4.4.",
      "nuorodos: kiekvienas numeris keičiamas vieną kartą: " + N_("pagal 4.2 punktą ir punkte 4.3; žr. 4.3, 4.5 ir 4.2 punktus", ZEM))
check(N_("USB 3.2 ir 4.3 versijos; kaina 4.2 Eur; nurodyta 3 ir 6 skyriuose, 6 skyriaus 2 lentelėje; 3 skyriai", ZEM)
      == "USB 3.2 ir 4.3 versijos; kaina 4.2 Eur; nurodyta 4 ir 7 skyriuose, 7 skyriaus 2 lentelėje; 3 skyriai",
      "nuorodos: versijos, kainos ir skaičiai neliečiami: " + N_("USB 3.2 ir 4.3 versijos; kaina 4.2 Eur; nurodyta 3 ir 6 skyriuose", ZEM))
LG = VAL["_lygiagretus"]
check(LG(["I grupė", "II grupė"]) and LG(["1 dalis", "2 dalis", "3 dalis"]) and LG(["A", "B"]) and LG(["Nešiojamasis kompiuteris", "Stacionarus kompiuteris"])
      and LG(["Reikalavimas I grupei", "Reikalavimas II grupei"]) and not LG(["Aprašymas", "Įrodymas"]) and not LG(["Paskirtis", "Formatas", "Kalba"]),
      "lygiagrečių stulpelių atpažinimas")
JD3 = JD.replace("| Reikalavimas | I grupė | II grupė |", "| Reikalavimas | Aprašymas | Įrodymas |")
rv3, j3 = V(JD3)
check("atskirais stulpeliais" not in rv3["pastabos"] and j3["reikalavimu_eilutes"][0]["req_reiksme"] == "„macOS“ arba lygiavertė.; „Windows 11 Pro“ arba lygiavertė.",
      "skirtingų požymių stulpeliai dalimis neskaidomi (kaip anksčiau): %s" % j3["reikalavimu_eilutes"][0])
JD2 = JD.replace("| Reikalavimas | I grupė | II grupė |", "| Reikalavimas | Reikalaujama reikšmė | Pastabos |")
_, j2 = V(JD2)
check(j2["reikalavimu_eilutes"][0]["req_eil"].strip() == "1." and all(x["req_tema"] != "Pastabos" for x in j2["reikalavimu_eilutes"]),
      "stulpelis „Pastabos“ nelaikomas grupe: %s" % j2["reikalavimu_eilutes"][0])

# ---------- 4. Word: automatinė numeracija ir jos patikra ----------
tmp = tempfile.mkdtemp()
jf, raw = os.path.join(tmp, "j.json"), os.path.join(tmp, "pa.docx")
json.dump(j, open(jf, "w", encoding="utf-8"), ensure_ascii=False)
pr = subprocess.run(["python3", "-I", os.path.join(HERE, "..", "tpl", "pa_sim.py"), os.path.join(TPL, "Fiksuoto_ikainio_kainodara_sablonas.docx"), raw, jf, FLOW,
                     "fiksuoto_ikainio"], capture_output=True, text=True)
check(pr.returncode == 0, "PA imitacija: " + pr.stderr[-300:])
if pr.returncode == 0:
    pries = zipfile.ZipFile(raw).read("word/document.xml").decode("utf-8")
    check(PARSE["_f_rankiniai_numeriai"](PARSE["_unwrap_sdt_xml"](pries)) >= 1, "be formatavimo punktų numeriai – tekstu (tai patikra ir aptinka)")
    out = PARSE["flatten_docx_bytes"](open(raw, "rb").read())
    x = zipfile.ZipFile(__import__("io").BytesIO(out)).read("word/document.xml").decode("utf-8")
    check(PARSE["_FMT"].get("ok") is True and PARSE["_FMT"].get("rankiniai") == 0 and "klaida" not in PARSE["_FMT"], "po formatavimo: %s" % PARSE["_FMT"])
    # pagrindinio teksto pastraipos: ne kelių stulpelių lentelių langeliuose (visas šablono tekstas yra vieno stulpelio lentelėje)
    from lxml import etree
    _W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    _q = lambda n_: "{%s}%s" % (_W, n_)
    su_tekstu = []
    for p_ in etree.fromstring(x.encode("utf-8")).iter(_q("p")):
        tr = next((a_ for a_ in p_.iterancestors() if a_.tag == _q("tr")), None)
        t_ = "".join(y.text or "" for y in p_.iter(_q("t")))
        if t_.strip() and (tr is None or len(tr.findall(_q("tc"))) == 1):
            su_tekstu.append((p_.find(_q("pPr") + "/" + _q("numPr")) is not None, t_))
    be_nr = [t[:60] for n_, t in su_tekstu if not n_]
    check(not any(re.match(r"^\s*\d+(\.\d+)+\.?\s", t) for _, t in su_tekstu), "nė viena pastraipa neprasideda tekstu įrašytu numeriu")
    check(sum(1 for n_, t in su_tekstu if n_ and re.match(r"^(Prekės – šioje|Šalys – Užsakovas)", t)) == 2, "papildomos sąvokos – automatiškai numeruotos pastraipos")
    check(len(be_nr) <= 5 and all(re.match(r"^(TECHNINĖ SPECIFIKACIJA|Nešiojamųjų|\s*1 lentelė|Kainodara:|Užsakovas įsipareigoja)", t) for t in be_nr),
          "be automatinio numerio – tik antraštė, pavadinimas, „1 lentelė“ ir kainodaros blokas: %s" % be_nr)
    check(sum(1 for n_, _ in su_tekstu if n_) >= 20 and "„Windows 11 Pro“" in x and "I grupė" in x, "automatiškai numeruotų pastraipų: %d" % sum(1 for n_, _ in su_tekstu if n_))
    # sugadintas dokumentas: formatavimas nepavyksta – tai užfiksuojama, o ne nutylima
    blogas = __import__("io").BytesIO()
    with zipfile.ZipFile(raw) as zin, zipfile.ZipFile(blogas, "w") as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == "word/document.xml":
                data = data.replace(b"</w:tbl>", b"", 1)
            zout.writestr(info, data)
    try:
        PARSE["flatten_docx_bytes"](blogas.getvalue())
    except Exception:
        pass
    check(PARSE["_FMT"].get("klaida") and not PARSE["_FMT"].get("ok"), "formatavimo klaida užfiksuojama: %s" % PARSE["_FMT"])

# ---------- 5. Pranešimai šalia nuorodos: aišku, ar numeracija automatinė ----------
KW = dict(http_body=json.dumps({"status": "ok", "fileUrl": "https://x.sharepoint.com/sites/A/Docs/f.docx"}), status_code=200, pa_flow_url="x")
for pavad in ("Parse URL + Reset", "Parse URL + Reset (po juodraščio)"):
    P = ns_of(pavad)

    def su(fmt, rez, **env):
        def netikras(*a, **k):
            P["_FMT"].clear()
            P["_FMT"].update(fmt)
            return rez
        P["flatten_sharepoint_docx"] = netikras
        return P["main"](**dict(KW, **env))["user_message"]
    G = dict(graph_tenant_id="t", graph_client_id="c", graph_client_secret="s")
    m = su({"ok": True, "rankiniai": 0}, (True, ""), **G)
    check("Punktų numeracija dokumente automatinė (Word sąrašas)" in m and "⚠️" not in m and "paprastas tekstas" not in m, pavad + ": automatinė – " + m[-200:])
    m = su({"ok": True, "rankiniai": 2}, (True, ""), **G)
    check("išskyrus 2 pastraipą(-as)" in m and "⚠️" in m, pavad + ": dalis numerių tekstu – " + m[-160:])
    m = su({"klaida": "formatavimo patikra nepraėjo"}, (True, ""), **G)
    check("⚠️ Automatinė numeracija nepritaikyta (formatavimo klaida: formatavimo patikra nepraėjo)" in m and "automatinė (Word sąrašas)" not in m,
          pavad + ": formatavimo klaida – " + m[-200:])
    m = su({}, (True, ""))
    check("⚠️ Automatinė numeracija nepritaikyta: Dify programoje neįrašytas GRAPH_CLIENT_SECRET" in m and "punktų numeriai įrašyti tekstu" in m,
          pavad + ": be GRAPH_CLIENT_SECRET – " + m[-260:])
    m = su({}, (False, "Graph HTTP 403: denied"), **G)
    check("⚠️ Automatinė numeracija nepritaikyta – nepavyko sutvarkyti Word failo per Graph" in m and "Graph HTTP 403" in m, pavad + ": Graph klaida – " + m[-200:])
    check("https://x.sharepoint.com/sites/A/Docs/f.docx" in m, pavad + ": nuoroda pateikiama ir be formatavimo")

# ---------- 6. Promptai ----------
for pavad in ("LLM Juodraštis", "LLM Taisymas", "LLM TS atnaujinimas"):
    t = json.dumps(N[pavad]["prompt_template"], ensure_ascii=False)
    check("lietuviškose kabutėse: „macOS“, „Windows 11 Pro“" in t and "KO Į TS NERAŠYTI" in t and "Netesybų ir jų dydžių" in t
          and "Etaloninis procesorius – „Apple M5“" in t and "nejunk kabliataškiu" in t, pavad + ": VP vadovo taisymų taisyklės")
    check("skaidymo skyriaus nerašyk" not in t and "be pagrindimo" in t, pavad + ": 2 skyrius rašomas visada (prieštaravimas pašalintas)")
t = json.dumps(N["LLM Juodraštis"]["prompt_template"], ensure_ascii=False)
check("Palyginamosios lentelės su atskiru stulpeliu kiekvienai prekei ar grupei nerašyk" in t and "Pasiūlymo formos pildymo neaprašinėk" in t,
      "juodraštis: prekių lentelės forma ir kainodaros eilutė")
t = json.dumps(N["LLM Kokybės patikra"]["prompt_template"], ensure_ascii=False)
check("be lietuviškų kabučių" in t and "Siūlomas … laikomas lygiaverčiu, jeigu …“ – NE klaida" in t and "Nuostatos, kurių vieta Sutartyje" in t,
      "kokybės patikra: kabutės, lygiavertiškumo forma, ne TS nuostatos")
check("12-03 nr. 11" in d["app"]["name"], "laida: " + d["app"]["name"])

print("R11", "OK" if not fails else "FAIL", "checks:", ok + len(fails), "FAILS:", len(fails))
for f in fails:
    print("  FAIL:", f[:600])
sys.exit(1 if fails else 0)
