"""Ephemeral cache only for auxiliary deterministic checks."""
from copy import deepcopy
from time import monotonic
from .plans import digest

REQUIRED={'project','tree','untracked','config','tool','platform','policy','env','suite','dependencies'}


class Auxiliary:
    def __init__(self,ttl=60,clock=monotonic):
        self.rows={}
        self.ttl=ttl
        self.clock=clock

    def evaluate(self, inputs, run, *, kind='mandatory'):
        if (kind!='auxiliary' or set(inputs)!=REQUIRED or
                not all(isinstance(x,str) and x for x in inputs.values())):
            return run(), 'bypass'
        key=digest(inputs)
        cached=self.rows.get(key)
        if cached:
            expires,proof,value=cached
            if expires>self.clock() and proof==digest(value):
                return deepcopy(value),'hit'
        value=run()
        if value.get('passed') is True and value.get('complete') is True:
            self.rows[key]=(self.clock()+self.ttl,digest(value),deepcopy(value))
        return value,'miss'
