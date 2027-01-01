"""Forecast on demand. All durations in seconds, windows in Unix time."""
from datetime import datetime
from graphlib import TopologicalSorter
from statistics import median
from zoneinfo import ZoneInfo


def estimate(step, samples, minimum=3):
    keys = ('project','tool','model','effort')
    rows = [s for s in samples if all(s[k]==step[k] for k in keys)]
    durations = sorted(s['process'] for s in rows if not s.get('failed'))
    enough = len(durations)>=minimum
    return dict(n=len(durations),seconds=median(durations) if enough else step['human'],
                source='history' if enough else 'plan',human=step['human'],
                range=[durations[0],durations[-1]] if enough else None,
                failures=sum(bool(s.get('failed')) for s in rows),
                totals={k:sum(s.get(k,0) for s in rows) for k in ('process','queue','external')})


def forecast(steps, samples, workers, now, zone='America/Sao_Paulo'):
    if workers<1:
        raise ValueError('workers')
    graph = {k:s.get('deps',[]) for k,s in steps.items()}
    order = list(TopologicalSorter(graph).static_order())
    estimates = {k:estimate(s,samples) for k,s in steps.items()}
    critical, end, free = {}, {}, [now]*workers
    for k in order:
        if k not in steps or steps[k].get('ready',now) is None:
            return dict(blocked=k,finish=None,estimates=estimates)
        duration = estimates[k]['seconds']
        if duration<0:
            raise ValueError('negative duration')
        critical[k] = duration+max((critical[d] for d in graph[k]),default=0)
        slot = free.index(min(free))
        start = max(free[slot],steps[k].get('ready',now),*(end[d] for d in graph[k]))
        windows = steps[k].get('windows',[(now,float('inf'))])
        for a,b in sorted(windows):
            if max(start,a)+duration<=b:
                free[slot] = end[k] = max(start,a)+duration
                break
        else:
            return dict(blocked=k,finish=None,estimates=estimates)
    return dict(critical=max(critical.values(),default=0),seconds=max(free)-now,
                finish=datetime.fromtimestamp(max(free),ZoneInfo(zone)).isoformat(),estimates=estimates)
