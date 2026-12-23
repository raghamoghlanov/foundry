"""The locks that allow one ticket loop at a time in each project. Loops in different projects run in parallel."""
import json
import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from core.clock import now
from core.config import ROOT
from core.errors import FoundryError

LOCKS_FOLDER = ROOT / ".run" / "locks"


def list_lock_holders() -> list[dict]:
    """The live loops, one per project at most, in project order."""
    holders = [_read_holder(lock_file) for lock_file in sorted(LOCKS_FOLDER.glob("*.json"))]
    return [holder for holder in holders if holder]


@contextmanager
def hold_run_lock(project_slug: str, feature: str) -> Iterator[None]:
    """Hold the project's lock for the length of a `with` block."""
    lock_file = LOCKS_FOLDER / f"{project_slug}.json"
    _acquire(lock_file, project_slug, feature)
    try:
        yield
    finally:
        _release(lock_file)


def _read_holder(lock_file: Path) -> dict | None:
    """The live loop holding this lock, or None. A lock left by a dead process is ignored."""
    try:
        holder = json.loads(lock_file.read_text())
        os.kill(int(holder["pid"]), 0)  # signal 0 only tests that the process exists
    except (ValueError, KeyError, OSError):
        return None
    return holder


def _acquire(lock_file: Path, project_slug: str, feature: str) -> None:
    holder = _read_holder(lock_file)
    if holder:
        raise FoundryError(f"a ticket loop is already running in this project: "
                           f"{holder['project']}/{holder['feature']} (pid {holder['pid']})")
    lock_file.parent.mkdir(parents=True, exist_ok=True)
    lock_file.write_text(json.dumps(
        {"pid": os.getpid(), "project": project_slug, "feature": feature, "started": now()}))


def _release(lock_file: Path) -> None:
    try:
        if json.loads(lock_file.read_text()).get("pid") == os.getpid():
            lock_file.unlink()
    except (OSError, ValueError):
        pass
