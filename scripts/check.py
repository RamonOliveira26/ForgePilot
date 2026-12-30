"""Offline quality gates. Run at repository root."""
import ast
import subprocess
import sys
from pathlib import Path

for folder in ("forgepilot", "scripts", "tests"):
    for file in Path(folder).glob("*.py"):
        text = file.read_text("utf8")
        ast.parse(text, str(file))
        if any(row.rstrip() != row or "\t" in row for row in text.splitlines()):
            raise SystemExit(f"whitespace: {file}")
subprocess.run([sys.executable, "-m", "unittest", "discover"], check=True)
