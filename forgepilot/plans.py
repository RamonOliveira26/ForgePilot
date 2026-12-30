"""Inert Markdown subset: ATX headings and CommonMark fenced blocks."""
import json
import re
from hashlib import sha256
from pathlib import Path


def digest(data):
    return sha256(json.dumps(data,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def unique(pairs):
    result = dict(pairs)
    if len(result)!=len(pairs):
        raise ValueError("duplicate field")
    return result


def blocks(text):
    fence = None
    for i,line in enumerate(text.splitlines(),1):
        if fence:
            if re.fullmatch(r' {0,3}'+re.escape(fence[0])+'{'+str(len(fence))+r',}\s*',line):
                yield start,kind,'\n'.join(lines)
                fence = None
            else:
                lines.append(line)
        elif match:=re.fullmatch(r' {0,3}(`{3,}|~{3,})\s*([\w+-]*).*',line):
            fence,kind = match.groups()
            start,lines = i,[]
        elif re.match(r'^#{1,6} ',line):
            yield i,'heading',line
    if fence:
        raise ValueError(f'line {start}: unfinished block')


def native(text):
    items = []
    row = None
    for i,kind,value in blocks(text):
        if kind=='heading':
            if row and not row.get('prompt'):
                raise ValueError(f'line {i}: incomplete step')
            match = re.match(r'^### ([A-Z]{2,8}-\d{2,3}[AB]?) · ',value)
            row = None
            if match:
                row = dict(line=i,key=match[1])
                items.append(row)
        elif row and kind in ('json','text'):
            if kind=='json':
                if 'stage' in row:
                    raise ValueError('duplicate metadata')
                meta = json.loads(value,object_pairs_hook=unique)
                if meta['stage']!=row['key'] or meta.keys() & {'key','line','prompt'}:
                    raise ValueError('stage mismatch')
                row.update(meta)
            elif 'stage' in row and 'prompt' not in row:
                row['prompt'] = value
            else:
                raise ValueError(f'line {i}: ambiguous prompt')
    return items


def inspect(path, reader=native):
    with Path(path).open('rb') as f:
        raw = f.read(4000001)
    if len(raw)>4000000:
        raise ValueError('guide too large')
    text = raw.decode('utf-8-sig').replace('\r\n','\n')
    items = reader(text)
    if not 1<=len(items)<=500 or len({r['stage'] for r in items})!=len(items):
        raise ValueError('empty, duplicate or excessive stages')
    for n,r in enumerate(items,1):
        if not all(isinstance(r.get(k),str) and r[k].strip() for k in
                   ('target','prompt','stage','commit_message','reasoning_effort')):
            raise ValueError(f'incomplete step {n}')
        if r.get('ordinal',n)!=n or r.get('commit_required') is not True or '\n' in r['commit_message']:
            raise ValueError('unsafe metadata')
    return dict(source=sha256(raw).hexdigest(),normalized=digest(items),steps=items)


def cli(args):
    from .legacy import read, agentforge, postpilot
    from .planner import preview,approve
    from .app import home
    from .ledger import record
    from .projects import inspect as project
    from time import time
    action,path = args[1:3]
    if action=='inspect':
        reader = {'legacy':read,'af':agentforge,'pp':postpilot}[args[3]] if len(args)>3 else native
        return inspect(path,reader)
    data=inspect(path)
    if action=='import':
        record(home()/'plans',data['source'],data)
        return dict(id=data['source'],count=len(data['steps']))
    target,root=args[3:5]
    info=project(root)
    if info['dirty']:
        raise ValueError('dirty checkout')
    view=preview(data,{target:info},{'mode':'local','attempts':2,'effort':'high','paid':False})
    if action=='preview':
        return view
    if action!='approve':
        raise ValueError('unknown operation')
    value=approve(view,args[5],time())
    record(home()/'approvals',args[5],value)
    return value
