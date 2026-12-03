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

KABUTES_SRC = r'''
# Simboliniai pavadinimai (programos, operacinės sistemos, gamintojai, modeliai, testai) – lietuviškose kabutėse „…“.
# Kodas sutvarko tik tai, ką galima atpažinti patikimai: žinomus pavadinimus ir tuos, kuriuos juodraštyje modelis jau kartą
# parašė kabutėse. Standartų žymenys (LST EN, IEC), sąsajos (USB, HDMI) ir santrumpos kabutėse nerašomi.
_KB_PRADZIOS = frozenset((
    "Microsoft Windows macOS MacOS iOS iPadOS Android Linux Ubuntu ChromeOS Apple MacBook iMac iPhone iPad Intel AMD Ryzen NVIDIA "
    "Nvidia Qualcomm Snapdragon Adobe Photoshop Illustrator InDesign Acrobat Lightroom Google Chrome Gmail ESET Fortinet FortiClient "
    "FortiGate FileVault BitLocker Geekbench PassMark Cinebench Intune Entra Office Outlook Teams SharePoint OneDrive Excel Word "
    "PowerPoint Copilot ClickUp Doclogix Cloudflare Zoom Slack Canva Figma Dropbox Dify Lenovo ThinkPad Dell Asus ASUS Acer Samsung "
    "Cisco Jira Confluence Mailchimp Facebook Instagram LinkedIn TikTok YouTube Spotify WordPress Salesforce HubSpot PostgreSQL MySQL "
    "VMware Citrix Kaspersky Bitdefender Sophos CrowdStrike Okta Zendesk Trello Asana Midjourney ChatGPT OpenAI Anthropic Azure "
    "Firefox Viber WhatsApp Telegram Skype Webex Hootsuite Semrush Brandwatch Meltwater Tableau Shopify PayPal Airbnb Tripadvisor "
    "GitHub GitLab Docker Kubernetes Claude Gemini Shutterstock CapCut Twilio SendGrid TableAir DeepL Grammarly Single-Core Multi-Core").split())
_KB_FRAZES = (("Power", "BI"), ("Power", "Automate"), ("Power", "Apps"), ("Power", "Platform"), ("Creative", "Cloud"),
              ("Visual", "Studio"))
_KB_VERSIJOS = frozenset("Windows macOS MacOS iOS iPadOS Android Office Microsoft Geekbench Cinebench PassMark Ultra Core Ryzen "
                         "Server iPhone iPad Ubuntu Acrobat Snapdragon".split())
_KB_NE = frozenset("USB HDMI SSD HDD RAM GB TB MB PVM EUR Eur ES LR LST EN ISO IEC SABIS TS PDF DOCX XLSX LAN WLAN LTE CPV VPT Nr UAB AB "
                   "Ne Jei Jeigu Kai Tai Ir Ar Arba Bei Su Be Per Nuo Iki Tik Taip Visi Visos Visas Turi Gali Yra Bus Kiti Kita Kitas "
                   "Go".split())
_KB_STOP = re.compile(r"^(Sutart|Paslaug|Prek|Darb|Pirkim|Pasiul|Tiek|Uzsakov|Europ|Lietuv|Vilni|Sal(is|ys|iu|ims|ies|imi)$)")
_KB_MATAS = re.compile(r"^\d+(?:[.,]\d+)?(?:GB|TB|MB|GHz|MHz|Hz|W|Wh|mAh|mm|cm|kg|g|V|A|nit|nits|px|p|K|k|MP|ms|h|d|m|vnt)$")
_KB_SAUGOMA = re.compile(r"„[^„“”\"\n]{0,600}[“”\"]|\S*(?:://|@|www\.)\S*")
_KB_TOK = re.compile(r"^([(\[|*_]*)(.*?)([)\]|.,;:!?*_]*)$", re.S)


def _kb_zodis(z):
    """Ar žodis gali būti pavadinimo dalis: lotyniškas, iš didžiosios raidės (ar modelio kodas), ne lietuviška sąvoka."""
    if not z or z in _KB_NE or _KB_STOP.match(z) or _KB_MATAS.match(z) or not re.fullmatch(r"[A-Za-z0-9+#.-]+", z):
        return False
    if z in _KB_PRADZIOS:
        return True
    return bool(re.fullmatch(r"[A-Z][A-Za-z0-9+#]*(?:[-.][A-Za-z0-9]+)*", z)
                or (re.fullmatch(r"[a-z]{0,2}\d[A-Za-z0-9]*(?:-[A-Za-z0-9]+)*", z) and re.search(r"[A-Za-z]", z)))


def _kb_norm(ln):
    """Kabučių ženklai: „X” / „X" / “X” / "X" / «X» -> „X“ (colių ženklas po skaičiaus neliečiamas)."""
    ln = re.sub(r"„([^„“”\"\n]{1,200}?)[”\"]", "„\\1“", ln)
    ln = re.sub(r"«\s*([^«»\n]{1,200}?)\s*»", "„\\1“", ln)
    ln = re.sub(r"(?<![\w„“”])“(?=\S)([^„“”\"\n]{1,200}?)(?<=\S)”", "„\\1“", ln)
    ln = re.sub(r"(?<![\w\"„“”])\"(?=[^\s\"])([^\"„“”\n]{0,120}?[^\s\"„“”])\"(?![\w\"])", "„\\1“", ln)
    return ln


def _kb_zinomi(t):
    """Pavadinimai, kuriuos modelis tekste jau parašė kabutėse (kelių žodžių arba su vidine didžiąja raide ar skaitmeniu)."""
    out = set()
    for m in re.finditer(r"„([^„“”\"\n]{2,40})“", t or ""):
        zod = m.group(1).split()
        if not zod or len(zod) > 5 or not _kb_zodis(zod[0]) or not all(_kb_zodis(z) or re.fullmatch(r"\d{1,4}", z) for z in zod):
            continue
        if len(zod) == 1 and not re.search(r"[a-z][A-Z]|\d", zod[0]):
            continue
        out.add(tuple(zod))
    return out


def _kb_eilute(ln, zinomi):
    if not re.search(r"[A-Za-z]{2}", ln):
        return ln
    sau = [(m.start(), m.end()) for m in _KB_SAUGOMA.finditer(ln)]
    dal = re.split(r"(\s+|/)", ln)
    poz, p = [], 0
    for d in dal:
        poz.append(p)
        p += len(d)
    sk = [_KB_TOK.match(d).groups() if k % 2 == 0 else None for k, d in enumerate(dal)]
    frazes = sorted(list(zinomi) + list(_KB_FRAZES), key=len, reverse=True)
    i, n = 0, len(dal)
    while i < n:
        pr, core, su = sk[i]
        if not core or any(a <= poz[i] < b for a, b in sau) or "„" in pr or "“" in su:
            i += 2
            continue
        e = -1
        for fr in frazes:  # tiksli kelių žodžių seka
            if core != fr[0]:
                continue
            j, ok = i, True
            for x in fr[1:]:
                if sk[j][2] or j + 2 >= n or not dal[j + 1].isspace() or "\n" in dal[j + 1] or sk[j + 2][0] or sk[j + 2][1] != x:
                    ok = False
                    break
                j += 2
            if ok:
                e = j
                break
        if e < 0 and core in _KB_PRADZIOS:
            e = i
        if e < 0:
            i += 2
            continue
        kiek = (e - i) // 2 + 1
        while kiek < 7 and not sk[e][2] and e + 2 < n and dal[e + 1].isspace() and "\n" not in dal[e + 1] and not sk[e + 2][0]:
            z = sk[e + 2][1]
            if re.fullmatch(r"\d{1,4}", z):
                kitas = sk[e + 4][1] if (e + 4 < n and not sk[e + 2][2] and dal[e + 3].isspace() and not sk[e + 4][0]) else ""
                if not (sk[e][1] in _KB_VERSIJOS or _kb_zodis(kitas)):
                    break
            elif not _kb_zodis(z):
                break
            e += 2
            kiek += 1
        if i == e:
            dal[i] = pr + "„" + core + "“" + su
        else:
            dal[i] = pr + "„" + core + sk[i][2]
            dal[e] = sk[e][0] + sk[e][1] + "“" + sk[e][2]
        i = e + 2
    return "".join(dal)


def _kabutes(t, visur=False):
    """Juodraščio tekstas -> tas pats tekstas su sutvarkytomis kabutėmis. Pavadinimo eilutės iki pirmo skyriaus neliečiamos."""
    if not t:
        return t
    eil = [_kb_norm(x) for x in t.split("\n")]
    zinomi = _kb_zinomi("\n".join(eil))
    out, pradeta = [], bool(visur)
    for k, ln in enumerate(eil):
        if not pradeta:
            if re.match(r"^\s*(?:#+\s*)?\**\d{1,2}[.)]\s", ln):
                pradeta = True
            else:
                out.append(t.split("\n")[k])
                continue
        out.append(_kb_eilute(ln, zinomi))
    return "\n".join(out)
'''
