"""Confirm scaffolding added its files, run install, check and build, and record the verdict (stage 02's check).

    uv run _tools/check_repo.py <slug>

Writes .run/logs/<slug>/check.md: line 1 is `pass` or `fail: <why>`. Exit code 0 on pass, 1 on fail.
"""
from pathlib import Path

from foundry_lib.clock import now
from foundry_lib.command_line import create_parser, run_tool
from foundry_lib.processes import last_lines
from foundry_lib.projects import Project, load_project
from foundry_lib.repo_checks import CheckResult, load_check_commands, run_checks
from foundry_lib.verdicts import Verdict

SHOWN_OUTPUT_LINES = 60
# Listed in every product repo's AGENTS.md as added in stage 02.
SCAFFOLDED_FILES = ("docs/agents/commands.md", "CODING_STANDARDS.md")


def find_missing_files(repo: Path) -> list[str]:
    return [file for file in SCAFFOLDED_FILES if not (repo / file).is_file()]


def decide_verdict(results: list[CheckResult]) -> str:
    last_result = results[-1]  # the checks stop at the first failure, so only the last one can fail
    if last_result.passed:
        return Verdict.PASS
    return f"{Verdict.FAIL}: `{last_result.command}` exited {last_result.exit_code}"


def describe_result(result: CheckResult) -> str:
    outcome = "ok" if result.passed else f"exit {result.exit_code}"
    output = last_lines(result.output, SHOWN_OUTPUT_LINES)
    return f"## {result.step}: `{result.command}` → {outcome}\n\n```\n{output}\n```"


def write_report(project: Project, verdict: str, results: list[CheckResult]) -> None:
    sections = "\n\n".join(describe_result(result) for result in results)
    report = (f"{verdict}\n# Scaffold check: {project.slug}\n\n"
              f"Run {now()} in `{project.repo}`.\n\n{sections}\n")
    project.logs.mkdir(parents=True, exist_ok=True)
    (project.logs / "check.md").write_text(report, encoding="utf-8")


def main() -> int:
    parser = create_parser(__doc__)
    parser.add_argument("slug")
    arguments = parser.parse_args()

    project = load_project(arguments.slug)
    missing_files = find_missing_files(project.repo)
    if missing_files:
        results = []
        verdict = f"{Verdict.FAIL}: missing {', '.join(missing_files)}"
    else:
        results = list(run_checks(project.repo, load_check_commands(project.repo)))
        verdict = decide_verdict(results)
    write_report(project, verdict, results)
    print(verdict)
    return 0 if verdict == Verdict.PASS else 1


if __name__ == "__main__":
    run_tool(main)
