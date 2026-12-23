"""The repo checks: the install, check and build commands a product repo declares in docs/agents/commands.md."""
from collections.abc import Iterator
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from foundry_lib.errors import FoundryError
from foundry_lib.frontmatter import read_markdown
from foundry_lib.processes import run


class CheckStep(StrEnum):
    """The commands every product repo declares, in the order they run."""
    # Install the dependencies.
    INSTALL = "install"
    # Check the code: lint, types and tests, whatever the stack uses.
    CHECK = "check"
    # Build the project.
    BUILD = "build"


@dataclass
class CheckResult:
    step: CheckStep
    command: str
    exit_code: int
    output: str

    @property
    def passed(self) -> bool:
        return self.exit_code == 0


def load_check_commands(repo: Path) -> dict[CheckStep, str]:
    path = repo / "docs" / "agents" / "commands.md"
    if not path.exists():
        raise FoundryError(f"missing {path}")
    fields, _ = read_markdown(path)
    missing_steps = [step for step in CheckStep if not fields.get(step)]
    if missing_steps:
        raise FoundryError(f"{path} lacks {', '.join(missing_steps)}")
    return {step: str(fields[step]) for step in CheckStep}


def run_checks(repo: Path, commands: dict[CheckStep, str]) -> Iterator[CheckResult]:
    """Run the steps in order and stop after the first one that fails."""
    for step in CheckStep:
        process = run(commands[step], cwd=repo, check=False, shell=True)
        result = CheckResult(step, commands[step], process.returncode, process.stdout + process.stderr)
        yield result
        if not result.passed:
            return
