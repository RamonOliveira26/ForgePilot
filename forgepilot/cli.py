import argparse
import importlib
import json


def main():
    p = argparse.ArgumentParser(prog="forgepilot")
    p.add_argument("command", choices=COMMANDS)
    args, rest = p.parse_known_args()
    if args.command == "serve":
        import uvicorn
        uvicorn.run("forgepilot.app:create_app", factory=True, host="127.0.0.1", port=8071)
        return
    mod = importlib.import_module("forgepilot." + COMMANDS[args.command])
    print(json.dumps(mod.cli([args.command, *rest]), ensure_ascii=False, indent=2))


COMMANDS = {"serve": "app"}
COMMANDS["tokens"] = "tokens"

if __name__ == "__main__":
    main()
