"""Leitor offline restrito à revisão 2. Não executa prompts nem importa código externo."""
import ast
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

AF = "825b40f92aee63d41d99c61d1cee2f154a497e84"
SOURCES = {
    "scripts/tracking.py": [
        "6946da6356abc2273d69af3b32a2e8fe6cfe5a9e943e2dbf4089c9c22b28adc5",
        [
            "atomic",
            "lock",
            "history",
            "receipt",
            "reconcile"
        ]
    ],
    "scripts/quality.py": [
        "e1ec7a247be96f2d5688062a418bd046b99c904349a742283d980210570d2133",
        [
            "run"
        ]
    ],
    "packages/models/base.py": [
        "9f1f4fd92b40c025336b74f44a3c98c210c7e2f1a584c3c3a92b64ca69049470",
        [
            "Usage",
            "GenerationError",
            "Request",
            "Done"
        ]
    ],
    "evals/fixtures.py": [
        "8b8c4476e785fe5940834e2804f55694fbc296e5a3038a5755af3c5f1479f142",
        [
            "canonical"
        ]
    ],
    "evals/benchmark.py": [
        "9df08d2de0f467c5fd431611be25f2ba9d9ab9f7d44ae3ef272d1b812e3a7d91",
        [
            "schedule",
            "summarize"
        ]
    ],
    "packages/core/drift.py": [
        "8e2ff1493aa973d5c48d7f1c1ff584ddb1a3369e45fcfbf38c898434828a9875",
        [
            "Window",
            "examine",
            "observations"
        ]
    ]
}
ORDER = "FP-01 TO-01 FP-02 TO-02 FP-03 FP-04 FP-05 FP-06 FP-07 FP-08 TO-03 FP-09 FP-10 FP-11 TO-04 TO-05 TO-06 FP-12 FP-13 TO-07 FP-14 TO-08 FP-15 TO-09 FP-16 FP-17 TO-10 FP-18 FP-19 FP-20 FP-21 FP-22 FP-23 FP-24 TO-11 FP-25 FP-26 FP-27 FP-28 TO-12 FP-29 FP-30 FP-31 FP-32 FP-33 FP-34 FP-35 FP-36 FP-37 FP-38 FP-39 FP-40 FP-41 FP-42 FP-43 FP-44 FP-45 FP-46 FP-47 FP-48 PRD-01 PRD-02 PRD-03 PRD-04".split()

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "chave repetida")
    return obj

def read_plan(source):
    data = source.read_bytes()
    require(len(data) < 2_000_000, "tamanho")
    raw = data.decode("utf-8-sig").replace("\r\n", "\n")
    digest = hashlib.sha256(data).hexdigest()
    segments = re.findall(
        r"^### ((?:FP|TO|PRD)-\d\d) · ([^\n]+)\n\n"
        r"```json\n([^\n]+)\n```\n\n```text\n(.*?)\n```$",
        raw, re.M | re.S)
    require([x[0] for x in segments] == ORDER, "ordem ou ficha incompleta")
    require(re.findall(r"^### ((?:FP|TO|PRD)-\d\d) · ",raw,re.M) == ORDER,"título")
    catalog, totals, subjects = {}, Counter(), set()
    for pos,(key,title,line,prompt) in enumerate(segments,1):
        item = json.loads(line, object_pairs_hook=unique)
        require(item["stage"] == key and item["ordinal"] == pos, key)
        require(item["schema_version"] == 1 and item["commit_required"] is True,key)
        require(item["model"]=="gpt-6.3-astra" and item["reasoning_effort"]=="high",key)
        require(item["commit_trailer"] == "ForgePilot-Step: " + key,key)
        require(item["commit_message"].strip() and item["commit_message"] not in subjects,key)
        require(type(item["estimated_hours"]) is int and item["estimated_hours"]>0,key)
        subjects.add(item["commit_message"])
        deps = item["depends_on"]
        require(isinstance(deps,list) and len(deps)==len(set(deps)),key)
        require(all(d in catalog for d in deps) and (pos==1 or deps),key)
        expected = ("Controle Local" if key in "FP-29 FP-30 FP-31 FP-32 FP-38 FP-39 FP-45".split()
                    else "LifeCore" if key in "FP-33 FP-34 FP-35 FP-36 FP-37 FP-46".split()
                    else "ForgePilot")
        require(item["target"]==expected and "Aceite obrigatório" in prompt,key)
        totals[expected] += 1
        catalog[key] = (item, title, prompt)
    return digest, totals, catalog

def inspect_source(path, name):
    expected, symbols = SOURCES[name]
    body = path.read_bytes()
    require(len(body) <= 100000, "origem extensa")
    text = body.decode("utf-8").replace("\r\n","\n").rstrip("\n")+"\n"
    require(hashlib.sha256(text.encode()).hexdigest()==expected,"origem divergente")
    found = set()
    for node in ast.parse(text).body:
        if isinstance(node,(ast.ClassDef,ast.FunctionDef)) and node.name in symbols:
            first = min([node.lineno]+[d.lineno for d in node.decorator_list])
            print(name,node.name,first,node.end_lineno)
            found.add(node.name)
    require(found==set(symbols),"símbolo ausente")

if __name__=="__main__":
    args = sys.argv[1:]
    if len(args)==3 and args[0]=="source":
        require(args[1] in SOURCES,"arquivo não mapeado")
        inspect_source(Path(args[2]),args[1])
    else:
        require(len(args) in (1,2),"leitor.py GUIA [ID] ou leitor.py source NOME ARQUIVO")
        digest, counts, rows = read_plan(Path(args[0]))
        if len(args)==1:
            print(digest,dict(counts),sum(v[0]["estimated_hours"] for v in rows.values()))
        else:
            obj,title,prompt=rows[args[1]]
            print(title)
            print(json.dumps(obj,ensure_ascii=False))
            print(prompt)
