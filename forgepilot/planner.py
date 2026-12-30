from graphlib import TopologicalSorter
from .plans import digest


def schedule(rows, roots):
    nodes = {r['stage']:r for r in rows}
    if len(nodes)!=len(rows):
        raise ValueError('duplicate stage')
    graph = TopologicalSorter()
    for k in nodes:
        graph.add(k)
    for k,r in nodes.items():
        deps = r['depends_on']
        if not isinstance(deps,list) or set(deps)-nodes.keys():
            raise ValueError('unresolved dependency '+k)
        graph.add(k,*deps)
    blocked, order = {},[]
    for k in graph.static_order():
        r = nodes[k]
        if r['target'] not in roots:
            blocked[k]='missing root'
        elif r.get('review') or r['reasoning_effort']!='high':
            blocked[k]='review required'
        elif any(d in blocked for d in r['depends_on']):
            blocked[k]='dependency blocked'
        else:
            order.append(k)
    return {'order':order,'blocked':blocked,'revision':digest([rows,roots])}
