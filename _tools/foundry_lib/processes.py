"""Run other programs and read what they print."""
import subprocess
from pathlib import Path

from foundry_lib.errors import FoundryError


def run(command: list[str] | str, cwd: Path, check: bool = True,
        shell: bool = False) -> subprocess.CompletedProcess:
    """Run a command and capture its output. With check, a failing command raises FoundryError."""
    result = subprocess.run(command, cwd=cwd, text=True, capture_output=True, shell=shell)
    if check and result.returncode != 0:
        shown_command = command if isinstance(command, str) else " ".join(command)
        raise FoundryError(f"`{shown_command}` failed in {cwd}:\n{result.stdout}{result.stderr}".rstrip())
    return result


def last_lines(text: str, line_count: int) -> str:
    return "\n".join(text.strip().splitlines()[-line_count:])
