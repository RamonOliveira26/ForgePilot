"""Adapter contract. No model invocation during validation or demonstration."""
import json
import shutil
import subprocess
from pathlib import Path
from jsonschema import validate
from .context import compile_stage

MODEL='gpt-6.3-astra'
SCHEMA={'type':'object','additionalProperties':False,'required':['stage','status','files','summary'],
        'properties':{'stage':{'type':'string'},'status':{'enum':['ready','blocked']},
                      'files':{'type':'array','items':{'type':'string'},'maxItems':200},
                      'summary':{'type':'string','maxLength':1024}}}


def available():
    exe=shutil.which('codex')
    if not exe:
        return False
    help_text=subprocess.check_output([exe,'exec','--help'],timeout=5,text=True)
    return all(flag in help_text for flag in ['--sandbox','--model','--json','--output-schema','--output-last-message'])


def prepare_call(root,stage,private):
    if stage.get('model')!=MODEL or stage.get('reasoning_effort')!='high':
        raise ValueError('incompatible profile')
    private=Path(private).resolve()
    if private.is_relative_to(Path(root).resolve()):
        raise ValueError('private output must be separate')
    private.mkdir(mode=0o700,parents=True,exist_ok=False)
    schema=private/'schema.json'
    schema.write_text(json.dumps(SCHEMA))
    argv=['codex','exec','--model',MODEL,'-c','model_reasoning_effort="high"',
          '--sandbox','workspace-write','--json','--output-schema',str(schema),
          '--output-last-message',str(private/'result.json'),'-']
    task='Managed mode. Do not stage, commit or publish. '+stage['stage']+' '+stage['prompt']
    return argv,compile_stage(root,task)['payload']


def verify(response, key, files):
    validate(response,SCHEMA)
    if response['stage']!=key or sorted(response['files'])!=sorted(files) or response['status']!='ready':
        raise ValueError('review required')
    return dict(requested='high',observed=None,stage=key)


class Fixture:
    simulated=True

    def apply(self, root, step, body):
        path=Path(root)/'value.txt'
        path.write_text(body,encoding='utf8')
        return dict(stage=step,status='ready',files=[path.name],summary='fixture')


def execute_isolated(root,stage,private,changed,*,authorized=False):
    """Only for pre-isolated workers without host credentials or writable Git metadata."""
    from .runner import run
    if not authorized or not available() or (Path(root)/'.git').exists():
        raise PermissionError('isolated export and explicit authorization required')
    argv,data=prepare_call(root,stage,private)
    status,_,_=run(argv,root,data,timeout=600,idle=120)
    dest=Path(private)/'result.json'
    if status or dest.is_symlink() or dest.stat().st_size>16384:
        raise ValueError('unconfirmed result')
    return verify(json.loads(dest.read_bytes()),stage['stage'],changed())
