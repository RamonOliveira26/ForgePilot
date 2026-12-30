"""Git belongs to the controller. Call under an exclusive workspace lease."""
import re
from hashlib import sha256
from pathlib import Path
from .ledger import lock,record
from .projects import git
from .review import inventory
from .plans import digest


def confirm(root,intent):
    head=git(root,'rev-parse','HEAD')
    for field,key in [('%P','base'),('%T','tree'),('%B','message')]:
        if git(root,'show','-s','--format='+field,head)!=intent[key]:
            raise ValueError('Git evidence mismatch: '+key)
    if (git(root,'branch','--show-current')!=intent['branch']
            or git(root,'rev-list','--count',intent['base']+'..'+head)!='1'
            or git(root,'status','--porcelain')):
        raise ValueError('unexpected working state')
    return dict(intent,head=head)


def commit(root,private,base,step,tested,proof):
    key=step['stage']
    subject=step['commit_message']
    trailer=step['commit_trailer']
    if (not re.fullmatch(r'[A-Z]{1,8}-[0-9]{2,3}[AB]?',key)
            or not re.fullmatch(r'[A-Za-z-]+: '+key,trailer)
            or not re.fullmatch(r'[^\r\n\x00]{1,200}',subject)):
        raise ValueError('invalid subject or trailer')
    paths=[i['path'] for i in tested]
    with lock(private/'writer'):
        if not proof.get('passed') or proof.get('input')!=digest(tested):
            raise ValueError('unverified changes')
        if git(root,'rev-parse','HEAD')!=base or inventory(root,paths)!=tested:
            raise ValueError('base or worktree changed')
        if (private/'receipts'/(key+'.json')).exists():
            raise ValueError('already recorded')
        message=subject+'\n\n'+trailer
        intent=dict(stage=key,base=base,message=message,checks=proof['proof'],
                    branch=git(root,'branch','--show-current'),input=digest(tested))
        record(private/'intents',key,intent)
        git(root,'--literal-pathspecs','add','--',*paths)
        git(root,'diff','--cached','--check')
        for item in tested:
            path=item['path']
            if (git(root,'rev-parse',':'+path)!=git(root,'hash-object','--no-filters','--',path)
                    or sha256((Path(root)/path).read_bytes()).hexdigest()!=item['sha256']):
                raise ValueError('staged content mismatch')
        intent['tree']=git(root,'write-tree')
        record(private/'staged',key,intent)
        git(root,'commit','-m',message)
        receipt=confirm(root,intent)
        record(private/'receipts',key,receipt)
        return receipt
