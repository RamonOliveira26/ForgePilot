"""Window/examine adapted from AgenteForge drift, revision 825b40f. Read only."""
from dataclasses import dataclass
from statistics import median
from .plans import digest
from .ledger import record

ACTIONS = {'duplicates':'Deduplicar por conteúdo', 'loops':'Rever a condição de parada',
           'oversized':'Restringir a seleção opcional','invalid_cache':'Revalidar dependências',
           'interrupted':'Conciliar a tentativa antes de repetir','repeated':'Conferir a chave de cache',
           'tokens':'Inspecionar o contexto das tentativas extras','bytes':'Rever arquivos selecionados',
           'blocked':'Verificar dependências','extra':'Revisar a primeira falha'}


@dataclass(frozen=True)
class Window:
    project: str
    revision: str
    model: str
    policy: str
    task: str
    start: float
    end: float
    rows: tuple

    def summary(self, project):
        if project!=self.project:
            raise PermissionError('scope')
        n = len(self.rows)
        approved = sum(bool(r['passed']) for r in self.rows)
        measured = [r for r in self.rows if r.get('tokens') is not None]
        prices = {(r.get('currency'),r.get('price_source')) for r in self.rows}
        known = len(prices)==1 and all(next(iter(prices))) and all(r.get('cost') is not None for r in self.rows)
        def rate(k):
            if not approved or any(r.get(k) is None for r in self.rows):
                return None
            return sum(r[k] for r in self.rows)/approved
        return dict(revision=self.revision,n=n,coverage=len(measured)/n if n else 0,
                    approved=approved,tokens=rate('tokens'),bytes=rate('bytes'),
                    extra=sum(r.get('attempt',1)>1 for r in self.rows)/n if n else None,
                    cost=sum(r['cost'] for r in self.rows) if known else None,
                    currency=next(iter(prices))[0] if known else None,
                    **{k:rate(k) for k in (*ACTIONS,'hits','maintenance') if k not in ('tokens','bytes','extra')})


def examine(home, project, before, after, minimum=3, coverage=.9):
    a,b = (w.summary(project) for w in (before,after))
    if not before.start<before.end<=after.start<after.end or any(
            getattr(before,k)!=getattr(after,k) for k in ('task','policy','model','revision')):
        raise ValueError('incompatible series')
    result = dict(before=a,after=b,alerts={},status='insufficient')
    if min(a['n'],b['n'])<minimum or min(a['coverage'],b['coverage'])<coverage:
        return result
    alerts = {k:v for k,v in ACTIONS.items() if a[k] is not None and b[k] is not None and b[k]>a[k]}
    result.update(alerts=alerts,status='partial' if min(a['coverage'],b['coverage'])<1 else 'observed')
    if alerts:
        record(home/'alerts'/digest(project),digest([after.model,after.policy,after.task,
               after.revision,after.start,after.end]),alerts)
    return result


def preview(window, project):
    stats = window.summary(project)
    if stats['coverage']!=1 or stats['n']<3:
        return None
    return dict(previous=window.policy,proposed=digest(stats),maintenance=stats['maintenance'],
                median_tokens=median(r['tokens'] for r in window.rows),
                candidate_limit=max(r['tokens'] for r in window.rows),applied=False)
