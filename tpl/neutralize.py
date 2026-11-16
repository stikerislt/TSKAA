# -*- coding: utf-8 -*-
"""Neutralizuoja Go Vilnius TS Word šablonus, nekeisdamas content control (SDT) ID."""
import re
import sys
import zipfile

from lxml import etree

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
XML = "http://www.w3.org/XML/1998/namespace"


def q(n):
    return "{%s}%s" % (W, n)


DELETE_PREFIXES = [
    "Geltonai pažymėtą tekstą reikia trinti",
    "Žaliai pažymėtame tekste reikia pasirinkti",
    "Žaliai  pažymėtame tekste reikia pasirinkti",
    "PASTABA: jeigu pirkimo objektas neskaidomas",
    "PASTABA: gali būti taikoma ir mišri kainodara",
    "Avansas nebus mokamas.",
    "Užsakymai, patvirtinimai Tiekėjui teikiami",
]

# (šablonas arba None = visi, regex, pakeitimas) – taikoma tekstui tarp content control'ų
RULES = [
    (None, r"^PASLAUGŲ TECHNINĖ SPECIFIKACIJA", "TECHNINĖ SPECIFIKACIJA"),
    (None, r"Tiekėjo\s*/\s*Teikėjo|Tiekėjo\s*/\s*Tiekėjo", "Tiekėjo"),
    (None, r"Tiekėjas\s*/\s*Teikėjas", "Tiekėjas"),
    (None, r"Tiekėjas s ", "Tiekėjas "),
    (None, r"^Perkamos šios Prekės / Paslaugos\s*$", "Pirkimo objektą sudaro:"),
    (None, r"^Prekės / Paslaugos pavadinimas$", "Pavadinimas"),
    (None, r"^Preliminarus, Prekių/Paslaugų kiekis$", "Preliminarus kiekis"),
    (None, r"^Vertinamas Prekių/Paslaugų kiekis$", "Vertinamas kiekis"),
    (None, r"^Prekių/Paslaugų kiekis$", "Kiekis"),
    (None, r"Prekės / Paslaugos bus perkamos pagal poreikį, pritaikant Tiekėjo pasiūlyme nurodytus įkainius Užsakovas numato, "
           r"bet neįsipareigoja per Sutarties galiojimo laikotarpį nupirkti Prekių/ Paslaugų ne daugiau kaip už\s*",
     "Pirkimo objektas bus perkamas pagal poreikį, taikant Tiekėjo pasiūlyme nurodytus įkainius. Užsakovas numato, "
     "bet neįsipareigoja per Sutarties galiojimo laikotarpį nupirkti Pirkimo objekto ne daugiau kaip už "),
    (None, r"^ EUR be PVM$", " EUR be PVM."),
    (None, r"Esant poreikiui pagal Sutartį pirkti iš Tiekėjo papildomų Prekių / Paslaugų, nenurodytų techninės specifikacijos "
           r"3\.1\. punkto 1 lentelėje, bet susijusių su Pirkimo objektu, (?:Pirkėjas|Užsakovas) galės pirkti tokių Prekių / Paslaugų ne daugiau, "
           r"kaip 10 procentų, skaičiuojant nuo Sutarties vertės \(t\. y\. už\s*",
     "Esant poreikiui pagal Sutartį pirkti iš Tiekėjo papildomų prekių ar paslaugų, nenurodytų techninės specifikacijos "
     "3.1. punkto 1 lentelėje, bet susijusių su Pirkimo objektu, Užsakovas galės jų pirkti ne daugiau kaip už 10 procentų "
     "Sutarties vertės (t. y. už "),
    (None, r"neviršydamas\s+šios sumos", "neviršydamas šios sumos"),
    (None, r"Prekės / Paslaugos perkamos už Tiekėjo pasiūlyme nurodytą bendrą fiksuotą kainą, kuri yra lygi Tiekėjo pasiūlymo "
           r"bendrai pasiūlytai kainai\.", "Pirkimo objektas perkamas už Tiekėjo pasiūlyme nurodytą bendrą fiksuotą kainą."),
    (None, r"Nurodyti Prekių / Paslaugų kiekiai", "Nurodyti kiekiai"),
    (None, r"Prekės / Paslaugos perkamos pagal poreikį, taikant", "Pirkimo objektas perkamas pagal poreikį, taikant"),
    (None, r"Prekės / Paslaugos bus perkamos pagal poreikį, pritaikant Tiekėjo pasiūlyme nurodytą įkainį su nuolaidą\. "
           r"Užsakovas numato, bet neįsipareigoja per Sutarties galiojimo laikotarpį nupirkti Prekių / užsakyti Paslaugų ne daugiau kaip už\s*",
     "Pirkimo objektas bus perkamas pagal poreikį, taikant Tiekėjo pasiūlyme nurodytą įkainį su nuolaida. "
     "Užsakovas numato, bet neįsipareigoja per Sutarties galiojimo laikotarpį nupirkti Pirkimo objekto ne daugiau kaip už "),
    (None, r"Prekės / Paslaugos bus perkamos pagal įkainius", "Pirkimo objektas bus perkamas pagal įkainius"),
    (None, r"ir/arba Prekių / Paslaugų pardavimo vietoje", "ir (arba) pardavimo vietoje"),
    (None, r"prekes / paslaugas", "prekes ar paslaugas"),
    (None, r"prekių / paslaugų", "prekių ar paslaugų"),
    (None, r"^Reikalavimai perkamoms Prekėms/Paslaugoms:$", "Techniniai reikalavimai:"),
    (None, r"^PREKIŲ PRISTATYMO VIETA / PASLAUGŲ VYKDYMO VIETA", "VYKDYMO VIETA"),
    (None, r"^Prekės pristatomos adresu:\.? ?$", ""),
    # 6.1 sutarties galiojimas: visa frazė po „galioja [trukmė]“ sudaroma v2 kode (lauke sutarties_pratesimo_likutis_menesiai),
    # todėl statinis tekstas tarp laukų išvalomas – nepratęsiamai sutarčiai pratęsimo sakinio nebelieka
    (None, r"(?s)^ mėn(?:esių|\.) arba iki bus panaudota maksimali Sutarties vertė.*$", ""),
    (None, r"(?s)^ \(nurodyti terminą, ne trumpesnį.*$", ""),
    (None, r"(?s)^ mėn(?:esių|\.), nesudarant atskiro rašytinio Šalių susitarimo.*$", ""),
    (None, r"(?s)^ mėn(?:esiai|\.)(?: \(maksimalus terminas 36 mėnesiai\))?\.\s*$", ""),
    # aplinkosauga ir apmokėjimas
    (None, r"^Paslaugos/Prekės teikiamos taikant", "Pirkimo objektas teikiamas taikant"),
    (None, r"paslaugos užsakomos elektroniniu būdu", "užsakymai teikiami elektroniniu būdu"),
    (None, r"^Perkančioji organizacija tiekėjui sumoka per 30 kalendorinių dienų nuo priėmimo-perdavimo akto pasirašymo ir "
           r"sąskaitos-faktūros gavimo dienos\.",
     "Užsakovas Tiekėjui sumoka per 30 (trisdešimt) kalendorinių dienų nuo Pirkimo objekto priėmimo ir sąskaitos faktūros gavimo dienos."),
    (None, r"\bPirkėjas\b", "Užsakovas"),
]
AFTER_JC = {q(n) for n in ("textDirection", "textAlignment", "textboxTightWrap", "outlineLvl", "divId",
                            "cnfStyle", "rPr", "sectPr", "pPrChange")}
MULTILINE = {"bendrieji_reikalavimai", "kainodara_blokas", "papildomos_apmokejimo_salygos", "aplinkosaugos_reikalavimai",
             "skaidymas_blokas", "vykdymo_vieta", "subtiekeju_blokas", "req_tema"}
LEFTOVER = re.compile(r"Prekės\s*/\s*Paslaugos|Prekių\s*/\s*Paslaugų|Paslaugos/Prekės|Teikėj|Pirkėj|nurodyti terminą|PASLAUGŲ TECHNINĖ")


def in_sdt(el):
    return any(True for _ in el.iterancestors(q("sdt")))


def ptext(p):
    return "".join(t.text or "" for t in p.iter(q("t")))


def segments(p):
    """Grupės iš eilės einančių tiesioginių w:r vaikų, atskirtos SDT ar kitais elementais."""
    seg, out = [], []
    for ch in p:
        if ch.tag == q("r"):
            seg.append(ch)
        elif ch.tag in (q("bookmarkStart"), q("bookmarkEnd"), q("proofErr")):
            continue
        else:
            if seg:
                out.append(seg)
            seg = []
    if seg:
        out.append(seg)
    return out


def set_seg_text(seg, new):
    first_t = None
    for r in seg:
        for t in r.findall(q("t")):
            if first_t is None:
                first_t = t
            else:
                r.remove(t)
    if first_t is None:
        return
    first_t.text = new
    first_t.set("{%s}space" % XML, "preserve")
    for r in seg:
        if r is not first_t.getparent() and not r.findall(q("t")) and not r.findall(q("tab")) and not r.findall(q("br")):
            r.getparent().remove(r)


def transform(xml, key, log):
    root = etree.fromstring(xml)
    body = root.find(q("body"))
    # 1) trinamos instrukcijų pastraipos
    for p in list(root.iter(q("p"))):
        if in_sdt(p) or p.find(".//" + q("sdt")) is not None:
            continue
        t = ptext(p).strip()
        if any(t.startswith(x) for x in DELETE_PREFIXES):
            p.getparent().remove(p)
            log.append("ištrinta: " + t[:70])
    # 2) tekstas tarp content control'ų
    for p in root.iter(q("p")):
        if in_sdt(p):
            continue
        rules = [(pat, rep) for tk, pat, rep in RULES if tk in (None, key)]
        for seg in segments(p):
            old = "".join(t.text or "" for r in seg for t in r.findall(q("t")))
            # a) pirmiausia keičiame atskiruose run'uose – išlieka formatavimas (žymėjimas, paryškinimas)
            for r in seg:
                for tt in r.findall(q("t")):
                    s = tt.text or ""
                    for pat, rep in rules:
                        if "^" not in pat[:6]:  # inkaruotos taisyklės – tik visam segmentui
                            s = re.sub(pat, rep, s)
                    if s != (tt.text or ""):
                        tt.text = s
                        tt.set("{%s}space" % XML, "preserve")
            # b) likę (per kelis run'us išsidėstę) – sujungiant segmentą
            cur = "".join(t.text or "" for r in seg for t in r.findall(q("t")))
            new = cur
            for pat, rep in rules:
                new = re.sub(pat, rep, new)
            if new != cur:
                set_seg_text(seg, new)
            if new != old:
                log.append("pakeista: %r -> %r" % (old[:60], new[:60]))
    # 3) žymėjimai, kursyvas ir pilka placeholder spalva: žymėjimas lieka tik ten, kur reikia ranka įrašyti ___
    for rpr in root.iter(q("rPr")):
        p = next(rpr.iterancestors(q("p")), None)
        # geltonas žymėjimas lieka tik statinėse vietose, kurias pildo žmogus (___, privalomi nurodymai)
        keep_hl = (p is not None and not in_sdt(rpr) and re.search(r"___|privalom|nurodomas pilnas", ptext(p), re.I) is not None)
        hint = p is not None and "(Metai, mėnesiai" in ptext(p)
        for el in rpr.findall(q("highlight")):
            if not keep_hl or (el.get(q("val")) or "") != "yellow":
                rpr.remove(el)
        for tag in (["i", "iCs"] if not hint else []):
            for el in rpr.findall(q(tag)):
                rpr.remove(el)
        for el in rpr.findall(q("color")):
            if (el.get(q("val")) or "").upper() == "808080":
                rpr.remove(el)
        for st in rpr.findall(q("rStyle")):
            if st.get(q("val")) == "PlaceholderText":
                rpr.remove(st)
    # 4) daugiaeiluti laukai (tas pats ID – Power Automate susiejimas nesikeičia)
    for sdt in root.iter(q("sdt")):
        pr = sdt.find(q("sdtPr"))
        tg = pr.find(q("tag"))
        txt = pr.find(q("text"))
        if tg is not None and txt is not None and tg.get(q("val")) in MULTILINE:
            txt.set(q("multiLine"), "1")
            log.append("daugiaeilutis: " + tg.get(q("val")))
            # abipusis lygiavimas su eilučių lūžiais ištempia eilutes – lygiuojame kairėn
            for par in [x for x in sdt.iter(q("p"))] + [a for a in sdt.iterancestors(q("p"))][:1]:
                ppr = par.find(q("pPr"))
                if ppr is None:
                    ppr = etree.SubElement(par, q("pPr"))
                    par.insert(0, ppr)
                jc = ppr.find(q("jc"))
                if jc is None:
                    jc = etree.Element(q("jc"))
                    after = [c for c in ppr if c.tag in AFTER_JC]
                    if after:
                        after[0].addprevious(jc)
                    else:
                        ppr.append(jc)
                jc.set(q("val"), "left")
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def sdt_ids(xml):
    r = etree.fromstring(xml)
    return sorted(s.find(q("sdtPr")).find(q("id")).get(q("val")) for s in r.iter(q("sdt")))


def run(src, dst, key):
    zin = zipfile.ZipFile(src)
    log = []
    doc = zin.read("word/document.xml")
    new = transform(doc, key, log)
    assert sdt_ids(doc) == sdt_ids(new), "SDT ID pasikeitė!"
    left = [ptext(p) for p in etree.fromstring(new).iter(q("p")) if not in_sdt(p) and LEFTOVER.search(ptext(p))]
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = new if info.filename == "word/document.xml" else zin.read(info.filename)
            zout.writestr(info, data)
    return log, left


if __name__ == "__main__":
    for src, dst, key in zip(sys.argv[1::3], sys.argv[2::3], sys.argv[3::3]):
        log, left = run(src, dst, key)
        print("=====", key, len(log), "pakeitimų")
        for l in log:
            print("  ", l)
        print("  LIKO:", left)
