# -*- coding: utf-8 -*-
"""Surenka „Validate Spec JSON“ (v3) mazgo kodą: validate_v3.py + bendros funkcijos + Word šablonų statinių sakinių atspaudai."""
import glob
import os
import re
import zipfile

import robust_src as R

HERE = os.path.dirname(os.path.abspath(__file__))
_ns = {"re": re}
exec(R.FUZZY_SRC, _ns)


def _zodziai(s):
    return [w[:6] for w in re.findall(r"[a-z0-9]+", _ns["_ascii"](s)) if len(w) > 2]


def sablono_atspaudai(tpl_dir):
    """Statiniai (ne laukelių) šablonų sakiniai -> žodžių atspaudai (visas sakinys). Pagal juos juodraščio eilutė,
    dubliuojanti šablono tekstą, į Word nekeliama antrą kartą. tpl_dir gali būti keli aplankai (pvz. ir pirminiai
    šablonai – jų formuluotės patenka į juodraštį iš anksčiau sugeneruotų dokumentų, įkeltų kaip pavyzdys)."""
    from lxml import etree
    W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    q = lambda n: "{%s}%s" % (W, n)
    fps = []
    aplankai = [tpl_dir] if isinstance(tpl_dir, str) else list(tpl_dir)
    for f in sum((sorted(glob.glob(os.path.join(a, "*.docx"))) for a in aplankai), []):
        root = etree.fromstring(zipfile.ZipFile(f).read("word/document.xml"))
        for p in root.iter(q("p")):
            if any(a.tag == q("sdtContent") for a in p.iterancestors()):
                continue
            t = "".join(x.text or "" for x in p.iter(q("t")) if not any(a.tag == q("sdtContent") for a in x.iterancestors()))
            for sak in re.split(r"(?<=[.;:])\s+", t.strip()):
                z = _zodziai(sak)
                if len(z) >= 6 and "___" not in sak and not " ".join(z).startswith("sutart isigal"):
                    fp = " ".join(z[:80])
                    if fp not in fps:
                        fps.append(fp)
    return fps


def validate_code(tpl_dir):
    src = open(os.path.join(HERE, "validate_v3.py"), encoding="utf-8").read()
    assert src.count("# __ROBUST__") == 1 and src.count("SABLONO_TEKSTAI = []") == 1
    src = src.replace("# __ROBUST__", R.FUZZY_SRC.strip("\n") + "\n\n" + R.SKAICIUS_SRC.strip("\n") + "\n\n" + R.KABUTES_SRC.strip("\n"))
    orig = os.path.join(tpl_dir, "..", "originalai")
    fps = sablono_atspaudai([tpl_dir] + ([orig] if os.path.isdir(orig) else []))
    assert len(fps) > 10, len(fps)
    lst = "SABLONO_TEKSTAI = [\n" + "".join("    %r,\n" % fp for fp in fps) + "]"
    return src.replace("SABLONO_TEKSTAI = []", lst)


if __name__ == "__main__":
    import sys
    c = validate_code(sys.argv[1])
    compile(c, "validate", "exec")
    print(len(c), "simb.;", c.count("\n"), "eil.; atspaudų:", len(sablono_atspaudai(sys.argv[1])))
    for fp in sablono_atspaudai(sys.argv[1]):
        print("  ", fp)
