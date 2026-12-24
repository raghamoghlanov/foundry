"""Start an agent CLI on one stage and keep its transcript."""
import json
import subprocess
import tomllib
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from core.config import ROOT
from core.errors import FoundryError
from core.projects import Project
from core.tickets import Ticket

TIMEOUT_EXIT_CODE = 124
NO_VALUE = "none"  # what a placeholder says when the task has nothing for it


class AgentRole(StrEnum):
    """Who an agent is. foundry.toml [roles] picks the CLI for each one."""
    # Writes the code of a ticket (stage 05).
    IMPLEMENT = "implement"
    # Reviews the code of a ticket (stage 06).
    REVIEW = "review"
    # Redraws the code map when a feature is done (stage 07).
    MAP = "map"


class AgentMode(StrEnum):
    """What an agent is asked to do in this run. The stage contracts name these modes."""
    # First attempt at a ticket.
    IMPLEMENT = "implement"
    # Another attempt, after failed repo checks or an attempt without commits; the evidence file says which.
    RETRY = "retry"
    # Fix what a failed review found; the evidence file is that review.
    FIX = "fix"
    # Review the ticket branch and write a verdict.
    REVIEW = "review"
    # Draw the code map.
    MAP = "map"


STAGE_BY_ROLE = {
    AgentRole.IMPLEMENT: "05_implement",
    AgentRole.REVIEW: "06_code_review",
    AgentRole.MAP: "07_map_code",
}


@dataclass
class AgentTask:
    """One agent run: who runs, on which ticket (none for the code map), and the files it reads or writes."""
    role: AgentRole
    mode: AgentMode
    ticket: Ticket | None = None
    evidence: Path | None = None
    review_file: Path | None = None
    map_file: Path | None = None


def _decode_output(output: bytes | str | None) -> str:
    """A timed-out process hands over raw bytes on macOS and Linux, even when text was asked for."""
    if output is None:
        return ""
    if isinstance(output, bytes):
        return output.decode("utf-8", errors="replace")
    return output


class AgentLauncher:
    def __init__(self, config: dict, project: Project, feature: str):
        self.config = config
        self.project = project
        self.feature = feature
        self.timeout_minutes = config["caps"]["agent_timeout_min"]

    def cli_name(self, role: AgentRole) -> str:
        return self.config["roles"][role]

    def run(self, task: AgentTask, transcript: Path) -> str:
        """Run the agent to its end, write the transcript and return what it printed."""
        prompt = self._build_prompt(task)
        command = self._build_command(task.role, prompt)
        try:
            exit_code, output = self._execute(command)
        except FileNotFoundError:
            raise FoundryError(f"agent CLI not found: {command[0]} "
                               f"(roles.{task.role} = {self.cli_name(task.role)} in foundry.toml)")
        transcript.write_text(f"$ {command[0]} (exit {exit_code})\n\n{prompt}\n---\n{output}", encoding="utf-8")
        return output

    def _execute(self, command: list[str]) -> tuple[int, str]:
        try:
            result = subprocess.run(command, cwd=self.project.repo, text=True, capture_output=True,
                                    timeout=float(self.timeout_minutes) * 60)
        except subprocess.TimeoutExpired as timeout:
            partial_output = _decode_output(timeout.stdout) + _decode_output(timeout.stderr)
            return TIMEOUT_EXIT_CODE, f"{partial_output}\n[timed out after {self.timeout_minutes} min]"
        return result.returncode, result.stdout + result.stderr

    def _build_prompt(self, task: AgentTask) -> str:
        stage = STAGE_BY_ROLE[task.role]
        ticket = task.ticket
        placeholders = {
            "foundry": ROOT,
            "repo": self.project.repo,
            "slug": self.project.slug,
            "feature": self.feature,
            "ticket": ticket.path if ticket else NO_VALUE,
            "ticket_id": ticket.id if ticket else NO_VALUE,
            "branch": ticket.branch if ticket else NO_VALUE,
            "evidence": task.evidence or NO_VALUE,
            "review_out": task.review_file or NO_VALUE,
            "map_out": task.map_file or NO_VALUE,
        }
        placeholder_lines = "\n".join(f"- {{{name}}} = {value}" for name, value in placeholders.items())
        return (f"You are running Foundry stage {stage} headless, mode `{task.mode}`. "
                f"Read {ROOT}/stages/{stage}/CONTEXT.md and follow it exactly. "
                f"Placeholders in it have these values:\n{placeholder_lines}\n- mode = {task.mode}\n")

    def _build_command(self, role: AgentRole, prompt: str) -> list[str]:
        """Fill the command template foundry.toml gives for this role's CLI."""
        cli = self.config["cli"][self.cli_name(role)]
        command = []
        for part in cli["cmd"]:
            if part == "{prompt}":
                command.append(prompt)
            elif part == "{allowlist}":
                command.extend(cli.get("tools", []) + self._allow_rules(cli))
            elif part == "{allow_settings}":
                command.append(json.dumps({"permissions": {"allow": self._allow_rules(cli)}}))
            else:
                command.append(part.replace("{repo}", str(self.project.repo)).replace("{foundry}", str(ROOT)))
        return command

    def _allow_rules(self, cli: dict) -> list[str]:
        """Every allowed command, spelled the way this CLI's allow_rule says."""
        allowed_commands = self.config.get("allow", {}).get("commands", []) + self._stack_commands()
        return [cli["allow_rule"].format(command=command) for command in allowed_commands]

    def _stack_commands(self) -> list[str]:
        """The extra commands the project's stack allows, if it has an allowlist."""
        stack = self.project.fields.get("stack")
        allowlist = ROOT / "_shared" / "stacks" / str(stack) / "allowlist.toml"
        if not stack or not allowlist.exists():
            return []
        return tomllib.loads(allowlist.read_text(encoding="utf-8")).get("commands", [])
