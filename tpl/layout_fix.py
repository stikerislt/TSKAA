# -*- coding: utf-8 -*-
"""Po neutralize.py: šablono struktūros pataisos v3 (pažodinis juodraščio perkėlimas).
- 4 skyrius: laukelio pastraipa be automatinio numerio (numerius „4.1.“ rašo kodas, formatavimas paverčia automatiniais);
  pašalintos etiketės „Bendrieji reikalavimai:“ ir „Techniniai reikalavimai:“.
- 5 skyrius: vietos pastraipa – 1 lygio (5.1), kaip kiti punktai.
- 6 skyrius: vykdymo punktų įtrauka kaip 6.1; 6.1.1 – ta pati įtrauka kaip kitų papunkčių.
- 8 skyrius: papildomos apmokėjimo sąlygos – pastraipa be automatinio numerio (numerį „8.2.“ rašo kodas).
- Daugiaeiliai laukeliai, [trash] dalių pašalinimas, rašybos klaida „APLIKOSAUGOS“.
SDT ID nekeičiami (Power Automate susiejimas pagal ID)."""
import os
import sys
import zipfile

from lxml import etree

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
q = lambda n: "{%s}%s" % (W, n)
ORDER = ["pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr", "widowControl", "numPr", "suppressLineNumbers", "pBdr",
         "shd", "tabs", "suppressAutoHyphens", "kinsoku", "wordWrap", "overflowPunct", "topLinePunct", "autoSpaceDE",
         "autoSpaceDN", "bidi", "adjustRightInd", "snapToGrid", "spacing", "ind", "contextualSpacing", "mirrorIndents",
         "suppressOverlap", "jc", "textDirection", "textAlignment", "textboxTightWrap", "outlineLvl", "divId", "cnfStyle",
         "rPr", "sectPr", "pPrChange"]
MULTI = {"bendrieji_reikalavimai", "kainodara_blokas", "papildomos_apmokejimo_salygos", "aplinkosaugos_reikalavimai",
         "skaidymas_blokas", "vykdymo_vieta", "subtiekeju_blokas", "req_tema", "req_reiksme", "punktas",
         "pirkimo_objekto_apibreztis", "prek_pavadinimas"}


def put(ppr, el):
    name = etree.QName(el).localname
    old = ppr.find(q(name))
    if old is not None:
        ppr.replace(old, el)
        return
    idx = ORDER.index(name)
    for i, c in enumerate(ppr):
        ln = etree.QName(c).localname
        if ln in ORDER and ORDER.index(ln) > idx:
            ppr.insert(i, el)
            return
    ppr.append(el)


def drop(ppr, name):
    old = ppr.find(q(name))
    if old is not None:
        ppr.remove(old)


def E(name, **a):
    el = etree.Element(q(name))
    for k, v in a.items():
        el.set(q(k), v)
    return el


def para_of(sdt):
    p = sdt.getparent()
    while p is not None and p.tag != q("p"):
        p = p.getparent()
    return p


def tag(sdt):
    t = sdt.find(q("sdtPr")).find(q("tag"))
    return t.get(q("val")) if t is not None else ""


def ppr_of(p):
    ppr = p.find(q("pPr"))
    if ppr is None:
        ppr = E("pPr")
        p.insert(0, ppr)
    return ppr


def ptext(p):
    return "".join(t.text or "" for t in p.iter(q("t")))


def num(ilvl):
    n = E("numPr")
    n.append(E("ilvl", val=str(ilvl)))
    n.append(E("numId", val="2"))
    return n


def fix(path):
    z = zipfile.ZipFile(path)
    root = etree.fromstring(z.read("word/document.xml"))
    ids_before = sorted(s.find(q("sdtPr")).find(q("id")).get(q("val")) for s in root.iter(q("sdt")))
    log = []
    for s in list(root.iter(q("sdt"))):
        tg = tag(s)
        pr = s.find(q("sdtPr"))
        txt = pr.find(q("text"))
        if tg in MULTI and txt is not None:
            txt.set(q("multiLine"), "1")
        p = para_of(s)
        if p is None:
            continue
        ppr = ppr_of(p)
        if tg == "punktas":
            put(ppr, E("ind", left="164", firstLine="11"))
            put(ppr, E("jc", val="both"))
        elif tg in ("bendrieji_reikalavimai", "papildomos_apmokejimo_salygos", "aplinkosaugos_reikalavimai"):
            drop(ppr, "numPr")
            put(ppr, E("pStyle", val="ListParagraph"))
            put(ppr, E("ind", left="164", firstLine="11"))
            put(ppr, E("jc", val="both"))
            log.append(tg + ": be auto numerio")
        elif tg == "vykdymo_vieta":
            put(ppr, E("pStyle", val="ListParagraph"))
            put(ppr, num(1))
            put(ppr, E("ind", left="164", firstLine="11"))
            put(ppr, E("jc", val="both"))
            log.append("vieta: 1 lygis")
        elif tg == "sutarties_trukme_menesiuose":
            put(ppr, E("ind", left="448", firstLine="0"))
            put(ppr, E("jc", val="both"))
        elif tg == "kainodara_blokas":
            put(ppr, E("jc", val="both"))
    # etikečių šalinimas ir rašybos klaida
    for p in list(root.iter(q("p"))):
        t = ptext(p).strip()
        inside = any(a.tag == q("sdtContent") for a in p.iterancestors())
        if not inside and p.find(".//" + q("sdt")) is None and t in ("Bendrieji reikalavimai:", "Techniniai reikalavimai:",
                                                                      "Reikalavimai perkamoms Prekėms/Paslaugoms:"):
            p.getparent().remove(p)
            log.append("pašalinta etiketė: " + t)
        for te in p.iter(q("t")):
            if te.text and "APLIKOSAUG" in te.text:
                te.text = te.text.replace("APLIKOSAUG", "APLINKOSAUG")
                log.append("rašyba: APLINKOSAUGOS")
    ids_after = sorted(s.find(q("sdtPr")).find(q("id")).get(q("val")) for s in root.iter(q("sdt")))
    assert ids_before == ids_after, "SDT ID pasikeitė!"
    tmp = path + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as out:
        for info in z.infolist():
            if info.filename.startswith("[trash]/"):
                continue
            out.writestr(info, etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
                         if info.filename == "word/document.xml" else z.read(info.filename))
    z.close()
    os.replace(tmp, path)
    return log


if __name__ == "__main__":
    for f in sys.argv[1:]:
        print(os.path.basename(f), fix(f))
