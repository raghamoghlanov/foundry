"""A stand-in agent CLI for tests. Behaviour comes from FAKE_MODE; every call is logged to FAKE_LOG."""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

PLACEHOLDER_LINE = re.compile(r"^- \{?(\w+)\}? = (.*)$", re.MULTILINE)


class FakeAgent:
    def __init__(self, prompt: str, behaviour: str):
        placeholders = dict(PLACEHOLDER_LINE.findall(prompt))
        self.mode = placeholders["mode"]
        self.repo = Path(placeholders["repo"])
        self.ticket_id = placeholders["ticket_id"]
        self.review_file = Path(placeholders["review_out"])
        self.behaviour = behaviour
        self.fix_path = f"src/{self.ticket_id}.fixed"

    def run(self) -> None:
        actions = {"implement": self.implement, "retry": self.implement, "fix": self.fix, "review": self.review}
        actions[self.mode]()
        print(f"fake agent: {self.mode} {self.ticket_id} done")

    def implement(self) -> None:
        if self.behaviour == "nocommit":
            print("I cannot do this ticket.")
            sys.exit(0)
        self.commit(f"src/{self.ticket_id}.txt", f"{self.mode} {time.time_ns()}\n")
        if self.behaviour == "badcheck" and not (self.repo / "BROKEN").exists():
            self.commit("BROKEN", "x\n")

    def fix(self) -> None:
        self.commit(self.fix_path, "fixed\n")

    def review(self) -> None:
        self.review_file.write_text(f"{self.decide_verdict()}\n# Review: {self.ticket_id}\n")

    def decide_verdict(self) -> str:
        if self.behaviour == "badreview":
            return "fail: always wrong"
        if self.behaviour == "fixable" and not (self.repo / self.fix_path).exists():
            return "fail: needs a fix"
        return "pass"

    def commit(self, path: str, content: str) -> None:
        file = self.repo / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content)
        subprocess.run(["git", "add", "-A"], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", f"{self.ticket_id}: {path}"], cwd=self.repo, check=True)


def log_call(agent: FakeAgent) -> None:
    log_path = os.environ.get("FAKE_LOG")
    if not log_path:
        return
    with open(log_path, "a") as log:
        log.write(json.dumps({"mode": agent.mode, "ticket": agent.ticket_id}) + "\n")


if __name__ == "__main__":
    fake_agent = FakeAgent(prompt=sys.argv[1], behaviour=os.environ.get("FAKE_MODE", "good"))
    log_call(fake_agent)
    fake_agent.run()
