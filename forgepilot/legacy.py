"""Read-only migration; never infer execution privileges from prose."""
import json
import re
from .plans import blocks, unique


def read(text):
    rows = []
    lines = text.splitlines()
    title,meta = None,None
    project=None
    for i,kind,body in blocks(text):
        if kind=='heading':
            title,meta=body,None
        if kind=='yaml' and title:
            meta=json.loads(body,object_pairs_hook=unique)
            if meta.get('project') in ('LifeCore','BidPilot'):
                project=meta['project']
                meta=None
        if kind!='text' or not title:
            continue
        if meta:
            if type(meta.get('stage')) is int:
                number=meta['stage']
                if project is None or number!=len(rows)+1:
                    raise ValueError('unmapped numeric metadata')
                prefix={'LifeCore':'LC','BidPilot':'BP'}[project]
                meta=dict(meta,stage=f'{prefix}-{number:02}',source_stage=number,target=project,
                          depends_on=[rows[-1]['stage']] if rows else [])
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


def agentforge(text):
    rows = []
    key = None
    for i,kind,value in blocks(text):
        if kind=='heading':
            key=re.match(r'^#### (\d{3}) · ',value)
        elif kind=='text' and key:
            number=key[1]
            trailer='AgentForge-Step: '+number
            task,split,end=value.rpartition('Commit único\n')
            if not split or end.splitlines()[-1]!=trailer or int(number)!=len(rows)+1:
                raise ValueError('inconsistent AgentForge history at '+number)
            rows.append(dict(line=i,stage=number,commit_trailer=trailer,
                             commit_message=end.splitlines()[0],target='AgentForge',
                             depends_on=[rows[-1]['stage']] if rows else [],
                             prompt=task,commit_required=True,reasoning_effort='high',review=True))
            key=None
    if len(rows)!=100:
        raise ValueError('incomplete AgentForge edition')
    return rows


def postpilot(text):
    from .plans import native
    rows=native(text)
    if len(rows)!=80:
        raise ValueError('incomplete PostPilot edition')
    for i,row in enumerate(rows,1):
        key=f'PP-{i:02}'
        target='LifeCore' if 51<=i<=54 else 'PostPilot'
        if (row['stage']!=key or row['target']!=target or row['reasoning_effort']!='high'
                or row['commit_trailer']!='PostPilot-Step: '+key):
            raise ValueError('inconsistent PostPilot metadata '+key)
        row['review']=True
    return rows
