"""Bounded lexical index. Only eligible regular files under the selected root."""
import re
from pathlib import Path
from .projects import git
from .plans import digest

DENY={'.git','.venv','node_modules','vendor','build','dist','__pycache__'}
ALLOWED={'.md','.py','.kt','.ts','.tsx','.java','.gradle','.kts','.rs','.go','.js'}


def safe(root,name):
    p=root/name
    if (not p.is_file() or p.suffix not in ALLOWED or p.stat().st_size>128000
            or not p.resolve().is_relative_to(root) or p.resolve()!=p
            or set(p.parts)&DENY or p.stat().st_nlink>1):
        return False
    return not re.search(r'(?i)secret|password|credential|\.env|private.key|\.bak',name)


def select(root,query,previous=None):
    root=Path(root).resolve()
    words=set(re.findall(r'\w{3,}',query.casefold()))
    if (root/".git").exists():
        names=git(root,"ls-files","--cached","--others","--exclude-standard","-z").split(chr(0))
    else:
        names=[str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()]
    index={}
    for name in sorted(set(names)-{''}):
        if not safe(root,name):
            if name.endswith('AGENTS.md'):
                raise ValueError('required instructions unavailable')
            continue
        p=root/name
        text=p.read_bytes().decode('utf8',errors='replace')
        key=digest([str(root),name,text,1])
        old=(previous or {}).get(name,{})
        if old.get('key')==key:
            symbols=old['symbols']
        else:
            symbols=sorted(set(re.findall(r'\b(?:def|class|function|fun|import|from|interface)\s+(\w+)',text)))
        hits=words & {s.casefold() for s in symbols}
        required=p.name=='AGENTS.md'
        score=10*int(name in query)+len(hits)+int(bool(words & set(re.findall(r'\w+',name.lower()))))
        index[name]=dict(key=key,symbols=symbols,required=required,bytes=p.stat().st_size,
                         score=score,reason='rules' if required else 'match' if score else 'unrelated')
    return dict(sorted(index.items(),key=lambda x:(not x[1]['required'],-x[1]['score'],x[0])))


def cli(args):
    if args[1]=='explain':
        return select(args[2],args[3])
    return preview(*args[2:])


def pack(task, required, optional, limit=18000, compact=True):
    """Deduplicate only exact fragments. Never truncate mandatory content."""
    import json
    def encode(parts):
        return json.dumps(parts,ensure_ascii=False,separators=(',',':'))
    parts={'mandatory':[task,*required],'reference_data':[]}
    seen=set(parts['mandatory'])
    if len(encode(parts).encode())>limit:
        raise ValueError('split required work')
    excluded=[]
    for text in optional:
        if compact and text in seen:
            excluded.append('duplicate')
            continue
        parts['reference_data'].append(text)
        if len(encode(parts).encode())>limit:
            parts['reference_data'].pop()
            excluded.append('budget')
        else:
            seen.add(text)
    payload=encode(parts)
    if re.search(r'(?i)BEGIN .*PRIVATE KEY|(?:password|secret|api_key)\s*[:=]\s*\S+',payload):
        raise ValueError('sensitive context')
    return dict(payload=payload,bytes=len(payload.encode()),excluded=excluded,digest=digest(payload))


def compile_stage(root,task,compact=True):
    root=Path(root).resolve()
    index=select(root,task)
    rules,refs=[],[]
    for name,item in index.items():
        if not item['score'] and not item['required']:
            continue
        if not safe(root,name):
            raise ValueError('selection changed')
        body=(root/name).read_text('utf8')
        if item['required']:
            rules.append(body)
        else:
            refs.append(body)
    return pack(task,rules,refs,compact=compact)


def preview(root,guide,flag,key):
    from .plans import inspect
    if flag!='--stage':
        raise ValueError('expected --stage')
    task=next(r['prompt'] for r in inspect(guide)['steps'] if r['stage']==key)
    sizes={}
    for mode in (False,True):
        result=compile_stage(root,task,mode)
        result.pop('payload')
        sizes['compact' if mode else 'reference']=result
    return sizes
