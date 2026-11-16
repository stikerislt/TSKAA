# -*- coding: utf-8 -*-
import inspect
import json
import re
import sys
from collections import defaultdict

import yaml

d = yaml.safe_load(open(sys.argv[1], encoding="utf-8"))
wf = d["workflow"]
nodes = {n["id"]: n["data"] for n in wf["graph"]["nodes"]}
edges = wf["graph"]["edges"]
conv = {v["name"] for v in wf["conversation_variables"]}
env = {v["name"] for v in wf["environment_variables"]}
errs = []

# 1) briaunos ir rankenos
out = defaultdict(list)
inc = defaultdict(list)
for e in edges:
    s, t, h = e["source"], e["target"], e["sourceHandle"]
    if s not in nodes or t not in nodes:
        errs.append("edge to missing node %s->%s" % (s, t)); continue
    if nodes[s]["type"] == "if-else":
        ok = {c["case_id"] for c in nodes[s]["cases"]} | {"false"}
        if h not in ok:
            errs.append("bad handle %s on %s" % (h, s))
    elif h != "source":
        errs.append("handle %s on non-ifelse %s" % (h, s))
    out[s].append(t); inc[t].append(s)
for nid, dd in nodes.items():
    if dd["type"] == "if-else":
        used = {e["sourceHandle"] for e in edges if e["source"] == nid}
        need = {c["case_id"] for c in dd["cases"]} | {"false"}
        if used != need:
            errs.append("if-else %s handles used %s need %s" % (nid, used, need))

start = [n for n, dd in nodes.items() if dd["type"] == "start"][0]
seen, stack = set(), [start]
while stack:
    x = stack.pop()
    if x in seen: continue
    seen.add(x); stack += out[x]
for n in nodes:
    if n not in seen: errs.append("unreachable " + n)
    if not out[n] and nodes[n]["type"] != "answer": errs.append("dead end non-answer " + n)

# protėviai
anc = {}
def ancestors(n):
    if n in anc: return anc[n]
    r, st = set(), list(inc[n])
    while st:
        x = st.pop()
        if x in r: continue
        r.add(x); st += inc[x]
    anc[n] = r
    return r

def outputs(nid):
    dd = nodes[nid]; t = dd["type"]
    if t == "code": return set(dd["outputs"])
    return {"llm": {"text"}, "knowledge-retrieval": {"result"}, "document-extractor": {"text"},
            "http-request": {"body", "status_code", "headers", "files"}, "tool": {"text", "files", "json"},
            "start": {"sys.query", "sys.files"}}.get(t, set())

def check_sel(nid, sel, where):
    if sel[0] == "conversation":
        if sel[1] not in conv: errs.append("%s %s: unknown conv %s" % (nid, where, sel[1]))
    elif sel[0] == "env":
        if sel[1] not in env: errs.append("%s %s: unknown env %s" % (nid, where, sel[1]))
    elif sel[0] == "sys":
        pass
    else:
        if sel[0] not in nodes: errs.append("%s %s: missing node %s" % (nid, where, sel[0])); return
        if sel[0] not in ancestors(nid): errs.append("%s %s: %s not upstream" % (nid, where, sel[0]))
        if sel[1] not in outputs(sel[0]): errs.append("%s %s: %s has no output %s" % (nid, where, sel[0], sel[1]))

REF = re.compile(r"\{\{#([^#]+)#\}\}")
def walk(nid, obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("value_selector", "variable_selector", "query_variable_selector") and isinstance(v, list) and v and isinstance(v[0], str):
                if not (k == "variable_selector" and nodes[nid]["type"] == "assigner" and path.endswith("items")):
                    check_sel(nid, v, path + "." + k)
            if k == "value" and isinstance(v, list) and nodes[nid]["type"] == "assigner":
                check_sel(nid, v, "assigner value")
            if k == "variable_selector" and nodes[nid]["type"] == "assigner":
                if v[0] != "conversation" or v[1] not in conv: errs.append("%s assigner target %s" % (nid, v))
                continue
            walk(nid, v, path + "." + k)
    elif isinstance(obj, list):
        for x in obj: walk(nid, x, path)
    elif isinstance(obj, str):
        for m in REF.findall(obj):
            if m == "context": continue
            parts = m.split(".", 1)
            if parts[0] == "sys": continue
            check_sel(nid, parts, "template")

for nid, dd in nodes.items():
    if dd["type"] == "code":
        walk(nid, {"variables": dd["variables"]})
    else:
        walk(nid, dd)
    if dd["type"] == "llm":
        txt = " ".join(p["text"] for p in dd["prompt_template"])
        if "{{#context#}}" in txt and not dd["context"]["enabled"]:
            errs.append(nid + " uses context but disabled")
        if dd["context"].get("enabled"):
            check_sel(nid, dd["context"]["variable_selector"], "context")

# 2) kodo mazgai: parametrai ir išvestys
for nid, dd in nodes.items():
    if dd["type"] != "code": continue
    ns = {}
    try:
        exec(compile(dd["code"], nid, "exec"), ns)
    except Exception as ex:
        errs.append("code %s compile %s" % (nid, ex)); continue
    params = inspect.signature(ns["main"]).parameters
    for v in dd["variables"]:
        if v["variable"] not in params: errs.append("code %s var %s not a param" % (nid, v["variable"]))
    for p, prm in params.items():
        if prm.default is inspect._empty and p not in {v["variable"] for v in dd["variables"]}:
            errs.append("code %s required param %s not bound" % (nid, p))
print("ERRORS:" if errs else "STRUCTURE OK", *errs, sep="\n")
