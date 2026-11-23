"""v2 Code mazgų šaltiniai. Kiekvienas *_CODE yra atskiro Dify Code mazgo kodas."""

# ---------------------------------------------------------------------------
# N1 Paruošti kontekstą
# ---------------------------------------------------------------------------
KONTEKSTAS_CODE = r'''import json


def main(naujas, esamas_dok: str = "", busena: str = "", juodrastis: str = "", q: str = "") -> dict:
    if isinstance(naujas, str):
        naujas = [naujas]
    dalys = [p.strip() for p in (naujas or []) if isinstance(p, str) and p.strip()]
    naujas_tekstas = "\n\n".join(dalys).strip()
    if not naujas_tekstas and len((q or "").strip()) >= 6000:
        naujas_tekstas = q.strip()  # vartotojas įklijavo dokumentą į pokalbį vietoj failo
    neperskaitytas = bool(naujas) and not naujas_tekstas  # failas įkeltas, bet teksto nepavyko ištraukti
    dokumentas = (naujas_tekstas or (esamas_dok or "")).strip()[:80000]

    try:
        b = json.loads(busena) if (busena or "").strip() else {}
        if not isinstance(b, dict):
            b = {}
    except Exception:
        b = {}
    busena_txt = json.dumps(b, ensure_ascii=False)
    if len(busena_txt) > 60000:  # apsauga: sugadinta ar per didelė būsena neturi užblokuoti pokalbio
        b = {k: (v[:3000] if isinstance(v, str) else v) for k, v in b.items()
             if isinstance(v, (str, bool, int, float)) and not str(k).startswith("_dokumento")}
        busena_txt = json.dumps(b, ensure_ascii=False)[:60000]
        if len(json.dumps(b, ensure_ascii=False)) > 60000:
            b, busena_txt = {}, "{}"

    jd = (juodrastis or "").strip()
    return {
        "dokumentas": dokumentas,
        "naujas_dokumentas": bool(naujas_tekstas),
        "dokumento_istrauka": naujas_tekstas[:12000],
        "dokumentas_pokalbiui": dokumentas[:24000],
        "failas_neperskaitytas": neperskaitytas,
        "busena_json": busena_txt,
        "juodrastis_yra": "taip" if jd else "ne",
        "juodrascio_pradzia": jd[:4000],
    }
'''

# ---------------------------------------------------------------------------
# N3 Būsena ir sprendimas
# ---------------------------------------------------------------------------
SPRENDIMAS_CODE = r'''import json
import re

ENUM = {
    "pirkimo_rusis": ["prekes", "paslaugos", "darbai"],
    "kainodara_tipas": ["fiksuoto_ikainio", "fiksuotos_kainos", "kintamo_ikainio", "islaidu_atlyginimo", "misri"],
    "uzsakymo_modelis": ["vienkartinis", "periodinis_fiksuotas", "periodinis_pagal_uzsakymus", "misrus"],
    "skaidymas_i_dalis": ["taip", "ne"],
    "vykdymo_vieta_tipas": ["adresas", "uzsakovo_patalpos", "tiekejo_patalpos", "nuotolinis", "derinama"],
    "dokumento_rezimas": ["nera", "atnaujinti", "precedentas", "medziaga"],
}
TEKSTAS = [
    "pirkimo_objektas", "pirkimo_verte_eur", "skaidymo_priezastis", "vykdymo_vieta", "kiekiai",
    "rezultato_reikalavimai", "etapai_ir_terminai", "kainodaros_salygos", "sutarties_trukme",
    "uzsakymu_tvarka", "priemimo_tvarka", "apmokejimo_salygos", "trukumu_salinimas",
    "aplinkosauga", "kontaktai", "kitos_pastabos",
]
PRIVALOMI = [
    ("pirkimo_objektas", "ką ir kam perkate"),
    ("pirkimo_rusis", "pirkimo rūšis (prekės / paslaugos / darbai)"),
    ("pirkimo_verte_eur", "numatoma pirkimo vertė Eur be PVM su visais pratęsimais"),
    ("kainodara_tipas", "kainodaros būdas"),
    ("uzsakymo_modelis", "kaip užsakysite (vienkartinis / nuolatinis / pagal poreikį / mišrus)"),
    ("vykdymo_vieta_tipas", "vykdymo ar pristatymo vieta"),
    ("rezultato_reikalavimai", "ką tiksliai turi gauti Užsakovas: turinys, apimtis, formatas, kokybė"),
]
NUMATYTIEJI = [
    ("sutarties_trukme", "sutarties trukmė ir pratęsimai"),
    ("uzsakymu_tvarka", "užsakymų teikimas ir patvirtinimas"),
    ("priemimo_tvarka", "kaip patvirtinamas įvykdymas"),
    ("apmokejimo_salygos", "apmokėjimo sąlygos (avansas, terminas)"),
    ("trukumu_salinimas", "trūkumų šalinimo terminas"),
]
TRUMPAI = {
    "pirkimo_objektas": "ką perkate", "pirkimo_rusis": "pirkimo rūšis", "pirkimo_verte_eur": "numatoma vertė",
    "kainodara_tipas": "kainodaros būdas", "uzsakymo_modelis": "kaip bus užsakoma", "vykdymo_vieta_tipas": "vykdymo vieta",
    "rezultato_reikalavimai": "ką tiksliai turi gauti Užsakovas", "skaidymas_i_dalis": "skaidymas į dalis",
    "dokumento_rezimas": "kam skirtas įkeltas dokumentas",
}
KAIN_RAIDES = {
    "a": ("fiksuoto_ikainio", "Fiksuoti įkainiai – žinoma vieneto ar paketo kaina, Sutartyje nurodoma maksimali vertė"),
    "b": ("fiksuotos_kainos", "Fiksuota kaina – viena suma už visą tiksliai apibrėžtą apimtį"),
    "c": ("kintamo_ikainio", "Kintamas įkainis – pagal viešą kainoraštį ar indeksą su nuolaida"),
    "d": ("islaidu_atlyginimo", "Išlaidų atlyginimas"),
}
KAIN_PAVADINIMAI = {v[0]: v[1].split(" – ")[0].lower() for v in KAIN_RAIDES.values()}
KAIN_KLAUSIMAS = ("Word failui dar reikia kainodaros būdo – parašykite vieną raidę:\n"
                  + "\n".join(r + ". " + v[1] for r, v in KAIN_RAIDES.items()))
KETINIMAI = ["informacija", "klausimas", "rasyti_juodrasti", "taisyti", "patvirtinti", "generuoti",
             "naujas_pirkimas", "kita"]


def _json(raw):
    t = (raw or "").strip()
    if t.startswith("```"):
        t = t.strip("`")
        if t.lower().startswith("json"):
            t = t[4:]
    a, b = t.find("{"), t.rfind("}")
    if a == -1 or b <= a:
        return {}
    try:
        d = json.loads(t[a:b + 1])
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


__ROBUST__

_sk = _skaicius


def _zodziai(q):
    return [w for w in re.split(r"[^a-z0-9ąčęėįšųūž]+", (q or "").lower()) if w]


def _budas(rusis, verte, mazos_pp, mazos_darbai, tarpt_pp, tarpt_darbai):
    v = _sk(verte)
    if v is None:
        return "nezinomas"
    darbai = rusis == "darbai"
    mazos = _sk(mazos_darbai if darbai else mazos_pp)
    tarpt = _sk(tarpt_darbai if darbai else tarpt_pp)
    if tarpt and v >= tarpt:
        return "tarptautinis"
    if mazos and v < mazos:
        return "mazos_vertes"
    return "supaprastintas"


def _uzpildyta(b, k):
    return bool(str(b.get(k, "") or "").strip())


def main(raw: str, busena_json: str = "", juodrastis_yra: str = "ne", naujas_dokumentas: bool = False,
         dokumentas: str = "", juodrastis: str = "", q: str = "", patvirtinta: bool = False,
         search_done: bool = False, paieskos: str = "", mazos_pp: str = "", mazos_darbai: str = "",
         tarpt_pp: str = "", tarpt_darbai: str = "", failas_neperskaitytas: bool = False,
         vartotojo_tekstai: str = "") -> dict:
    a = _json(raw)
    analize_ok = bool(a)
    ketinimas = str(a.get("ketinimas", "") or "").strip()
    if ketinimas not in KETINIMAI:
        ketinimas = "kita"

    # Deterministinės komandos turi pirmenybę (veikia ir sugedus analizei)
    w = [_ascii(x) for x in _zodziai(q)]
    klausimas = "?" in (q or "")
    KOM = ("tvirtinu", "patvirtinu", "tvirtinti", "generuok", "generuoti", "generuokite")
    neigimas = (any(x.startswith("ne") and len(x) > 6 and _panasu(x[2:], KOM) for x in w[:5])
                or any(w[i] in ("ne", "nereikia", "negalima", "nenoriu", "neskubek") and _panasu(w[i + 1], KOM)
                       for i in range(min(len(w) - 1, 4)))
                or any(w[i] in ("ne", "nereikia", "nenoriu") and w[i + 1] in ("dar", "kol", "jau") and i + 2 < len(w) and _panasu(w[i + 2], KOM)
                       for i in range(min(len(w) - 2, 3)))
                or any(x in ("palauk", "palaukite", "stop", "sustok") for x in w[:3]))
    if re.search(r"\bne\s*,\s*(su)?generuok|\bne\s*,\s*(pa)?tvirtinu", _ascii(q or "")):
        neigimas = False  # „ne, generuok“ – atsakymas į ankstesnį klausimą ir komanda
    trump = w[:5]
    # 3-iasis asmuo ar bendratis sakinyje – tai faktas („direktorius tvirtina aktą“), ne komanda
    ne_komanda = ("tvirtina", "patvirtina", "tvirtinti", "patvirtinti", "patvirtinta", "patvirtintas", "tvirtinama",
                  "generuoja", "generuojama", "generuojamas", "generuojami")
    kom_gen = (not klausimas and not neigimas and len(w) <= 5 and
               (any(x not in ne_komanda + ("generuoti", "sugeneruoti", "generuot") and _panasu(x, ("generuok", "generuokite", "sugeneruok", "generate")) for x in trump)
                or (len(w) <= 2 and any(x in ("generuoti", "sugeneruoti", "generuot") for x in w))))
    kom_tv = (not klausimas and not neigimas and len(w) <= 4 and
              any(x not in ne_komanda and _panasu(x, ("tvirtinu", "patvirtinu", "tvirtinam", "patvirtinam", "tvirtiname"), 1)
                  for x in trump))
    komanda_naujas = (not klausimas and not neigimas and any(
        _panasu(w[i], ("naujas", "nauja"), 1) and w[i + 1] not in ("pirkimo", "pirkimu", "pirkimui")
        and _panasu(w[i + 1], ("pirkimas", "pirkima"), 1)
        for i in range(min(len(w) - 1, 2)))) or w[:3] == ["pradek", "is", "naujo"]
    # „word“, „word formatu“, „į word“, „docx“ – vartotojas rašo, ko nori gauti; tai ta pati komanda kaip „generuok“
    kom_word = (not klausimas and not neigimas and 1 <= len(w) <= 5 and
                any(re.fullmatch(r"word\w{0,2}|docx|doc", x) for x in w) and
                not any(x in ("ne", "nereikia", "nenoriu", "nebereikia", "palauk", "palaukite", "stop") for x in w))
    # „rašyk / parenk / paruošk juodraštį“, „parašyk TS“ – atpažįstama kodu, ne tik analizės modeliu
    VEIKSM_JD = ("rasyk", "parasyk", "rasykite", "parasykite", "parenk", "parenkite", "parengk", "paruosk", "paruoskite",
                 "sudaryk", "sudarykite", "padaryk", "rengk", "pateik", "kurk", "sukurk")
    kom_jd = (not klausimas and not neigimas and len(w) <= 6
              and any(x in VEIKSM_JD or (len(x) >= 5 and _panasu(x, VEIKSM_JD, 1)) for x in w[:3])
              and any(x in ("ts", "juodrasti", "juodrastis", "juodrascio", "specifikacija", "specifikacijos")
                      or _panasu(x, ("juodrasti", "specifikacija"), 2) for x in w))
    if kom_gen or kom_word:
        ketinimas = "generuoti"
    elif kom_tv and juodrastis_yra == "taip":
        ketinimas = "patvirtinti"
    elif komanda_naujas:
        ketinimas = "naujas_pirkimas"
    elif kom_jd:
        ketinimas = "rasyti_juodrasti"
    elif ketinimas in ("generuoti", "patvirtinti") and (neigimas or (klausimas and any(
            x in ("kaip", "ar", "kada", "kodel", "kas", "kur", "kiek", "galima", "galiu") for x in w))):
        ketinimas = "klausimas"  # „dar netvirtinu“, „ne, negeneruok“, „kaip generuoti?“
    elif ketinimas in ("generuoti", "patvirtinti") and any(x in ne_komanda for x in w):
        ketinimas = "informacija"  # „direktorius tvirtina aktą“ – faktas juodraščiui
    qa = " ".join(w)
    ignoruoti = bool(re.search(r"vis ?(tiek|tik|vien|tiel)|nepaisant|ignoruo|be patikr", qa))

    try:
        b = json.loads(busena_json) if (busena_json or "").strip() else {}
    except Exception:
        b = {}
    if not isinstance(b, dict):
        b = {}
    # sugadintos būsenos apsauga: tik žinomi laukai ir teisingi tipai
    b = {k: v for k, v in b.items()
         if (k in ENUM and isinstance(v, str) and v in ENUM[k]) or (k in TEKSTAS and isinstance(v, str))
         or (str(k).startswith("_") and isinstance(v, (str, bool, int, dict)))}
    # atsakymas raide į kodo užduotą klausimą apie kainodarą („a“ … „d“) – suprantamas be analizės modelio
    klaustas = b.pop("_klausta", "")
    m_raide = re.fullmatch(r"\s*([a-dA-D])\s*[.)]?\s*", q or "")
    kain_atsakyta = ""
    if klaustas == "kainodara_tipas" and m_raide:
        kain_atsakyta = KAIN_RAIDES[m_raide.group(1).lower()][0]
        ketinimas = "informacija"
    jd = juodrastis or ""
    dok = dokumentas or ""
    s_done = bool(search_done)
    paie = paieskos or ""
    patvirtinti_nauja = False
    if (ketinimas == "naujas_pirkimas" and not komanda_naujas
            and (jd.strip() or sum(1 for k in TEKSTAS + list(ENUM) if str(b.get(k, "") or "").strip()) >= 3)):
        # LLM mano, kad tai naujas pirkimas – būsenos netriname be aiškios komandos
        ketinimas = "kita"
        patvirtinti_nauja = True
    tuscia_pradzia = not jd.strip() and not any(str(b.get(k, "") or "").strip() for k in TEKSTAS + list(ENUM))
    if ketinimas == "naujas_pirkimas" and not komanda_naujas and tuscia_pradzia:
        ketinimas = "informacija"  # pirmoji pokalbio žinutė: nėra ankstesnio pirkimo, kurį reikėtų uždaryti
    uzdarytas = ketinimas == "naujas_pirkimas" and not tuscia_pradzia
    vt = vartotojo_tekstai or ""
    if ketinimas == "naujas_pirkimas":
        b, jd, s_done, paie = {}, "", False, ""
        vt = ""
        if not naujas_dokumentas:
            dok = ""
    qz = (q or "").strip()
    if qz and not (kom_gen or kom_tv or kom_word or kom_jd) and (len(qz) >= 25 or "\n" in qz) and len(qz) < 6000:
        nr = len(re.findall(r"(?m)^\[\d+\] ", vt)) + 1
        vt += ("\n\n" if vt else "") + "[" + str(nr) + "] " + qz
    if len(vt) > 30000:  # pirmoji žinutė (pirkimo aprašymas) išlieka visada
        vt = vt[:9000] + "\n\n[… dalis ankstesnių žinučių praleista …]\n\n" + vt[-20000:]

    pastabos = []
    if str(a.get("pastaba", "") or "").strip():
        pastabos.append(str(a.get("pastaba"))[:500])
    atn = a.get("atnaujinimai")
    if not isinstance(atn, dict) or patvirtinti_nauja or kain_atsakyta:
        atn = {}
    if kain_atsakyta:
        b["kainodara_tipas"] = kain_atsakyta
    if patvirtinti_nauja:
        pastabos.append("vartotojas galbūt aprašo KITĄ pirkimą – paklausk, ar pradėti naują (tada tegul parašo „naujas pirkimas“), ar tai priklauso dabartiniam")
    rezimas_dabar = False
    for k, v in atn.items():
        k = str(k)
        if k.startswith("_"):
            continue
        if isinstance(v, (list, tuple)):
            v = "\n".join(str(x) for x in v if x is not None)
        elif isinstance(v, dict):
            v = "; ".join(str(kk) + ": " + str(vv) for kk, vv in v.items())
        v = "" if v is None else str(v).strip()
        if k == "dokumento_rezimas" and v:
            rezimas_dabar = True
        if k in ENUM:
            kanon = _enum_reiksme(k, v, ENUM[k])
            if kanon:
                b[k] = kanon
            elif v and _ascii(v).strip(" .").startswith(("nezin", "neapsisprend", "nenusp")):
                pastabos.append("vartotojas nežino, ką rinktis laukui " + k + " – NEKARTOK to paties klausimo: trumpai paaiškink variantus ir rekomenduok vieną pagal turimus faktus")
            elif v:
                pastabos.append(k + ": neatpažinta reikšmė „" + v + "“")
        elif k in TEKSTAS and v:
            b[k] = v[:12000]  # vieno lauko riba – b\u016bsena turi tilpti \u012f Dify Code i\u0161vesties rib\u0105
    fakt = a.get("dokumento_faktai") or {}
    if isinstance(fakt, dict) and fakt:
        b["_dokumento_faktai"] = {k: str(v) for k, v in fakt.items() if str(v or "").strip()}
    if uzdarytas:
        pastabos.append("ankstesnis pirkimas uždarytas – pasakyk tai vienu sakiniu ir tęsk apie naują")
    if naujas_dokumentas and not (rezimas_dabar and b.get("dokumento_rezimas") in ENUM["dokumento_rezimas"]):
        # naujas failas: paskirtį bandome suprasti iš pačios žinutės („įkeliu pavyzdį“), kad nereikėtų klausti to, kas jau pasakyta
        qa_ = _ascii(q or "")
        spejimai = [r for r, pat in (
            ("precedentas", r"pavyzd|panas|preceden|kitos organizac|kito pirkimo|analog"),
            ("atnaujinti", r"atnaujin|pernyk|praeit\w* met|ankstesn\w* (ts|technin|specifik)|sen\w+ (ts|technin|specifik)"),
            ("medziaga", r"komercin|pasiulym|kainorast|samat")) if re.search(pat, qa_)]
        b["dokumento_rezimas"] = spejimai[0] if len(spejimai) == 1 else ""
        if b["dokumento_rezimas"]:
            pastabos.append("įkelto dokumento paskirtį vartotojas nurodė pats (" + b["dokumento_rezimas"] +
                            ") – apie tai nebeklausk, tik vienu sakiniu pasakyk, kaip dokumentą naudosi")

    budas = _budas(b.get("pirkimo_rusis", ""), b.get("pirkimo_verte_eur", ""),
                   mazos_pp, mazos_darbai, tarpt_pp, tarpt_darbai)
    b["_pirkimo_budas"] = budas
    if budas in ("mazos_vertes", "supaprastintas") and not b.get("skaidymas_i_dalis"):
        b["skaidymas_i_dalis"] = "ne"

    truksta = [(k, t) for k, t in PRIVALOMI if not _uzpildyta(b, k)]
    verte_txt = str(b.get("pirkimo_verte_eur", "") or "")
    if verte_txt.strip() and _sk(verte_txt) is None and not _ascii(verte_txt).startswith("nezin"):
        truksta.append(("pirkimo_verte_eur", "numatoma pirkimo vertė vienu skaičiumi, Eur be PVM (dabar įrašyta: „" + verte_txt[:80] + "“)"))
    if budas == "tarptautinis" and not _uzpildyta(b, "skaidymas_i_dalis"):
        truksta.append(("skaidymas_i_dalis", "ar skaidoma į dalis (tarptautiniam pirkimui reikia pagrindimo)"))
    if dok and not b.get("dokumento_rezimas"):
        truksta.insert(0, ("dokumento_rezimas", "kas yra įkeltas dokumentas"))
    numatytieji = [(k, t) for k, t in NUMATYTIEJI if not _uzpildyta(b, k)]

    turi_jd = bool(jd.strip())
    siulyti_numatytuosius = False
    if failas_neperskaitytas:
        pastabos.append("\u012fkelto failo teksto nepavyko perskaityti (galbūt skenuotas PDF ar paveikslėlis) \u2013 paprašyk vartotojo įkelti DOCX arba tekstinį PDF")
    objektas_zinomas = _uzpildyta(b, "pirkimo_objektas")
    if ketinimas in ("generuoti", "rasyti_juodrasti") and not turi_jd and not objektas_zinomas:
        pastabos.append("vartotojas nori juodraščio ar Word failo, bet dar nežinoma, ką perka – paklausk to pirmiausia")
    if (kom_tv or ketinimas == "patvirtinti") and not turi_jd:
        pastabos.append("vartotojas nori tvirtinti, bet juodraščio dar nėra – paaiškink, kas bus toliau")
    if patvirtinti_nauja or (failas_neperskaitytas and ketinimas not in ("generuoti", "patvirtinti", "naujas_pirkimas")):
        veiksmas = "pokalbis"
    elif ketinimas == "generuoti":
        # Word failas kuriamas tik iš išsaugoto juodraščio. Jei jo dar nėra – pirmiausia parengiamas juodraštis
        # (trūkstamos vietos pažymimos ⚠️), o ne pokalbis: pokalbio tekstas niekur neišsaugomas ir į Word nepatenka.
        if turi_jd:
            veiksmas = "generuoti"
        elif not objektas_zinomas:
            veiksmas = "pokalbis"
        elif dok and b.get("dokumento_rezimas") == "atnaujinti":
            veiksmas = "atnaujinti"
        else:
            veiksmas = "juodrastis"
    elif kain_atsakyta and turi_jd:
        veiksmas = "taisyti"
    elif ketinimas == "patvirtinti" and turi_jd:
        veiksmas = "patvirtinti"
    elif ketinimas == "naujas_pirkimas":
        veiksmas = "pokalbis"
    elif turi_jd and dok and not b.get("dokumento_rezimas"):
        veiksmas = "pokalbis"
    elif turi_jd and naujas_dokumentas and ketinimas != "taisyti":
        # naujas failas, kai juodraštis jau yra, o vartotojas nepasakė, ką keisti – juodraščio neliečiame, klausiame
        veiksmas = "pokalbis"
        pastabos.append("įkeltas naujas dokumentas, kai juodraštis jau parengtas – paklausk, ką konkrečiai iš jo įtraukti į juodraštį")
    elif turi_jd:
        veiksmas = "taisyti" if ketinimas in ("taisyti", "informacija", "rasyti_juodrasti") else "pokalbis"
    elif dok and b.get("dokumento_rezimas") == "atnaujinti":
        veiksmas = "atnaujinti"
    elif ketinimas == "rasyti_juodrasti" and _uzpildyta(b, "pirkimo_objektas"):
        veiksmas = "juodrastis"
    elif not truksta:
        if numatytieji and not b.get("_numatytieji_pasiulyti"):
            veiksmas = "pokalbis"
            siulyti_numatytuosius = True
            b["_numatytieji_pasiulyti"] = True
        else:
            veiksmas = "juodrastis"
    else:
        veiksmas = "pokalbis"

    # priminimas „rašyk juodraštį“: tik vieną kartą, ne pirmame atsakyme ir tik kai trūksta nebedaug
    ejimas = b.get("_ejimas", 0)
    ejimas = ejimas if isinstance(ejimas, int) and not isinstance(ejimas, bool) else 0
    priminti = False
    if (veiksmas == "pokalbis" and not turi_jd and ejimas >= 1 and 0 < len(truksta) <= 2 and _uzpildyta(b, "pirkimo_objektas")
            and not b.get("_juodrastis_primintas") and ketinimas != "naujas_pirkimas" and not patvirtinti_nauja):
        priminti = True
        b["_juodrastis_primintas"] = True
    b["_ejimas"] = ejimas + 1

    # Word failui būtinas kainodaros būdas (pagal jį parenkamas šablonas). Jei jo nėra – klausimą raidėmis užduoda kodas
    # (po juodraščio arba Word klaidos), o kitame žingsnyje atsakymą „a“–„d“ supranta be analizės modelio.
    word_truksta = ""
    if veiksmas in ("juodrastis", "taisyti", "atnaujinti", "generuoti") and not b.get("kainodara_tipas"):
        word_truksta = KAIN_KLAUSIMAS
        b["_klausta"] = "kainodara_tipas"
    taisymo_nurodymas = str(a.get("taisymo_nurodymas", "") or "")
    if kain_atsakyta:
        taisymo_nurodymas = ("Kainodaros būdas – " + KAIN_PAVADINIMAI.get(kain_atsakyta, kain_atsakyta) + ". Pagal tai sutvarkyk "
                             "3 skyriaus eilutę „Kainodara:“ ir 6.1.1 punktą (sakinį apie maksimalią Sutarties vertę), daugiau nieko nekeisk.")
    truksta_zmogui = ", ".join(TRUMPAI.get(k, t) for k, t in truksta)

    if veiksmas == "patvirtinti":
        patv = True
    elif veiksmas in ("juodrastis", "taisyti", "atnaujinti"):
        patv = False
    else:
        patv = bool(patvirtinta) and ketinimas != "naujas_pirkimas"

    objektas = str(b.get("pirkimo_objektas", "") or "")
    reikia_paieskos = (not s_done and bool(objektas.strip()) and veiksmas in ("pokalbis", "juodrastis")
                       and b.get("dokumento_rezimas") != "atnaujinti")
    kb = " ".join(x for x in [objektas, "techninė specifikacija", b.get("pirkimo_rusis", ""),
                               str(b.get("kainodara_tipas", "")).replace("_", " ")] if x).strip()

    busena_txt = json.dumps(b, ensure_ascii=False)
    if len(busena_txt) > 60000:  # apsauga: per didel\u0117 b\u016bsena užblokuotų visą pokalbį
        for k in sorted(TEKSTAS, key=lambda x: -len(str(b.get(x, "")))):
            if len(busena_txt) <= 60000:
                break
            if isinstance(b.get(k), str) and len(b[k]) > 3000:
                b[k] = b[k][:3000] + " [\u2026 sutrumpinta]"
                busena_txt = json.dumps(b, ensure_ascii=False)
        b.pop("_dokumento_faktai", None) if len(busena_txt) > 60000 else None
        busena_txt = json.dumps(b, ensure_ascii=False)
        if len(busena_txt) > 60000:  # paskutinė apsauga – tik žinomi laukai, trumpai
            b = {k: (str(b[k])[:2000] if k in TEKSTAS else b[k]) for k in list(ENUM) + TEKSTAS + ["_pirkimo_budas"] if k in b}
            busena_txt = json.dumps(b, ensure_ascii=False)
    return {
        "busena_nauja": busena_txt,
        "veiksmas": veiksmas,
        "ketinimas": ketinimas,
        "truksta": "\n".join("- " + t + " (" + k + ")" for k, t in truksta) or "(nieko)",
        "numatytieji_truksta": "\n".join("- " + t for k, t in numatytieji) or "(nieko)",
        "siulyti_numatytuosius": "taip" if siulyti_numatytuosius else "ne",
        "priminti_juodrasti": "taip" if priminti else "ne",
        # ar pokalbio atsakyme juodraščio paminėjimas yra pagrįstas (kitaip pabaigos pasiūlymai pašalinami kodu)
        "leisti_juodrascio_uzuominas": "taip" if (siulyti_numatytuosius or turi_jd or not truksta or ketinimas in (
            "klausimas", "rasyti_juodrasti", "generuoti", "patvirtinti")) else "ne",
        "pastabos": "; ".join(pastabos) + ("" if analize_ok else " (analizės JSON nenuskaitytas)"),
        "taisymo_nurodymas": taisymo_nurodymas,
        "word_truksta": word_truksta,
        "truksta_zmogui": truksta_zmogui,
        "turi_juodrasti": "taip" if turi_jd else "ne",
        "pirkimo_objektas": objektas,
        "pirkimo_rusis": b.get("pirkimo_rusis", ""),
        "kainodara_tipas": b.get("kainodara_tipas", ""),
        "uzsakymo_modelis": b.get("uzsakymo_modelis", ""),
        "skaidymas_i_dalis": b.get("skaidymas_i_dalis", ""),
        "vykdymo_vieta_tipas": b.get("vykdymo_vieta_tipas", ""),
        "dokumento_rezimas": b.get("dokumento_rezimas", ""),
        "pirkimo_budas": budas,
        "kb_uzklausa": kb or (q or "")[:200],
        "reikia_paieskos": reikia_paieskos,
        "ignoruoti_patikra": ignoruoti,
        "patvirtinta_out": patv,
        "juodrastis_out": jd,
        "dokumentas_out": dok,
        "search_done_out": s_done,
        "paieskos_out": paie,
        "vartotojo_tekstai_out": vt,
    }
'''

# ---------------------------------------------------------------------------
# Išskyrimo kodas (juodraštis / taisymas / atnaujinimas)
# ---------------------------------------------------------------------------
_ISSKIRTI_TPL = r'''import re

REZIMAS = "__REZIMAS__"
PABAIGA = ("\n\n---\n✅ Jei viskas tinka – parašykite **tvirtinu**, o Word failui – **generuok**. "
           "Pakeitimus galite rašyti laisva forma, pvz. „5.3 punkte vietoj 5 d.d. – 3 d.d.“.")


def _dalis(t, zyme):
    m = re.search(r"<<<" + zyme + r">>>(.*?)(?=<<<[A-Z_]+>>>|\Z)", t, re.S)
    return m.group(1).strip() if m else ""


def main(tekstas: str, senas: str = "", q: str = "", word_truksta: str = "") -> dict:
    t = tekstas or ""
    qa = (q or "").lower().translate(str.maketrans("ąčęėįšųūž", "aceeisuuz"))
    trumpinti = bool(re.search(r"ismesk|isimk|pasalink|panaikink|istrink|sutrumpink|trumpiau|isbrauk|nereikia|atsisakyk|nebereikia|sujunk|apjunk", qa))
    t = re.sub(r"<{2,3}\s*([A-Za-z_]+)\s*>{2,3}", lambda m: "<<<" + m.group(1).upper() + ">>>", t)
    dok = _dalis(t, "DOKUMENTAS")
    pak = _dalis(t, "PAKEITIMAI")
    past = _dalis(t, "PASTABOS")
    visa = "<<<RODYTI_VISA>>>" in t
    if not dok:
        svarus = re.sub(r"<<<[A-Z_]+>>>", "", t).strip()
        if REZIMAS == "juodrastis" or (len(svarus) > 2500 and not pak):
            dok = svarus
        else:
            dok = (senas or "").strip()
            if not pak:
                pak = svarus
    dok = re.split(r"\n-{3,}\s*\n\s*✅", dok)[0].strip()

    # Apsauga nuo nukirsto atsakymo (max tokens): nežymiai pakeistas dokumentas negali sutrumpėti per pusę
    sen = (senas or "").strip()
    ispejimas = ""
    if REZIMAS != "juodrastis" and len(sen) > 1500 and len(dok) < 0.6 * len(sen) and not visa and not trumpinti:
        dok = sen
        ispejimas = ("⚠️ Atsakymas buvo nepilnas, todėl juodraštis nepakeistas. "
                     "Pakartokite prašymą arba padėkite administratoriui padidinti Max Tokens.")
    if not dok:
        dok = sen

    if REZIMAS == "juodrastis":
        rodyti = dok + ("\n\n" + past if past else "")
    elif REZIMAS == "taisyti":
        rodyti = (pak or "Pakeitimų nereikėjo.") + ("\n\n" + dok if visa else "") + ("\n\n" + past if past else "")
    else:
        rodyti = (pak or "") + ("\n\n" + past if past else "") + ("\n\n" + dok if visa else "")
    if ispejimas:
        rodyti = ispejimas + "\n\n" + rodyti
    rodyti = rodyti.strip()
    if len(rodyti) > 78000:  # Dify Code mazgo eilut\u0117s riba ~80 000 simb.
        rodyti = rodyti[:78000] + "\n\n[\u2026 tekstas sutrumpintas rodymui; visas juodra\u0161tis i\u0161saugotas]"
    sablono = ("\n\nℹ️ Eilutės „[Šablono …]“ žymi standartinį Go Vilnius šablono tekstą – Word dokumente jis bus įrašytas pilnas. "
               "Visa kita į Word perkeliama pažodžiui, su ta pačia numeracija.") if "[Šablon" in rodyti else ""
    pabaiga = PABAIGA
    if (word_truksta or "").strip():  # be kainodaros Word nesugeneruojamas – klausimas raidėmis (atsakymą supranta kodas)
        pabaiga = ("\n\n---\n✅ Juodraštis išsaugotas. " + word_truksta.strip()[:1500] +
                   "\n\nTada Word failui parašykite **generuok**. Kitus pakeitimus galite rašyti laisva forma.")
    return {"juodrastis": dok[:80000], "rodyti": rodyti + sablono + pabaiga, "patvirtinta": False}
'''


import robust_src as _R  # noqa: E402
SPRENDIMAS_CODE = SPRENDIMAS_CODE.replace("__ROBUST__", _R.FUZZY_SRC + _R.SKAICIUS_SRC)


def isskirti_code(rezimas: str) -> str:
    return _ISSKIRTI_TPL.replace("__REZIMAS__", rezimas)


# ---------------------------------------------------------------------------
# Patikros rezultatas
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Pokalbio atsakymo sutvarkymas (po LLM Pokalbis)
# ---------------------------------------------------------------------------
VALYTI_CODE = r'''import re

PRIMINIMAS = ("Jei likusių dalykų dabar nežinote, parašykite „rašyk juodraštį“ – parengsiu juodraštį iš turimos informacijos, "
              "o trūkstamas vietas pažymėsiu ⚠️.")
BE_TS = ("Techninės specifikacijos tekstą rengiu kaip juodraštį – tik jis išsaugomas ir perkeliamas į Word. "
         "Parašykite „rašyk juodraštį“ – parengsiu jį iš turimos informacijos, o trūkstamas vietas pažymėsiu ⚠️.")
_OBJ = re.compile(r"juodrašt|juodrast|\bTS\b|technin\w+ specifikacij", re.I)
_SIULO = re.compile(r"parengsiu|paruošiu|parašysiu|sugeneruosiu|pateiksiu|galiu\b|galėsiu|galite (pa)?rašyti|parašykite „|rašyk juodraštį|rasyk juodrasti|"
                    r"jei norite|jeigu norite|kai būsite pasiruoš", re.I)
# modelio sugalvotos komandos („Galite rašyti „generuok““, „pakanka parašyti: „Word““), kai juodraščio dar nėra
_KOMANDA = re.compile(r"[„\"“']\s*(generuok\w*|word\w*|tvirtinu)\s*[“\"”']|\b(galite|pakanka|užtenka|tiesiog|tereikia)\b[^.!?\n]{0,40}\b(generuok\w*|word\w*)\b", re.I)
_SVETIMI = re.compile("[\u0530-\u058f\u0590-\u06ff\u0900-\u0dff\u0e00-\u0e7f\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+ ?")
_SKYRIAI = (r"sąvok|savok", r"pirkimo objekt", r"apimt|kiek", r"vykdymo viet|vieta\b|pristatymo viet", r"reikalavim|aprašym|aprasym",
            r"tvark|termin|pristatym", r"kokyb|trūkum|trukum", r"apmokėjim|apmokejim", r"aplinkosaug", r"skaidym")


def _atrodo_kaip_ts(t):
    # visas TS tekstas pokalbyje (ne klausimai): antraštė arba bent 4 numeruoti skyriai su TS skyrių pavadinimais
    if len(t) < 1500:
        return False
    if re.search(r"(?im)^\W*techninė specifikacija\W*$", t) and len(t) > 2500:
        return True
    ant = [m.group(1) for m in re.finditer(r"(?m)^\s*(?:#+\s*)?\**\d{1,2}\.\s+([^\n?]{3,90})$", t)]
    temos = {i for x in ant for i, p in enumerate(_SKYRIAI) if re.search(p, x, re.I)}
    return len(t) > 3000 and len(ant) >= 4 and len(temos) >= 4


def main(tekstas: str = "", priminti: str = "ne", leisti: str = "taip", turi_jd: str = "taip", truksta: str = "") -> dict:
    orig = tekstas or ""
    t = orig.strip()
    # 0) pokalbyje parašytas visas TS tekstas niekur neišsaugomas ir į Word nepatenka – vietoj jo paaiškinimas
    if turi_jd != "taip" and _atrodo_kaip_ts(t):
        return {"tekstas": BE_TS}
    # 1) vidiniai laukų pavadinimai skliaustuose, pvz. „(viduje: uzsakymo_modelis; …)“ ar „(pirkimo_rusis)“
    t = re.sub(r"[ \t]*\([^()\n]*\b[a-z]{3,}_[a-z_]{2,}\b[^()\n]*\)", "", t)
    # 2) kitų rašmenų intarpai (modelio klaida, pvz. armėniškas žodis lietuviškame sakinyje)
    t = _SVETIMI.sub("", t)
    # 3) kol juodraščio nėra – jokių „generuok“ / „Word“ komandų (Word kuriamas tik iš juodraščio)
    if turi_jd != "taip":
        eil = []
        for ln in t.split("\n"):
            if _KOMANDA.search(ln):
                sak = [x for x in re.split(r"(?<=[.!?…])\s+", ln) if not _KOMANDA.search(x)]
                ln = " ".join(sak)
                if not ln.strip():
                    continue
            eil.append(ln)
        t = re.sub(r"\n{3,}", "\n\n", "\n".join(eil)).strip()
    # 4) atsakymo pabaigos pasiūlymai rašyti juodraštį, kai tam dar ne laikas (trūksta pagrindinių duomenų)
    if leisti != "taip":
        eil = t.split("\n")
        while eil:
            pask = eil[-1].strip()
            if not pask or re.fullmatch(r"[-–—*_ ]+", pask):
                eil.pop()
                continue
            sak = re.split(r"(?<=[.!?…])\s+", pask)
            pasalinta = False
            while sak and _OBJ.search(sak[-1]) and _SIULO.search(sak[-1]) and not sak[-1].rstrip().endswith(("?", ":")):
                sak.pop()
                pasalinta = True
            if not pasalinta:
                break
            if sak:
                eil[-1] = " ".join(sak)
                break
            eil.pop()
        t = "\n".join(eil).rstrip()
    if not t:
        t = orig.strip()
    # 5) priminimą, kai jam laikas, prideda kodas – visada tuo pačiu tekstu, su tuo, ko dar trūksta, ir tik vieną kartą per pirkimą
    if priminti == "taip" and "rašyk juodraštį" not in t:
        t += "\n\n" + (("Dar nežinoma: " + truksta.strip() + ". ") if (truksta or "").strip() else "") + PRIMINIMAS
    # 6) atsakymas be klausimo, nors juodraščio nėra ir dar kai ko trūksta – vartotojas turi žinoti, ką daryti toliau
    elif turi_jd != "taip" and (truksta or "").strip() and "?" not in t and "rašyk juodraštį" not in t:
        t += ("\n\nDar nežinoma: " + truksta.strip()[:300] + ". Jei žinote – parašykite; jei ne – parašykite „rašyk juodraštį“, "
              "o trūkstamas vietas pažymėsiu ⚠️.")
    return {"tekstas": t[:79000]}
'''

PATIKRA_CODE = r'''import json


def main(raw: str, ignoruoti: bool = False) -> dict:
    t = (raw or "").strip()
    a, b = t.find("{"), t.rfind("}")
    d = {}
    if a != -1 and b > a:
        try:
            d = json.loads(t[a:b + 1])
        except Exception:
            d = {}
    if not isinstance(d, dict):
        d = {}

    def _sarasas(v):
        if isinstance(v, str):
            v = [v]
        if not isinstance(v, list):
            return []
        return [str(x)[:600] for x in v if x is not None and str(x).strip()][:20]
    krit = _sarasas(d.get("kritines"))
    past = _sarasas(d.get("pastabos"))
    kritines = "\n".join("- " + x for x in krit)
    pastabos = ""
    if past or (krit and ignoruoti):
        pastabos = "\U0001F50E Peržiūrėkite:\n" + "\n".join("- " + x for x in (krit + past))
    return {"blokuoti": bool(krit) and not bool(ignoruoti), "kritines": kritines, "pastabos": pastabos}
'''
