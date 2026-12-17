"""A throwaway Foundry (copied from this one) plus a product repo with tickets, for each test."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REAL = Path(__file__).resolve().parents[2]
FAKE = Path(__file__).resolve().parent / "fake_agent.py"


class World:
    def __init__(self, root: Path):
        self.root = root
        self.repo = root.parent / "repos" / "demo"
        self.log = root / "agent-calls.jsonl"
        self.env = {**os.environ, "FOUNDRY_ROOT": str(root), "FAKE_LOG": str(self.log),
                    "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
                    "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.invalid"}

    def tool(self, name: str, *args: str, mode: str = "good", check: bool = True):
        res = subprocess.run([sys.executable, str(self.root / "_tools" / f"{name}.py"), *args],
                             cwd=self.root, env={**self.env, "FAKE_MODE": mode}, text=True, capture_output=True)
        if check and res.returncode != 0:
            raise AssertionError(f"{name} failed:\n{res.stdout}\n{res.stderr}")
        return res

    def git(self, *args: str) -> str:
        return subprocess.run(["git", *args], cwd=self.repo, env=self.env, text=True,
                              capture_output=True, check=True).stdout.strip()

    def ticket(self, tid: str, slug: str, blocked_by=()):
        d = self.repo / "features" / "mvp" / "tickets"
        d.mkdir(parents=True, exist_ok=True)
        blocked = "[" + ", ".join(f'"{b}"' for b in blocked_by) + "]"
        (d / f"{tid}-{slug}.md").write_text(
            f'---\nid: "{tid}"\ntitle: Ticket {tid}\nstatus: ready-for-agent\nblocked_by: {blocked}\n---\n'
            f"# {tid}: Ticket {tid}\n\n**What to build:** something.\n\n- [ ] it works\n")

    def status_of(self, path: str) -> str:
        import yaml
        text = (self.repo / path).read_text()
        return yaml.safe_load(text.split("---")[1])["status"]

    def calls(self) -> list[str]:
        import json
        if not self.log.exists():
            return []
        return [json.loads(l)["mode"] for l in self.log.read_text().splitlines()]


@pytest.fixture
def world(tmp_path):
    root = tmp_path / "foundry"
    for part in ("stages", "_templates", "_shared", "ops"):
        shutil.copytree(REAL / part, root / part)
    shutil.copytree(REAL / "_tools", root / "_tools", ignore=shutil.ignore_patterns("tests", "__pycache__"))
    (root / "projects").mkdir()
    (root / "_shared" / "foundry.toml").write_text(f'''
repos_root = "{tmp_path / 'repos'}"
github_owner = ""
[roles]
implement = "fake"
review = "fake"
[caps]
implement_attempts = 3
review_fix_rounds = 2
agent_timeout_min = 1
[allow]
commands = []
[cli.fake]
cmd = ["{sys.executable}", "{FAKE}", "{{prompt}}"]
[notify]
channels = []
''')
    w = World(root)
    w.tool("new_project", "demo", "--name", "Demo")
    w.tool("create_repo", "demo", "--no-remote")
    w.tool("new_feature", "demo", "mvp")
    cmds = w.repo / "docs" / "agents" / "commands.md"
    cmds.write_text("---\ninstall: \"true\"\ncheck: test ! -f BROKEN\nbuild: \"true\"\n---\n# Commands\n")
    w.git("add", "-A")
    w.git("commit", "-qm", "commands")
    return w
