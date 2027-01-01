"""Opt-in test with a reviewed PostPilot checkout on PYTHONPATH. No live delivery."""
from bridge.agent import Reader
from bridge.ship import drain
from forgepilot import bridge
from forgepilot.panel import operate
from forgepilot.app import create_app
import tempfile, os, uvicorn, threading, time
from pathlib import Path
with tempfile.TemporaryDirectory() as tmp:
    os.environ['FORGEPILOT_HOME']=tmp
    def act(action,**kw):
        return operate('owner',dict(action=action,**kw))
    job=act('register')['job']
    v=act('import',job=job)['view']
    for action in ('approve','start'):
        act(action,job=job,approval=v['approval'])
    p=bridge.pair(job,'alpha','run-a',audience='postpilot',alias='demo',own='self-id')
    p['contract_confirmed']=True
    settings={k:p[k] for k in ('binding','project','run','alias')}
    settings.update(own_project='self-id',visibility='review',host='test.example.org',token='a'*64,public_ref=None)
    server=uvicorn.Server(uvicorn.Config(create_app(),host='127.0.0.1',port=8071,log_level='error'))
    t=threading.Thread(target=server.run,daemon=True)
    t.start()
    try:
        for i in range(100):
            if server.started:break
            time.sleep(.03)
        assert server.started
        events=[]
        def deliver(_,fact):
            events.append(fact['sequence'])
            return dict(schema_version=1,event_id=fact['event_id'],receipt_id='receipt-'+str(fact['sequence']),result='stored')
        q=Path(tmp)/'queue.db'
        client=Reader(p,q)
        assert client.poll('run-a')==6
        assert drain(p,settings,client.queue,deliver)==6
        assert events==list(range(1,7)),events
        assert Reader(p,q).poll('run-a')==0
        bridge.revoke(p['binding'])
        from bridge.agent import Blocked
        try:Reader(p,q).poll('run-a')
        except Blocked: print('M18 OK: 6 events, 6 projected, 0 replayed, access revoked')
        else:raise AssertionError()
    finally:
        server.should_exit=True
        t.join(5)
