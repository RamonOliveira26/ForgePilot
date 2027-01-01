"""Append-only requirement revisions and evidence references, scoped by project."""
from .plans import digest
from .ledger import atomic, lock, read

DIMENSIONS = ('implemented','tested','accepted')


class Trace:
    def __init__(self, home, project):
        self.project = project
        self.folder = home/'trace'/digest(project)
        self.path = self.folder/'journal.json'

    def load(self):
        return read(self.path) if self.path.exists() else {'versions':[], 'proofs':[]}

    def publish(self, requirements, owner):
        if not owner or len({r['id'] for r in requirements})!=len(requirements):
            raise ValueError('owner or duplicate')
        for r in requirements:
            if not all(r.get(k) for k in ('id','criteria','stages','files','tests','environment')):
                raise ValueError('orphan requirement')
        with lock(self.folder):
            data = self.load()
            version = dict(owner=owner,items=requirements,revision=digest(requirements))
            data['versions'].append(version)
            atomic(self.path,data)
            return version['revision']

    def record(self, project, revision, item, dimension, evidence, *, reviewer=None, reason=None):
        if project!=self.project or dimension not in DIMENSIONS:
            raise PermissionError('scope')
        if (dimension=='accepted' or reason is not None) and not reviewer:
            raise PermissionError('review required')
        with lock(self.folder):
            data = self.load()
            current = data['versions'][-1]
            if current['revision']!=revision:
                raise ValueError('stale review')
            req = next((r for r in current['items'] if r['id']==item),None)
            if not req or not evidence or (reason is not None and not reason.strip()):
                raise ValueError('missing evidence or justification')
            if not reason and (not evidence.get('tree') or not evidence.get('commit')
                               or not evidence.get('checks') or evidence.get('environment')!=req['environment']):
                raise ValueError('incomplete proof')
            key = digest([project,evidence])
            atomic(self.folder/(key+'.json'),evidence)
            data['proofs'].append(dict(item=item,dimension=dimension,version=digest(req),
                                       key=key,reviewer=reviewer,reason=reason,revision=revision))
            atomic(self.path,data)

    def matrix(self):
        data = self.load()
        result = {}
        for r in data['versions'][-1]['items'] if data['versions'] else []:
            cells = result[r['id']] = {}
            for dim in DIMENSIONS:
                p = next((p for p in reversed(data['proofs']) if p['item']==r['id']
                          and p['dimension']==dim),None)
                if not p:
                    cells[dim] = dict(status='pending')
                    continue
                path = self.folder/(p['key']+'.json')
                evidence = read(path) if path.exists() else {}
                checks = evidence.get('checks',{})
                if digest(r)!=p['version'] or digest([self.project,evidence])!=p['key']:
                    status = 'stale'
                elif p['reason']:
                    status = 'not_applicable'
                elif any(v is False for v in checks.values()):
                    status = 'failed'
                elif all(checks.get(c) is True for c in r['criteria']):
                    status = 'approved'
                else:
                    status = 'partial'
                cells[dim] = dict(status=status,**p)
        return result
