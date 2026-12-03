# -*- coding: utf-8 -*-
"""Word dokumento formatavimas po Power Automate (vykdomas „Parse URL + Reset“ mazge, kartu su SDT pašalinimu per Graph).
Tik stdlib ir tekstinės operacijos – veikia Dify sandbox. Įterpiama į mazgo kodą kaip tekstas."""

FORMAT_SRC = r'''
_F_BR = "\ue000"      # eilutės lūžis laukelio tekste
_F_START = "\ue001"   # laukelio teksto pradžia
_F_SPLIT = "\ue002"   # pastraipos dalijimo vieta
_F_TUSCIA = "\ue003"  # pastraipa, kurioje buvo tik tuščias laukelis
_F_START2 = "\ue004"  # laukelio teksto pradžia, kai numeracija netaikoma (kainodara, lentelių langeliai)
_F_NUMERUOJAMI = ("bendrieji_reikalavimai", "punktas", "vykdymo_vieta", "aplinkosaugos_reikalavimai",
                  "papildomos_apmokejimo_salygos", "skaidymas_blokas", "pirkimo_objekto_apibreztis")
_F_LAUKAI = ("bendrieji_reikalavimai", "punktas", "vykdymo_vieta", "aplinkosaugos_reikalavimai",
             "papildomos_apmokejimo_salygos", "kainodara_blokas", "skaidymas_blokas", "pirkimo_objekto_apibreztis",
             "req_tema", "req_reiksme", "prek_pavadinimas", "subtiekeju_blokas")
_F_ATITIKTIS = "Pirkimo objektas atitinka visus šio skyriaus reikalavimus."
_F_NR = r"\s*(\d{1,2}(?:\.\d{1,3}){1,5})\.\s+"  # kodo sugeneruotas numeris visada baigiasi tašku („4.2.1. “)
_F_IND = {1: (164, 11), 2: (448, 0), 3: (732, 0)}
_FMT = {}  # paskutinio formatavimo rezultatas: ok, rankiniai (kiek punktų numerių liko tekstu), klaida


def _f_zymeti(xml: str) -> str:
    """Pažymi daugiaeilučių laukelių tekstą: eilučių lūžius (PA rašo „\\n“ tiesiai į w:t arba <w:br/>) ir teksto pradžią."""
    def blokas(m):
        b = m.group(0)
        tg = re.search(r'<w:tag w:val="([^"]*)"', b)
        if not tg or tg.group(1) not in _F_LAUKAI:
            return b
        i = b.find("<w:sdtContent>")
        if i < 0:
            return b
        galva, turinys = b[:i], b[i:]
        turinys = re.sub(r"</w:t>\s*<w:br\s*/>\s*<w:t(?:\s[^>]*)?>", _F_BR, turinys)
        turinys = re.sub(r"</w:t>\s*</w:r>\s*<w:r(?:\s[^>]*)?>\s*(?:<w:rPr>(?:(?!</w:rPr>).)*</w:rPr>\s*)?<w:br\s*/>\s*</w:r>\s*"
                         r"<w:r(?:\s[^>]*)?>\s*(?:<w:rPr>(?:(?!</w:rPr>).)*</w:rPr>\s*)?<w:t(?:\s[^>]*)?>", _F_BR, turinys, flags=re.S)

        def tekstas(t):
            return t.group(1) + re.sub(r"\r\n|\r|\n", _F_BR, t.group(2)) + "</w:t>"
        turinys = re.sub(r"(<w:t(?:\s[^>]*)?>)((?:(?!</w:t>).)*)</w:t>", tekstas, turinys, flags=re.S)
        zyme = _F_START if tg.group(1) in _F_NUMERUOJAMI else _F_START2
        turinys = re.sub(r"(<w:t(?:\s[^>]*)?>)", lambda t: t.group(1) + zyme, turinys, count=1)
        return galva + turinys
    return re.sub(r"<w:sdt(?:\s[^>]*)?>(?:(?!<w:sdt[ >]).)*?</w:sdt>", blokas, xml, flags=re.S)


def _f_matomas(seg: str) -> str:
    return re.sub(r"<[^>]+>", "", seg)


def _f_ppr_numeruota(lygis: int, num_id: str) -> str:
    kaire, pirma = _F_IND.get(lygis, (1016, 0))
    return ('<w:pPr><w:pStyle w:val="ListParagraph"/><w:numPr><w:ilvl w:val="%d"/><w:numId w:val="%s"/></w:numPr>'
            '<w:ind w:left="%d" w:firstLine="%d"/><w:jc w:val="both"/></w:pPr>' % (min(lygis, 8), num_id, kaire, pirma))


def _f_ppr_tesinys(ppr: str, papildoma: int) -> str:
    """Tęsinio pastraipa: tas pats stilius be automatinio numerio (ir be skyriaus pabaigos žymių)."""
    p = re.sub(r"<w:numPr>.*?</w:numPr>", "", ppr or "", flags=re.S)
    p = re.sub(r"<w:sectPr.*?</w:sectPr>", "", p, flags=re.S)
    if not p:
        p = "<w:pPr></w:pPr>"
    m = re.search(r'<w:ind [^>]*w:left="(\d+)"[^>]*/>', p)
    kaire = (int(m.group(1)) if m else 164) + papildoma
    ind = '<w:ind w:left="%d" w:firstLine="0"/>' % kaire
    if m:
        p = p.replace(m.group(0), ind)
    elif "<w:jc " in p:
        p = p.replace("<w:jc ", ind + "<w:jc ", 1)
    elif "<w:rPr>" in p:
        p = p.replace("<w:rPr>", ind + "<w:rPr>", 1)
    else:
        p = p.replace("</w:pPr>", ind + "</w:pPr>")
    return p


def _f_pastraipa(p: str, num_id: str) -> str:
    if "<w:pPrChange" in p or "<w:txbxContent" in p:
        return p
    m = re.match(r"(<w:p(?:\s[^>]*)?>)(.*)</w:p>$", p, re.S)
    if not m:
        return p
    atidarymas, vidus = m.group(1), m.group(2)
    mp = re.match(r"\s*(<w:pPr>.*?</w:pPr>)", vidus, re.S)
    ppr = mp.group(1) if mp else ""
    kunas = vidus[mp.end():] if mp else vidus

    def run(r):
        x = r.group(0)
        if _F_BR not in x:
            return x
        rpr = re.search(r"<w:rPr>.*?</w:rPr>", x, re.S)
        rpr = rpr.group(0) if rpr else ""
        t = "".join(re.findall(r"<w:t(?:\s[^>]*)?>((?:(?!</w:t>).)*)</w:t>", x, re.S))
        return _F_SPLIT.join('<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r>' % (rpr, d) for d in t.split(_F_BR))
    kunas = re.sub(r"<w:r(?:\s[^>]*)?>(?:(?!</w:r>).)*</w:r>", run, kunas, flags=re.S)
    dalys = kunas.split(_F_SPLIT)
    yra_numeris = "<w:numPr>" in ppr
    numeruoti = _F_START in kunas
    out = []
    for j, d in enumerate(dalys):
        mat = _f_matomas(d)
        svarus = mat.replace(_F_START, "").replace(_F_START2, "").replace(_F_BR, "").strip()
        if not svarus and len(dalys) > 1:
            continue
        nr = re.match(r"^" + _F_START + r"?" + _F_NR, mat) if (numeruoti and (j > 0 or mat.lstrip().startswith(_F_START))) else None
        if nr and not (j == 0 and yra_numeris):
            lygis = len(nr.group(1).split(".")) - 1
            d = re.sub(r"(<w:t(?:\s[^>]*)?>)" + _F_START + r"?" + _F_NR, r"\1", d, count=1)
            naujas = _f_ppr_numeruota(lygis, num_id)
        elif j == 0:
            naujas = ppr
        else:
            sarasas = bool(re.match(r"^\s*(?:[–—•-]|[a-z]\))\s", svarus))
            naujas = _f_ppr_tesinys(ppr, 284 if sarasas else 0)
        out.append((atidarymas if j == 0 else "<w:p>") + naujas + d + "</w:p>")
    if not out:
        tuscia = atidarymas + ppr + "</w:p>"
        if not _f_matomas(kunas).replace(_F_START, "").replace(_F_START2, "").replace(_F_BR, "").strip() and "<w:drawing" not in kunas:
            return _F_TUSCIA + tuscia  # tuščias laukelis (pvz. nėra papildomų aplinkosaugos reikalavimų)
        return tuscia
    return "".join(out)


def _f_be_atitikties_lenteles(xml: str) -> str:
    """Paslaugų TS (reikalavimai pastraipomis): viena „atitikties“ eilutė reiškia, kad lentelės nereikia – ji pašalinama."""
    i = xml.find(_F_ATITIKTIS)
    if i < 0:
        return xml
    a = xml.rfind("<w:tbl>", 0, i)
    b = xml.find("</w:tbl>", i)
    if a < 0 or b < 0 or "</w:tbl>" in xml[a:i]:
        return xml
    b += len("</w:tbl>")
    eilutes = len(re.findall(r"<w:tr[ >]", xml[a:b]))
    if eilutes > 2:  # antraštė + viena atitikties eilutė; jei daugiau – tai tikra reikalavimų lentelė
        return xml
    po = xml[b:b + 200].lstrip()
    return xml[:a] + ("" if po.startswith("<w:p") else "<w:p/>") + xml[b:]


def _f_rankiniai_numeriai(xml: str) -> int:
    """Kiek pastraipų prasideda tekstu įrašytu punkto numeriu („4.2. “) be automatinės numeracijos. Tikrinamos visos pastraipos:
    šablone visas tekstas yra vieno stulpelio lentelėje, o kiekių ir reikalavimų lentelių eilučių numeriai („1.“) šio pavidalo neturi."""
    n = 0
    for p in re.findall(r"<w:p(?:\s[^>]*)?>(?:(?!<w:p[ >]).)*?</w:p>", xml, flags=re.S):
        if "<w:numPr>" not in p and re.match(r"^" + _F_NR + r"\S", _f_matomas(p)):
            n += 1
    return n


def formatuoti_dokumenta(xml: str) -> str:
    """Visas document.xml: laukelių žymėjimas -> SDT pašalinimas -> pastraipos ir automatinė numeracija -> lentelė."""
    for zyme in (_F_BR, _F_START, _F_SPLIT, _F_TUSCIA, _F_START2):  # jei tokie simboliai netyčia būtų pačiame tekste
        xml = xml.replace(zyme, "")
    m = re.search(r'<w:ilvl w:val="0"\s*/>\s*<w:numId w:val="(\d+)"', xml)
    num_id = m.group(1) if m else "2"
    x = _unwrap_sdt_xml(_f_zymeti(xml))
    if _F_BR in x or _F_START in x or _F_START2 in x:
        def par(mm):
            p = mm.group(0)
            if _F_BR not in p and _F_START not in p and _F_START2 not in p:
                return p
            return _f_pastraipa(p, num_id)
        x = re.sub(r"<w:p(?:\s[^>]*)?>(?:(?!<w:p[ >]).)*?</w:p>", par, x, flags=re.S)
    # tuščio laukelio pastraipa šalinama tik tada, kai prieš ją toje pačioje vietoje yra kita pastraipa
    x = re.sub(r"(</w:p>)\s*" + _F_TUSCIA + r"<w:p(?:\s[^>]*)?>(?:(?!</w:p>).)*</w:p>", r"\1", x, flags=re.S)
    x = x.replace(_F_BR, " ").replace(_F_START, "").replace(_F_START2, "").replace(_F_SPLIT, "").replace(_F_TUSCIA, "")
    x = _f_be_atitikties_lenteles(x)
    # tarpai teksto pradžioje ar pabaigoje turi būti išsaugomi (kitaip Word juos pameta)
    x = re.sub(r"<w:t>(\s[^<]*|[^<]*\s)</w:t>", r'<w:t xml:space="preserve">\1</w:t>', x)
    if x.count("<w:tbl>") != x.count("</w:tbl>") or x.count("<w:tc>") != x.count("</w:tc>") or "<w:sdt" in x:
        raise ValueError("formatavimo patikra nepraėjo")
    try:
        import xml.etree.ElementTree as _ET
    except Exception:
        _ET = None
    if _ET is not None:
        _ET.fromstring(x.encode("utf-8"))  # jei XML sugadintas – išimtis, ir naudojamas paprastas SDT pašalinimas
    return x
'''
