# -*- coding: utf-8 -*-
"""Atsitiktiniai juodraščiai -> Validate -> PA imitacija (abu lūžių variantai, visi 4 šablonai) -> formatavimas.
Tikrinama: formatavimas nekrenta (nenaudojamas atsarginis kelias), XML taisyklingas, nelieka laukelių ir žymų."""
import json, os, random, re, subprocess, sys, tempfile, zipfile, io
import xml.etree.ElementTree as ET
import yaml
APP, TPL, FLOW = sys.argv[1], sys.argv[2], sys.argv[3]
random.seed(int(sys.argv[4]) if len(sys.argv) > 4 else 1)
NRUNS = int(sys.argv[5]) if len(sys.argv) > 5 else 40
HERE = os.path.dirname(os.path.abspath(__file__))
d = yaml.safe_load(open(APP, encoding="utf-8"))
N = {n["data"]["title"]: n["data"] for n in d["workflow"]["graph"]["nodes"]}
nv, npu = {}, {}
exec(N["Validate Spec JSON"]["code"], nv); exec(N["Parse URL + Reset"]["code"], npu)
T = {"fiksuoto_ikainio": "Fiksuoto_ikainio", "fiksuotos_kainos": "Fiksuoto_kainos", "kintamo_ikainio": "Kintamo_ikainio", "islaidu_atlyginimo": "Islaidu_atlyginimo", "misri": "Fiksuoto_ikainio"}
ZOD = ["Tiekėjas", "privalo", "per 5 (penkias) darbo dienas", "4.2.1 punktą", "&", "<b>", "\"kabutės\"", "„lietuviškos“", "100 %", "a < b > c",
       "–", "nr.", "1.", "2026-11-05", "😀", "\t", "  ", "x" * 300, "]]>", "&amp;", "'", "ĄČĘĖĮŠŲŪŽ"]
def sak(): return " ".join(random.choice(ZOD) for _ in range(random.randint(1, 14)))
def sek(nr, pav):
    L = ["%d. %s" % (nr, pav)]
    for i in range(random.randint(0, 9)):
        k = random.random()
        if k < 0.45: L.append("%d.%d. %s" % (nr, i + 1, sak()))
        elif k < 0.6: L.append("%d.%d.%d. %s" % (nr, i + 1, random.randint(1, 4), sak()))
        elif k < 0.7: L.append("- " + sak())
        elif k < 0.78: L.append("| Eil. Nr. | Reikalavimas | Reikalaujama reikšmė |\n|---|---|---|\n" + "\n".join("| %d | %s | %s |" % (j, sak().replace("|", "/"), sak().replace("|", "/")) for j in range(random.randint(0, 4))))
        elif k < 0.84: L.append("")
        elif k < 0.9: L.append("[Šablono standartinė nuostata]")
        else: L.append(sak() + (":" if random.random() < 0.4 else ""))
    return L
def juodrastis():
    S = [(1, "SĄVOKOS IR SUTRUMPINIMAI"), (2, "PIRKIMO OBJEKTO SKAIDYMAS Į DALIS"), (3, "PIRKIMO OBJEKTAS IR KIEKIAI"), (4, "PIRKIMO OBJEKTO APRAŠYMAS"),
         (5, "VYKDYMO VIETA"), (6, "VYKDYMO TVARKA IR TERMINAI"), (7, "APLINKOSAUGOS REIKALAVIMAI"), (8, "APMOKĖJIMO SĄLYGOS"), (9, "KITA DALIS")]
    L = ["TECHNINĖ SPECIFIKACIJA", sak()[:60]] if random.random() < 0.7 else []
    for nr, pav in S:
        if random.random() < 0.85:
            L += sek(nr, pav)
            if nr == 1 and random.random() < 0.8: L.append("1.4. Pirkimo objektas – " + sak() + " (toliau – Paslaugos).")
            if nr == 6 and random.random() < 0.7: L.append("6.1.1. Sutartis įsigalioja nuo jos pasirašymo dienos ir galioja %d mėn. %s" % (random.randint(1, 40), sak()))
    return "\n".join(L)
tmp = tempfile.mkdtemp(); bad = 0; n = 0
for i in range(NRUNS):
    kt = random.choice(list(T))
    b = {"pirkimo_rusis": random.choice(["prekes", "paslaugos", "darbai", ""]), "kainodara_tipas": kt, "pirkimo_verte_eur": random.choice(["15000", "", "x"]),
         "_pirkimo_budas": random.choice(["mazos_vertes", "supaprastintas", "nezinomas"])}
    jd = juodrastis()
    r = nv["main"](juodrastis=jd, busena=json.dumps(b, ensure_ascii=False))
    if not r["valid"]:
        continue
    jf = os.path.join(tmp, "j.json"); open(jf, "w", encoding="utf-8").write(r["json_final"])
    for br in ([], ["br"]):
        n += 1
        raw = os.path.join(tmp, "pa.docx")
        pr = subprocess.run(["python3", "-I", os.path.join(HERE, "..", "tpl", "pa_sim.py"), os.path.join(TPL, T[kt] + "_kainodara_sablonas.docx"), raw, jf, FLOW, kt] + br, capture_output=True, text=True)
        if pr.returncode: bad += 1; print("PA sim klaida:", pr.stderr[-300:]); continue
        x = zipfile.ZipFile(raw).read("word/document.xml").decode("utf-8")
        try:
            y = npu["formatuoti_dokumenta"](x)
            ET.fromstring(y.encode("utf-8"))
            assert "<w:sdt" not in y and not re.search("[-]", y)
            # tekstas neprarastas: visi JSON tekstų žodžiai yra dokumente
            vis = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", y)).replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&apos;", "'").replace("&amp;", "&")
            j = json.loads(r["json_final"])
            for key in ("bendrieji_reikalavimai", "kainodara_blokas", "vykdymo_vieta", "papildomos_apmokejimo_salygos"):
                for ln in str(j[key]).split("\n"):
                    t = re.sub(r"^\d+(\.\d+)+\.\s+", "", ln)
                    t = re.sub(r"\s+", " ", t).strip()
                    if t and t not in vis:
                        raise AssertionError("dingo tekstas (%s): %r" % (key, t[:80]))
            out = npu["flatten_docx_bytes"](open(raw, "rb").read())
            assert zipfile.ZipFile(io.BytesIO(out)).read("word/document.xml").decode("utf-8") == y, "naudotas atsarginis kelias"
        except Exception as e:
            bad += 1; print("KLAIDA", kt, br, repr(e)[:300]); open(os.path.join(tmp, "bad_%d.txt" % i), "w").write(jd)
print("FMT FUZZ: paleidimų", n, "klaidų", bad, tmp if bad else "")
