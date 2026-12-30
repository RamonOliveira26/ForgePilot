"""Local catalog. The synthetic check reads data, never application code."""
from pathlib import Path
import sys
from .plans import digest
from .runner import run
from .diagnostic import summarize

PROFILES={'python':('python','-m','unittest','discover'),
          'node':('node','--test'),'gradle':('gradle','test'),
          'compose':('docker','compose','config','-q')}


def check(root,profile,expected=None,*,isolation=None):
    if profile=='fixture':
        path=Path(root)/'value.txt'
        if path.is_symlink() or not path.is_file() or not isinstance(expected,str):
            raise ValueError('invalid fixture')
        argv=[sys.executable,'-I','-c',
              'import sys,pathlib;sys.exit(int(pathlib.Path("value.txt").read_bytes()!=sys.argv[1].encode()))',
              expected]
        result=run(argv,root)
    elif profile in PROFILES and isolation is not None:
        result=isolation.execute(PROFILES[profile],root)
    else:
        raise PermissionError('approved isolated test host required')
    code,out,err=result
    summary=summarize([out.encode(),err.encode()],code)
    return dict(profile=profile,passed=summary['ok'],diagnostics=summary,
                proof=digest([profile,code,out,err,expected]))
