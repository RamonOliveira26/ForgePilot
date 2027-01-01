"""End-to-end synthetic run. No external model, network, or user repository."""
import json
import re
import shutil
import time as clock
from pathlib import Path
from time import time
from .app import home
from .benchmark import benchmark, markdown
from .checks import check
from .commit import commit
from .context import pack
from .executor import Fixture, verify, MODEL
from .ledger import atomic, lock, read
from .memory import remember, recall
from .planner import approve, preview, require
from .plans import digest, inspect
from .policy import reserve, finish
from .projects import git
from .recovery import reconcile
from .review import inventory
from .storage import connect, transition, import_receipt
from .workspace import prepare


def init(root):
    root.mkdir()
    git(root,'init','-b','main')
    identity(root)
    (root/'README.md').write_text('# Immutable demo source\n',encoding='utf8')
    git(root,'add','README.md')
    git(root,'commit','-m','seed fixture')


def identity(root):
    git(root,'config','user.name','ForgePilot Fixture')
    git(root,'config','user.email','fixture@example.invalid')


def guide():
    text=''
    for n in (1,2,3):
        key=f'DEMO-{n:02}'
        step=dict(stage=key,target='Demo',model=MODEL,reasoning_effort='high',
                  commit_message=f'feat(demo): write value {n}',commit_required=True,
                  depends_on=[] if n==1 else [f'DEMO-{n-1:02}'],commit_trailer='Demo-Step: '+key)
        text+=f'### {key} · Increment\n\n~~~json\n{json.dumps(step)}\n~~~\n\n~~~text\nWrite {n} to value.txt\n~~~\n\n'
    return text


def run_demo(name, approved, interrupt=False, gate=None):
    if not re.fullmatch('[a-zA-Z0-9_-]{1,40}',name):
        raise ValueError('invalid run name')
    private=home()/'demos'/name
    if not approved:
        raise PermissionError('demo requires --approve-demo')
    with lock(private):
        if (private/'report.json').exists():
            report=read(private/'report.json')
            checkout=private/'copy'
            if (git(checkout,'rev-parse','HEAD')!=report['receipts'][-1]['head']
                    or git(checkout,'status','--porcelain')):
                raise ValueError('finished run diverged')
            return report
        return perform(private,name,interrupt,gate)


def perform(private,name,interrupt,gate=None):
    src=private/'source'
    root=private/'copy'
    path=private/'plan.md'
    if not src.exists():
        init(src)
        path.write_text(guide(),encoding='utf8')
    if path.read_text('utf8')!=guide():
        raise ValueError('fixture modified')
    source=git(src,'rev-parse','HEAD')
    data=inspect(path)
    view=preview(data,{'Demo':source},{'model':MODEL,'attempts':2,'fixture':True})
    permit=private/'permit.json'
    if not permit.exists():
        atomic(permit,approve(view,view['approval'],time()))
    require(view,read(permit),time())
    if not root.exists():
        prepare(src,root,source)
        identity(root)
    db=connect(private/'events.db')
    try:
        with db:
            db.execute("INSERT OR IGNORE INTO owner VALUES ('demo')")
        receipts=[]
        for n,step in enumerate(data['steps'],1):
            if gate:
                gate()
            key=step['stage']
            base=receipts[-1]['head'] if receipts else source
            receipt_path=private/'receipts'/(key+'.json')
            with db:
                db.execute("INSERT OR IGNORE INTO run(id,owner) VALUES (?,'demo')",(key,))
            transition(db,'demo',key,0,'running',key+'-start')
            if receipt_path.exists():
                receipt=read(receipt_path)
                if receipt['base']!=base or git(root,'show','-s','--format=%P',receipt['head'])!=base:
                    raise ValueError('chain changed')
            elif (private/'staged'/(key+'.json')).exists():
                recovered=reconcile(root,private,key,True)
                if 'receipt' not in recovered:
                    raise ValueError('partial commit, review required')
                receipt=recovered['receipt']
            else:
                if git(root,'rev-parse','HEAD')!=base:
                    raise ValueError('head changed')
                memory=recall(name,data['source'],base)
                if memory and memory['next']!=key:
                    raise ValueError('memory mismatch')
                failure=None
                for _ in range(2):
                    require(view,read(permit),time())
                    count=reserve(private/'budget',key,failure)
                    start=clock.monotonic()
                    context_args=(step['prompt'],['only value.txt'],['demo','demo',failure or 'initial'])
                    baseline=pack(*context_args,compact=False)
                    context=pack(*context_args)
                    if json.loads(context['payload'])['mandatory']!=json.loads(baseline['payload'])['mandatory']:
                        raise ValueError('lost mandatory context')
                    value='wrong' if n==2 and count==1 else str(n)
                    response=Fixture().apply(root,key,value)
                    files=inventory(root,['value.txt'])
                    verify(response,key,[f['path'] for f in files])
                    proof=check(root,'fixture',str(n))
                    proof['input']=digest(files)
                    failure=None if proof['passed'] else proof['proof']
                    atomic(private/'attempts'/f'{key}-{count}.json',
                           dict(stage=key,attempt=count,bytes=context['bytes'],reference=baseline['bytes'],
                                removed=len(context['excluded']),elapsed=clock.monotonic()-start,
                                passed=proof['passed'],tokens=None))
                    finish(private/'budget',key,count,failure)
                    if not failure:
                        break
                if failure:
                    raise ValueError('repair failed')
                transition(db,'demo',key,1,'checking',key+'-check')
                transition(db,'demo',key,2,'committing',key+'-write')
                def write():
                    return commit(root,private,base,step,files,proof)
                receipt=gate(write) if gate else write()
            import_receipt(db,key,receipt)
            transition(db,'demo',key,3,'completed',key+'-end')
            receipts.append(receipt)
            remember(name,data['source'],receipt,f'DEMO-{n+1:02}' if n<3 else 'complete')
            atomic(private/'status.json',dict(last=key,completed=n,total=3))
            if interrupt and n==1:
                raise InterruptedError('simulated interruption')
        if git(src,'rev-parse','HEAD')!=source or git(src,'status','--porcelain'):
            raise ValueError('original changed')
        if git(root,'rev-list','--count',source+'..HEAD')!='3' or git(root,'rev-parse','HEAD')!=receipts[-1]['head']:
            raise ValueError('unexpected history')
        result=benchmark()
        if result['failures'] or result['saved_pct']<=0:
            raise ValueError('benchmark regression')
        atomic(private/'benchmark.json',result)
        (private/'benchmark.md').write_text(markdown(result),encoding='utf8')
        details=[read(p) for p in sorted((private/'attempts').glob('*.json'))]
        report=dict(measurements=details,simulated=True,commits=len(receipts),attempts=len(list((private/'attempts').glob('*.json'))),
                    source=source,receipts=receipts,usage=None,real_calls=0,simulated_calls=len(details),
                    provider_cost=None,attempt_profile='high',observed_effort=None,
                    benchmark_bytes=result['bytes'],codex_installed=bool(shutil.which('codex')))
        atomic(private/'report.json',report)
        return report
    finally:
        db.close()


def command(args):
    if args[0]=='demo':
        return run_demo(args[1],args[2:]==['--approve-demo'])
    if args[1]=='start':
        return run_demo(args[2],args[3:]==['--approve-demo'])
    if args[1] not in ('status','report') or not re.fullmatch('[a-zA-Z0-9_-]{1,40}',args[2]):
        raise ValueError('invalid request')
    return read(home()/'demos'/args[2]/(args[1]+'.json'))


cli=command
