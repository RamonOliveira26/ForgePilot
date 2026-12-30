"""Generate the portable v1 contract. These are proposed routes, not active handlers."""
import json
from hashlib import sha256
from pathlib import Path
from jsonschema import Draft202012Validator

ID = dict(type='string', pattern='^[a-zA-Z0-9_-]{1,80}$')
TIME = dict(type='string', format='date-time', pattern='Z$')
FIELDS = {
    'manifest': {'project':ID,'plan':ID},
    'snapshot': {'project':ID,'state':ID,'expires':TIME},
    'event': {'run':ID,'sequence':dict(type='integer',minimum=1),'event_id':ID},
    'request': {'request_id':ID,'action':dict(enum=['pause','resume'])},
    'challenge': {'request_id':ID,'ttl':dict(type='integer',minimum=1,maximum=120)},
    'decision': {'request_id':ID,'channel':dict(const='android'),'accept':dict(type='boolean')},
    'receipt': {'request_id':ID,'state':dict(enum=['applied','failed','rejected'])},
    'error': {'code':ID},
}


def schema(name):
    fields = {'version':{'const':1}, **FIELDS[name]}
    return dict(type='object',properties=fields,required=list(fields),additionalProperties=False)


def validate(name, payload):
    if len(json.dumps(payload).encode()) > 4096:
        raise ValueError('size')
    Draft202012Validator(schema(name)).validate(payload)


def bundle(root):
    root.mkdir(parents=True,exist_ok=True)
    schemas = {name:schema(name) for name in FIELDS}
    routes = {}
    for path, kind in [('projects','manifest'),('runs/{id}','snapshot'),
                       ('runs/{id}/events','event'),('requests','request'),
                       ('requests/{id}/decision','decision')]:
        op = 'post' if kind in ('decision','request') else 'get'
        params = [] if '{id}' not in path else [
            {'in':'path','name':'id','required':True,'schema':ID}]
        routes['/v1/'+path] = {op:{'parameters':params,'responses':{'200':{
            'description':kind,'content':{'application/json':{'schema':schemas[kind]}}}}}}
    data = {'schemas':schemas,'openapi':dict(openapi='3.1.0',info=dict(title='ForgePilot',version='1.0'),paths=routes),
            'examples':{'request':dict(version=1,request_id='demo',action='pause'),
                        'decision':dict(version=1,request_id='demo',channel='android',accept=True),
                        'receipt':dict(version=1,request_id='demo',state='applied')}}
    hashes = {}
    for key,obj in data.items():
        body = (json.dumps(obj,indent=2,sort_keys=True)+'\n').encode()
        (root/(key+'.json')).write_bytes(body)
        hashes[key] = sha256(body).hexdigest()
    (root/'index.json').write_text(json.dumps(hashes,indent=2)+'\n')
    return hashes


def verify(root, expected):
    return (json.loads((root/'index.json').read_text()) == expected and
            all(sha256((root/(k+'.json')).read_bytes()).hexdigest()==v for k,v in expected.items()))
