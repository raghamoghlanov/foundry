"""The install, check and build commands a product repo declares in docs/agents/commands.md."""
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from foundry_lib.errors import FoundryError
from foundry_lib.frontmatter import read_markdown
from foundry_lib.processes import run

CHECK_STEPS = ("install", "check", "build")


@dataclass
class CheckResult:
    step: str
    command: str
    exit_code: int
    output: str

    @property
    def passed(self) -> bool:
        return self.exit_code == 0


def load_check_commands(repo: Path) -> dict[str, str]:
    path = repo / "docs" / "agents" / "commands.md"
    if not path.exists():
        raise FoundryError(f"missing {path}")
    fields, _ = read_markdown(path)
    missing_steps = [step for step in CHECK_STEPS if not fields.get(step)]
    if missing_steps:
        raise FoundryError(f"{path} lacks {', '.join(missing_steps)}")
    return {step: str(fields[step]) for step in CHECK_STEPS}


def run_checks(repo: Path, commands: dict[str, str]) -> Iterator[CheckResult]:
    """Run the steps in order and stop after the first one that fails."""
    for step in CHECK_STEPS:
        process = run(commands[step], cwd=repo, check=False, shell=True)
        result = CheckResult(step, commands[step], process.returncode, process.stdout + process.stderr)
        yield result
        if not result.passed:
            return
