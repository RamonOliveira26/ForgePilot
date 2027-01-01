"""Strict, private, read-only v1 projection. No Git or outbound client here."""
import base64
import re
import secrets
from fastapi import HTTPException

FORBIDDEN = re.compile(r'pp[_-]*sentinel|gh[pousr]_|github_pat_|sk-|xox[baprs]-|akia|eyj[a-z0-9_-]{10}|'
                       r'token|password|secret|senha|privado|confidencial|internal|[0-9]{11}',re.I)
CATEGORIES = {'commit','test_passed','test_failed','review','merge','release','deploy'}
STATES = {'queued','running','completed','failed','cancelled'}


def allow(project, run, alias, own):
    for ref in (project,run,alias,own):
        if (not isinstance(ref,str) or not re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_-]{2,63}',ref)
                or FORBIDDEN.search(ref)):
            raise ValueError('invalid or private reference')
    if project.casefold()==own.casefold() or any(
            re.sub('[^a-z0-9]','',s.lower()).startswith('postpilot') for s in (project,alias)):
        raise ValueError('self-reference')


def profile(base, alias):
    return dict(base,alias=alias,key_id='k'+secrets.token_hex(10),proof=secrets.token_hex(32),
                storage_key=base64.urlsafe_b64encode(secrets.token_bytes(32)).decode(),
                contract_confirmed=False)


def projects(binding):
    return dict(schema_version=1,projects=[dict(project_ref=binding['project'])])


def snapshot(binding,last):
    return dict(schema_version=1,project_ref=binding['project'],run_ref=binding['run'],
                sequence=last['seq'] if last else 0,state=last['state'] if last else 'queued',revision=1)


def page(binding, rows, cursor):
    result = []
    for r in rows:
        if r['category'] not in CATEGORIES or r['state'] not in STATES:
            raise HTTPException(409,'unsupported event')
        result.append(dict(schema_version=1,project_ref=binding['project'],run_ref=binding['run'],
                           event_id=r['event'].translate(str.maketrans('0123456789','ghijklmnop')),
                           sequence=r['seq'],category=r['category'],state=r['state'],
                           occurred_at=r['at'],revision=1,public_ref=None))
    return dict(schema_version=1,events=result,cursor=cursor)
