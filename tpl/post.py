# -*- coding: utf-8 -*-
"""Paleidžia TIKRĄ „Parse URL + Reset“ mazgo kodą (iš DSL) – flatten_docx_bytes – su PA imitacijos failu."""
import sys, yaml
d = yaml.safe_load(open(sys.argv[1], encoding="utf-8"))
code = [n["data"]["code"] for n in d["workflow"]["graph"]["nodes"] if n["data"]["title"].startswith("Parse URL")][0]
ns = {}
exec(code, ns)
out = ns["flatten_docx_bytes"](open(sys.argv[2], "rb").read())
open(sys.argv[3], "wb").write(out)
print("formatuota:", sys.argv[3], len(out))
