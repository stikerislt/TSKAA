# -*- coding: utf-8 -*-
"""Supakuoja DSL į .ifpkg ir patikrina paketą pagal Dify paketo skaitytuvo taisykles
(api/services/app_package_service.py ir agent/roster_package_reader.py): manifestas, zip nariai, sha256/dydis,
griežtas YAML (be nuorodų, be pasikartojančių ar ne tekstinių raktų), DSL kind/mode.
Naudojimas: pack.py app.yml išvestis.ifpkg   |   pack.py --check paketas.ifpkg"""
import hashlib, io, posixpath, re, sys, zipfile
import yaml

MODES = {"workflow", "advanced-chat", "chat", "completion", "agent-chat", "channel", "rag-pipeline"}


class Strict(yaml.SafeLoader):
    pass


def _mapping(loader, node, deep=False):
    seen = set()
    for k, _ in node.value:
        key = loader.construct_object(k, deep=deep)
        if not isinstance(key, str):
            raise ValueError("ne tekstinis raktas %r (eil. %d)" % (key, k.start_mark.line + 1))
        if key in seen:
            raise ValueError("pasikartojantis raktas %r (eil. %d)" % (key, k.start_mark.line + 1))
        seen.add(key)
    return yaml.SafeLoader.construct_mapping(loader, node, deep)


Strict.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)


def strict_yaml(raw: bytes, name: str):
    text = raw.decode("utf-8")  # ne UTF-8 -> klaida
    for ev in yaml.parse(text):
        if isinstance(ev, yaml.AliasEvent) or getattr(ev, "anchor", None):
            raise ValueError("%s: YAML nuoroda (&/*) eil. %d – Dify tokio failo nepriima" % (name, ev.start_mark.line + 1))
    return yaml.load(text, Loader=Strict)


def check(pkg: bytes):
    z = zipfile.ZipFile(io.BytesIO(pkg))
    names = [i.filename for i in z.infolist()]
    assert len(set(n.lower() for n in names)) == len(names), "pasikartojantys nariai"
    for i in z.infolist():
        n = i.filename
        assert "/" not in n and "\\" not in n and posixpath.normpath(n) == n and not n.endswith("/"), "narys ne šakninis: " + n
        assert i.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED), "nepalaikomas glaudinimas: " + n
        assert not (i.flag_bits & 0x1), "užšifruotas narys: " + n
        assert (i.external_attr >> 16) & 0o170000 != 0o120000, "simbolinė nuoroda: " + n
    m = strict_yaml(z.read("manifest.yaml"), "manifest.yaml")
    assert m.get("format") == "dify.app" and m.get("format_version") in (1, 2), "manifesto formatas"
    assert isinstance(m.get("apps"), list) and len(m["apps"]) == 1, "apps turi būti lygiai vienas"
    a = m["apps"][0]
    assert re.fullmatch(r"[0-9a-f]{64}", str(a.get("sha256", ""))), "sha256 turi būti 64 mažosios hex"
    assert isinstance(a.get("size"), int) and a["size"] >= 0 and re.fullmatch(r"[^/\\]{1,255}\.ya?ml", a["path"]) and a["path"] != "manifest.yaml"
    assert sorted(names) == sorted(["manifest.yaml", a["path"]]), "zip nariai nesutampa su manifestu: %s" % names
    raw = z.read(a["path"])
    assert len(raw) == a["size"], "dydis nesutampa"
    assert hashlib.sha256(raw).hexdigest() == a["sha256"], "sha256 nesutampa"
    assert len(raw) < 10 * 1024 * 1024, "DSL per didelis"
    d = strict_yaml(raw, a["path"])
    assert isinstance(d, dict) and d.get("kind") == "app" and isinstance(d.get("app"), dict) and d["app"].get("mode") in MODES, "DSL kind/app.mode"
    assert isinstance(d.get("workflow"), dict) and isinstance(d["workflow"].get("graph"), dict), "DSL be workflow.graph"
    return d


if __name__ == "__main__":
    if sys.argv[1] == "--check":
        d = check(open(sys.argv[2], "rb").read())
        print("PAKETAS OK:", sys.argv[2].split("/")[-1], "| mazgų:", len(d["workflow"]["graph"]["nodes"]), "| version:", d.get("version"))
    else:
        raw = open(sys.argv[1], "rb").read()
        strict_yaml(raw, "app.yaml")
        man = ("apps:\n- path: app.yaml\n  sha256: %s\n  size: %d\nformat: dify.app\nformat_version: 1\n" % (hashlib.sha256(raw).hexdigest(), len(raw))).encode()
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("manifest.yaml", man)
            z.writestr("app.yaml", raw)
        check(buf.getvalue())
        open(sys.argv[2], "wb").write(buf.getvalue())
        print("supakuota ir patikrinta:", sys.argv[2], len(buf.getvalue()), "B | sha256", hashlib.sha256(raw).hexdigest())
