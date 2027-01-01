import argparse
import importlib
import json


def main():
    p = argparse.ArgumentParser(prog="forgepilot")
    p.add_argument("command", choices=COMMANDS)
    args, rest = p.parse_known_args()
    if args.command == "demo" and not rest:
        rest=["quickstart","--approve-demo"]
    if args.command == "serve":
        import uvicorn
        from .app import create_app
        import sys
        app = create_app()
        if sys.stdout.isatty():
            print("Local pairing (60 s):", app.state.sessions.issue("owner","local","pair",(),60))
        uvicorn.run(app, host="127.0.0.1", port=8071, access_log=False)
        return
    mod = importlib.import_module("forgepilot." + COMMANDS[args.command])
    print(json.dumps(mod.cli([args.command, *rest]), ensure_ascii=False, indent=2))


COMMANDS = {"serve": "app"}
COMMANDS["bridge"] = "bridge"
COMMANDS["demo"] = "demo"
COMMANDS["run"] = "recovery"
COMMANDS["memory"] = "memory"
COMMANDS["context"] = "context"
COMMANDS["plan"] = "plans"
COMMANDS["project"] = "projects"
COMMANDS["tokens"] = "tokens"

if __name__ == "__main__":
    main()
