# -*- coding: utf-8 -*-
"""Sudaro Viešųjų pirkimų AI agentas v2 Dify DSL iš originalaus app.yaml."""
import copy
import sys
import uuid

import yaml

sys.path.insert(0, sys.argv[3])
import code_nodes as C  # noqa: E402
import prompts as P  # noqa: E402
import assemble as A  # noqa: E402
import format_src as F  # noqa: E402
TPL_DIR = sys.argv[4] if len(sys.argv) > 4 else __import__("os").path.join(sys.argv[3], "..", "tpl", "out")

SRC, OUT = sys.argv[1], sys.argv[2]
d = yaml.safe_load(open(SRC, encoding="utf-8"))
old = {n["id"]: n for n in d["workflow"]["graph"]["nodes"]}

START = "1777892144047"
DOCX = "1778200000001"
KW = "1778400000001"
MCPQ, MCP1, MCP2, MCP3, MCPR, MCPT, MCPJ = ("1779500000001", "1779500000002", "1779500000003",
                                            "1779500000004", "1779500000005", "1779500000006", "1779500000007")
NERASTA, GOOGLE, MERGE, BAIGTI_G, BAIGTI = ("1779700000001", "1779600000001", "1779700000002",
                                            "1779700000003", "1779700000004")
KB = "1777892168750"
LJSON = "1777892335337"
VALID, VALID_OK, VALID_ERR = "1779200000001", "1779200000002", "1779200000004"
HTTP, PARSE, FINAL = "1777900586773", "1778300000001", "answer"

N = {k: "20010000000%02d" % i for i, k in enumerate([
    "kontekstas", "analize", "sprendimas", "saugoti", "paieska_if", "veiksmas",
    "pokalbis", "ans_pokalbis", "juodrastis", "isk_jd", "as_jd", "ans_jd",
    "taisymas", "isk_t", "as_t", "ans_t", "atnaujinimas", "isk_a", "as_a", "ans_a",
    "ans_patv", "patikra", "patikra_kod", "blokuoti_if", "ans_blok", "valyti",
    "ans_klausti", "ans_rodyti", "word_if"], start=1)}


def sub(text):
    return (text.replace("__N1__", N["kontekstas"]).replace("__N3__", N["sprendimas"]))


nodes = {}
pos = {}


def place(nid, x, y):
    pos[nid] = (x, y)


def node(nid, data):
    data = dict(data)
    data.setdefault("selected", False)
    data.setdefault("desc", "")
    nodes[nid] = data


def keep(nid, **changes):
    data = copy.deepcopy(old[nid]["data"])
    data.update(changes)
    node(nid, data)


def var(sel, name, vtype="string"):
    return {"value_selector": sel, "value_type": vtype, "variable": name}


def outs(**kw):
    return {k: {"children": None, "type": v} for k, v in kw.items()}


def code(nid, title, src, variables, outputs):
    node(nid, {"type": "code", "title": title, "code_language": "python3", "code": src,
               "variables": variables, "outputs": outputs})


def llm(nid, title, system, user=None, temp=0.2, memory=None, context=None):
    pt = [{"id": str(uuid.uuid4()), "role": "system", "text": sub(system)}]
    if user:
        pt.append({"id": str(uuid.uuid4()), "role": "user", "text": sub(user)})
    data = {"type": "llm", "title": title,
            "model": {"completion_params": {"temperature": temp}, "mode": "chat", "name": "gpt-5.4",
                      "provider": "langgenius/openai/openai"},
            "prompt_template": pt, "vision": {"enabled": False},
            "context": {"enabled": bool(context), "variable_selector": context or []}}
    if memory:
        data["memory"] = {"query_prompt_template": "{{#sys.query#}}", "role_prefix": {"assistant": "", "user": ""},
                          "window": {"enabled": True, "size": memory}}
    node(nid, data)


def answer(nid, title, text):
    node(nid, {"type": "answer", "title": title, "answer": sub(text), "variables": []})


def assign(nid, title, pairs):
    node(nid, {"type": "assigner", "title": title, "version": "2", "items": [
        {"input_type": "variable", "operation": "over-write", "value": src,
         "variable_selector": ["conversation", dst], "write_mode": "over-write"} for dst, src in pairs]})


def cond(sel, value, vtype="string"):
    return {"comparison_operator": "is", "id": str(uuid.uuid4()), "value": value, "varType": vtype,
            "variable_selector": sel}


def ifelse(nid, title, cases):
    node(nid, {"type": "if-else", "title": title, "cases": [
        {"case_id": cid, "id": cid, "logical_operator": "and", "conditions": cs} for cid, cs in cases]})


S = N["sprendimas"]
# ---------------- bendroji dalis ----------------
keep(START)
keep(DOCX)
code(N["kontekstas"], "Paruošti kontekstą", C.KONTEKSTAS_CODE,
     [var([DOCX, "text"], "naujas", "array[string]"),
      var(["conversation", "ikelto_dokumento_tekstas"], "esamas_dok"),
      var(["conversation", "ts_busena"], "busena"),
      var(["conversation", "juodrastis"], "juodrastis"),
      var([START, "sys.query"], "q")],
     outs(dokumentas="string", naujas_dokumentas="boolean", dokumento_istrauka="string", failas_neperskaitytas="boolean",
          dokumentas_pokalbiui="string",
          busena_json="string", juodrastis_yra="string", juodrascio_pradzia="string"))
llm(N["analize"], "LLM Analizė", P.ANALIZE, temp=0.1, memory=6)
code(S, "Būsena ir sprendimas", C.SPRENDIMAS_CODE,
     [var([N["analize"], "text"], "raw"),
      var([N["kontekstas"], "busena_json"], "busena_json"),
      var([N["kontekstas"], "juodrastis_yra"], "juodrastis_yra"),
      var([N["kontekstas"], "naujas_dokumentas"], "naujas_dokumentas", "boolean"),
      var([N["kontekstas"], "dokumentas"], "dokumentas"),
      var(["conversation", "juodrastis"], "juodrastis"),
      var([START, "sys.query"], "q"),
      var(["conversation", "patvirtinta"], "patvirtinta", "boolean"),
      var(["conversation", "search_done"], "search_done", "boolean"),
      var(["conversation", "paieskos_rezultatai"], "paieskos"),
      var(["env", "MAZOS_VERTES_RIBA_PP"], "mazos_pp"),
      var(["env", "MAZOS_VERTES_RIBA_DARBAI"], "mazos_darbai"),
      var(["env", "TARPT_RIBA_PP"], "tarpt_pp"),
      var(["env", "TARPT_RIBA_DARBAI"], "tarpt_darbai"),
      var([N["kontekstas"], "failas_neperskaitytas"], "failas_neperskaitytas", "boolean"),
      var(["conversation", "vartotojo_tekstai"], "vartotojo_tekstai")],
     outs(busena_nauja="string", veiksmas="string", ketinimas="string", truksta="string",
          numatytieji_truksta="string", siulyti_numatytuosius="string", priminti_juodrasti="string", leisti_juodrascio_uzuominas="string", pastabos="string",
          taisymo_nurodymas="string", word_truksta="string", jd_ivadas="string", testi_word="string", kodo_atsakymas="string",
          word_klausimas="string", truksta_zmogui="string", turi_juodrasti="string",
          pirkimo_objektas="string", pirkimo_rusis="string",
          kainodara_tipas="string", uzsakymo_modelis="string", skaidymas_i_dalis="string",
          vykdymo_vieta_tipas="string", dokumento_rezimas="string", pirkimo_budas="string",
          kb_uzklausa="string", reikia_paieskos="boolean", ignoruoti_patikra="boolean",
          patvirtinta_out="boolean", juodrastis_out="string", dokumentas_out="string",
          search_done_out="boolean", paieskos_out="string", vartotojo_tekstai_out="string"))
assign(N["saugoti"], "Išsaugoti būseną", [
    ("ts_busena", [S, "busena_nauja"]), ("patvirtinta", [S, "patvirtinta_out"]),
    ("juodrastis", [S, "juodrastis_out"]), ("ikelto_dokumento_tekstas", [S, "dokumentas_out"]),
    ("search_done", [S, "search_done_out"]), ("paieskos_rezultatai", [S, "paieskos_out"]),
    ("vartotojo_tekstai", [S, "vartotojo_tekstai_out"])])
ifelse(N["paieska_if"], "Reikia paieškos?", [("true", [cond([S, "reikia_paieskos"], True, "boolean")])])

# ---------------- paieška (esami mazgai) ----------------
kw = copy.deepcopy(old[KW]["data"])
kw.pop("memory", None)
kw["prompt_template"] = [{"id": str(uuid.uuid4()), "role": "system", "text": P.KEYWORDS},
                         {"id": str(uuid.uuid4()), "role": "user", "text": "{{#%s.pirkimo_objektas#}}" % S}]
node(KW, kw)
for nid in (MCPQ, MCP1, MCP2, MCP3, MCPR, MCPT, MCPJ, NERASTA, GOOGLE, MERGE, BAIGTI_G, BAIGTI):
    keep(nid)

# ---------------- veiksmo maršrutizatorius ----------------
V_ = [S, "veiksmas"]
ifelse(N["veiksmas"], "Veiksmas?", [
    ("juodrastis", [cond(V_, "juodrastis")]), ("taisyti", [cond(V_, "taisyti")]),
    ("atnaujinti", [cond(V_, "atnaujinti")]), ("patvirtinti", [cond(V_, "patvirtinti")]),
    ("generuoti", [cond(V_, "generuoti")]), ("klausti", [cond(V_, "klausti")]), ("rodyti", [cond(V_, "rodyti")])])
# kodo klausimas (pvz. kainodaros būdas prieš Word) ir išsaugoto juodraščio parodymas – be LLM
answer(N["ans_klausti"], "Atsakymas: klausimas", "{{#%s.kodo_atsakymas#}}" % S)
answer(N["ans_rodyti"], "Atsakymas: rodyti juodraštį",
       "{{#%s.juodrastis_out#}}\n\n---\n✅ Tai dabartinis išsaugotas juodraštis. Pakeitimus galite rašyti laisva forma, "
       "o Word failui parašykite **generuok**." % S)

# pokalbis
llm(N["pokalbis"], "LLM Pokalbis", P.POKALBIS, temp=0.3, memory=10)
code(N["valyti"], "Sutvarkyti atsakymą", C.VALYTI_CODE,
     [var([N["pokalbis"], "text"], "tekstas"), var([S, "priminti_juodrasti"], "priminti"),
      var([S, "leisti_juodrascio_uzuominas"], "leisti"), var([S, "turi_juodrasti"], "turi_jd"),
      var([S, "truksta_zmogui"], "truksta"), var([S, "word_klausimas"], "word_klausimas")],
     outs(tekstas="string"))
answer(N["ans_pokalbis"], "Atsakymas: pokalbis", "{{#%s.tekstas#}}" % N["valyti"])

# juodraštis
keep(KB, query_variable_selector=[S, "kb_uzklausa"],
     multiple_retrieval_config=dict(old[KB]["data"]["multiple_retrieval_config"], top_k=6))
llm(N["juodrastis"], "LLM Juodraštis", P.JUODRASTIS, user="{{#sys.query#}}", temp=0.3, context=[KB, "result"])
for key, rez, src in (("jd", "juodrastis", "juodrastis"), ("t", "taisyti", "taisymas"), ("a", "atnaujinti", "atnaujinimas")):
    code(N["isk_" + key], "Išskirti: " + rez, C.isskirti_code(rez),
         [var([N[src], "text"], "tekstas"),
          var(["conversation", "ikelto_dokumento_tekstas" if key == "a" else "juodrastis"], "senas"),
          var([START, "sys.query"], "q"), var([S, "word_truksta"], "word_truksta"), var([S, "jd_ivadas"], "ivadas")],
         outs(juodrastis="string", rodyti="string", patvirtinta="boolean", pastabos="string"))
    assign(N["as_" + key], "Išsaugoti juodraštį: " + rez,
           [("juodrastis", [N["isk_" + key], "juodrastis"]), ("patvirtinta", [N["isk_" + key], "patvirtinta"])])
    answer(N["ans_" + key], "Atsakymas: " + rez, "{{#%s.rodyti#}}" % N["isk_" + key])

llm(N["taisymas"], "LLM Taisymas", P.TAISYMAS, temp=0.1, memory=4)
llm(N["atnaujinimas"], "LLM TS atnaujinimas", P.ATNAUJINIMAS, user="{{#sys.query#}}", temp=0.2)
# po naujo juodraščio: jei vartotojas prašė Word („generuok“, „word“, „taip“) – tame pačiame žingsnyje tęsiama į Word generavimą
ifelse(N["word_if"], "Word iš karto?", [("true", [cond([S, "testi_word"], "taip")])])
answer(N["ans_patv"], "Atsakymas: patvirtinta",
       "✅ Juodraštis patvirtintas.\n\nWord dokumentui parašykite **generuok**. "
       "Jei dar norite ką nors pakeisti – tiesiog parašykite, ką keisti.")

# ---------------- generavimas ----------------
vd = copy.deepcopy(old[VALID]["data"])
vd["code"] = A.validate_code(TPL_DIR)
vd["variables"] = [var(["conversation", "juodrastis"], "juodrastis"), var([S, "busena_nauja"], "busena")]
vd["outputs"] = outs(valid="boolean", errors="string", json_final="string", pastabos="string", pirkimo_rusis="string",
                     kainodara_tipas="string", uzsakymo_modelis="string", skaidymas_i_dalis="string",
                     vykdymo_vieta_tipas="string")
vd["desc"] = "v3: patvirtintas juodraštis perkeliamas į Word laukus pažodžiui (kodu, be LLM)"
node(VALID, vd)
keep(VALID_OK)
keep(VALID_ERR, answer="⚠️ Word dokumento dar negaliu sugeneruoti:\n\n{{#%s.errors#}}\n\n"
     "Parašykite atsakymą laisva forma – juodraštį papildysiu, tada vėl parašykite **generuok**." % VALID)
llm(N["patikra"], "LLM Kokybės patikra", P.PATIKRA, user="{{#%s.json_final#}}" % VALID, temp=0.1)
code(N["patikra_kod"], "Patikros rezultatas", C.PATIKRA_CODE,
     [var([N["patikra"], "text"], "raw"), var([S, "ignoruoti_patikra"], "ignoruoti", "boolean")],
     outs(blokuoti="boolean", kritines="string", pastabos="string"))
keep(HTTP, url="{{#env.PA_FLOW_URL#}}")
pr = copy.deepcopy(old[PARSE]["data"])
pr["variables"] = [v for v in pr["variables"] if v["value_selector"][0] != "conversation"]
node(PARSE, pr)
keep(FINAL, answer="{{#%s.user_message#}}\n\n{{#%s.pastabos#}}\n\n{{#%s.pastabos#}}\n\n"
     "Norėdami ką nors pakeisti – parašykite pataisymą ir vėl **generuok**. Juodraščio tekstą pokalbyje parodysiu parašius "
     "**rodyk juodraštį**. Kitam pirkimui – **naujas pirkimas**."
     % (PARSE, VALID, N["patikra_kod"]))

# ---------------- briaunos ----------------
edges = []


def e(src, tgt, handle="source"):
    edges.append((src, handle, tgt))


e(START, DOCX); e(DOCX, N["kontekstas"]); e(N["kontekstas"], N["analize"]); e(N["analize"], S)
e(S, N["saugoti"]); e(N["saugoti"], N["paieska_if"])
e(N["paieska_if"], KW, "true"); e(N["paieska_if"], N["veiksmas"], "false")
e(KW, MCPQ); e(MCPQ, MCP1); e(MCP1, MCP2); e(MCP2, MCP3); e(MCP3, MCPR); e(MCPR, NERASTA)
e(NERASTA, GOOGLE, "true"); e(GOOGLE, MERGE); e(MERGE, BAIGTI_G); e(BAIGTI_G, N["veiksmas"])
e(NERASTA, MCPT, "false"); e(MCPT, MCPJ); e(MCPJ, BAIGTI); e(BAIGTI, N["veiksmas"])
e(N["veiksmas"], KB, "juodrastis"); e(KB, N["juodrastis"]); e(N["juodrastis"], N["isk_jd"])
e(N["isk_jd"], N["as_jd"]); e(N["as_jd"], N["word_if"]); e(N["word_if"], N["ans_jd"], "false")
e(N["veiksmas"], N["ans_klausti"], "klausti"); e(N["veiksmas"], N["ans_rodyti"], "rodyti")
e(N["veiksmas"], N["taisymas"], "taisyti"); e(N["taisymas"], N["isk_t"]); e(N["isk_t"], N["as_t"]); e(N["as_t"], N["ans_t"])
e(N["veiksmas"], N["atnaujinimas"], "atnaujinti"); e(N["atnaujinimas"], N["isk_a"]); e(N["isk_a"], N["as_a"]); e(N["as_a"], N["ans_a"])
e(N["veiksmas"], N["ans_patv"], "patvirtinti")
e(N["veiksmas"], VALID, "generuoti"); e(VALID, VALID_OK)
e(VALID_OK, N["patikra"], "true"); e(VALID_OK, VALID_ERR, "false")
e(N["patikra"], N["patikra_kod"]); e(N["patikra_kod"], HTTP)
e(HTTP, PARSE); e(PARSE, FINAL)
e(N["veiksmas"], N["pokalbis"], "false"); e(N["pokalbis"], N["valyti"]); e(N["valyti"], N["ans_pokalbis"])

# ---------------- pozicijos ----------------
col = 320
layout = [
    (START, 0, 0), (DOCX, 1, 0), (N["kontekstas"], 2, 0), (N["analize"], 3, 0), (S, 4, 0), (N["saugoti"], 5, 0),
    (N["paieska_if"], 6, 0), (KW, 6, 2), (MCPQ, 7, 2), (MCP1, 8, 2), (MCP2, 9, 2), (MCP3, 10, 2), (MCPR, 11, 2),
    (NERASTA, 12, 2), (GOOGLE, 13, 1.5), (MERGE, 14, 1.5), (BAIGTI_G, 15, 1.5), (MCPT, 13, 3), (MCPJ, 14, 3),
    (BAIGTI, 15, 3), (N["veiksmas"], 16, 0),
    (N["pokalbis"], 17, -3), (N["valyti"], 18, -3), (N["ans_pokalbis"], 19, -3),
    (KB, 17, -1.5), (N["juodrastis"], 18, -1.5), (N["isk_jd"], 19, -1.5), (N["as_jd"], 20, -1.5), (N["word_if"], 21, -1.5), (N["ans_jd"], 22, -1.5),
    (N["ans_klausti"], 17, -4.5), (N["ans_rodyti"], 18, -4.5),
    (N["taisymas"], 17, 0), (N["isk_t"], 18, 0), (N["as_t"], 19, 0), (N["ans_t"], 20, 0),
    (N["atnaujinimas"], 17, 1.5), (N["isk_a"], 18, 1.5), (N["as_a"], 19, 1.5), (N["ans_a"], 20, 1.5),
    (N["ans_patv"], 17, 3), (VALID, 18, 4.5), (VALID_OK, 19, 4.5), (VALID_ERR, 20, 6),
    (N["patikra"], 20, 4.5), (N["patikra_kod"], 21, 4.5),
    (HTTP, 22, 4.5), (PARSE, 23, 4.5), (FINAL, 24, 4.5),
]
for nid, cx, cy in layout:
    place(nid, 80 + cx * col, 300 + int(cy * 200))
assert set(pos) == set(nodes), (set(nodes) - set(pos), set(pos) - set(nodes))

types = {nid: dd["type"] for nid, dd in nodes.items()}
g_nodes = []
for nid, dd in nodes.items():
    x, y = pos[nid]
    g_nodes.append({"id": nid, "type": "custom", "data": dd, "position": {"x": x, "y": y},
                    "positionAbsolute": {"x": x, "y": y}, "width": 242, "height": 120, "selected": False,
                    "sourcePosition": "right", "targetPosition": "left", "zIndex": 0})
g_edges = [{"id": "%s-%s-%s-target" % (s, h, t), "source": s, "sourceHandle": h, "target": t,
            "targetHandle": "target", "type": "custom", "zIndex": 0, "selected": False,
            "data": {"isInIteration": False, "isInLoop": False, "sourceType": types[s], "targetType": types[t]}}
           for s, h, t in edges]

wf = d["workflow"]
wf["graph"] = {"nodes": g_nodes, "edges": g_edges, "viewport": {"x": 0, "y": 0, "zoom": 0.35}}


def cv(name, vtype, value, desc):
    return {"id": str(uuid.uuid5(uuid.NAMESPACE_URL, "govilnius-ts-v2-" + name)), "name": name,
            "selector": ["conversation", name], "value_type": vtype, "value": value, "description": desc}


wf["conversation_variables"] = [
    cv("ts_busena", "string", "", "Pirkimo būsena (JSON): visi žinomi faktai; atnaujinama kiekvieną ėjimą"),
    cv("juodrastis", "string", "", "Dabartinis TS juodraštis – vienintelis Word šaltinis"),
    cv("patvirtinta", "boolean", False, "Ar dabartinis juodraštis patvirtintas"),
    cv("ikelto_dokumento_tekstas", "string", "", "Įkelto dokumento tekstas (iki 80 000 simb.)"),
    cv("search_done", "boolean", False, "Precedentų paieška atlikta"),
    cv("paieskos_rezultatai", "string", "", "viespirkiai.org paieškos rezultatai"),
    cv("vartotojo_tekstai", "string", "", "Vartotojo žinutės pažodžiui (pirminis šaltinis juodraščiui; iki 30 000 simb.)"),
]


def ev(name, vtype, value, desc):
    return {"id": str(uuid.uuid5(uuid.NAMESPACE_URL, "govilnius-ts-v2-env-" + name)), "name": name,
            "selector": ["env", name], "value_type": vtype, "value": value, "description": desc}


env = [x for x in wf["environment_variables"] if x["name"] != "GRAPH_SSL_VERIFY"]
env += [
    ev("GRAPH_SSL_VERIFY", "string", "", "SSL patikra Graph API: tuščia = bandyti su patikra, po sertifikato klaidos – be jos (kaip v1 su korporatyviniu proxy); true = visada tikrinti"),
    ev("MAZOS_VERTES_RIBA_PP", "string", "58000", "VPĮ 4 str. 3 d.: mažos vertės riba prekėms ir paslaugoms (Eur be PVM) – patikrinkite e-TAR"),
    ev("MAZOS_VERTES_RIBA_DARBAI", "string", "145000", "VPĮ 4 str. 3 d.: mažos vertės riba darbams (Eur be PVM) – patikrinkite e-TAR"),
    ev("TARPT_RIBA_PP", "string", "216000", "ES riba 2026–2027 m. ne centrinėms perkančiosioms organizacijoms, prekės ir paslaugos (Reg. 2025/2152)"),
    ev("TARPT_RIBA_DARBAI", "string", "5404000", "ES riba 2026–2027 m., darbai (Reg. 2025/2152)"),
    ev("PA_FLOW_URL", "secret", "", "Power Automate srauto trigerio URL (su sig=). Įrašykite po importo"),
]
wf["environment_variables"] = env
# pasisveikinimo tekstas paliekamas pirminis (iš originalaus eksporto) – vartotojo sprendimas, 2026-11-11;
# keičiama tik 3 žingsnio pabaiga: aiškiai išvardijama, ką ir kada rašyti (vartotojo prašymas, 2026-11-11)
_PAS_SENA = ("Jį galėsite peržiūrėti, koreguoti ir papildyti.\n"
             "Jei sugeneruotas variantas tinka, parašykite „tvirtinu“.\n"
             "Po patvirtinimo, jei norėsite gauti Word dokumentą, parašykite „generuok“.")
_PAS_NAUJA = ("Prieš tai paklaus, ar juodraštį norite gauti iš karto Word formatu (nuoroda į failą), ar pirma peržiūrėti pokalbyje.\n"
              "Juodraštį galėsite koreguoti ir papildyti – pakeitimus rašykite laisva forma.\n\n"
              "Ką rašyti:\n\n"
              "„generuok“ (arba „word“) – kai norite gauti Word dokumentą: gausite nuorodą į failą. "
              "Jei juodraščio dar nėra, jis bus parengtas tame pačiame žingsnyje.\n"
              "„rašyk juodraštį“ – jei dalies informacijos dar neturite, o juodraštį norite pamatyti pokalbyje. "
              "Trūkstamos vietos bus pažymėtos ⚠️.\n"
              "„rodyk juodraštį“ – kai norite pamatyti išsaugotą juodraštį pokalbyje.\n"
              "„tvirtinu“ – kai juodraštis tinka.\n"
              "„naujas pirkimas“ – kai norite pradėti kitą pirkimą tame pačiame pokalbyje.")
_pas = wf["features"]["opening_statement"]
assert _pas.count(_PAS_SENA) == 1, "pasisveikinimo tekstas pasikeitė – patikrinkite 3 žingsnį"
wf["features"]["opening_statement"] = _pas.replace(_PAS_SENA, _PAS_NAUJA)
LAIDA = "12-03 nr. 11"  # keičiama su kiekvienu pateiktu paketu, kad Dify programų sąraše būtų matyti, kuri versija atidaryta
d["app"]["name"] = "Viešųjų pirkimų AI agentas v2 (" + LAIDA + ")"
d["app"]["description"] = "Laida " + LAIDA + ". Kai informacijos pakanka, agentas klausia, ar juodraštį pateikti Word formatu; „generuok“ / „word“ visada baigiasi Word nuoroda tame pačiame žingsnyje."
if "site" in d:
    d["site"]["title"] = d["app"]["name"]

# --- Atsparumas išorinių paslaugų klaidoms (3-ioji peržiūra) ---
_BY = {n["id"]: n["data"] for n in g_nodes}
def _def(nid, *vals, retry=None):
    x = _BY[nid]
    x["error_strategy"] = "default-value"
    x["default_value"] = [{"key": k, "type": t, "value": v} for k, t, v in vals]
    if retry:
        x["retry_config"] = {"max_retries": retry[0], "retry_enabled": True, "retry_interval": retry[1]}
for _mcp in ("1779500000002", "1779500000003", "1779500000004", "1779500000006"):
    _def(_mcp, ("body", "string", ""), ("status_code", "number", 0), retry=(2, 1000))
_def("1779600000001", ("text", "string", ""), retry=(1, 1000))          # Google
_def("2001000000002", ("text", "string", ""), retry=(2, 2000))          # LLM Analizė -> Sprendimas: „nenuskaitytas“
_def("1778400000001", ("text", "string", ""), retry=(2, 2000))          # Keywords
_def("2001000000022", ("text", "string", ""), retry=(2, 2000))          # Kokybės patikra -> neblokuoja
for _llm in ("2001000000007", "2001000000009", "2001000000013", "2001000000017"):
    _BY[_llm]["retry_config"] = {"max_retries": 2, "retry_enabled": True, "retry_interval": 2000}
# Power Automate: vienas pakartojimas po 5 s (ne 3 x 100 ms) – mažiau dubliuotų Word failų; klaida -> Parse URL pranešimas
_def("1777900586773", ("body", "string", ""), ("status_code", "number", 0), retry=(1, 5000))
_pc = _BY["1778300000001"]["code"]
_fl_old = """                if info.filename in _PARTS:
                    text = raw.decode("utf-8")
                    text = _unwrap_sdt_xml(text)
                    raw = text.encode("utf-8")"""
assert _pc.count(_fl_old) == 1
_pc = _pc.replace(_fl_old, """                if info.filename in _PARTS:
                    text = raw.decode("utf-8")
                    naujas = None
                    if info.filename == "word/document.xml":
                        _FMT.clear()
                        try:
                            naujas = formatuoti_dokumenta(text)
                            _FMT["ok"] = bool(naujas)
                            _FMT["rankiniai"] = _f_rankiniai_numeriai(naujas or "")
                        except Exception as e:
                            naujas = None  # formatavimas nepavyko – paliekamas paprastas laukelių pašalinimas (apie tai pranešama)
                            _FMT["klaida"] = str(e)[:120]
                    text = naujas if naujas else _unwrap_sdt_xml(text)
                    raw = text.encode("utf-8")""")
_anchor = "def _share_token(file_url: str) -> str:"
assert _pc.count(_anchor) == 1
_pc = _pc.replace(_anchor, F.FORMAT_SRC.strip("\n") + "\n\n\n" + _anchor)
_pc = _pc.replace("(content control blokai pašalinti automatiškai)", "(laukeliai pašalinti, pastraipos ir numeracija sutvarkytos automatiškai)")
_fn_old = """                elif flatten_note:
                    user_message += (
                        "\\n\\n⚠️ Nepavyko pašalinti Word laukų automatiškai (Graph): \""""
assert _pc.count(_fn_old) == 1, _pc.count(_fn_old)
_pc = _pc.replace(_fn_old, """                elif not flatten_note:
                    user_message += (
                        "\\n\\n⚠️ Automatinė numeracija nepritaikyta: Dify programoje neįrašytas GRAPH_CLIENT_SECRET (Env). "
                        "Visas tekstas dokumente yra, bet punktų numeriai įrašyti tekstu ir punktai nesuskaidyti į atskiras pastraipas. "
                        "Administratorius turi įrašyti reikšmę ir paspausti Publish – tada parašykite **generuok** dar kartą."
                    )
""" + _fn_old)
# pranešimas apie numeraciją: pasakoma tiksliai, kas dokumente automatiška, o kas įrašyta tekstu (vartotojo klausimas, 2026-12-03)
_ok_old = """                if flatten_note == "ok":
                    user_message += (
                        "\\n\\n📝 Dokumentas suformatuotas kaip paprastas tekstas "
                        "(laukeliai pašalinti, pastraipos ir numeracija sutvarkytos automatiškai)."
                    )"""
assert _pc.count(_ok_old) == 1, _pc.count(_ok_old)
_pc = _pc.replace(_ok_old, """                if flatten_note == "ok" and _FMT.get("ok") and not _FMT.get("rankiniai"):
                    user_message += (
                        "\\n\\n📝 Punktų numeracija dokumente automatinė (Word sąrašas): įterpus ar pašalinus punktą, kiti punktai "
                        "persinumeruoja patys. Nuorodos tekste (pvz. „6.3 punkte“) ir lentelių eilučių numeriai įrašyti tekstu – "
                        "po tokių pakeitimų juos peržiūrėkite."
                    )
                elif flatten_note == "ok" and _FMT.get("ok"):
                    user_message += (
                        "\\n\\n⚠️ Punktų numeracija dokumente automatinė, išskyrus " + str(_FMT.get("rankiniai")) + " pastraipą(-as), "
                        "kur numeris liko įrašytas tekstu – peržiūrėkite jas Word faile."
                    )
                elif flatten_note == "ok":
                    user_message += (
                        "\\n\\n⚠️ Automatinė numeracija nepritaikyta (formatavimo klaida" + ((": " + str(_FMT.get("klaida"))) if _FMT.get("klaida") else "")
                        + "). Visas tekstas dokumente yra, bet punktų numeriai įrašyti tekstu. Praneškite administratoriui."
                    )""")
_g_old = "⚠️ Nepavyko pašalinti Word laukų automatiškai (Graph): "
assert _pc.count(_g_old) == 1
_pc = _pc.replace(_g_old, "⚠️ Automatinė numeracija nepritaikyta – nepavyko sutvarkyti Word failo per Graph, todėl punktų numeriai liko įrašyti tekstu: ")
_old = """                if not parts:
                    parts.append("""
assert _pc.count(_old) == 1
_pc = _pc.replace(_old, """                if not parts and sc == 0 and not raw and not (pa_flow_url or "").strip():
                    parts.append(
                        "Nenustatytas Power Automate srauto adresas: Dify programos aplinkos kintamasis PA_FLOW_URL tuščias. "
                        "Administratorius turi jį įrašyti (Env) ir paspausti Publish – tada vėl parašykite **generuok**."
                    )
                if not parts and sc == 0 and not raw:
                    parts.append(
                        "Power Automate neatsakė laiku arba buvo nepasiekiamas. Prieš kartodami **generuok** "
                        "patikrinkite SharePoint aplanką – dokumentas galėjo būti sukurtas."
                    )
""" + _old)
# PA_FLOW_URL perduodamas tik tam, kad būtų galima pasakyti, jog jis neįrašytas (reikšmė niekur nerodoma)
_sig_old = """    graph_ssl_verify: str = "",
) -> dict:"""
assert _pc.count(_sig_old) == 1, _pc.count(_sig_old)
_pc = _pc.replace(_sig_old, """    graph_ssl_verify: str = "",
    pa_flow_url: str = "",
) -> dict:""")
_BY["1778300000001"]["code"] = _pc
_BY["1778300000001"]["variables"].append({"value_selector": ["env", "PA_FLOW_URL"], "value_type": "string", "variable": "pa_flow_url"})
# Dify Code mazgo išvesties eilutės riba ~80 000 simb. – paieškos tekstai apkarpomi
def _cap(nid, old, new):
    c = _BY[nid]["code"]
    assert c.count(old) == 1, (nid, old)
    _BY[nid]["code"] = c.replace(old, new)
_cap("1779500000007", '''"final_combined": "\\n\\n".join([d for d in dalys if d]).strip(),''',
     '''"final_combined": "\\n\\n".join([d for d in dalys if d]).strip()[:60000],''')
_cap("1779700000002", '''return {"final_combined": result, "search_done": True}''',
     '''return {"final_combined": result[:60000], "search_done": True}''')
_cap("1779500000005", '''        "santrauka": santrauka,
        "body_tekstas": body_tekstas,''', '''        "santrauka": santrauka[:40000],
        "body_tekstas": body_tekstas[:70000],''')
import re as _re
def _wrap(nid):
    """main() -> _main_v2(); naujas main su tuo pačiu parašu apkarpo bet kurią per ilgą eilutės išvestį."""
    c = _BY[nid]["code"]
    m = _re.search(r"^def main\((.*?)\)\s*->\s*dict:", c, _re.S | _re.M)
    assert m and c.count("\ndef main(") + c.startswith("def main(") == 1, nid
    params = [p.strip().split(":")[0].split("=")[0].strip() for p in m.group(1).split(",") if p.strip()]
    c = c[:m.start()] + "def _main_v2(" + c[m.start() + len("def main("):]
    c += ("\n\n\n" + m.group(0) + "\n    r = _main_v2(" + ", ".join(p + "=" + p for p in params) + ")\n"
          "    for k, v in list(r.items()):\n"
          "        if isinstance(v, str) and len(v) > 79000:  # Dify Code išvesties riba\n"
          "            r[k] = v[:79000]\n"
          "    return r\n")
    _BY[nid]["code"] = c
for _nid in (S, "1779200000001", "1778300000001", N["kontekstas"], "1779500000005", "1779500000007", "1779700000002"):
    _wrap(_nid)
# Tik tie formatai, kuriuos Document Extractor patikimai nuskaito (be .doc/.ppt/.msg/paveikslėlių)
wf["features"]["file_upload"]["allowed_file_types"] = ["custom"]
wf["features"]["file_upload"]["allowed_file_extensions"] = [".PDF", ".DOCX", ".TXT", ".MD", ".XLSX", ".CSV", ".HTML"]

# Word generavimo grandinė po naujo juodraščio („Word iš karto?“ = taip). Tai tų pačių mazgų kopijos, kurių Validate
# juodraštį ima tiesiai iš „Išskirti: juodrastis“ išvesties – taip nepriklausoma nuo to, ar pokalbio kintamasis, ką tik
# įrašytas „Išsaugoti juodraštį“, tame pačiame paleidime jau matomas kitiems mazgams.
import json as _json
_re_uuid = __import__("re").compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_GRANDINE = [VALID, VALID_OK, VALID_ERR, N["patikra"], N["patikra_kod"], HTTP, PARSE, FINAL]
_KOP = {nid: "20020000000%02d" % i for i, nid in enumerate(_GRANDINE, start=1)}
_gn = {n["id"]: n for n in g_nodes}


def _kopija(obj):
    t = _json.dumps(obj, ensure_ascii=False)
    for senas, naujas in _KOP.items():
        if senas == FINAL:  # galutinio atsakymo mazgo ID yra žodis „answer“ – jo tekstu keisti negalima (sutampa su mazgo tipu)
            continue
        t = t.replace('"' + senas + '"', '"' + naujas + '"').replace("{{#" + senas + ".", "{{#" + naujas + ".")
    # vidiniai sąlygų ir promptų dalių ID (UUID) kopijoje – nauji, kad nesikartotų su originalu
    t = _re_uuid.sub(lambda m: str(uuid.uuid4()), t)
    o = _json.loads(t)
    for k in ("id", "source", "target"):
        if isinstance(o, dict) and o.get(k) == FINAL:
            o[k] = _KOP[FINAL]
    return o


for _nid in _GRANDINE:
    _n = _kopija(_gn[_nid])
    assert _n["id"] == _KOP[_nid], _nid
    _n["data"]["title"] = _n["data"]["title"] + " (po juodraščio)"
    _n["position"] = {"x": _n["position"]["x"], "y": _n["position"]["y"] - 2100}
    _n["positionAbsolute"] = dict(_n["position"])
    g_nodes.append(_n)
_gn2 = {n["id"]: n for n in g_nodes}
_v2 = _gn2[_KOP[VALID]]["data"]
for _v in _v2["variables"]:
    if _v["variable"] == "juodrastis":
        _v["value_selector"] = [N["isk_jd"], "juodrastis"]
assert [v["value_selector"] for v in _v2["variables"] if v["variable"] == "juodrastis"] == [[N["isk_jd"], "juodrastis"]]
_gn2[_KOP[VALID_ERR]]["data"]["answer"] = (
    "⚠️ Juodraštį parengiau ir išsaugojau, bet Word dokumento dar negaliu sugeneruoti:\n\n{{#%s.errors#}}\n\n"
    "Parašykite atsakymą laisva forma – juodraštį papildysiu, tada vėl parašykite **generuok**.\n\n---\n\n{{#%s.rodyti#}}"
    % (_KOP[VALID], N["isk_jd"]))
_gn2[_KOP[FINAL]]["data"]["answer"] = (
    "{{#%s.user_message#}}\n\n{{#%s.pastabos#}}\n\n{{#%s.pastabos#}}\n\n{{#%s.pastabos#}}\n\n"
    "Juodraštis parengtas ir išsaugotas. Norėdami ką nors pakeisti – parašykite pataisymą ir vėl **generuok**. "
    "Juodraščio tekstą pokalbyje parodysiu parašius **rodyk juodraštį**. Kitam pirkimui – **naujas pirkimas**."
    % (_KOP[PARSE], _KOP[VALID], _KOP[N["patikra_kod"]], N["isk_jd"]))
for _e in list(g_edges):
    if _e["source"] in _KOP and _e["target"] in _KOP:
        _k = _kopija(_e)
        _k["id"] = "%s-%s-%s-target" % (_k["source"], _k["sourceHandle"], _k["target"])
        g_edges.append(_k)
g_edges.append({"id": "%s-true-%s-target" % (N["word_if"], _KOP[VALID]), "source": N["word_if"], "sourceHandle": "true",
                "target": _KOP[VALID], "targetHandle": "target", "type": "custom", "zIndex": 0, "selected": False,
                "data": {"isInIteration": False, "isInLoop": False, "sourceType": "if-else", "targetType": "code"}})


class _BeNuorodu(yaml.SafeDumper):
    """Dify paketo skaitytuvas atmeta YAML nuorodas (&id001 / *id001), todėl kiekviena reikšmė išrašoma pilnai."""
    def ignore_aliases(self, data):
        return True


with open(OUT, "w", encoding="utf-8") as f:
    yaml.dump(d, f, Dumper=_BeNuorodu, allow_unicode=True, sort_keys=False, width=4096)
print("nodes", len(g_nodes), "edges", len(g_edges))
