"""A throwaway Foundry (copied from this one) plus a product repo with tickets, for each test."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REAL_FOUNDRY = Path(__file__).resolve().parents[2]
FAKE_AGENT = Path(__file__).resolve().parent / "fake_agent.py"
COPIED_FOLDERS = ("stages", "_templates", "_shared", "ops")

TICKET_TEXT = """---
id: "{ticket_id}"
title: Ticket {ticket_id}
status: ready-for-agent
blocked_by: {blocked_by}
---
# {ticket_id}: Ticket {ticket_id}

**What to build:** something.

- [ ] it works
"""

COMMANDS_TEXT = """---
install: "true"
check: test ! -f BROKEN
build: "true"
---
# Commands
"""


class World:
    def __init__(self, root: Path):
        self.root = root
        self.repo = root.parent / "repos" / "demo"
        self.agent_log = root / "agent-calls.jsonl"
        self.environment = {
            **os.environ,
            "FOUNDRY_ROOT": str(root),
            "FAKE_LOG": str(self.agent_log),
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.invalid",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.invalid",
        }

    def run_tool(self, name: str, *arguments: str, mode: str = "good", check: bool = True):
        result = subprocess.run([sys.executable, str(self.root / "_tools" / f"{name}.py"), *arguments],
                                cwd=self.root, env={**self.environment, "FAKE_MODE": mode},
                                text=True, capture_output=True)
        if check and result.returncode != 0:
            raise AssertionError(f"{name} failed:\n{result.stdout}\n{result.stderr}")
        return result

    def git(self, *arguments: str) -> str:
        return subprocess.run(["git", *arguments], cwd=self.repo, env=self.environment, text=True,
                              capture_output=True, check=True).stdout.strip()

    def add_ticket(self, ticket_id: str, slug: str, blocked_by=()) -> None:
        tickets_folder = self.repo / "features" / "mvp" / "tickets"
        tickets_folder.mkdir(parents=True, exist_ok=True)
        (tickets_folder / f"{ticket_id}-{slug}.md").write_text(
            TICKET_TEXT.format(ticket_id=ticket_id, blocked_by=json.dumps(list(blocked_by))))

    def status_of(self, path: str) -> str:
        frontmatter = (self.repo / path).read_text().split("---")[1]
        return yaml.safe_load(frontmatter)["status"]

    def agent_calls(self) -> list[str]:
        """The mode of every agent run so far, in order."""
        if not self.agent_log.exists():
            return []
        return [json.loads(line)["mode"] for line in self.agent_log.read_text().splitlines()]


@pytest.fixture
def world(tmp_path):
    root = tmp_path / "foundry"
    copy_foundry(root)
    write_config(root, repos_root=tmp_path / "repos")
    world = World(root)
    world.run_tool("new_project", "demo", "--name", "Demo")
    world.run_tool("create_repo", "demo", "--no-remote")
    world.run_tool("new_feature", "demo", "mvp")
    (world.repo / "docs" / "agents" / "commands.md").write_text(COMMANDS_TEXT)
    world.git("add", "-A")
    world.git("commit", "-qm", "commands")
    return world


def copy_foundry(root: Path) -> None:
    for folder in COPIED_FOLDERS:
        shutil.copytree(REAL_FOUNDRY / folder, root / folder)
    shutil.copytree(REAL_FOUNDRY / "_tools", root / "_tools", ignore=shutil.ignore_patterns("tests", "__pycache__"))
    (root / "projects").mkdir()


def write_config(root: Path, repos_root: Path) -> None:
    (root / "_shared" / "foundry.toml").write_text(f'''
repos_root = "{repos_root}"
github_owner = ""
[roles]
implement = "fake"
review = "fake"
map = "fake"
[caps]
implement_attempts = 3
review_fix_rounds = 2
agent_timeout_min = 1
[code_map]
max_rows = 2
[allow]
commands = []
[cli.fake]
cmd = ["{sys.executable}", "{FAKE_AGENT}", "{{prompt}}"]
[notify]
channels = []
''')
