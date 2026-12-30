"""Prepare repositories independently from the credential-free execution sandbox."""
from pathlib import Path
from .projects import inspect, git


def prepare(source, dest, expected):
    source=Path(source).resolve(strict=True)
    dest=Path(dest)
    if dest.exists() or dest.is_symlink() or dest.resolve().is_relative_to(source):
        raise ValueError('invalid workspace')
    base=inspect(source)
    if base['dirty'] or base['head']!=expected or not base['branch']:
        raise ValueError('stale base')
    dest.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    git(dest.parent,'clone','--no-hardlinks','--no-checkout','--no-recurse-submodules',
        '--',str(source),str(dest.absolute()))
    git(dest,'remote','remove','origin')
    git(dest,'checkout','-b','forgepilot-run',expected)
    if inspect(dest)['head']!=expected or git(dest,'remote'):
        raise ValueError('workspace mismatch')
    return dest


def export(root, destination):
    path=Path(destination).absolute()
    if path.exists() or path.is_relative_to(Path(root).resolve()):
        raise ValueError('destination in use')
    git(root,'bundle','create',str(path),'HEAD')
    git(root,'bundle','verify',str(path))
