"""The 05/06 loop and the code map (07), end to end, with a fake agent CLI."""
import json
import os

import pytest


def write_live_lock(world, slug):
    """A lock held by a process that is alive: this test run."""
    lock = world.root / ".run" / "locks" / f"{slug}.json"
    lock.parent.mkdir(parents=True, exist_ok=True)
    lock.write_text(json.dumps({"pid": os.getpid(), "project": slug, "feature": "mvp", "started": "now"}))
    return lock


def start_building(world, *tickets):
    for ticket in tickets:
        world.add_ticket(*ticket)
    world.run_tool("set_status", "demo", "mvp", "building")


def test_happy_path_merges_in_dependency_order(world):
    start_building(world, ("01", "first"), ("02", "second", ["01"]))
    world.run_tool("run_tickets", "demo", "mvp")
    assert world.status_of("features/mvp/tickets/01-first.md") == "done"
    assert world.status_of("features/mvp/tickets/02-second.md") == "done"
    assert world.status_of("features/mvp/feature.md") == "done"
    assert (world.repo / "features/mvp/tickets/01-first.review.md").read_text().startswith("pass")
    assert world.agent_calls() == ["implement", "review", "implement", "review", "map"]
    merges = world.git("log", "--merges", "--format=%s").splitlines()
    assert merges == ["02: Ticket 02", "01: Ticket 01"]
    assert world.git("branch", "--list", "01-first") == ""
    assert list((world.root / ".run" / "locks").iterdir()) == []


def test_red_check_leaves_ticket_stuck_after_three_attempts(world):
    start_building(world, ("01", "first"), ("02", "second", ["01"]))
    result = world.run_tool("run_tickets", "demo", "mvp", mode="badcheck")
    assert world.status_of("features/mvp/tickets/01-first.md") == "ready-for-human"
    assert world.status_of("features/mvp/tickets/02-second.md") == "ready-for-agent"  # its blocker 01 is not done
    assert world.agent_calls() == ["implement", "retry", "retry"]
    ticket = (world.repo / "features/mvp/tickets/01-first.md").read_text()
    assert "## Stuck" in ticket and "after 3 attempts" in ticket
    assert world.git("branch", "--list", "01-first").strip() == "01-first"
    assert world.git("rev-parse", "--abbrev-ref", "HEAD") == "main"
    assert not (world.repo / "BROKEN").exists()
    assert "1 stuck" in result.stdout
    assert world.status_of("features/mvp/feature.md") == "building"


def test_failed_review_is_fixed_then_merged(world):
    start_building(world, ("01", "first"))
    world.run_tool("run_tickets", "demo", "mvp", mode="fixable")
    assert world.agent_calls() == ["implement", "review", "fix", "review", "map"]
    assert world.status_of("features/mvp/tickets/01-first.md") == "done"


def test_review_that_never_passes_leaves_ticket_stuck_after_two_fix_rounds(world):
    start_building(world, ("01", "first"))
    world.run_tool("run_tickets", "demo", "mvp", mode="badreview")
    assert world.agent_calls() == ["implement", "review", "fix", "review", "fix", "review"]
    assert world.status_of("features/mvp/tickets/01-first.md") == "ready-for-human"
    review = (world.repo / "features/mvp/tickets/01-first.review.md").read_text()
    assert review.startswith("fail: always wrong")


def test_agent_without_commits_counts_as_failed_attempt(world):
    start_building(world, ("01", "first"))
    world.run_tool("run_tickets", "demo", "mvp", mode="nocommit")
    assert world.agent_calls() == ["implement", "retry", "retry"]
    assert "I cannot do this ticket." in (world.repo / "features/mvp/tickets/01-first.md").read_text()


def test_live_lock_refuses_a_second_loop_in_the_same_project(world):
    start_building(world, ("01", "first"))
    write_live_lock(world, "demo")
    result = world.run_tool("run_tickets", "demo", "mvp", check=False)
    assert result.returncode == 1 and "already running" in result.stderr
    assert world.agent_calls() == []


def test_loop_runs_while_another_project_has_one(world):
    start_building(world, ("01", "first"))
    other_lock = write_live_lock(world, "other")
    world.run_tool("run_tickets", "demo", "mvp")
    assert world.status_of("features/mvp/feature.md") == "done"
    assert other_lock.exists()


def test_status_lists_every_running_loop(world):
    write_live_lock(world, "demo")
    write_live_lock(world, "other")
    report = world.run_tool("status").stdout
    assert "demo/mvp (pid" in report and "other/mvp (pid" in report


def test_loop_refuses_a_feature_that_is_not_building(world):
    world.add_ticket("01", "first")
    result = world.run_tool("run_tickets", "demo", "mvp", check=False)
    assert result.returncode == 1 and "not 'building'" in result.stderr


def test_status_reports_stuck_ticket(world):
    start_building(world, ("01", "first"))
    world.run_tool("run_tickets", "demo", "mvp", mode="badcheck")
    report = world.run_tool("status").stdout
    assert "Needs you" in report and "ticket 01" in report


def test_set_status_requeues_a_stuck_ticket(world):
    start_building(world, ("01", "first"))
    world.run_tool("run_tickets", "demo", "mvp", mode="badcheck")
    world.run_tool("set_status", "demo", "mvp", "--ticket", "01", "ready-for-agent", "-m", "mvp: ticket 01 unblocked")
    assert world.status_of("features/mvp/tickets/01-first.md") == "ready-for-agent"
    assert world.git("log", "-1", "--format=%s") == "mvp: ticket 01 unblocked"


def test_finished_feature_gets_a_code_map(world):
    start_building(world, ("01", "first"))
    world.run_tool("run_tickets", "demo", "mvp")
    agents_text = (world.repo / "AGENTS.md").read_text()
    assert "| `src/01.txt` |" in agents_text
    assert agents_text.index("## Where things live") < agents_text.index("## Code map") < agents_text.index("## Rules")
    assert "| code map | updated | 1 rows |" in (world.repo / "features/mvp/run-log.md").read_text()
    assert not (world.repo / "STRAY").exists()
    assert world.git("branch", "--format=%(refname:short)") == "main"
    assert world.git("status", "--porcelain") == ""


def test_next_feature_redraws_the_map_and_reports_when_it_is_outgrown(world):
    start_building(world, ("01", "first"))
    world.run_tool("run_tickets", "demo", "mvp")
    start_building(world, ("02", "second"), ("03", "third"))
    result = world.run_tool("run_tickets", "demo", "mvp")
    agents_text = (world.repo / "AGENTS.md").read_text()
    assert agents_text.count("## Code map") == 1 and agents_text.count("## Rules") == 1
    assert "| `src/03.txt` |" in agents_text
    assert "3 rows, outgrown one table" in result.stdout


@pytest.mark.parametrize(("mode", "reason"), [("badmap", "do not exist: src/imagined"), ("nomap", "wrote no map")])
def test_unusable_map_is_dropped_and_the_feature_is_still_done(world, mode, reason):
    start_building(world, ("01", "first"))
    agents_text = (world.repo / "AGENTS.md").read_text()
    world.run_tool("run_tickets", "demo", "mvp", mode=mode)
    assert world.status_of("features/mvp/feature.md") == "done"
    assert (world.repo / "AGENTS.md").read_text() == agents_text
    assert reason in (world.repo / "features/mvp/run-log.md").read_text()


def test_map_that_breaks_the_checks_is_dropped(world):
    commands_file = world.repo / "docs/agents/commands.md"
    commands_file.write_text(commands_file.read_text().replace("test ! -f BROKEN", "'! grep -q \"## Code map\" AGENTS.md'"))
    start_building(world, ("01", "first"))
    world.run_tool("run_tickets", "demo", "mvp")
    assert world.status_of("features/mvp/feature.md") == "done"
    assert "## Code map" not in (world.repo / "AGENTS.md").read_text()
    assert "checks fail with it" in (world.repo / "features/mvp/run-log.md").read_text()
