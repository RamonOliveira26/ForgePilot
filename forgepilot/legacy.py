"""Read-only migration; never infer execution privileges from prose."""
import json
import re
from .plans import blocks, unique


def read(text):
    rows = []
    lines = text.splitlines()
    title,meta = None,None
    for i,kind,body in blocks(text):
        if kind=='heading':
            title,meta=body,None
        if kind=='yaml' and title:
            meta=json.loads(body,object_pairs_hook=unique)
        if kind!='text' or not title:
            continue
        if meta:
            rows.append({**meta,'line':i,'prompt':body,'review':True})
            title=None
            continue
        match=re.match(r'^### ((?:RI-)?\d\d[AB]?) ·',title)
        if not match:
            continue
        key=match[1]
        ruby=key.startswith('RI')
        if not ruby:
            key='CL-'+key
        head=' '.join(lines[max(0,i-5):i-1])
        mode=re.search(r'\b(xhigh|high|medium|low|pro)\b',head,re.I)
        messages=re.findall(r'^[a-z]+(?:\([^)]+\))?!?: .+$',body,re.M)
        if not mode or len(messages)!=1 or not body.startswith('Execute '+key+' '):
            raise ValueError(f'unmapped {key} at {i}')
        deps=re.findall(r'RI-\d\d[AB]?',head.split('Depende de')[-1]) if ruby else []
        rows.append(dict(stage=key,target='Ruby' if ruby else 'Controle Local',
                         line=i,commit_message=messages[0],commit_required=True,
                         prompt=body,reasoning_effort=mode[1].lower(),review=True,
                         depends_on=deps or ([rows[-1]['stage']] if rows else []),
                         conflicts=['manual review of target, dependencies and side effects']))
        title=None
    return rows
