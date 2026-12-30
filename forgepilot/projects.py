import hashlib
import os
import subprocess
from pathlib import Path
from urllib.parse import urlsplit
from .app import home
from .ledger import read, atomic, lock


def git(root,*args, env=None):
    clean = {k:v for k,v in os.environ.items() if k in ('PATH','SYSTEMROOT','WINDIR','TEMP','TMP')}
    clean.update(GIT_CONFIG_GLOBAL=os.devnull,GIT_CONFIG_NOSYSTEM='1',GIT_TERMINAL_PROMPT='0')
    result = subprocess.run(['git','-c','core.fsmonitor=false','-c','core.hooksPath='+os.devnull,
                             '-c','protocol.ext.allow=never',*args],cwd=root,
                            env=clean | (env or {}),capture_output=True,timeout=45)
    if result.returncode:
        raise ValueError('git operation rejected: '+args[0])
    return result.stdout.decode('utf8').rstrip('\n')


def inspect(path):
    root = Path(path).resolve(strict=True)
    common = Path(git(root,'rev-parse','--path-format=absolute','--git-common-dir')).resolve()
    if Path(git(root,'rev-parse','--show-toplevel')).resolve()!=root:
        raise ValueError('use repository root')
    key = hashlib.sha256(os.path.normcase(str(common)).encode()).hexdigest()
    tools = {'pyproject.toml':'Python','package.json':'Node','settings.gradle':'Gradle',
             'settings.gradle.kts':'Gradle','Cargo.toml':'Rust'}
    return dict(id=key,root=str(root),head=git(root,'rev-parse','HEAD'),
                branch=git(root,'branch','--show-current'),
                dirty=bool(git(root,'status','--porcelain')),
                stacks=sorted({v for k,v in tools.items() if (root/k).is_file()}))


def quarantine(url, target, approved=False):
    parsed = urlsplit(url)
    if (parsed.scheme!='https' or not parsed.hostname or parsed.username is not None
            or parsed.query or parsed.fragment or Path(target).exists()):
        raise ValueError('invalid remote')
    if approved:
        git(Path(target).parent,'clone','--no-checkout','--no-recurse-submodules','--',url,str(Path(target).absolute()))
    return dict(host=parsed.hostname,quarantined=approved)


def cli(args):
    _,action,path=args
    info = inspect(path)
    if action=='inspect':
        return info
    if action!='add' or info['dirty'] or not info['branch']:
        raise ValueError('clean named branch required')
    with lock(home()):
        dest = home()/'projects.json'
        data = read(dest) if dest.exists() else {}
        if info['id'] in data:
            raise ValueError('already registered')
        data[info['id']] = info
        atomic(dest,data)
    return info
