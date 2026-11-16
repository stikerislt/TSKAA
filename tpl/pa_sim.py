# -*- coding: utf-8 -*-
"""Power Automate „Populate a Microsoft Word template“ imitacija pagal REALŲ PA išvesties pavyzdį (2026-11-10 failas):
tekstas įrašomas į vieną <w:t>, eilučių lūžiai – tiesiog „\\n“ simboliai; pasikartojančios sekcijos dauginamos; SDT lieka.
Naudojimas: pa_sim.py šablonas.docx išvestis.docx json_final.json flow_definition.json atvejis [br]
  br – alternatyvus variantas: lūžiai kaip <w:br/> (jei PA taip elgtųsi su multiLine laukeliais)."""
import copy, json, re, sys, zipfile
from lxml import etree
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W15 = "http://schemas.microsoft.com/office/word/2012/wordml"
XML = "http://www.w3.org/XML/1998/namespace"
q = lambda n: "{%s}%s" % (W, n)
BR = len(sys.argv) > 6 and sys.argv[6] == "br"

def sid(sdt):
    i = sdt.find(q("sdtPr")).find(q("id")); return i.get(q("val")) if i is not None else ""
def tag(sdt):
    t = sdt.find(q("sdtPr")).find(q("tag")); return t.get(q("val")) if t is not None else ""
def set_text(sdt, value):
    content = sdt.find(q("sdtContent"))
    runs = list(content.iter(q("r")))
    rpr = copy.deepcopy(runs[0].find(q("rPr"))) if runs and runs[0].find(q("rPr")) is not None else None
    holder = runs[0].getparent() if runs else content
    for r in runs: r.getparent().remove(r)
    r = etree.SubElement(holder, q("r"))
    if rpr is not None: r.append(rpr)
    value = "" if value is None else str(value)
    if BR:
        for i, line in enumerate(value.split("\n")):
            if i: etree.SubElement(r, q("br"))
            t = etree.SubElement(r, q("t")); t.text = line; t.set("{%s}space" % XML, "preserve")
    else:
        t = etree.SubElement(r, q("t")); t.text = value
    pr = sdt.find(q("sdtPr"))
    for n in ("showingPlcHdr",):
        e = pr.find(q(n))
        if e is not None: pr.remove(e)

src, dst, jf, flow, case = sys.argv[1:6]
data = json.load(open(jf, encoding="utf-8"))
d = json.load(open(flow, encoding="utf-8"))
sw = d["properties"]["definition"]["actions"]["Generate_Document"]["actions"]["Switch_kainodara_tipas"]
node = sw["cases"].get(case) or sw["default"]
act = [x for x in node["actions"].values() if x.get("type") == "OpenApiConnection"][0]
schema = act["inputs"]["parameters"]["dynamicFileSchema"]   # {w:id: išraiška}
def field(expr):
    m = re.search(r"\['([a-z_0-9]+)'\]", json.dumps(expr)); return m.group(1) if m else None
z = zipfile.ZipFile(src)
root = etree.fromstring(z.read("word/document.xml"))
used = set()
for sdt in list(root.iter(q("sdt"))):
    i = sid(sdt)
    if i not in schema: continue
    f = field(schema[i]); used.add(i)
    pr = sdt.find(q("sdtPr"))
    if pr.find("{%s}repeatingSection" % W15) is not None:
        content = sdt.find(q("sdtContent")); item = content.find(q("sdt"))
        for row in data.get(f) or []:
            new = copy.deepcopy(item)
            for inner in new.iter(q("sdt")):
                if tag(inner) in row: set_text(inner, row[tag(inner)])
            content.append(new)
        content.remove(item)
    else:
        set_text(sdt, data.get(f, ""))
missing = sorted(set(schema) - used)
assert not missing, "PA schema ID nerasti šablone: %s" % missing
with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as out:
    for info in z.infolist():
        out.writestr(info, etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
                     if info.filename == "word/document.xml" else z.read(info.filename))
print("PA imitacija:", dst, "| užpildyta laukelių:", len(used))
