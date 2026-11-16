# -*- coding: utf-8 -*-
"""Mažas Dify chatflow interpretatorius v2 DSL patikrai su imituotais LLM/HTTP atsakymais."""
import copy
import json
import re
import sys

import yaml

d = yaml.safe_load(open(sys.argv[1], encoding="utf-8"))
wf = d["workflow"]
NODES = {n["id"]: n["data"] for n in wf["graph"]["nodes"]}
EDGES = wf["graph"]["edges"]
TITLE = {nid: dd["title"] for nid, dd in NODES.items()}
START = [n for n, dd in NODES.items() if dd["type"] == "start"][0]
ENV = {v["name"]: v["value"] for v in wf["environment_variables"]}
ENV.update(PA_FLOW_URL="https://pa.example/flow", GRAPH_CLIENT_SECRET="")
REF = re.compile(r"\{\{#([^#]+)#\}\}")
CODE_TYPES = {"string": str, "boolean": bool, "number": (int, float), "array[string]": list, "object": dict}


class Conversation:
    def __init__(self, mocks):
        self.conv = {v["name"]: copy.deepcopy(v["value"]) for v in wf["conversation_variables"]}
        self.mocks = mocks
        self.history = []

    def resolve(self, sel, pool):
        if sel[0] == "conversation":
            return self.conv[sel[1]]
        if sel[0] == "env":
            return ENV[sel[1]]
        if sel[0] == "sys":
            return pool[(START, "sys." + sel[1])]
        key = (sel[0], sel[1])
        if key not in pool:
            raise KeyError("neapibrėžta reikšmė %s (%s)" % (key, TITLE.get(sel[0])))
        return pool[key]

    def render(self, text, pool, context=""):
        def rep(m):
            ref = m.group(1)
            if ref == "context":
                return context
            a, b = ref.split(".", 1)
            if a == "sys":
                return str(pool[(START, ref)])
            v = self.resolve([a, b], pool)
            return json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else str(v)
        out = REF.sub(rep, text)
        assert "{{#" not in out, "liko neišspręsta nuoroda"
        return out

    def turn(self, q, files=(), expect_path=None):
        pool = {(START, "sys.query"): q, (START, "sys.files"): list(files)}
        nid, path, answers = START, [], []
        steps = 0
        while nid:
            steps += 1
            assert steps < 200
            dd = NODES[nid]
            t = dd["type"]
            path.append(dd["title"])
            handle = "source"
            if t == "document-extractor":
                pool[(nid, "text")] = list(files)
            elif t == "code":
                kw = {v["variable"]: self.resolve(v["value_selector"], pool) for v in dd["variables"]}
                for v in dd["variables"]:
                    exp = CODE_TYPES.get(v["value_type"])
                    if exp and not isinstance(kw[v["variable"]], exp):
                        raise TypeError("%s: įvestis %s tipas %s" % (dd["title"], v["variable"], type(kw[v["variable"]])))
                ns = {}
                exec(dd["code"], ns)
                r = ns["main"](**kw)
                assert set(r) == set(dd["outputs"]), (dd["title"], set(r) ^ set(dd["outputs"]))
                for k, spec in dd["outputs"].items():
                    if not isinstance(r[k], CODE_TYPES[spec["type"]]):
                        raise TypeError("%s: išvestis %s %s" % (dd["title"], k, type(r[k])))
                    if isinstance(r[k], str) and len(r[k]) > 80000:
                        raise ValueError("%s: %s ilgesnis nei 80000" % (dd["title"], k))
                    pool[(nid, k)] = r[k]
            elif t == "llm":
                ctx = ""
                if dd["context"].get("enabled"):
                    ctx = "\n".join(x["content"] for x in self.resolve(dd["context"]["variable_selector"], pool))
                prompts = [self.render(p["text"], pool, ctx) for p in dd["prompt_template"]]
                if dd.get("memory"):
                    prompts.append(self.render(dd["memory"]["query_prompt_template"], pool))
                pool[(nid, "text")] = self.mocks(dd["title"], prompts, self)
            elif t == "knowledge-retrieval":
                qv = self.resolve(dd["query_variable_selector"], pool)
                assert qv, "tuščia KB užklausa"
                pool[(nid, "result")] = [{"content": "KB: " + str(qv)[:40], "title": "TS pavyzdys"}]
            elif t == "http-request":
                url = self.render(dd["url"], pool)
                body = self.render(dd["body"]["data"][0]["value"], pool) if dd["body"]["data"] else ""
                b, sc = self.mocks(dd["title"], [url, body], self)
                pool[(nid, "body")], pool[(nid, "status_code")] = b, sc
            elif t == "tool":
                self.render(dd["tool_parameters"]["query"]["value"], pool)
                pool[(nid, "text")] = self.mocks(dd["title"], [], self)
            elif t == "assigner":
                for it in dd["items"]:
                    self.conv[it["variable_selector"][1]] = self.resolve(it["value"], pool)
            elif t == "if-else":
                handle = "false"
                for c in dd["cases"]:
                    if all(self.resolve(x["variable_selector"], pool) == x["value"] for x in c["conditions"]):
                        handle = c["case_id"]
                        break
            elif t == "answer":
                answers.append(self.render(dd["answer"], pool))
            nxt = [e["target"] for e in EDGES if e["source"] == nid and e["sourceHandle"] == handle]
            assert len(nxt) <= 1, (dd["title"], nxt)
            nid = nxt[0] if nxt else None
        assert len(answers) == 1, (q, answers)
        self.history.append((q, answers[0]))
        self.last_path = path
        self.pool = pool
        return answers[0], path
