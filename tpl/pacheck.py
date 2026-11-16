import json, re, sys, zipfile
from lxml import etree
W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"; q=lambda n:"{%s}%s"%(W,n)
d=json.load(open(sys.argv[1],encoding="utf-8"))
sw=d["properties"]["definition"]["actions"]["Generate_Document"]["actions"]["Switch_kainodara_tipas"]
TPL={"fiksuoto_ikainio":"Fiksuoto_ikainio","fiksuotos_kainos":"Fiksuoto_kainos","kintamo_ikainio":"Kintamo_ikainio","islaidu_atlyginimo":"Islaidu_atlyginimo","default":"Fiksuoto_ikainio"}
def ids(path):
    root=etree.fromstring(zipfile.ZipFile(path).read("word/document.xml")); m={}
    for s in root.iter(q("sdt")):
        pr=s.find(q("sdtPr")); i=pr.find(q("id")); t=pr.find(q("tag"))
        if i is not None: m[i.get(q("val"))]=t.get(q("val")) if t is not None else ""
    return m
cases=dict(sw["cases"]); cases["default"]=sw["default"]
bad=0; out={}
for c,v in cases.items():
    a=[x for x in v["actions"].values() if x.get("type")=="OpenApiConnection"][0]
    sch=a["inputs"]["parameters"]["dynamicFileSchema"]
    m=ids("out/%s_kainodara_sablonas.docx"%TPL[c])
    tags=set()
    for wid,expr in sch.items():
        if wid not in m: print(c,"MISSING id",wid,str(expr)[:80]); bad+=1; continue
        tags.add(m[wid])
        s=json.dumps(expr,ensure_ascii=False)
        f=re.findall(r"\['([a-z_0-9]+)'\]",s)
        if f and m[wid] not in f and not isinstance(expr,list): print(c,"tag/field mismatch",wid,m[wid],f[:3]); bad+=1
    out[c]=sorted(tags)
    print(c, TPL[c], "mapped", len(sch), "template sdts", len(m))
json.dump(out,open("mapped.json","w"),ensure_ascii=False,indent=0)
print("BAD",bad)
