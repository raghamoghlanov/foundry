"""The 05/06 loop: implement and review every ready ticket of one feature, unattended.

    uv run _tools/run_tickets.py <slug> <feature> [--ticket NN]

For each unblocked `ready-for-agent` ticket, lowest id first:
  in-progress → branch NN-slug → fresh agent runs stage 05 → runner runs install/check/build
  (up to implement_attempts) → in-review → fresh agent runs stage 06 → pass merges with --no-ff,
  fail goes back to 05 in fix mode (up to review_fix_rounds) → done, or ready-for-human with
  a ## Blocked section and a notification.
Only this runner changes ticket status, merges and pushes during the loop. One loop at a time
across all projects (.run/lock). Agent transcripts go to .run/logs/<slug>/<feature>/.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import tomllib
from pathlib import Path

from foundry_lib import (LOCK, ROOT, FoundryError, Ticket, commands, commit_all, config, feature_dir, frontier,
                         git, lock_holder, main_guard, now, project, push, read_md, run, set_fields, tickets)
from notify import notify

STAGES = {"implement": "05_implement", "review": "06_code_review"}


def tail(text: str, n: int) -> str:
    return "\n".join(text.strip().splitlines()[-n:])


class Runner:
    def __init__(self, slug: str, feature: str):
        self.cfg = config()
        self.p = project(slug)
        self.repo = self.p.repo
        self.feature = feature
        self.fdir = feature_dir(self.p, feature)
        self.cmds = commands(self.repo)
        self.caps = self.cfg["caps"]
        self.logs = ROOT / ".run" / "logs" / slug / feature
        self.logs.mkdir(parents=True, exist_ok=True)

    # --- plumbing -------------------------------------------------------------

    def say(self, msg: str) -> None:
        print(f"[{now()}] {msg}", flush=True)

    def allowlist(self) -> list[str]:
        cmds = list(self.cfg.get("allow", {}).get("commands", []))
        stack = self.p.front.get("stack")
        extra = ROOT / "_shared" / "stacks" / str(stack) / "allowlist.toml"
        if stack and extra.exists():
            cmds += tomllib.loads(extra.read_text(encoding="utf-8")).get("commands", [])
        return cmds

    def branch_now(self) -> str:
        return git(self.repo, "rev-parse", "--abbrev-ref", "HEAD")

    def save_leftovers(self, t: Ticket) -> None:
        if git(self.repo, "status", "--porcelain"):
            commit_all(self.repo, f"{t.id}: uncommitted changes left by the agent")

    def on_main(self, t: Ticket, change, message: str) -> None:
        """Make a status change on main (committed, pushed), then return to the branch we were on."""
        back = self.branch_now()
        if back != "main":
            self.save_leftovers(t)
            git(self.repo, "checkout", "-q", "main")
        change()
        commit_all(self.repo, message)
        push(self.repo)
        if back != "main":
            git(self.repo, "checkout", "-q", back)

    def log_line(self, t: Ticket, outcome: str, detail: str) -> None:
        log = self.fdir / "run-log.md"
        with log.open("a", encoding="utf-8") as f:
            f.write(f"| {now()} | {t.id} {t.title} | {outcome} | {detail.replace('|', '/')} |\n")

    # --- agents and checks ----------------------------------------------------

    def agent(self, role: str, t: Ticket, mode: str, tag: str, evidence: Path | None = None,
              review_out: Path | None = None) -> str:
        cli = self.cfg["roles"][role]
        spec = self.cfg["cli"][cli]
        values = {
            "foundry": str(ROOT), "repo": str(self.repo), "slug": self.p.slug, "feature": self.feature,
            "ticket": str(t.path), "ticket_id": t.id, "branch": t.slug,
            "evidence": str(evidence) if evidence else "none",
            "review_out": str(review_out) if review_out else "none",
        }
        prompt = (f"You are running Foundry stage {STAGES[role]} headless, mode `{mode}`. "
                  f"Read {ROOT}/stages/{STAGES[role]}/CONTEXT.md and follow it exactly. "
                  "Placeholders in it have these values:\n"
                  + "\n".join(f"- {{{k}}} = {v}" for k, v in values.items()) + f"\n- mode = {mode}\n")
        args: list[str] = []
        for part in spec["cmd"]:
            if part == "{prompt}":
                args.append(prompt)
            elif part == "{allowlist}":
                args += list(spec.get("tools", [])) + [f"Bash({c}:*)" for c in self.allowlist()]
            else:
                args.append(part.replace("{repo}", str(self.repo)).replace("{foundry}", str(ROOT)))
        logfile = self.logs / f"{t.id}-{tag}.log"
        self.say(f"ticket {t.id}: {role} ({cli}, {mode})")
        try:
            res = subprocess.run(args, cwd=self.repo, text=True, capture_output=True,
                                 timeout=float(self.caps["agent_timeout_min"]) * 60)
            out = res.stdout + res.stderr
            code = res.returncode
        except subprocess.TimeoutExpired as e:
            out = f"{e.stdout or ''}{e.stderr or ''}\n[timed out after {self.caps['agent_timeout_min']} min]"
            code = 124
        except FileNotFoundError:
            raise FoundryError(f"agent CLI not found: {args[0]} (roles.{role} = {cli} in foundry.toml)")
        logfile.write_text(f"$ {args[0]} (exit {code})\n\n{prompt}\n---\n{out}", encoding="utf-8")
        return out

    def checks(self, t: Ticket, tag: str) -> Path | None:
        """Run install, check, build on the current branch. None when green, else the evidence file."""
        for key in ("install", "check", "build"):
            res = run(self.cmds[key], cwd=self.repo, check=False, shell=True)
            if res.returncode != 0:
                evidence = self.logs / f"{t.id}-{tag}-{key}.txt"
                evidence.write_text(f"`{self.cmds[key]}` exited {res.returncode}\n\n{tail(res.stdout + res.stderr, 200)}\n",
                                    encoding="utf-8")
                self.say(f"ticket {t.id}: {key} failed")
                return evidence
        return None

    def made_commits(self, t: Ticket) -> bool:
        return int(git(self.repo, "rev-list", "--count", f"main..{t.slug}")) > 0

    # --- one ticket -----------------------------------------------------------

    def process(self, t: Ticket) -> bool:
        """Run one ticket to done or ready-for-human. Returns True when done."""
        self.on_main(t, lambda: set_fields(t.path, status="in-progress"), f"{self.feature}: ticket {t.id} in-progress")
        exists = git(self.repo, "branch", "--list", t.slug)
        git(self.repo, "checkout", "-q", *([t.slug] if exists else ["-b", t.slug, "main"]))

        evidence, mode, last_out = None, "implement", ""
        for attempt in range(1, int(self.caps["implement_attempts"]) + 1):
            last_out = self.agent("implement", t, mode, f"implement-{attempt}", evidence=evidence)
            self.guard_branch(t)
            self.save_leftovers(t)
            if not self.made_commits(t):
                evidence = self.logs / f"{t.id}-implement-{attempt}-nocommits.txt"
                evidence.write_text("The agent made no commits on the ticket branch. Its last words:\n\n"
                                    + tail(last_out, 40) + "\n", encoding="utf-8")
            else:
                evidence = self.checks(t, f"attempt-{attempt}")
            if evidence is None:
                break
            mode = "retry"
        else:
            return self.block(t, f"`check`/`build` still failing after {self.caps['implement_attempts']} attempts",
                              evidence, last_out)

        self.on_main(t, lambda: set_fields(t.path, status="in-review"), f"{self.feature}: ticket {t.id} in-review")
        rounds = int(self.caps["review_fix_rounds"])
        for rnd in range(rounds + 1):
            review_out = self.logs / f"{t.id}-review-{rnd}.md"
            review_out.unlink(missing_ok=True)
            last_out = self.agent("review", t, "review", f"review-{rnd}", review_out=review_out)
            self.guard_branch(t)
            self.save_leftovers(t)
            verdict = self.verdict(review_out)
            if verdict == "pass":
                return self.finish(t, review_out)
            if rnd == rounds:
                return self.block(t, f"review failed after {rounds} fix rounds: {verdict}", review_out, last_out)
            last_out = self.agent("implement", t, "fix", f"fix-{rnd + 1}", evidence=review_out)
            self.guard_branch(t)
            self.save_leftovers(t)
            red = self.checks(t, f"fix-{rnd + 1}")
            if red is not None:
                return self.block(t, "`check`/`build` failed after fixing review findings", red, last_out)
        return False  # unreachable

    def verdict(self, review_out: Path) -> str:
        if not review_out.exists() or not review_out.read_text(encoding="utf-8").strip():
            return "fail: the reviewer wrote no verdict"
        first = review_out.read_text(encoding="utf-8").strip().splitlines()[0].strip()
        return first if first == "pass" or first.startswith("fail") else f"fail: unreadable verdict {first!r}"

    def guard_branch(self, t: Ticket) -> None:
        if self.branch_now() != t.slug:
            git(self.repo, "checkout", "-q", t.slug)

    def finish(self, t: Ticket, review_out: Path) -> bool:
        git(self.repo, "checkout", "-q", "main")
        git(self.repo, "merge", "--no-ff", "-q", "-m", f"{t.id}: {t.title}", t.slug)
        shutil.copyfile(review_out, t.review_path)
        set_fields(t.path, status="done")
        self.log_line(t, "done", "merged; review passed")
        commit_all(self.repo, f"{self.feature}: ticket {t.id} done")
        push(self.repo)
        git(self.repo, "branch", "-q", "-d", t.slug)
        self.say(f"ticket {t.id}: done")
        return True

    def block(self, t: Ticket, why: str, evidence: Path | None, last_out: str) -> bool:
        self.save_leftovers(t)
        git(self.repo, "checkout", "-q", "main")
        if evidence and evidence.suffix == ".md" and evidence.name.startswith(f"{t.id}-review"):
            shutil.copyfile(evidence, t.review_path)
        where = f"`{evidence.relative_to(ROOT)}` in Foundry" if evidence else "none"
        quote = "\n".join("> " + line for line in tail(last_out, 15).splitlines()) or "> (no output)"
        with t.path.open("a", encoding="utf-8") as f:
            f.write(f"\n## Blocked\n\n{now()}: {why}\n\n- Evidence: {where}\n- Branch: `{t.slug}` (kept)\n"
                    f"- Agent's last words:\n\n{quote}\n")
        set_fields(t.path, status="ready-for-human")
        self.log_line(t, "ready-for-human", why)
        commit_all(self.repo, f"{self.feature}: ticket {t.id} ready-for-human")
        push(self.repo)
        self.say(f"ticket {t.id}: ready-for-human ({why})")
        notify(f"Foundry: {self.p.slug} needs you", f"Ticket {t.id} {t.title}: {why}")
        return False

    # --- the loop -------------------------------------------------------------

    def loop(self, only: str | None) -> None:
        if self.branch_now() != "main" or git(self.repo, "status", "--porcelain"):
            raise FoundryError(f"{self.repo} must be on a clean main before the loop starts")
        if git(self.repo, "remote"):
            git(self.repo, "pull", "-q", "--ff-only")
        done_now, blocked_now = 0, 0
        while True:
            ready = frontier(tickets(self.fdir))
            if only:
                ready = [t for t in ready if t.id == only.zfill(2)]
            if not ready:
                break
            if self.process(ready[0]):
                done_now += 1
            else:
                blocked_now += 1
            if only:
                break
        self.wrap_up(done_now, blocked_now)

    def wrap_up(self, done_now: int, blocked_now: int) -> None:
        ts = tickets(self.fdir)
        left = [t for t in ts if t.status != "done"]
        if ts and not left:
            red = self.checks(Ticket("all", "main", "", [], self.fdir / "feature.md"), "final")
            if red is None:
                set_fields(self.fdir / "feature.md", status="done")
                commit_all(self.repo, f"{self.feature}: done")
                push(self.repo)
                notify(f"Foundry: {self.p.slug}/{self.feature} done", f"All {len(ts)} tickets merged; check and build green.")
                self.say("feature done")
                return
            notify(f"Foundry: {self.p.slug} needs you", f"All tickets merged but main is red: see {red.name}")
            self.say(f"all tickets merged but main is red: {red}")
            return
        waiting = sum(t.status == "ready-for-human" for t in ts)
        self.say(f"loop stopped: {done_now} done this run, {blocked_now} blocked, {waiting} waiting for you, "
                 f"{len(left) - waiting} not ready")
        if done_now and not blocked_now:
            notify(f"Foundry: {self.p.slug}/{self.feature}", f"{done_now} tickets merged; nothing else is ready.")


def acquire(slug: str, feature: str) -> None:
    holder = lock_holder()
    if holder:
        raise FoundryError(f"a loop is already running: {holder['project']}/{holder['feature']} (pid {holder['pid']})")
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    LOCK.write_text(json.dumps({"pid": os.getpid(), "project": slug, "feature": feature, "started": now()}))


def release() -> None:
    try:
        if json.loads(LOCK.read_text()).get("pid") == os.getpid():
            LOCK.unlink()
    except (OSError, ValueError):
        pass


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    ap.add_argument("feature")
    ap.add_argument("--ticket", help="run only this ticket id")
    a = ap.parse_args()
    runner = Runner(a.slug, a.feature)
    status = read_md(runner.fdir / "feature.md")[0].get("status")
    if status != "building":
        raise FoundryError(f"feature {a.feature} is {status!r}, not 'building': finish stage 04 first")
    acquire(a.slug, a.feature)
    try:
        runner.loop(a.ticket)
    finally:
        release()


if __name__ == "__main__":
    main_guard(main)
