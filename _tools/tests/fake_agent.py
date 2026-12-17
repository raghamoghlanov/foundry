"""A stand-in agent CLI for tests. Behaviour comes from FAKE_MODE; every call is logged to FAKE_LOG."""
import json
import os
import pathlib
import re
import subprocess
import sys
import time

prompt = sys.argv[1]
vals = dict(re.findall(r"^- \{?(\w+)\}? = (.*)$", prompt, re.M))
mode, repo, tid = vals["mode"], pathlib.Path(vals["repo"]), vals["ticket_id"]
behaviour = os.environ.get("FAKE_MODE", "good")
if os.environ.get("FAKE_LOG"):
    with open(os.environ["FAKE_LOG"], "a") as f:
        f.write(json.dumps({"mode": mode, "ticket": tid}) + "\n")


def commit(path: str, content: str) -> None:
    p = repo / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-qm", f"{tid}: {path}"], cwd=repo, check=True)


if mode in ("implement", "retry"):
    if behaviour == "nocommit":
        print("I cannot do this ticket.")
        sys.exit(0)
    commit(f"src/{tid}.txt", f"{mode} {time.time_ns()}\n")
    if behaviour == "badcheck" and not (repo / "BROKEN").exists():
        commit("BROKEN", "x\n")
elif mode == "fix":
    commit(f"src/{tid}.fixed", "fixed\n")
elif mode == "review":
    if behaviour == "badreview":
        verdict = "fail: always wrong"
    elif behaviour == "fixable":
        verdict = "pass" if (repo / "src" / f"{tid}.fixed").exists() else "fail: needs a fix"
    else:
        verdict = "pass"
    pathlib.Path(vals["review_out"]).write_text(f"{verdict}\n# Review: {tid}\n")
print(f"fake agent: {mode} {tid} done")
