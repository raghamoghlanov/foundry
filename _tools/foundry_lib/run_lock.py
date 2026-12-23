"""The lock that allows one ticket loop at a time across all projects."""
import json
import os
from collections.abc import Iterator
from contextlib import contextmanager

from foundry_lib.clock import now
from foundry_lib.config import ROOT
from foundry_lib.errors import FoundryError

LOCK_FILE = ROOT / ".run" / "lock"


def read_lock_holder() -> dict | None:
    """The live loop holding the lock, or None. A lock left by a dead process is ignored."""
    try:
        holder = json.loads(LOCK_FILE.read_text())
        os.kill(int(holder["pid"]), 0)  # signal 0 only tests that the process exists
    except (ValueError, KeyError, OSError):
        return None
    return holder


@contextmanager
def hold_run_lock(project_slug: str, feature: str) -> Iterator[None]:
    """Hold the lock for the length of a `with` block."""
    _acquire(project_slug, feature)
    try:
        yield
    finally:
        _release()


def _acquire(project_slug: str, feature: str) -> None:
    holder = read_lock_holder()
    if holder:
        raise FoundryError(f"a ticket loop is already running: {holder['project']}/{holder['feature']} "
                           f"(pid {holder['pid']})")
    LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
    LOCK_FILE.write_text(json.dumps(
        {"pid": os.getpid(), "project": project_slug, "feature": feature, "started": now()}))


def _release() -> None:
    try:
        if json.loads(LOCK_FILE.read_text()).get("pid") == os.getpid():
            LOCK_FILE.unlink()
    except (OSError, ValueError):
        pass
