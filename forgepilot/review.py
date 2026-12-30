import html
import re
from hashlib import sha256
from pathlib import Path
from .projects import git
from .plans import digest


def inventory(root, allowed):
    root=Path(root).resolve()
    if git(root,'diff','--cached','--name-only'):
        raise PermissionError('index already in use')
    names=set(git(root,'diff','--no-renames','--name-only','-z','HEAD').split('\0'))
    names.update(git(root,'ls-files','--others','--exclude-standard','-z').split('\0'))
    result=[]
    for name in sorted(names-{''}):
        path=root/name
        if (name not in allowed or path.resolve()!=path or not path.resolve().is_relative_to(root)
                or re.search(r'(?i)(^|/)(\.|tests?|scripts/|ci/)|secret|\.pem$|lock$',name)):
            raise PermissionError('requires operator review')
        if not path.is_file() or path.stat().st_size>1048576 or path.stat().st_nlink!=1:
            raise PermissionError('deleted, linked or oversized file')
        data=path.read_bytes()
        if (b'\0' in data or path.stat().st_mode & 0o111 or
                re.search(rb'(?i)BEGIN .*PRIVATE KEY|(?:password|secret|api.key)\s*[:=]',data)):
            raise PermissionError('sensitive change')
        result.append(dict(path=name,bytes=len(data),sha256=sha256(data).hexdigest()))
    if not result:
        raise ValueError('empty diff')
    return result


def page(items,start=0):
    return [(html.escape(i['path']),i['bytes']) for i in items[start:start+25]]


def repair(apply, verify, limit=2):
    failure=None
    for attempt in range(min(limit,2)):
        apply(attempt,failure)
        checks=verify()
        if checks['passed']:
            return checks
        current=digest(checks)
        if failure==current:
            break
        failure=current
    raise ValueError('checks failed')
