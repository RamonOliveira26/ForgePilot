"""Bounded pipes for approved commands in a separately isolated process environment."""
import os
import signal
import subprocess
import threading
import time


def run(argv, cwd, data='', timeout=30, idle=20, limit=262144, cancel=None):
    if os.name!='posix':
        raise RuntimeError('process isolation requires POSIX worker')
    env={k:os.environ[k] for k in ('PATH','LANG') if k in os.environ}
    env['PYTHONDONTWRITEBYTECODE']='1'
    p=subprocess.Popen(argv,cwd=cwd,env=env,start_new_session=True,stdin=subprocess.PIPE,
                       stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    start=time.monotonic()
    last=[start]
    excess=threading.Event()
    out,err=bytearray(),bytearray()

    def drain(pipe,buf):
        with pipe:
            while chunk:=pipe.read1(8192):
                last[0]=time.monotonic()
                if len(buf)+len(chunk)>limit:
                    excess.set()
                    return
                buf.extend(chunk)

    def feed():
        try:
            with p.stdin:
                p.stdin.write(data.encode())
        except BrokenPipeError:
            pass

    threads=[threading.Thread(target=drain,args=(pipe,buf),daemon=True)
             for pipe,buf in [(p.stdout,out),(p.stderr,err)]]
    threads.append(threading.Thread(target=feed,daemon=True))
    for thread in threads:
        thread.start()
    try:
        while p.poll() is None:
            now=time.monotonic()
            if now-start>timeout or now-last[0]>idle or excess.is_set() or (cancel and cancel.is_set()):
                raise TimeoutError('process limit')
            time.sleep(0.01)
    finally:
        try:
            os.killpg(p.pid,signal.SIGKILL)
        except ProcessLookupError:
            pass
        p.wait()
        for thread in threads:
            thread.join(timeout=1)
    if excess.is_set() or any(t.is_alive() for t in threads):
        raise ValueError('incomplete result')
    return p.returncode, out.decode('utf8','replace'),err.decode('utf8','replace')
