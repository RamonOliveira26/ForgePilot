"""Private worktree ledger. Operates offline and never runs repository configuration."""
import json
import os
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

Data = dict[str, Any]


def utc() -> str:
    return datetime.now(UTC).isoformat()


def read(path: Path) -> Data:
    result = json.loads(path.read_text(encoding="utf8"))
    if not isinstance(result, dict):
        raise TypeError("invalid ledger")
    return result


def atomic(path: Path, data: Data) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf8") as f:
        json.dump(data, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    temp = Path(f.name)
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


@contextmanager
def lock(home: Path) -> Iterator[None]:
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (home / "lock").open("a+b") as handle:
        handle.seek(0)
        if sys.platform == "win32":
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def record(home: Path, key: str, value: Data) -> None:
    if not key.isascii() or not key.replace("-", "").isalnum():
        raise ValueError("invalid key")
    with lock(home):
        path = home / (key + ".json")
        if path.exists() and read(path) != value:
            raise ValueError("conflicting receipt")
        atomic(path, value)
