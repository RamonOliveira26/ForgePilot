"""Browser gate using the runner's ChromeDriver, local W3C WebDriver only."""
import os
import shutil
import subprocess
import tempfile
import threading
import time
import httpx
import uvicorn
from forgepilot.app import create_app


def check(client, session, app, width):
    base = '/session/'+session
    def call(route, **body):
        r = client.post(base+route,json=body)
        r.raise_for_status()
        return r.json()['value']

    def js(script, *args):
        return call('/execute/sync',script=script,args=list(args))

    def wait(script):
        for _ in range(100):
            if js('return '+script):
                return
            time.sleep(.1)
        raise AssertionError(js("return document.querySelector('#status').textContent"))

    call('/window/rect',width=width,height=900)
    call('/url',url='http://127.0.0.1:8071')
    js("document.querySelector('#key').value=arguments[0];document.querySelector('#login').requestSubmit()",
       app.state.sessions.issue(str(width),'local','pair',()))
    wait("!document.querySelector('#desk').hidden && !document.body.dataset.busy")
    js("window.confirm=()=>true")
    for name in ['Cadastrar','Importar e validar','Aprovar','Iniciar']:
        ref = js("return [...document.querySelectorAll('button')].find(x=>x.textContent===arguments[0])",name)
        call('/element/'+next(iter(ref.values()))+'/value',text='\ue007')
        wait('!document.body.dataset.busy')
    wait("document.body.innerText.includes('3 de 3 etapas')")
    js("document.querySelector('summary').click()")
    assert js('return document.body.scrollWidth<=innerWidth')
    js("document.querySelector('summary').click()")
    js("[...document.querySelectorAll('button')].find(b=>b.textContent==='Revisar execução').click()")
    wait("document.querySelector('#matrix') && !document.body.dataset.busy")
    js("[...document.querySelectorAll('button')].find(b=>b.textContent==='Homologar').click()")
    wait("document.querySelector('[data-ok]') && !document.body.dataset.busy")
    from forgepilot.panel import folder
    from forgepilot.trace import Trace
    from tests.test_trace import example
    from unittest.mock import patch
    from forgepilot.projects import git
    project = next(folder(str(width)).glob('*/project.json')).parent
    trace = Trace(project,project.name)
    req,_ = example(trace,str(width))
    req[0]['environment']='changed'
    trace.publish(req,str(width))
    def large(root,*args):
        if '--no-ext-diff' in args:
            return '<img src=x onerror=alert(1)>'+'x'*40000
        return git(root,*args)
    with patch('forgepilot.inspection.git',large):
        js("[...document.querySelectorAll('button')].find(b=>b.textContent==='Revisar execução').click()")
        wait("document.querySelector('#matrix').innerText.includes('stale')")
        assert js("return document.querySelectorAll('#matrix p').length===4 && !document.querySelector('#review img') && document.querySelector('#review pre').textContent.length<=8192")
    js("document.querySelector('#exit').click()")
    wait("!document.querySelector('#login').hidden")
    print('Chrome passed',width,flush=True)


def main():
    with tempfile.TemporaryDirectory() as tmp, httpx.Client(base_url='http://127.0.0.1:9515',
                                                           trust_env=False,timeout=30) as client:
        os.environ['FORGEPILOT_HOME']=tmp
        app = create_app()
        server = uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=8071,log_level='error'))
        thread = threading.Thread(target=server.run,daemon=True)
        thread.start()
        driver = subprocess.Popen([shutil.which('chromedriver'),'--port=9515'])
        try:
            for _ in range(100):
                try:
                    if server.started and client.get('/status').is_success:
                        break
                except httpx.ConnectError:
                    pass
                time.sleep(.05)
            assert driver.poll() is None and server.started
            for width in (360,1440):
                options = {'args':['--headless=new','--disable-dev-shm-usage']}
                if width==360:
                    options['mobileEmulation']={'deviceMetrics':{'width':360,'height':820,'pixelRatio':1}}
                reply = client.post('/session',json={'capabilities':{'alwaysMatch':
                                    {'browserName':'chrome','goog:chromeOptions':options}}})
                reply.raise_for_status()
                session = reply.json()['value']['sessionId']
                try:
                    check(client,session,app,width)
                finally:
                    client.delete('/session/'+session)
        finally:
            server.should_exit=True
            driver.terminate()
            driver.wait(timeout=10)
            thread.join(5)


if __name__=='__main__':
    main()
