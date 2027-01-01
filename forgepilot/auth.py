"""Loopback, single-user sessions. Restart invalidates all ephemeral grants."""
import hashlib
import secrets
import time
from dataclasses import dataclass
from fastapi import HTTPException, Request, Response
from starlette.middleware.trustedhost import TrustedHostMiddleware


@dataclass(frozen=True)
class Grant:
    owner: str
    project: str
    audience: str
    scopes: tuple
    expires: float
    created: float
    csrf: str


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


class Sessions:
    def __init__(self, clock=time.monotonic):
        self.clock, self.grants = clock, {}

    def issue(self, owner, project, audience, scopes, ttl=300):
        raw = secrets.token_urlsafe(32)
        now = self.clock()
        self.grants[digest(raw)] = Grant(owner,project,audience,tuple(scopes),
                                          now+ttl,now,secrets.token_urlsafe(24))
        return raw

    def revoke(self, token):
        return self.grants.pop(digest(token),None)

    def require(self, token, project, audience, scope, csrf=None, critical=False):
        g = self.grants.get(digest(token))
        now = self.clock()
        if not g or now>=g.expires or (g.project,g.audience)!=(project,audience) or scope not in g.scopes:
            raise HTTPException(403)
        if critical and (now-g.created>60 or not secrets.compare_digest(csrf or '',g.csrf)):
            raise HTTPException(403)
        return g


def protect(app):
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=['127.0.0.1','localhost'])
    vault = app.state.sessions = Sessions()

    @app.post('/session')
    def exchange(request: Request, response: Response):
        if request.headers.get('origin')!='http://127.0.0.1:8071':
            raise HTTPException(403)
        one = vault.revoke(request.headers.get('x-pairing',''))
        if not one or one.audience!='pair' or vault.clock()>=one.expires:
            raise HTTPException(403)
        token = vault.issue(one.owner,one.project,'panel',('read','write','logout'))
        response.set_cookie('fp',token,httponly=True,samesite='strict',max_age=300)
        return {'csrf':vault.grants[digest(token)].csrf}

    @app.post('/logout')
    def logout(request: Request, response: Response):
        if request.headers.get('origin')!='http://127.0.0.1:8071':
            raise HTTPException(403)
        token = request.cookies.get('fp','')
        vault.require(token,'local','panel','logout',request.headers.get('x-csrf'),True)
        vault.revoke(token)
        response.delete_cookie('fp')
        return {'ok':True}
