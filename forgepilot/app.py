import os
from pathlib import Path
from fastapi import FastAPI, Response


def home():
    return Path(os.environ.get("FORGEPILOT_HOME", Path.home()/".forgepilot")).resolve()


def create_app():
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.get("/healthz")
    def health():
        return {"alive": True}

    @app.get("/readyz")
    def ready(response: Response):
        try:
            home().mkdir(mode=0o700, parents=True, exist_ok=True)
            if not os.access(home(), os.W_OK):
                raise PermissionError()
        except OSError:
            response.status_code = 503
            return {"ready": False}
        return {"ready": True}

    from .auth import protect
    protect(app)
    from .panel import mount
    mount(app)
    from . import bridge
    bridge.mount(app)
    from . import actions
    actions.mount(app)
    return app
