"""Owner-only review exports. Imported labels are represented by stable references."""
import json
import os
import tempfile
from pathlib import Path
from .plans import digest
from .ledger import atomic, read


def audit(trace, report, owner, *, blocked=(), external=()):
    versions = trace.load()['versions']
    if not owner or any(v['owner']!=owner for v in versions):
        raise PermissionError('different owner')
    matrix = trace.matrix()
    changes, prior = [], {}
    for v in versions:
        current = {digest(r['id'])[:16]:digest(r) for r in v['items']}
        changes.append(dict(revision=v['revision'],added=sorted(current.keys()-prior.keys()),
                            removed=sorted(prior.keys()-current.keys()),
                            changed=sorted(k for k in current.keys() & prior.keys() if current[k]!=prior[k])))
        prior = current
    gaps = {digest(i)[:16]:{d:c['status'] for d,c in cells.items()
            if c['status'] not in ('approved','not_applicable')} for i,cells in matrix.items()}
    receipts = report.get('receipts',[])
    return dict(owner=digest(owner),project=digest(trace.project),changes=changes,planned=len(matrix),
                accepted=sum(c['accepted']['status']=='approved' for c in matrix.values()),
                corrections={k:v for k,v in gaps.items() if v},delivered=len(receipts),
                commits=[{k:r[k] for k in ('base','head','tree','checks')} for r in receipts],
                seconds=sum(x['elapsed'] for x in report.get('measurements',[])) or None,
                cost=report.get('provider_cost'),simulation=report.get('simulated',True),
                blocked=[digest(x) for x in blocked],external=[digest(x) for x in external])


def export(folder, data, now, ttl=900):
    folder = Path(folder).resolve()
    if ttl<=0 or any((d/'.git').exists() for d in (folder,*folder.parents)):
        raise ValueError('use private directory outside checkout')
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=folder))
    doc = dict(data,expires=now+ttl)
    atomic(out/'report.json',doc)
    lines = ['# Rascunho para revisão','',f"Requisitos homologados · {data['accepted']} de {data['planned']}",
             'Ambiente simulado' if data['simulation'] else 'Verificar ambiente e recibos',
             '## Correções propostas','']
    for ref, gaps in data['corrections'].items():
        lines.append(f"- {ref} · revisar "+', '.join(gaps))
    lines += ['','Reproduza a demonstração isolada com `forgepilot demo` e confira as árvores no diário.',
              'A inclusão no Git requer nova etapa aprovada. Valores nulos indicam medição indisponível.',
              '', '~~~json',json.dumps(doc,indent=2),'~~~']
    path = out/'report.md'
    path.write_text('\n'.join(lines)+'\n',encoding='utf8')
    os.chmod(path,0o600)
    return out


def retrieve(folder, owner, now):
    doc = read(folder/'report.json')
    if now>=doc['expires'] or digest(owner)!=doc['owner']:
        raise PermissionError('expired or unauthorized')
    return doc
