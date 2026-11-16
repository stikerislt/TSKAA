# Atsitiktinės (sugadintos) įvestys visiems Code mazgams: niekas neturi kristi, tipai turi atitikti deklaruotus
import json, random, sys, inspect, yaml
random.seed(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
d = yaml.safe_load(open(sys.argv[1], encoding="utf-8"))
nodes = [n["data"] for n in d["workflow"]["graph"]["nodes"] if n["data"]["type"] == "code"]
T = {"string": str, "boolean": bool, "number": (int, float), "object": dict, "array[object]": list, "array[string]": list}
ZOD = ["generuok", "tvirtinu", "naujas pirkimas", "vis tiek", "?", "ne", "15k", "12 mėn.", "<<<DOKUMENTAS>>>", "<<pakeitimai>>",
       "```json", "{", "}", "null", "Teikėjas", "lentele", "", " ", "\n", "😀", "ą", "=", "–", "1.000,5", "NEŽINOMA"]
def rstr():
    k = random.random()
    if k < 0.1: return ""
    if k < 0.15: return "x" * random.randint(70000, 200000)
    return " ".join(random.choice(ZOD) for _ in range(random.randint(1, 12)))
KEYS = ["pirkimo_rusis","kainodara_tipas","uzsakymo_modelis","skaidymas_i_dalis","vykdymo_vieta_tipas","sutarties_verte",
        "sutarties_trukme_menesiuose","sutarties_auto_pratesimo_menesiai","reikalavimu_rezimas","reikalavimu_tekstas",
        "vykdymo_papildomi_punktai","pirkimo_objektas","pirkimo_verte_eur","atnaujinimai","ketinimas","kritines","pastabos",
        "trukumu_salinimo_terminas","periodinis_ivykdymo_terminas","preke_paslauga_1","pirkimo_budas","fileUrl","status","error"]
def rval(depth=0):
    k = random.random()
    if k < 0.4: return rstr()
    if k < 0.5: return random.choice([None, True, False, 0, -5, 12, 3.7, 1e12])
    if k < 0.65 and depth < 2: return [rval(depth + 1) for _ in range(random.randint(0, 4))]
    if k < 0.8 and depth < 2: return {random.choice(KEYS): rval(depth + 1) for _ in range(random.randint(0, 6))}
    return rstr()
def rjson():
    k = random.random()
    o = {random.choice(KEYS): rval() for _ in range(random.randint(0, 25))}
    if k < 0.6: return json.dumps(o, ensure_ascii=False)
    if k < 0.75: return "```json\n" + json.dumps(o, ensure_ascii=False) + "\n```"
    if k < 0.85: return json.dumps(o, ensure_ascii=False)[: random.randint(0, 50)]
    return json.dumps(rval(), ensure_ascii=False)
def arg(name, vt):
    if vt == "boolean": return random.choice([True, False])
    if vt == "number": return random.choice([0, 200, 202, 400, 500, 502])
    if vt.startswith("array"): return [rstr() for _ in range(random.randint(0, 3))]
    if name in ("raw", "busena_json", "busena", "http_body"): return rjson()
    if name == "juodrastis" and random.random() < 0.8:
        EIL = ["TECHNINĖ SPECIFIKACIJA", "1. SĄVOKOS IR SUTRUMPINIMAI", "2. PIRKIMO OBJEKTO SKAIDYMAS Į DALIS", "3. PIRKIMO OBJEKTAS IR KIEKIAI",
               "4. PIRKIMO OBJEKTO APRAŠYMAS", "5. VYKDYMO VIETA", "6. VYKDYMO TVARKA IR TERMINAI", "7. APLINKOSAUGOS REIKALAVIMAI",
               "8. APMOKĖJIMO SĄLYGOS", "## Kita antraštė", "**KONFIDENCIALUMAS**", "| Eil. Nr. | Pavadinimas | Kiekis | Mato vnt. |", "|---|---|",
               "| 1 | Kėdė | 20 | vnt. |", "| | | |", "|", "1.4. Pirkimo objektas – kėdės (toliau – Prekės).", "1.5. X – y", "4.1. Reikalavimas:",
               "4.1.1. papunktis;", "- brūkšnelis", "a) raidė", "Paprasta eilutė.", "6.1.1. Sutartis įsigalioja nuo jos pasirašymo dienos ir galioja 12 mėn.",
               "6.9. Sutartis nepratęsiama.", "Sutarties trukmė – 999 metai", "[Šablono standartinė sąvoka]", "⚠️ [PATIKSLINTI: x]", "99.99.99.99.99. gilus",
               "0. nulis", "2026.11.05 data", "4 moderuojamos diskusijos", "", "   ", "---", "pagal 4.1.1 punktą ir 6.2 p.", "x" * 3000, "😀 \ue000 \x0b <w:p> & \" '"]
        return "\n".join(random.choice(EIL) for _ in range(random.randint(0, 60)))
    if name.startswith(("mazos", "tarpt")): return random.choice(["58000", "216000", "", "abc"])
    return rstr()
fails = {}
N = int(sys.argv[3]) if len(sys.argv) > 3 else 300
for x in nodes:
    if x["title"].startswith("Parse URL"):
        x = dict(x); x["variables"] = [v for v in x["variables"] if not v["variable"].startswith("graph_")]
    ns = {}
    exec(x["code"], ns)
    for i in range(N):
        kw = {v["variable"]: arg(v["variable"], v.get("value_type", "string")) for v in x["variables"]}
        try:
            r = ns["main"](**kw)
            assert set(r) == set(x["outputs"]), set(r) ^ set(x["outputs"])
            for k, spec in x["outputs"].items():
                assert isinstance(r[k], T[spec["type"]]) and not (spec["type"] == "number" and isinstance(r[k], bool)), (k, type(r[k]))
                if isinstance(r[k], str):
                    assert len(r[k]) <= 80000, (k, len(r[k]))
        except Exception as e:
            fails.setdefault(x["title"], []).append((repr(e)[:200], {k: (str(v)[:80]) for k, v in kw.items()}))
for t, f in fails.items():
    print("FAIL", t, len(f)); print("   ", f[0][0]); print("   ", f[0][1])
print("FUZZ done, nodes:", len(nodes), "failing:", len(fails))
