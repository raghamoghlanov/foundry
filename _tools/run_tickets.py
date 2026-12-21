"""The 05/06 loop: implement and review every ready ticket of one feature, unattended, then map the code (07).

    uv run _tools/run_tickets.py <slug> <feature> [--ticket NN]

For each unblocked `ready-for-agent` ticket, lowest id first:
  in-progress → branch NN-slug → fresh agent runs stage 05 → runner runs install/check/build
  (up to implement_attempts) → in-review → fresh agent runs stage 06 → pass merges with --no-ff,
  fail goes back to 05 in fix mode (up to review_fix_rounds) → done, or ready-for-human with
  a ## Blocked section and a notification.
When every ticket is done and main is green, a fresh agent runs stage 07, the runner puts its
code map into the repo's AGENTS.md, and the feature is done. A bad map never holds a feature back.
Only this runner changes ticket status, merges and pushes during the loop. One loop at a time
across all projects (.run/lock). Agent transcripts go to .run/logs/<slug>/<feature>/.
"""
import shutil
from pathlib import Path

from foundry_lib.agents import AgentLauncher, AgentMode, AgentRole, AgentTask
from foundry_lib.clock import now
from foundry_lib.code_map import (CodeMapOutcome, extract_code_map, find_code_map_problem, insert_code_map,
                                  list_mapped_paths)
from foundry_lib.command_line import create_parser, run_tool
from foundry_lib.config import ROOT, load_config
from foundry_lib.errors import FoundryError
from foundry_lib.features import FeatureStatus, find_feature_folder, read_feature_status
from foundry_lib.frontmatter import set_fields
from foundry_lib.git import (MAIN_BRANCH, commit_all, current_branch, git, has_remote, has_uncommitted_changes,
                             push)
from foundry_lib.processes import last_lines
from foundry_lib.projects import load_project
from foundry_lib.repo_checks import load_check_commands, run_checks
from foundry_lib.run_lock import hold_run_lock
from foundry_lib.tickets import Ticket, TicketStatus, find_ready_tickets, load_tickets, normalize_ticket_id
from foundry_lib.verdicts import Verdict
from notify import notify

MAP_BRANCH = "foundry-code-map"  # thrown away after stage 07


class TicketBlocked(Exception):
    """The agents could not finish a ticket, so the owner has to look at it."""

    def __init__(self, reason: str, evidence: Path | None, agent_output: str):
        super().__init__(reason)
        self.reason = reason
        self.evidence = evidence
        self.agent_output = agent_output


def say(message: str) -> None:
    print(f"[{now()}] {message}", flush=True)


def read_verdict(review_file: Path) -> str:
    """The first line of a review: `pass` or `fail: <why>`. Anything else counts as a fail."""
    review = review_file.read_text(encoding="utf-8").strip() if review_file.exists() else ""
    if not review:
        return f"{Verdict.FAIL}: the reviewer wrote no verdict"
    first_line = review.splitlines()[0].strip()
    if first_line == Verdict.PASS or first_line.startswith(Verdict.FAIL):
        return first_line
    return f"{Verdict.FAIL}: unreadable verdict {first_line!r}"


def write_blocked_section(ticket: Ticket, blocked: TicketBlocked) -> None:
    evidence = f"`{blocked.evidence.relative_to(ROOT)}` in Foundry" if blocked.evidence else "none"
    quoted_lines = [f"> {line}" for line in last_lines(blocked.agent_output, 15).splitlines()]
    last_words = "\n".join(quoted_lines) or "> (no output)"
    with ticket.path.open("a", encoding="utf-8") as ticket_file:
        ticket_file.write(f"\n## Blocked\n\n{now()}: {blocked.reason}\n\n"
                          f"- Evidence: {evidence}\n"
                          f"- Branch: `{ticket.branch}` (kept)\n"
                          f"- Agent's last words:\n\n{last_words}\n")


class TicketRunner:
    def __init__(self, slug: str, feature: str):
        config = load_config()
        self.project = load_project(slug)
        self.repo = self.project.repo
        self.feature = feature
        self.feature_folder = find_feature_folder(self.project, feature)
        self.check_commands = load_check_commands(self.repo)
        self.max_implement_attempts = int(config["caps"]["implement_attempts"])
        self.max_fix_rounds = int(config["caps"]["review_fix_rounds"])
        self.max_map_rows = int(config["code_map"]["max_rows"])
        self.agents = AgentLauncher(config, self.project, feature)
        self.logs = self.project.logs / feature
        self.logs.mkdir(parents=True, exist_ok=True)

    # --- the loop -------------------------------------------------------------

    def run(self, only_ticket_id: str | None) -> None:
        """Run one ticket if it is ready, or every ready ticket when no id is given."""
        self.prepare_repo()
        if only_ticket_id:
            outcomes = [self.run_ticket(ticket) for ticket in self.find_ready_tickets()
                        if ticket.id == normalize_ticket_id(only_ticket_id)]
        else:
            outcomes = self.run_until_none_ready()
        self.wrap_up(done_count=outcomes.count(True), blocked_count=outcomes.count(False))

    def run_until_none_ready(self) -> list[bool]:
        """Run the first ready ticket, then look again: a finished ticket can make others ready."""
        outcomes = []
        while ready_tickets := self.find_ready_tickets():
            outcomes.append(self.run_ticket(ready_tickets[0]))
        return outcomes

    def find_ready_tickets(self) -> list[Ticket]:
        return find_ready_tickets(load_tickets(self.feature_folder))

    def prepare_repo(self) -> None:
        if current_branch(self.repo) != MAIN_BRANCH or has_uncommitted_changes(self.repo):
            raise FoundryError(f"{self.repo} must be on a clean main before the loop starts")
        if has_remote(self.repo):
            git(self.repo, "pull", "-q", "--ff-only")

    def wrap_up(self, done_count: int, blocked_count: int) -> None:
        tickets = load_tickets(self.feature_folder)
        unfinished_tickets = [ticket for ticket in tickets if ticket.status != TicketStatus.DONE]
        if tickets and not unfinished_tickets:
            self.finish_feature(ticket_count=len(tickets))
            return
        waiting_count = sum(ticket.status == TicketStatus.READY_FOR_HUMAN for ticket in unfinished_tickets)
        say(f"loop stopped: {done_count} done this run, {blocked_count} blocked, {waiting_count} waiting for you, "
            f"{len(unfinished_tickets) - waiting_count} not ready")
        if done_count and not blocked_count:
            notify(f"Foundry: {self.project.slug}/{self.feature}",
                   f"{done_count} tickets merged; nothing else is ready.")

    def finish_feature(self, ticket_count: int) -> None:
        """Mark the feature done if main passes its checks with every ticket merged."""
        failed_check = self.run_checks(subject="all", label="final")
        if failed_check:
            notify(f"Foundry: {self.project.slug} needs you",
                   f"All tickets merged but main is red: see {failed_check.name}")
            say(f"all tickets merged but main is red: {failed_check}")
            return
        map_note = self.update_code_map()
        set_fields(self.feature_folder / "feature.md", status=FeatureStatus.DONE)
        commit_all(self.repo, f"{self.feature}: {FeatureStatus.DONE}")
        push(self.repo)
        notify(f"Foundry: {self.project.slug}/{self.feature} done",
               f"All {ticket_count} tickets merged; check and build green. {map_note}".rstrip())
        say("feature done")

    # --- the code map ---------------------------------------------------------

    def update_code_map(self) -> str:
        """Redraw the code map in AGENTS.md and commit it. Returns what the owner should know, or ""."""
        code_map = self.draw_code_map()
        problem = find_code_map_problem(code_map, self.repo) or self.install_code_map(code_map)
        row_count = len(list_mapped_paths(code_map))
        if problem:
            outcome, detail, note = CodeMapOutcome.NOT_UPDATED, problem, f"Code map not updated: {problem}."
        elif row_count > self.max_map_rows and not (self.repo / "map").is_dir():
            outcome, detail = CodeMapOutcome.UPDATED, f"{row_count} rows, outgrown one table"
            note = f"The code map has {row_count} rows: ask for a full system map (icm-architect)."
        else:
            outcome, detail, note = CodeMapOutcome.UPDATED, f"{row_count} rows", ""
        self.append_run_log("code map", outcome, detail)
        commit_all(self.repo, f"{self.feature}: code map {outcome}")
        say(f"code map: {outcome} ({detail})")
        return note

    def draw_code_map(self) -> str:
        """Run stage 07 on a throwaway branch, so nothing it changes in the repo can reach main."""
        map_file = self.logs / "code-map.md"
        map_file.unlink(missing_ok=True)
        git(self.repo, "checkout", "-q", "-B", MAP_BRANCH, MAIN_BRANCH)
        say(f"code map: map ({self.agents.cli_name(AgentRole.MAP)})")
        try:
            task = AgentTask(AgentRole.MAP, AgentMode.MAP, map_file=map_file)
            self.agents.run(task, transcript=self.logs / "code-map.log")
        finally:
            commit_all(self.repo, "changes the code map agent should not have made")
            git(self.repo, "checkout", "-q", MAIN_BRANCH)
            git(self.repo, "branch", "-q", "-D", MAP_BRANCH)
        return extract_code_map(map_file.read_text(encoding="utf-8")) if map_file.exists() else ""

    def install_code_map(self, code_map: str) -> str | None:
        """Put the map into AGENTS.md. If the repo's checks reject it, put the old file back and say why."""
        agents_file = self.repo / "AGENTS.md"
        old_text = agents_file.read_text(encoding="utf-8")
        agents_file.write_text(insert_code_map(old_text, code_map), encoding="utf-8")
        failed_check = self.run_checks(subject="all", label="code-map")
        if failed_check is None:
            return None
        agents_file.write_text(old_text, encoding="utf-8")
        return f"the repo's checks fail with it, see {failed_check.name}"

    # --- one ticket -----------------------------------------------------------

    def run_ticket(self, ticket: Ticket) -> bool:
        """Run one ticket to done or ready-for-human. Returns True when done."""
        self.set_status_on_main(ticket, TicketStatus.IN_PROGRESS)
        self.check_out_ticket_branch(ticket)
        try:
            self.implement_until_green(ticket)
            self.set_status_on_main(ticket, TicketStatus.IN_REVIEW)
            passed_review = self.review_until_passed(ticket)
        except TicketBlocked as blocked:
            self.hand_to_owner(ticket, blocked)
            return False
        self.merge_ticket(ticket, passed_review)
        return True

    def implement_until_green(self, ticket: Ticket) -> None:
        mode, problem, agent_output = AgentMode.IMPLEMENT, None, ""
        for attempt in range(1, self.max_implement_attempts + 1):
            task = AgentTask(AgentRole.IMPLEMENT, mode, ticket, evidence=problem)
            agent_output = self.run_agent(task, label=f"implement-{attempt}")
            problem = self.find_implementation_problem(ticket, attempt, agent_output)
            if problem is None:
                return
            mode = AgentMode.RETRY
        raise TicketBlocked(f"`check`/`build` still failing after {self.max_implement_attempts} attempts",
                            problem, agent_output)

    def find_implementation_problem(self, ticket: Ticket, attempt: int, agent_output: str) -> Path | None:
        """The evidence file that says why this attempt failed, or None when it is good."""
        if self.has_commits(ticket):
            return self.run_checks(subject=ticket.id, label=f"attempt-{attempt}")
        evidence = self.logs / f"{ticket.id}-implement-{attempt}-nocommits.txt"
        evidence.write_text("The agent made no commits on the ticket branch. Its last words:\n\n"
                            f"{last_lines(agent_output, 40)}\n", encoding="utf-8")
        return evidence

    def review_until_passed(self, ticket: Ticket) -> Path:
        """Review, fix and review again. Returns the review that passed."""
        for review_round in range(self.max_fix_rounds + 1):
            if review_round > 0:
                self.fix_review_findings(ticket, review_round, self.review_file(ticket, review_round - 1))
            review_file = self.review_file(ticket, review_round)
            review_file.unlink(missing_ok=True)
            task = AgentTask(AgentRole.REVIEW, AgentMode.REVIEW, ticket, review_file=review_file)
            agent_output = self.run_agent(task, label=f"review-{review_round}")
            verdict = read_verdict(review_file)
            if verdict == Verdict.PASS:
                return review_file
        raise TicketBlocked(f"review failed after {self.max_fix_rounds} fix rounds: {verdict}",
                            review_file, agent_output)

    def review_file(self, ticket: Ticket, review_round: int) -> Path:
        return self.logs / f"{ticket.id}-review-{review_round}.md"

    def fix_review_findings(self, ticket: Ticket, fix_round: int, review_file: Path) -> None:
        label = f"fix-{fix_round}"
        task = AgentTask(AgentRole.IMPLEMENT, AgentMode.FIX, ticket, evidence=review_file)
        agent_output = self.run_agent(task, label)
        failed_check = self.run_checks(subject=ticket.id, label=label)
        if failed_check:
            raise TicketBlocked("`check`/`build` failed after fixing review findings", failed_check, agent_output)

    def merge_ticket(self, ticket: Ticket, passed_review: Path) -> None:
        git(self.repo, "checkout", "-q", MAIN_BRANCH)
        git(self.repo, "merge", "--no-ff", "-q", "-m", f"{ticket.id}: {ticket.title}", ticket.branch)
        shutil.copyfile(passed_review, ticket.review_path)
        self.record_outcome(ticket, TicketStatus.DONE, "merged; review passed")
        git(self.repo, "branch", "-q", "-d", ticket.branch)
        say(f"ticket {ticket.id}: {TicketStatus.DONE}")

    def hand_to_owner(self, ticket: Ticket, blocked: TicketBlocked) -> None:
        self.commit_leftovers(ticket)
        git(self.repo, "checkout", "-q", MAIN_BRANCH)
        if blocked.evidence and blocked.evidence.name.startswith(f"{ticket.id}-review"):
            shutil.copyfile(blocked.evidence, ticket.review_path)
        write_blocked_section(ticket, blocked)
        self.record_outcome(ticket, TicketStatus.READY_FOR_HUMAN, blocked.reason)
        say(f"ticket {ticket.id}: {TicketStatus.READY_FOR_HUMAN} ({blocked.reason})")
        notify(f"Foundry: {self.project.slug} needs you", f"Ticket {ticket.id} {ticket.title}: {blocked.reason}")

    # --- agents and checks ----------------------------------------------------

    def run_agent(self, task: AgentTask, label: str) -> str:
        """Run an agent and leave the repo on the ticket branch with everything committed."""
        ticket = task.ticket
        say(f"ticket {ticket.id}: {task.role} ({self.agents.cli_name(task.role)}, {task.mode})")
        agent_output = self.agents.run(task, transcript=self.logs / f"{ticket.id}-{label}.log")
        if current_branch(self.repo) != ticket.branch:
            git(self.repo, "checkout", "-q", ticket.branch)
        self.commit_leftovers(ticket)
        return agent_output

    def run_checks(self, subject: str, label: str) -> Path | None:
        """Run install, check and build on the current branch. None when green, else the evidence file."""
        for result in run_checks(self.repo, self.check_commands):
            if result.passed:
                continue
            evidence = self.logs / f"{subject}-{label}-{result.step}.txt"
            evidence.write_text(f"`{result.command}` exited {result.exit_code}\n\n"
                                f"{last_lines(result.output, 200)}\n", encoding="utf-8")
            say(f"ticket {subject}: {result.step} failed")
            return evidence
        return None

    # --- the product repo -----------------------------------------------------

    def check_out_ticket_branch(self, ticket: Ticket) -> None:
        if git(self.repo, "branch", "--list", ticket.branch):
            git(self.repo, "checkout", "-q", ticket.branch)
        else:
            git(self.repo, "checkout", "-q", "-b", ticket.branch, MAIN_BRANCH)

    def has_commits(self, ticket: Ticket) -> bool:
        return int(git(self.repo, "rev-list", "--count", f"{MAIN_BRANCH}..{ticket.branch}")) > 0

    def commit_leftovers(self, ticket: Ticket) -> None:
        if has_uncommitted_changes(self.repo):
            commit_all(self.repo, f"{ticket.id}: uncommitted changes left by the agent")

    def set_status_on_main(self, ticket: Ticket, status: TicketStatus) -> None:
        """Change a ticket's status on main (committed, pushed), then return to the branch we were on."""
        original_branch = current_branch(self.repo)
        if original_branch != MAIN_BRANCH:
            self.commit_leftovers(ticket)
            git(self.repo, "checkout", "-q", MAIN_BRANCH)
        set_fields(ticket.path, status=status)
        commit_all(self.repo, f"{self.feature}: ticket {ticket.id} {status}")
        push(self.repo)
        if original_branch != MAIN_BRANCH:
            git(self.repo, "checkout", "-q", original_branch)

    def record_outcome(self, ticket: Ticket, status: TicketStatus, detail: str) -> None:
        """Write the ticket's final status and a run-log line on main, then commit and push."""
        set_fields(ticket.path, status=status)
        self.append_run_log(f"{ticket.id} {ticket.title}", status, detail)
        commit_all(self.repo, f"{self.feature}: ticket {ticket.id} {status}")
        push(self.repo)

    def append_run_log(self, subject: str, outcome: str, detail: str) -> None:
        table_safe_detail = detail.replace("|", "/")
        with (self.feature_folder / "run-log.md").open("a", encoding="utf-8") as run_log:
            run_log.write(f"| {now()} | {subject} | {outcome} | {table_safe_detail} |\n")


def main() -> None:
    parser = create_parser(__doc__)
    parser.add_argument("slug")
    parser.add_argument("feature")
    parser.add_argument("--ticket", help="run only this ticket id")
    arguments = parser.parse_args()

    runner = TicketRunner(arguments.slug, arguments.feature)
    status = read_feature_status(runner.feature_folder)
    if status != FeatureStatus.BUILDING:
        raise FoundryError(f"feature {arguments.feature} is {status!r}, not '{FeatureStatus.BUILDING}': "
                           "finish stage 04 first")
    with hold_run_lock(arguments.slug, arguments.feature):
        runner.run(only_ticket_id=arguments.ticket)


if __name__ == "__main__":
    run_tool(main)
