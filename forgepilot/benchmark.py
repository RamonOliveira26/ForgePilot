"""Offline paired measurements. Scheduling adapted from AgentForge evals/benchmark.py."""
import json
from random import Random
from time import perf_counter_ns
from .context import pack
from .plans import digest

MODES=('reference','compact')
CASES=('minimal','unicode','mono','interface','large','diagnostic','resume','repeat',
       'reserved-test','reserved-min','reserved-error','reserved-budget')


def schedule(keys):
    return [(rep,case,mode) for rep in range(3) for i,case in enumerate(keys)
            for mode in (MODES if (rep+i)%2==0 else MODES[::-1])]


def saving(base,current):
    if not base or current is None:
        return None
    return round(100*(1-current/base),2)


def summarize(rows):
    expected=set(schedule(CASES))
    if len(expected)!=len(rows) or {(x['rep'],x['case'],x['mode']) for x in rows}!=expected:
        raise ValueError('missing or duplicated trial')
    totals={key:sum(x['bytes'] for x in rows if x['mode']==key) for key in MODES}
    failures=sum(not x['valid'] for x in rows)
    classes={}
    for case in CASES:
        pair=[sum(x['bytes'] for x in rows if x['case']==case and x['mode']==m) for m in MODES]
        classes[case]=dict(reference=pair[0],compact=pair[1],saved_pct=saving(*pair))
    return dict(simulated=True,trials=len(rows),failures=failures,classes=classes,
                bytes=totals,saved_pct=saving(*totals.values()),cost=None,
                provider_tokens=None,real_calls=0,observations=rows)


def benchmark():
    rows=[]
    rng=Random(26017)
    cases={}
    for i,name in enumerate(CASES):
        facts=[f'file{j}: value={rng.randrange(10000)}' for j in range(1+i)]
        refs=facts if name in ('minimal','reserved-min') else facts+[facts[0]]*(i+1)
        if name=='large':
            refs.extend(['x'*7000,'y'*7000])
        cases[name]=('read file0 · ação '+name,['test required','no publication'],refs)
    for rep,case,mode in schedule(CASES):
        task,rules,refs=cases[case]
        start=perf_counter_ns()
        expected_block=case=='reserved-budget'
        try:
            result=pack(task,rules,refs,limit=5 if expected_block else 18000,compact=mode=='compact')
            payload=json.loads(result['payload'])
            answer=next((x for x in payload['reference_data'] if x.startswith('file0:')),None)
            valid=not expected_block and payload['mandatory']==[task,*rules] and answer==refs[0]
            size=result['bytes']
        except ValueError as exc:
            valid=expected_block and str(exc)=='split required work'
            size=0
        rows.append(dict(rep=rep,case=case,mode=mode,valid=valid,bytes=size,
                         input_digest=digest([task,rules,refs]),elapsed_ns=perf_counter_ns()-start))
    return summarize(rows)


def markdown(report):
    lines=['# Offline benchmark · UTF-8 bytes','','| Case | Reference | Compact |','|---|---:|---:|']
    for case,values in report['classes'].items():
        lines.append(f"| {case} | {values['reference']} | {values['compact']} |")
    return '\n'.join(lines)+'\n'
