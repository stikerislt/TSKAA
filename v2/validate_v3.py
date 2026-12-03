# -*- coding: utf-8 -*-
# Dify Code mazgas „Validate Spec JSON“ (v3): patvirtintas juodraštis perkeliamas į Word laukus PAŽODŽIUI, kodu.
# LLM JSON (raw) – tik pagalbiniai metaduomenys; jei jo nėra ar jis sugadintas, dokumentas vis tiek sudaromas.
import json
import re

# __ROBUST__

SALIS = {
    "paslaugos": {"obj": "Paslaugos", "teik": "Paslaugos teikiamos"},
    "prekes": {"obj": "Prekės", "teik": "Prekės pristatomos"},
    "darbai": {"obj": "Darbai", "teik": "Darbai atliekami"},
}
KAINODAROS = ["fiksuoto_ikainio", "fiksuotos_kainos", "kintamo_ikainio", "islaidu_atlyginimo", "misri"]
ENUMAI = {
    "pirkimo_rusis": ["prekes", "paslaugos", "darbai"],
    "kainodara_tipas": KAINODAROS,
    "uzsakymo_modelis": ["vienkartinis", "periodinis_fiksuotas", "periodinis_pagal_uzsakymus", "misrus"],
    "skaidymas_i_dalis": ["taip", "ne"],
    "vykdymo_vieta_tipas": ["adresas", "uzsakovo_patalpos", "tiekejo_patalpos", "nuotolinis", "derinama"],
}
KAINODAROS_NUMATYTA = {
    "fiksuotos_kainos": "Tiekėjas pasiūlyme nurodo bendrą fiksuotą kainą visai pirkimo apimčiai.",
    "fiksuoto_ikainio": "Tiekėjas pasiūlyme nurodo kiekvienos 1 lentelės pozicijos įkainį be PVM.",
    "kintamo_ikainio": "Tiekėjas pasiūlyme nurodo nuolaidą nuo viešai skelbiamo kainoraščio kainų.",
    "islaidu_atlyginimo": "Tiekėjas pasiūlyme nurodo įkainius; trečiųjų šalių išlaidos atlyginamos pagal faktiškai patirtas ir dokumentais pagrįstas išlaidas.",
    "misri": "Tiekėjas pasiūlyme nurodo fiksuotą kainą apibrėžtai apimčiai ir įkainius pagal poreikį perkamai daliai.",
}
ATITIKTIS = "Pirkimo objektas atitinka visus šio skyriaus reikalavimus."  # pagal šį tekstą Word formatavimas pašalina lentelę
SEKCIJOS = [  # (raktas, Word skyriaus numeris, antraštės požymis be diakritikų) – tvarka svarbi
    ("savokos", 1, r"savok|sutrumpin"),
    ("skaidymas", 2, r"skaidym"),
    ("aplinkosauga", 7, r"aplinkosaug|aplikosaug|aplinkos apsaug"),
    ("apmokejimas", 8, r"apmok|atsiskaitym"),
    ("kiekiai", 3, r"objektas ir kiek|kiekiai|kainodar"),
    ("vieta", 5, r"\bvieta\b|\bvietos\b"),
    ("tvarka", 6, r"tvarka|termin"),
    ("aprasymas", 4, r"aprasym|reikalavim|uzduot|apimtis"),
]
SEK_NR = {k: n for k, n, _ in SEKCIJOS}
TRUMPOS_ANTRASTES = (r"^(ne)?skaidymas( i dalis)?$|^kainodara$|^vykdymo vieta$|^apmokejimo salygos.*$|"
                     r"^aplinkosaug\w*( reikalavimai)?$|^savokos.*$|^vykdymo tvarka.*$|"
                     r"^pirkimo objekt\w* aprasymas$|^pirkimo objektas ir kiekiai$|^techniniai reikalavimai$")
STANDARTINES_SAVOKOS = ("uzsakovas", "tiekejas", "teikejas", "sutartis", "pirkimo sutartis", "rangovas")
OBJEKTO_SAVOKOS = ("pirkimo objektas", "paslaugos", "prekes", "darbai")
SABLONO_TEKSTAI = []  # __SABLONO_TEKSTAI__ (įrašoma kuriant DSL: neutralių Word šablonų statiniai sakiniai)


def _t(d, k):
    v = d.get(k, "")
    return "" if v is None else str(v).strip()


def _eur(x):
    s = "{:,.2f}".format(x).replace(",", " ").replace(".", ",")
    return s[:-3] if s.endswith(",00") else s


def _json(raw):
    t = (raw or "").strip()
    a, b = t.find("{"), t.rfind("}")
    if a == -1 or b <= a:
        return {}
    try:
        d = json.loads(t[a:b + 1])
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _svarus(s):
    """Markdown žymų pašalinimas iš eilutės."""
    s = (s or "").replace("\t", " ").replace(" ", " ")
    s = re.sub(r"\*\*|__|`", "", s)
    s = re.sub(r"^\s*#+\s*", "", s)
    return re.sub(r"[ ]{2,}", " ", s).strip()


def _zodziai(s):
    return [w[:6] for w in re.findall(r"[a-z0-9]+", _ascii(s)) if len(w) > 2]


def _sablono(s):
    """Ar eilutė dubliuoja Word šablono statinį sakinį (jo perkelti nereikia). 2 – tai „[Šablono …]“ vietos žymė."""
    if re.search(r"\[[^\]]*(šablon|sablon)[^\]]*\]\.?\s*$", s.strip(), re.I) and len(re.sub(r"\[[^\]]*\]", "", s)) < 40:
        return 2
    z = _zodziai(s)
    if len(z) < 5:
        return False
    zs = set(z)
    # Eilutė laikoma šablono dublikatu, kai bent 75 % jos žodžių priklauso atpažintiems šablono sakiniams. Taip atpažįstama ir
    # ilga eilutė iš kelių šablono sakinių (pvz. visa aplinkosaugos pastraipa), ir senesnė to paties sakinio formuluotė,
    # o eilutė, kurioje šalia šablono sakinio yra vartotojo turinio, paliekama.
    dengia = set()
    for fp in SABLONO_TEKSTAI:
        f = fp.split()
        if len(f) < 5:
            continue
        pr = f[:12]
        if sum(1 for w in f if w in zs) >= 0.8 * len(f) or (len(f) > 12 and sum(1 for w in pr if w in zs) >= 0.8 * len(pr)):
            dengia.update(f)
    return bool(dengia) and sum(1 for w in z if w in dengia) >= 0.75 * len(z)


def _antraste(line):
    """Skyriaus antraštė -> (raktas, tekstas); raktas: sekcijos raktas | 'kita' | 'titulas'. Kitaip None."""
    raw = (line or "").strip()
    if not raw or raw.startswith("|"):
        return None
    md = raw.startswith("#")
    t = re.sub(r"^#+\s*", "", raw)
    bold = t.startswith("**") and t.rstrip(" :").endswith("**")
    t = _svarus(t)
    if re.match(r"^\d{1,2}\.\d", t):
        return None
    m = re.match(r"^(\d{1,2}[a-z]?)\s*[.)]\s*(\S.*)$", t)
    su_dvitaskiu = t.rstrip().endswith(":")
    body = (m.group(2) if m else t).strip().rstrip(":").strip()
    if not body or len(body) > 90 or body[-1] in ".;,":
        return None
    raides = [c for c in body if c.isalpha()]
    if len(raides) < 5:
        return None
    didz = sum(1 for c in raides if c.isupper()) / float(len(raides))
    a = _ascii(body)
    if re.search(r"^technin\w* specifikacij", a) and len(a.split()) <= 4:
        return ("titulas", body)
    stipri = didz >= 0.75 or md or (bold and bool(m))
    if not stipri:
        # mišrių raidžių antraštės: tik sunumeruotos („3. Pirkimo objekto aprašymas“), pusjuodės žinomos arba tiksliai žinomos trumpos
        zinoma = any(re.search(p, a) for _, _, p in SEKCIJOS)
        # „4.2“ tipo ar dvitaškiu užbaigta eilutė („1. Reikalavimai apžvalgai:“) – poskyris, ne skyriaus antraštė
        if su_dvitaskiu or not (((m or bold) and zinoma and len(body.split()) <= 8) or re.match(TRUMPOS_ANTRASTES, a)):
            return None
    for key, _, pat in SEKCIJOS:
        if re.search(pat, a):
            return (key, body)
    if not (m or md):
        return None  # nenumeruota neatpažinta didžiųjų raidžių eilutė (pvz. „SVARBU“) lieka paprasta teksto eilute
    return ("kita", body)


def _skaidyti(juodrastis):
    """Juodraštis -> (pavadinimas, [(raktas, antraštė, [eilutės])], [įžangos eilutės])."""
    eil = [x.rstrip() for x in (juodrastis or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    sek, dabar, izanga, pavadinimas, laukia_pav = [], None, [], "", False
    for ln in eil:
        if not ln.strip() or re.match(r"^\s*-{3,}\s*$", ln):
            continue
        h = _antraste(ln)
        if h and h[0] == "titulas":
            laukia_pav = True
            continue
        if h:
            dabar = [h[0], h[1], []]
            sek.append(dabar)
            laukia_pav = False
            continue
        if laukia_pav and dabar is None:
            t = _svarus(ln).strip(" „“\"")
            if t and len(t) <= 90 and not re.match(r"^\d", t):
                pavadinimas = t
                laukia_pav = False
                continue
        laukia_pav = False
        if dabar is None:
            izanga.append(_svarus(ln))
        else:
            dabar[2].append(ln)
    return pavadinimas, sek, izanga


def _lentele_eil(ln):
    c = [x.strip() for x in ln.strip().strip("|").split("|")]
    return [_svarus(x) for x in c]


def _elementai(lines):
    """Skyriaus eilutės -> elementai: {'t': tekstas, 'k': 'num'|'bul'|'plain', 'sen': '3.2.1'} arba {'tbl': [[langeliai]]}."""
    out, tbl = [], None
    for ln in lines:
        s = ln.strip()
        if s.startswith("|"):
            if re.match(r"^\|?[\s:|-]+\|?$", s):
                continue
            if tbl is None:
                tbl = []
                out.append({"tbl": tbl})
            tbl.append(_lentele_eil(s))
            continue
        tbl = None
        t = _svarus(s)
        if not t:
            continue
        m = re.match(r"^(\d{1,2}(?:\.\d{1,3})+)\.?\)?\s+(\S.*)$", t) or re.match(r"^(\d{1,2})[.)]\s+(\S.*)$", t)
        if m:
            out.append({"t": m.group(2).strip(), "k": "num", "sen": m.group(1), "n": len(m.group(1).split("."))})
            continue
        m = re.match(r"^(?:[-–—•*·▪●○]|[a-z]\))\s+(\S.*)$", t)
        if m:
            out.append({"t": m.group(1).strip(), "k": "bul", "sen": ""})
            continue
        out.append({"t": t, "k": "plain", "sen": ""})
    return out


def _lygiai(el):
    """Priskiria hierarchijos lygį (1 = aukščiausias) kiekvienam teksto elementui."""
    nums = [e["n"] for e in el if e.get("k") == "num"]
    base = min(nums) if nums else 1
    pask_num, pask = 0, 0  # paskutinio numeruoto ir paskutinio ne sąrašo elemento lygis
    pask_dvitaskis, po_saraso = False, False
    for e in el:
        if "tbl" in e:
            continue
        if e["k"] == "num":
            lv = e["n"] - base + 1
            pask_num = lv
            pask = lv
        elif e["k"] == "bul":
            lv = (pask or 0) + 1
        else:  # paprasta eilutė: po „…:“ – papunktis; po pasibaigusio sąrašo – to paties lygio punktas
            lv = (pask_num + 1) if (pask_num and pask_dvitaskis and not po_saraso) else max(pask_num, 1)
            pask = lv
        e["lv"] = max(1, lv)
        po_saraso = e["k"] == "bul"
        if e["k"] != "bul":
            pask_dvitaskis = e["t"].rstrip().endswith(":")
    # negalima peršokti lygio
    prev = 0
    for e in el:
        if "tbl" in e:
            continue
        if e["lv"] > prev + 1:
            e["lv"] = prev + 1
        prev = e["lv"]
    return el


def _numeruoti(el, sek_nr, pradzia=1, zemelapis=None):
    """Suteikia naujus numerius („4.2.1.“) pagal lygius; pildo senų -> naujų numerių žemėlapį."""
    sk = [pradzia - 1]
    for e in el:
        if "tbl" in e:
            continue
        lv = e["lv"]
        while len(sk) < lv:
            sk.append(0)
        del sk[lv:]
        sk[lv - 1] += 1
        e["nr"] = str(sek_nr) + "." + ".".join(str(x) for x in sk)
        if zemelapis is not None and e.get("sen"):
            zemelapis.setdefault(e["sen"], e["nr"])
    return el


def _nuorodos(tekstas, zemelapis):
    """Vidinių nuorodų („pagal 3.2 punktą“, „7.2–7.4 papunkčiuose“, „punkte 4.2“, „6 skyriuje“) numerių atnaujinimas pakeitus
    numeraciją. Kiekvienas numeris keičiamas vieną kartą (vienu praėjimu), todėl grandinės 4.3 -> 4.2 -> 4.5 nesusidaro."""
    if not zemelapis:
        return tekstas
    sk = {k[1:]: v for k, v in zemelapis.items() if k.startswith("§") and k[1:] != v}
    if sk:
        tekstas = re.sub(r"(?<![\d.,])(\d{1,2})(?=(?:\s*(?:ir|bei|arba|[–—-]|,)\s*\d{1,2})*\s+skyri(?:uje|aus|uose)\b)",
                         lambda m: sk.get(m.group(1), m.group(1)), tekstas)
    jungtis = r"(?:\s*(?:ir|bei|arba|[–—-]|,)\s*\d+(?:\.\d+)+\.?)*"
    rx = (r"(?<![\d.])(\d+(?:\.\d+)+)(?=\.?" + jungtis + r"\s*(?:punkt|p\.|papunk|dal[iy]|lentel))"   # numeris (sąrašas, intervalas) prieš žodį
          r"|((?:punkt\w*|papunk\w*)\s+)(\d+(?:\.\d+)+" + jungtis + r")")                              # numeris po žodžio

    def rep(m):
        if m.group(1):
            return zemelapis.get(m.group(1), m.group(1))
        return m.group(2) + re.sub(r"\d+(?:\.\d+)+", lambda x: zemelapis.get(x.group(0), x.group(0)), m.group(3))
    return re.sub(rx, rep, tekstas)


def _stulpeliai(antraste):
    """Lentelės stulpelių atpažinimas pagal antraštę -> {'nr','pav','kiek','mat','reiksme'} indeksai."""
    ix = {}
    for i, c in enumerate(antraste):
        a = _ascii(c)
        if re.search(r"^eil|^nr|^#$|^no\b", a) and "nr" not in ix:
            ix["nr"] = i
        elif re.search(r"kiek|skaic|apimt", a) and "kiek" not in ix:
            ix["kiek"] = i
        elif re.search(r"\bmat|vienet|vnt", a) and "mat" not in ix:
            ix["mat"] = i
        elif re.search(r"reiksm|rodikl|minimal|vert", a) and "reiksme" not in ix:
            ix["reiksme"] = i
        elif re.search(r"pavadin|paslaug|prek|produkt|licencij|reikalav|parametr|savyb|tema|objekt|pozicij|darb", a) and "pav" not in ix:
            ix["pav"] = i
    return ix


def _lygiagretus(antrastes):
    """Ar stulpelių antraštės žymi lygiagrečias prekes ar grupes („I grupė“ / „II grupė“, „1 dalis“ / „2 dalis“, „A“ / „B“,
    „Nešiojamasis kompiuteris“ / „Stacionarus kompiuteris“), o ne skirtingus požymius („Aprašymas“ / „Įrodymas“)."""
    zod = []
    for a in antrastes:
        z = [w for w in re.findall(r"[a-z]+", _ascii(a)) if len(w) > 1 and not re.fullmatch(r"[ivx]+", w)]
        zod.append(set(w[:5] for w in z))
    if all(not z for z in zod):
        return True
    bendri = set.intersection(*zod) if all(zod) else set()
    return bool(bendri) or all(re.search(r"grup|dal[iy]|tip|variant|model|komplekt|pozicij", _ascii(a)) for a in antrastes)


def _ar_antraste(row):
    a = " ".join(_ascii(c) for c in row)
    return bool(re.search(r"eil|pavadin|reikalav|kiek|mat|reiksm|parametr", a)) and not any(re.search(r"\d{2,}", c) for c in row)


def main(raw: str = "", juodrastis: str = "", busena: str = "") -> dict:
    klaidos, pastabos, neperkelta = [], [], []
    verte_info = ""
    # valdymo simboliai sugadintų Word XML
    juodrastis = re.sub("[\x00-\x08\x0b\x0c\x0e-\x1f\ue000-\uf8ff\ufffe\uffff]", "", juodrastis or "")
    try:
        juodrastis = _kabutes(juodrastis)
    except Exception:
        pass
    meta = _json(raw)
    meta = {str(k): ("" if v is None else v) for k, v in meta.items()}
    b = _json(busena)

    # ---- tipo duomenys: būsena -> LLM metaduomenys ----
    tip = {}
    for k, leid in ENUMAI.items():
        v = _enum_reiksme(k, b.get(k, ""), leid) or _enum_reiksme(k, meta.get(k, ""), leid)
        tip[k] = v
    budas = _t(b, "_pirkimo_budas") or _t(meta, "pirkimo_budas")
    rusis = tip["pirkimo_rusis"] or "paslaugos"
    S = SALIS.get(rusis, SALIS["paslaugos"])
    kt = tip["kainodara_tipas"]
    if not kt:
        klaidos.append("Nenurodytas kainodaros būdas – parašykite vieną raidę: a. Fiksuoti įkainiai; b. Fiksuota kaina; "
                       "c. Kintamas įkainis; d. Išlaidų atlyginimas.")

    pavadinimas, sek, izanga = _skaidyti(juodrastis)
    if not sek and izanga:  # juodraštis be atpažįstamų skyrių – visas tekstas keliamas į aprašymą, kad niekas nedingtų
        sek, izanga = [("aprasymas", "PIRKIMO OBJEKTO APRAŠYMAS", list(izanga))], []
        pastabos.append("Juodraštyje nerasta skyrių antraščių – visas tekstas perkeltas į 4 skyrių.")
    for x in izanga:
        if len(x) > 40:
            neperkelta.append("įžanga prieš pirmą skyrių: " + x)
    grupes = {}
    for key, title, lines in sek:
        grupes.setdefault(key, []).append((title, lines))

    # ---- elementai ir numeracija (pirmas praėjimas – nuorodų žemėlapiui) ----
    zem = {}
    # juodraščio skyriaus numeris -> Word šablono skyriaus numeris (raktas „§N“): juodraštis gali turėti kitokį skyrių skaičių
    for ln in juodrastis.split("\n"):
        h = _antraste(ln)
        m = re.match(r"^(\d{1,2})\s*[.)]", _svarus(re.sub(r"^#+\s*", "", ln.strip()))) if h and h[0] != "titulas" else None
        if m:
            zem.setdefault("§" + m.group(1), str(SEK_NR.get(h[0], 4)))

    # ---- 1. Sąvokos ----
    apibreztis, papildomos_savokos, ne_savokos = "", [], []
    obj_def, rus_def = "", None
    for e in _elementai(sum([l for _, l in grupes.get("savokos", [])], [])):
        if "tbl" in e:
            continue
        m = re.match(r"^(.{2,60}?)\s+[–—-]\s+(.+)$", e["t"])
        terminas = _ascii(m.group(1)).strip(" „“\"") if m else ""
        if m and terminas == "pirkimo objektas":
            obj_def = m.group(2).strip()
        elif m and terminas in OBJEKTO_SAVOKOS:
            # „Prekės – …“ / „Paslaugos – …“: jei yra ir atskira „Pirkimo objektas“ sąvoka, tai papildoma sąvoka (ji neprarandama);
            # jei „Pirkimo objektas“ neapibrėžtas – pirmoji tokia sąvoka naudojama kaip jo apibrėžtis
            if rus_def is None:
                rus_def = (e["t"], m.group(2).strip(), terminas)
            papildomos_savokos.append(e["t"])
        elif m and terminas in STANDARTINES_SAVOKOS:
            continue
        elif _sablono(e["t"]):
            continue
        elif m:
            papildomos_savokos.append(e["t"])
        else:  # 1 skyriuje atsidūrusi eilutė, kuri nėra sąvoka – keliama į aprašymą, kad nedingtų
            ne_savokos.append(e["t"])
    if obj_def:
        apibreztis = obj_def
    elif rus_def:
        apibreztis = rus_def[1]
        papildomos_savokos.remove(rus_def[0])
        rus_def = None
    if not apibreztis:
        apibreztis = _t(meta, "pirkimo_objekto_apibreztis") or _t(b, "pirkimo_objektas")
    apibreztis = re.sub(r"\s*\(toliau\s*[–-][^)]*\)\s*\.?\s*$", "", apibreztis).strip().rstrip(".")
    apibreztis = re.sub(r"^pirkimo objektas\s*[–—-]\s*", "", apibreztis, flags=re.I)
    if not apibreztis:
        klaidos.append("Juodraštyje nerastas pirkimo objekto apibrėžimas (1 skyrius, „Pirkimo objektas – …“).")
    # „(toliau – Prekės)“ nerašoma, jei ta pati sąvoka juodraštyje apibrėžta atskirai
    atskira = bool(rus_def) and rus_def[2] == _ascii(S["obj"])
    apib_tekstas = apibreztis + ("." if atskira else " (toliau – " + S["obj"] + ").")
    for i, sv in enumerate(papildomos_savokos):
        apib_tekstas += "\n1." + str(5 + i) + ". " + sv

    if ne_savokos:
        sek = [("aprasymas", "", ne_savokos)] + list(sek)

    # 4 skyrius: aprašymas + visi neatpažinti skyriai (kad niekas nedingtų)
    # (keli juodraščio skyriai, priskirti aprašymui, tiesiog tęsiami iš eilės; neatpažintas skyrius gauna poskyrio antraštę)
    apr = []
    for key, title, lines in sek:
        if key not in ("aprasymas", "kita"):
            continue
        e = _elementai(lines)
        if not e:
            continue
        e = _lygiai(e)
        gryna = re.search(r"aprasym|^technin\w* reikalavim\w*$|^reikalavimai$|^$", _ascii(title).strip())
        if key == "kita" or not gryna:  # antraštė, kuri nėra tiesiog skyriaus pavadinimas, išsaugoma kaip poskyrio pavadinimas
            apr.append({"t": (title.capitalize() if title.isupper() else title).rstrip(":") + ":", "k": "num", "sen": "", "lv": 1})
            for x in e:
                if "tbl" not in x:
                    x["lv"] += 1
        apr += e

    def filtruoti(el, sek_pav):
        out = []
        for e in el:
            if "tbl" in e:
                out.append(e)
                continue
            sb = _sablono(e["t"])
            if sb:
                if sb is True:
                    neperkelta.append(sek_pav + " (jau yra šablone): " + e["t"])
                continue
            out.append(e)
        return out

    apr = filtruoti(apr, "aprašymas")

    # ---- pavadinimas ----
    pav = pavadinimas or _t(meta, "pirkimo_pavadinimas")
    if not pav:
        pav = " ".join((apibreztis or _t(b, "pirkimo_objektas") or "Techninė specifikacija").split()[:6])
    pav = re.sub(r"[\\/:*?\"<>|]+", " ", pav).strip(" .„“")[:70].strip() or "Techninė specifikacija"

    # ---- 2. Skaidymas ----
    sk_el = filtruoti([e for e in _elementai(sum([l for _, l in grupes.get("skaidymas", [])], [])) if "tbl" not in e], "skaidymas")
    sk_el = [e for e in sk_el if not re.match(r"^(pastaba|⚠️?\s*\[)", e["t"], re.I)]
    skaidymas = "\n".join(("2." + str(i + 1) + ". " if i else "") + e["t"] for i, e in enumerate(sk_el))
    be_pagrindimo = not skaidymas or bool(re.match(r"^pirkim\w*( objektas)? i dalis neskaidom\w*\.?$", _ascii(skaidymas).strip()))
    if budas == "tarptautinis" and tip["skaidymas_i_dalis"] != "taip" and be_pagrindimo and skaidymas:
        klaidos.append("Tarptautiniam pirkimui reikia neskaidymo į dalis pagrindimo (VPĮ 28 str. 2 d.) – parašykite priežastį, "
                       "ir ji bus įrašyta į 2 skyrių.")
    if not skaidymas:
        if budas == "tarptautinis" and tip["skaidymas_i_dalis"] != "taip":
            klaidos.append("Tarptautiniam pirkimui reikia neskaidymo į dalis pagrindimo (VPĮ 28 str. 2 d.) – parašykite priežastį, "
                           "ir ji bus įrašyta į 2 skyrių.")
        elif tip["skaidymas_i_dalis"] == "taip":
            klaidos.append("Pirkimas skaidomas į dalis, bet juodraštyje nėra skyriaus su dalimis – paprašykite jį įrašyti.")
        skaidymas = "Pirkimo objektas į dalis neskaidomas."

    # ---- 3. Objektas ir kiekiai + kainodara ----
    kiek_el = _elementai(sum([l for _, l in grupes.get("kiekiai", [])], []))
    prekes, kain = [], []
    # kiekių lentelės: pirmoji visada; kitos – jei jų antraštė turi pavadinimą ir kiekį arba sutampa su pirmosios (pvz. atskira
    # lentelė kiekvienai pirkimo daliai). Visos jos sujungiamos į vieną Word lentelę:
    #  - eilutė prieš pat lentelę (dalies pavadinimas) tampa grupės eilute be numerio;
    #  - trumpos eilutės tarp lentelių (pvz. pastaba prie dalies) – pastabos eilute toje pačioje vietoje, kad neprarastų konteksto.
    # Kitokia lentelė (pvz. įkainių, kurią pildo Tiekėjas) Word šablone vietos neturi ir perkeliama eilutėmis į kainodaros bloką.
    def _ne_etikete(t):
        a_ = _ascii(t)
        return bool(re.match(r"^(\d+\s+)?lentele\.?$", a_) or re.match(r"^(perkam|pirkimo objekta sudaro)", a_)
                    or re.match(r"^kainodara\s*:", a_) or _sablono(t) or len(t) > 220
                    or not re.sub(r"⚠️?\s*\[[^\]]*\]", "", t).strip(" .:;–-"))

    kiekiu_idx, etiketes, pastabu_idx, pirma_ant = [], set(), set(), None
    for i, e in enumerate(kiek_el):
        if "tbl" in e and e["tbl"]:
            ant0 = e["tbl"][0] if _ar_antraste(e["tbl"][0]) else None
            ix0 = _stulpeliai(ant0) if ant0 else {}
            if not kiekiu_idx:
                pirma_ant = [_ascii(x) for x in ant0] if ant0 else None
            if (not kiekiu_idx or ("pav" in ix0 and "kiek" in ix0)
                    or (ant0 and pirma_ant and [_ascii(x) for x in ant0] == pirma_ant)):
                kiekiu_idx.append(i)
    if len(kiekiu_idx) >= 2:
        for i in kiekiu_idx:
            if i > 0 and "t" in kiek_el[i - 1] and not _ne_etikete(kiek_el[i - 1]["t"]):
                etiketes.add(i - 1)
        for i in range(kiekiu_idx[0] + 1, kiekiu_idx[-1]):
            e = kiek_el[i]
            if ("t" in e and i not in etiketes and len(e["t"]) <= 400
                    and not _sablono(e["t"]) and not re.match(r"^(kainodara\s*:|(\d+\s+)?lentele\.?$)", _ascii(e["t"]))):
                pastabu_idx.add(i)
        # žymos (⚠️ [...]) iškart po paskutinės lentelės priklauso jos daliai
        i = kiekiu_idx[-1] + 1
        while i < len(kiek_el) and "t" in kiek_el[i] and not re.sub(r"⚠️?\s*\[[^\]]*\]", "", kiek_el[i]["t"]).strip(" .:;–-") \
                and not _sablono(kiek_el[i]["t"]):
            pastabu_idx.add(i)
            i += 1
    # nuorodos į juodraščio 3 skyriaus papunkčius, kurie Word dokumente tapo 1 lentelės eilutėmis, nukreipiamos į 3.1 punktą
    for i in sorted(etiketes | pastabu_idx):
        sen = kiek_el[i].get("sen") or ""
        dal = sen.split(".")
        for n in range(len(dal), 1, -1):
            zem.setdefault(".".join(dal[:n]), "3.1")
    for i, e in enumerate(kiek_el):
        if i in etiketes or i in pastabu_idx:
            prekes.append({"prek_eil": " ", "prek_pavadinimas": e["t"].rstrip().rstrip(":"),
                           "prek_kiekis": " ", "prek_matas": " "})
            continue
        if "tbl" in e:
            rows = e["tbl"]
            if not rows:
                continue
            ant = rows[0] if _ar_antraste(rows[0]) else None
            ix = _stulpeliai(ant) if ant else {}
            duom = rows[1:] if ant else rows
            if i in kiekiu_idx:
                for r in duom:
                    kiti = [j for j in range(len(r)) if j != ix.get("nr", -1)]
                    if "nr" not in ix and len(r) >= 3 and re.match(r"^\d+\.?$", r[0]):
                        kiti = list(range(1, len(r)))
                    ip = ix.get("pav", kiti[0] if kiti else 0)
                    ik = ix.get("kiek", kiti[1] if len(kiti) > 1 else -1)
                    im = ix.get("mat", kiti[2] if len(kiti) > 2 else -1)
                    pv = r[ip] if 0 <= ip < len(r) else ""
                    if not pv or re.match(r"^(viso|iš viso|is viso|suma)\b", pv, re.I):
                        continue
                    # stulpeliai, kuriems Word lentelėje vietos nėra (planas, laikotarpis, data…) – prie pavadinimo, kad niekas nedingtų
                    naud = {ip, ik, im, ix.get("nr", -1)} | ({0} if "nr" not in ix and len(r) >= 3 and re.match(r"^\d+\.?$", r[0]) else set())
                    kitos = []
                    for j, c in enumerate(r):
                        if j in naud or not c:
                            continue
                        h = ant[j] if ant and j < len(ant) else ""
                        kitos.append((h + ": " + c) if h else c)
                    if kitos:
                        pv = pv + " (" + "; ".join(kitos) + ")"
                    kk = (r[ik] if 0 <= ik < len(r) else "").strip(" –-")
                    mm = (r[im] if 0 <= im < len(r) else "").strip(" –-")
                    nn = (r[ix["nr"]] if "nr" in ix and ix["nr"] < len(r) else (r[0] if "nr" not in ix and len(r) >= 3 and re.match(r"^\d+\.?$", r[0]) else "x"))
                    if not kk and not mm and not kitos and not nn.strip(" .–-"):
                        # eilutė be numerio, kiekio ir mato – grupės (pvz. pirkimo dalies) antraštė toje pačioje lentelėje
                        prekes.append({"prek_eil": " ", "prek_pavadinimas": pv, "prek_kiekis": " ", "prek_matas": " "})
                        continue
                    prekes.append({"prek_eil": str(sum(1 for x in prekes if x["prek_eil"].strip()) + 1) + ".", "prek_pavadinimas": pv,
                                   "prek_kiekis": (r[ik] if 0 <= ik < len(r) else "") or " ",
                                   "prek_matas": (r[im] if 0 <= im < len(r) else "") or " "})
            else:
                for r in duom:
                    c = [x for x in r if x]
                    if c:
                        kain.append("– " + "; ".join(c) + (" – nurodo Tiekėjas" if len(c) < len(r) else ""))
            continue
        t = e["t"]
        a = _ascii(t)
        if re.match(r"^(\d+\s+)?lentele\.?$", a) or re.match(r"^(perkam|pirkimo objekta sudaro)", a) and t.rstrip().endswith(":"):
            if e.get("sen"):  # kiekių lentelės įžanga Word šablone visada yra 3.1 punktas
                zem.setdefault(e["sen"], "3.1")
            continue
        sb = _sablono(t)
        if sb:
            if sb is True:
                neperkelta.append("kainodara (jau yra šablone): " + t)
            continue
        t = re.sub(r"^kainodara\s*:\s*", "", t, flags=re.I)
        if t:
            kain.append(("– " if e["k"] == "bul" else "") + t)
    if not prekes:
        for i in range(1, 8):
            pv = _t(meta, "preke_paslauga_" + str(i))
            if pv:
                prekes.append({"prek_eil": str(len(prekes) + 1) + ".", "prek_pavadinimas": pv,
                               "prek_kiekis": _t(meta, "kiekis_" + str(i)) or " ", "prek_matas": _t(meta, "matas_" + str(i)) or " "})
    if not prekes:
        prekes = [{"prek_eil": "1.", "prek_pavadinimas": pav, "prek_kiekis": "1", "prek_matas": "kompl."}]
        pastabos.append("Juodraštyje nerasta kiekių lentelė (3 skyrius) – Word įrašyta viena eilutė, patikslinkite ją.")
    kainodara = "\n".join(kain)
    if not kainodara:
        kainodara = KAINODAROS_NUMATYTA.get(kt, KAINODAROS_NUMATYTA["fiksuotos_kainos"])
    sv = _skaicius(b.get("pirkimo_verte_eur")) or _skaicius(meta.get("sutarties_verte"))
    verte = _eur(sv) if sv else "___"
    desimt = _eur(sv * 0.1) if sv else "___"
    if not sv and kt in ("fiksuoto_ikainio", "kintamo_ikainio", "islaidu_atlyginimo", "misri"):
        pastabos.append("Nenurodyta maksimali sutarties vertė – Word dokumente jos vietoje palikta „___“.")
    elif sv and kt in ("fiksuoto_ikainio", "kintamo_ikainio", "islaidu_atlyginimo", "misri"):
        # vertė į dokumentą įrašoma kodu iš pokalbio duomenų – parodoma šalia nuorodos, kad rašybos klaida būtų pastebėta iš karto
        verte_info = ("Į dokumentą įrašyta maksimali Sutarties vertė – " + _eur(sv) + " Eur be PVM (10 proc. – " + _eur(sv * 0.1) +
                      " Eur). Jei ji neteisinga, parašykite teisingą vertę ir vėl „generuok“.")

    if kt in ("fiksuoto_ikainio", "kintamo_ikainio") and re.search(
            r"(?<![a-z])isipareigoja[^.;\n]{0,80}\b(nupirkti|uzsakyti|isigyti|pirkti)\b[^.;\n]{0,80}\bvis[aą]\b", _ascii(kainodara + "\n" + juodrastis)):
        pastabos.append("Juodraštyje Užsakovas įsipareigoja nupirkti visą kiekį, o pasirinkto įkainių šablono 3 skyriaus standartinėse "
                        "nuostatose rašoma „bus perkamas pagal poreikį“ ir „neįsipareigoja“ – Word faile šios vietos prieštaraus viena "
                        "kitai. Pasitarkite su pirkimų specialistu: arba rinkitės kainodarą „b. Fiksuota kaina“, arba pataisykite "
                        "3 skyriaus nuostatas Word faile.")

    # ---- 4. Aprašymas: pastraipos ir (jei juodraštyje yra) reikalavimų lentelė ----
    req, sekc_kiek = [], sum(1 for e in apr if "tbl" in e)
    for i, e in enumerate(apr):
        if "tbl" not in e:
            continue
        rows = e["tbl"]
        ant = rows[0] if rows and _ar_antraste(rows[0]) else None
        ix = _stulpeliai(ant) if ant else {}
        # eilutė prieš lentelę: etiketė („…:“) – jei lentelių kelios, tampa lentelės sekcijos antrašte
        if i > 0 and "tbl" not in apr[i - 1] and apr[i - 1]["t"].rstrip().endswith(":") and len(apr[i - 1]["t"]) < 120:
            if sekc_kiek > 1:
                req.append({"req_eil": " ", "req_tema": apr[i - 1]["t"].rstrip(": "), "req_reiksme": " "})
            apr[i - 1]["praleisti"] = True
        duom = rows[1:] if ant else rows
        # Keli reikšmių stulpeliai (pvz. „Reikalavimas | I grupė | II grupė“): Word šablono lentelėje yra vienas reikšmės stulpelis
        # ir stulpelis Tiekėjo siūlomai specifikacijai, todėl kiekvienas stulpelis tampa atskira lentelės dalimi su savo antrašte –
        # Tiekėjas kiekvienai grupei pildo atskiras eilutes, ir nesusimaišo, kuri reikšmė kuriai grupei.
        grup = []
        if ant and "reiksme" not in ix:
            be_nr = [j for j in range(len(ant)) if j != ix.get("nr", -1)]
            if "nr" not in ix and len(ant) >= 3 and duom and all(re.match(r"^\d*\.?$", r[0]) for r in duom if r):
                be_nr = be_nr[1:]
            ip0 = ix.get("pav", be_nr[0] if be_nr else 0)
            grup = [j for j in be_nr if j != ip0 and j not in (ix.get("kiek", -1), ix.get("mat", -1)) and ant[j].strip()
                    and not re.search(r"siulom|tiekej|pastab|komentar", _ascii(ant[j]))]
            if len(grup) < 2 or len(ant[ip0]) > 60 or any(len(ant[j]) > 60 for j in grup) or not _lygiagretus([ant[j] for j in grup]):
                grup = []
        if grup:
            for j in grup:
                req.append({"req_eil": " ", "req_tema": ant[j].rstrip(": "), "req_reiksme": " "})
                for r in duom:
                    tema = r[ip0] if ip0 < len(r) else ""
                    reiksme = r[j] if j < len(r) else ""
                    if not tema and not reiksme:
                        continue
                    if not any(r[x] for x in grup if x < len(r)):  # eilutė be reikšmių – potemės antraštė
                        req.append({"req_eil": " ", "req_tema": tema, "req_reiksme": " "})
                    elif reiksme:
                        nr = sum(1 for x in req if x["req_eil"].strip()) + 1
                        req.append({"req_eil": str(nr) + ".", "req_tema": tema or " ", "req_reiksme": reiksme})
            pastabos.append("4 skyriaus lentelė su atskirais stulpeliais (" + ", ".join(ant[j] for j in grup) + ") Word dokumente išdėstyta "
                            "dalimis – po vieną kiekvienam stulpeliui: šablono lentelėje yra vienas reikšmės stulpelis ir stulpelis "
                            "Tiekėjo siūlomai specifikacijai.")
            continue
        for r in duom:
            kiti = [j for j in range(len(r)) if j != ix.get("nr", -1)]
            if "nr" not in ix and len(r) >= 3 and re.match(r"^\d*\.?$", r[0]):
                kiti = list(range(1, len(r)))
            ip = ix.get("pav", kiti[0] if kiti else 0)
            ir = ix.get("reiksme", kiti[1] if len(kiti) > 1 else -1)
            tema = r[ip] if 0 <= ip < len(r) else ""
            reiksme = r[ir] if 0 <= ir < len(r) else ""
            papild = [r[j] for j in kiti if j not in (ip, ir) and j < len(r) and r[j]]
            if papild and not re.search(r"siulom|tiekej", _ascii(" ".join(ant or []))):
                reiksme = "; ".join([x for x in [reiksme] + papild if x])
            if not tema and not reiksme:
                continue
            if tema and not reiksme and len(tema) < 100 and not tema.endswith("."):
                req.append({"req_eil": " ", "req_tema": tema, "req_reiksme": " "})  # sekcijos eilutė
            else:
                nr = sum(1 for x in req if x["req_eil"].strip()) + 1
                req.append({"req_eil": str(nr) + ".", "req_tema": tema or " ", "req_reiksme": reiksme or " "})
    apr_t = [e for e in apr if "tbl" not in e and not e.get("praleisti")]
    _numeruoti(apr_t, 4, 1, zem)
    lent_nr = "4." + str(max([int(e["nr"].split(".")[1]) for e in apr_t if e["lv"] == 1] or [0]) + 1)
    if req:
        for e in apr:
            if "tbl" not in e and e.get("praleisti") and e.get("sen"):
                zem[e["sen"]] = lent_nr

    # ---- 5. Vieta ----
    vt_el = filtruoti(_lygiai([e for e in _elementai(sum([l for _, l in grupes.get("vieta", [])], [])) if "tbl" not in e]), "vieta")
    _numeruoti(vt_el, 5, 1, zem)

    # ---- 6. Vykdymo tvarka: galiojimo punktas atskirai, kiti – pažodžiui ----
    tv = filtruoti(_lygiai([e for e in _elementai(sum([l for _, l in grupes.get("tvarka", [])], [])) if "tbl" not in e]), "vykdymo tvarka")
    gal, kiti_tv, i = [], [], 0
    GAL = r"^(sutartis (isigalioja|galioja|nepratesiama|pratesiama|gali buti prat|negali buti prat)|sutarties (trukme|galiojim|pratesim)|bendra\w* sutarties)"
    while i < len(tv):
        e = tv[i]
        if e["lv"] == 1 and re.search(GAL, _ascii(e["t"])) and len(e["t"]) < 900:
            gal.append(e["t"])
            i += 1
            while i < len(tv) and tv[i]["lv"] > 1:
                gal.append(tv[i]["t"])
                i += 1
            continue
        kiti_tv.append(e)
        i += 1
    _numeruoti(kiti_tv, 6, 2, zem)

    # ---- 7 ir 8 ----
    def papildomi(key, sek_pav):
        el = filtruoti(_lygiai([e for e in _elementai(sum([l for _, l in grupes.get(key, [])], [])) if "tbl" not in e]), sek_pav)
        out = []
        for e in el:
            if not re.sub(r"⚠️?\s*\[[^\]]*\]", "", e["t"]).strip(" .:;–-"):
                neperkelta.append(sek_pav + " (tik žyma be turinio): " + e["t"])
                continue
            out.append(e)
        return out
    apl = papildomi("aplinkosauga", "aplinkosauga")
    apm = papildomi("apmokejimas", "apmokėjimas")
    # standartinį apmokėjimo sakinį (30 d., SABIS) turi šablonas
    apm = [e for e in apm if not (re.search(r"sabis", _ascii(e["t"])) and re.search(r"\b30\b", e["t"]))]
    if not apm:
        apm = [{"t": "Avansas nemokamas.", "k": "plain", "sen": "", "lv": 1}]
    _numeruoti(apl, 7, 2, zem)
    _numeruoti(apm, 8, 2, zem)

    # ---- tekstų surinkimas (su atnaujintomis vidinėmis nuorodomis) ----
    def eilute(e, su_nr=True):
        return ((e["nr"] + ". ") if su_nr else "") + _nuorodos(e["t"], zem)

    bendrieji = [eilute(e) for e in apr_t]
    if req:
        rezimas = "lentele"
        bendrieji.append(lent_nr + ". Techniniai reikalavimai ir Tiekėjo siūlomos reikšmės nurodyti lentelėje:")
    else:
        rezimas = "tekstas"
        req = [{"req_eil": "1.", "req_tema": ATITIKTIS, "req_reiksme": "Atitinka"}]
    if not apr_t and rezimas == "tekstas":
        klaidos.append("Juodraštyje nerasta pirkimo objekto aprašymo ar reikalavimų (4 skyrius) – parašykite „rašyk juodraštį“ "
                       "arba papildykite reikalavimus.")

    if vt_el:
        vieta = "\n".join(eilute(e, su_nr=(j > 0)) for j, e in enumerate(vt_el))
    else:
        vieta = {
            "nuotolinis": S["teik"] + " nuotoliniu būdu.",
            "uzsakovo_patalpos": S["teik"] + " Užsakovo patalpose.",
            "tiekejo_patalpos": S["teik"] + " Tiekėjo patalpose.",
            "derinama": "Vykdymo vietą parenka Tiekėjas ir iš anksto suderina su Užsakovu.",
        }.get(tip["vykdymo_vieta_tipas"], "Vykdymo vieta: ___.")
        pastabos.append("Juodraštyje nerastas skyrius „Vykdymo vieta“ – įrašyta numatytoji formuluotė.")

    # 6.1.1: šablone yra „Sutartis įsigalioja nuo jos pasirašymo dienos ir galioja “ + šis tekstas
    gal = [g for g in gal if not re.match(r"^sutarties galiojimo (laikotarpis|terminas)\s*:?\s*$", _ascii(g))]
    gtxt = " ".join(g.strip() for g in gal).strip()
    galioja = ""
    if gtxt:
        m = re.search(r"\bgalioja\s+(.+)$", gtxt, re.S)
        if m:
            galioja = m.group(1).strip()
        else:
            men = None
            mm = re.search(r"(\d{1,3})\s*(?:\([^)]*\))?\s*(mėn|men|met)", gtxt, re.I)
            if mm:
                men = int(mm.group(1)) * (12 if mm.group(2).lower().startswith("met") else 1)
            likusieji = [g.strip() for g in gal if not re.match(r"^sutarties trukme", _ascii(g))]
            if men:
                galioja = (str(men) + " mėn. " + " ".join(likusieji)).strip()
            else:
                galioja = gtxt
    if not galioja:
        men = _menesiai(meta.get("sutarties_trukme_menesiuose")) or _menesiai(str(b.get("sutarties_trukme", "")))
        if men:
            galioja = str(men) + " mėn."
            pastabos.append("Juodraštyje nerastas sutarties galiojimo punktas – įrašyta tik trukmė (" + galioja + ").")
        else:
            galioja = "___ mėn."
            pastabos.append("Nenurodyta sutarties trukmė – Word dokumente palikta „___ mėn.“.")
    galioja = _nuorodos(galioja, zem)
    if not galioja.endswith((".", "!", "?")):
        galioja += "."
    mm = re.match(r"^(\d{1,3})\s*(?:\([^)]*\))?\s*(mėn|met)", galioja)
    if mm and int(mm.group(1)) * (12 if mm.group(2).startswith("met") else 1) > 36:
        pastabos.append("Sutarties trukmė ilgesnė nei 36 mėn. – patikrinkite, ar tokia trukmė leidžiama ir pagrįsta.")

    # punktai: kiekvienas aukščiausio lygio punktas – atskiras Word punktas (numeruojamas automatiškai nuo 6.2), papunkčiai – eilutėmis
    punktai = []
    for e in kiti_tv:
        if e["lv"] == 1 or not punktai:
            punktai.append({"punktas": _nuorodos(e["t"], zem)})
        else:
            punktai[-1]["punktas"] += "\n" + eilute(e)
    if not punktai:
        punktai = [{"punktas": "Pirkimo objektas laikomas perduotu, kai pasirašomas perdavimo–priėmimo aktas."}]
        pastabos.append("Juodraštyje nerastas skyrius „Vykdymo tvarka ir terminai“ – Word įrašytas tik standartinis priėmimo punktas.")

    aplinkosauga = "\n".join(eilute(e) for e in apl)
    apmokejimas = "\n".join(eilute(e) for e in apm)

    # nepatikslintos vietos: ⚠️ žymos ir vartotojo paliktos [ĮRAŠYTI …] / [PATIKSLINTI …] vietos (be ⚠️) – visame Word tekste
    visas = (" ".join(bendrieji) + vieta + galioja + " ".join(p["punktas"] for p in punktai) + apmokejimas + kainodara + skaidymas +
             " ".join(p["prek_pavadinimas"] + " " + p["prek_kiekis"] for p in prekes))
    zymos = len(re.findall(r"⚠|(?<!⚠️ )\[(?:ĮRAŠYTI|IRASYTI|PATIKSLINTI)", visas, re.I))
    if zymos:
        pastabos.append("Dokumente liko " + str(zymos) + " nepatikslinta(-os) vieta(-os), pažymėta(-os) ⚠️ ar [ĮRAŠYTI] – peržiūrėkite jas Word faile.")

    data = {
        "pirkimo_rusis": rusis, "kainodara_tipas": kt, "uzsakymo_modelis": tip["uzsakymo_modelis"],
        "skaidymas_i_dalis": tip["skaidymas_i_dalis"], "vykdymo_vieta_tipas": tip["vykdymo_vieta_tipas"],
        "pirkimo_budas": budas, "reikalavimu_rezimas": rezimas,
        "pirkimo_pavadinimas": pav,
        "pirkimo_objekto_apibreztis": apib_tekstas,
        "skaidymas_blokas": skaidymas,
        "prekiu_eilutes": prekes,
        "sutarties_verte": verte, "desimties_procentu_verte": desimt,
        "subtiekeju_blokas": _t(meta, "subtiekeju_blokas"),
        "kainodara_blokas": _nuorodos(kainodara, zem),
        "bendrieji_reikalavimai": "\n".join(bendrieji),
        "reikalavimu_eilutes": req,
        "vykdymo_vieta": vieta,
        "sutarties_trukme_menesiuose": galioja,
        "sutarties_pratesimo_likutis_menesiai": "", "sutarties_pratesimo_likutis_menesiai_2": "",
        "sutarties_auto_pratesimo_menesiai": "", "sutarties_maksimali_trukme_menesiai": "",
        "vykdymo_punktai": punktai,
        "aplinkosaugos_reikalavimai": aplinkosauga,
        "papildomos_apmokejimo_salygos": apmokejimas,
    }
    # nuorodos lentelių langeliuose („reikalavimai nurodyti 4 skyriuje“, „pagal 6.3 punktą“)
    for p_ in prekes:
        p_["prek_pavadinimas"] = _nuorodos(p_["prek_pavadinimas"], zem)
    for r_ in req:
        r_["req_tema"], r_["req_reiksme"] = _nuorodos(r_["req_tema"], zem), _nuorodos(r_["req_reiksme"], zem)
    json_final = json.dumps(data, ensure_ascii=False)
    if len(json_final) > 78000:  # Dify Code mazgo eilutės riba ~80 000 simb.
        klaidos.append("Specifikacija per ilga vienam Word generavimui – sutrumpinkite reikalavimus arba skaidykite į kelis dokumentus.")
        json_final = "{}"

    pastabu_txt = ""
    if verte_info and not klaidos:
        pastabos.insert(0, verte_info)
    if pastabos:
        pastabu_txt += "ℹ️ " + "\nℹ️ ".join(pastabos)
    if neperkelta:
        pastabu_txt += ("\n\n" if pastabu_txt else "") + "ℹ️ Į Word neperkeltos juodraščio eilutės:\n" + \
            "\n".join("- " + x[:170] for x in neperkelta[:12])
        if len(neperkelta) > 12:
            pastabu_txt += "\n- … ir dar " + str(len(neperkelta) - 12)
    return {
        "valid": not klaidos,
        "errors": "\n".join("- " + e for e in klaidos)[:4000],
        "json_final": json_final,
        "pastabos": pastabu_txt[:6000],
        "pirkimo_rusis": rusis,
        "kainodara_tipas": kt,
        "uzsakymo_modelis": tip["uzsakymo_modelis"],
        "skaidymas_i_dalis": tip["skaidymas_i_dalis"],
        "vykdymo_vieta_tipas": tip["vykdymo_vieta_tipas"],
    }
