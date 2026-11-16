# -*- coding: utf-8 -*-
"""Bendri atsparumo vartotojo klaidoms pagalbiniai kodai (įterpiami į Dify Code mazgus kaip tekstas).
Reikalauja, kad mazgo kode jau būtų `import re`."""

SKAICIUS_SRC = r'''
_SK_TOK = re.compile(r"\d{1,3}(?:[   ]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)*")


def _skaicius(v):
    """'15 000', '15.000 Eur', '15 tūkst.', '15k', '1,2 mln.', '10–15 tūkst.', '4400 x 3 = 13200' -> float; neaišku -> None."""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    t = str(v or "").lower()
    if "=" in t:
        t = t.rsplit("=", 1)[1]
    toks = []
    for m in _SK_TOK.finditer(t):
        s = re.sub(r"[   ]", "", m.group(0))
        if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", s):
            s = re.sub(r"[.,]", "", s)
        elif re.fullmatch(r"\d{1,3}(?:\.\d{3})+,\d+", s):
            s = s.replace(".", "").replace(",", ".")
        elif re.fullmatch(r"\d{1,3}(?:,\d{3})+\.\d+", s):
            s = s.replace(",", "")
        else:
            s = s.replace(",", ".")
        if s.count(".") > 1:
            continue
        try:
            x = float(s)
        except Exception:
            continue
        po = t[m.end():m.end() + 30]
        daug = (1000 if re.match(r"\s*(k\b|tūkst|tukst|tūks|tuks)", po)
                else 1000000 if re.match(r"\s*(mln|milijon)", po) else 1)
        toks.append((x, daug, po))
    if not toks:
        return None
    if len(toks) == 1:
        return toks[0][0] * toks[0][1]
    # intervalas „10–15 tūkst.“ -> didesnė reikšmė, daugiklis taikomas abiem
    if len(toks) == 2 and re.match(r"\s*(eur\w*\s*)?(-|–|—|iki|ar)\s*\d", toks[0][2]):
        d = toks[1][1] if toks[0][1] == 1 else toks[0][1]
        return max(toks[0][0] * d, toks[1][0] * toks[1][1])
    be = [x * d for x, d, po in toks if re.match(r"[^\d]{0,15}be\s*pvm", po)]
    if len(be) == 1:
        return be[0]
    kiti = [x * d for x, d, po in toks if not re.match(r"[^\d]{0,15}(su\s*pvm|%|proc)", po)]
    return kiti[0] if len(kiti) == 1 else None


def _menesiai(v):
    """'12', '12 mėn.', '1 metai', '1,5 metų', '24 mėn. (2 metai)' -> sveikas mėnesių skaičius arba None."""
    t = str(v if v is not None else "").lower()
    m = re.search(r"\d+(?:[.,]\d+)?", t)
    if not m:
        return None
    x = float(m.group(0).replace(",", "."))
    if re.match(r"\s*(met|year)", t[m.end():m.end() + 12]):
        x *= 12
    return int(round(x))
'''

FUZZY_SRC = r'''
_LT = str.maketrans("ąčęėįšųūž", "aceeisuuz")


def _ascii(s):
    return str(s or "").lower().translate(_LT)


def _lev(a, b):
    if abs(len(a) - len(b)) > 2:
        return 9
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def _panasu(zodis, tikslai, riba=2):
    """Žodis be diakritikų, su 1–2 rašybos klaidomis atitinka vieną iš tikslų."""
    z = _ascii(zodis)
    return any(z == t or (len(z) >= 5 and _lev(z, t) <= riba) for t in tikslai)


_ENUM_RAKTAI = {  # eilės tvarka svarbi: pirmas atitikęs laimi
    "pirkimo_rusis": [("prek", "prekes"), ("paslaug", "paslaugos"), ("darb", "darbai"), ("rangos", "darbai")],
    "kainodara_tipas": [("kintam", "kintamo_ikainio"), ("islaid", "islaidu_atlyginimo"), ("misr", "misri"),
                        ("ikain", "fiksuoto_ikainio"), ("vieneto", "fiksuoto_ikainio"), ("kain", "fiksuotos_kainos"),
                        ("suma", "fiksuotos_kainos")],
    "uzsakymo_modelis": [("vienkart", "vienkartinis"), ("misr", "misrus"), ("uzsakym", "periodinis_pagal_uzsakymus"),
                         ("poreik", "periodinis_pagal_uzsakymus"), ("grafik", "periodinis_fiksuotas"),
                         ("nuolat", "periodinis_fiksuotas"), ("fiks", "periodinis_fiksuotas")],
    "vykdymo_vieta_tipas": [("derin", "derinama"), ("parenk", "derinama"), ("parink", "derinama"), ("nenuspr", "derinama"),
                            ("nezin", "derinama"), ("neaisk", "derinama"), ("veliau", "derinama"),
                            ("nuotol", "nuotolinis"), ("online", "nuotolinis"), ("uzsakov", "uzsakovo_patalpos"),
                            ("go vilnius", "uzsakovo_patalpos"), ("tiekej", "tiekejo_patalpos"),
                            ("teikej", "tiekejo_patalpos"), ("adres", "adresas")],
    "skaidymas_i_dalis": [("neskaid", "ne"), ("ne", "ne"), ("nera", "ne"), ("nebus", "ne"), ("nereikia", "ne"),
                          ("taip", "taip"), ("skaid", "taip")],
    "dokumento_rezimas": [("nera", "nera"), ("nenaud", "nera"), ("atnauj", "atnaujinti"), ("preced", "precedentas"), ("pavyzd", "precedentas"), ("kitos organiz", "precedentas"),
                          ("medziag", "medziaga"), ("pasiul", "medziaga")],
}


def _enum_reiksme(laukas, v, leidziamos):
    """Grąžina kanoninę reikšmę arba "" (neatpažinta)."""
    a = _ascii(v).strip().strip(".").replace("-", "_")
    if not a:
        return ""
    if a in leidziamos:
        return a
    a2 = a.replace(" ", "_")
    if a2 in leidziamos:
        return a2
    kand = [x for x in leidziamos if x.startswith(a2[:5]) or a2.startswith(x[:5])]
    if len(kand) == 1 and len(a2) >= 4:
        return kand[0]
    zodziai = re.split(r"[^a-z0-9_]+", a.replace("_", " "))
    for raktas, kanon in _ENUM_RAKTAI.get(laukas, []):
        if kanon not in leidziamos:
            continue
        zodis = raktas in ("ne", "taip", "nera", "nebus", "nereikia")
        if (zodis and raktas in zodziai) or (not zodis and raktas in a.replace("_", " ")):
            return kanon
    return ""
'''
