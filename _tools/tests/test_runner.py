"""The 05/06 loop, end to end, with a fake agent CLI."""
import json
import os


def start(world, *tickets):
    for t in tickets:
        world.ticket(*t)
    world.tool("set_status", "demo", "mvp", "building")


def test_happy_path_merges_in_dependency_order(world):
    start(world, ("01", "first"), ("02", "second", ["01"]))
    world.tool("run_tickets", "demo", "mvp")
    assert world.status_of("features/mvp/tickets/01-first.md") == "done"
    assert world.status_of("features/mvp/tickets/02-second.md") == "done"
    assert world.status_of("features/mvp/feature.md") == "done"
    assert (world.repo / "features/mvp/tickets/01-first.review.md").read_text().startswith("pass")
    assert world.calls() == ["implement", "review", "implement", "review"]
    merges = world.git("log", "--merges", "--format=%s").splitlines()
    assert merges == ["02: Ticket 02", "01: Ticket 01"]
    assert world.git("branch", "--list", "01-first") == ""
    assert not (world.root / ".run" / "lock").exists()


def test_red_check_blocks_after_three_attempts(world):
    start(world, ("01", "first"), ("02", "second", ["01"]))
    res = world.tool("run_tickets", "demo", "mvp", mode="badcheck")
    assert world.status_of("features/mvp/tickets/01-first.md") == "ready-for-human"
    assert world.status_of("features/mvp/tickets/02-second.md") == "ready-for-agent"  # blocked by 01
    assert world.calls() == ["implement", "retry", "retry"]
    ticket = (world.repo / "features/mvp/tickets/01-first.md").read_text()
    assert "## Blocked" in ticket and "after 3 attempts" in ticket
    assert world.git("branch", "--list", "01-first").strip() == "01-first"
    assert world.git("rev-parse", "--abbrev-ref", "HEAD") == "main"
    assert not (world.repo / "BROKEN").exists()
    assert "1 blocked" in res.stdout
    assert world.status_of("features/mvp/feature.md") == "building"


def test_failed_review_is_fixed_then_merged(world):
    start(world, ("01", "first"))
    world.tool("run_tickets", "demo", "mvp", mode="fixable")
    assert world.calls() == ["implement", "review", "fix", "review"]
    assert world.status_of("features/mvp/tickets/01-first.md") == "done"


def test_review_that_never_passes_blocks_after_two_fix_rounds(world):
    start(world, ("01", "first"))
    world.tool("run_tickets", "demo", "mvp", mode="badreview")
    assert world.calls() == ["implement", "review", "fix", "review", "fix", "review"]
    assert world.status_of("features/mvp/tickets/01-first.md") == "ready-for-human"
    review = (world.repo / "features/mvp/tickets/01-first.review.md").read_text()
    assert review.startswith("fail: always wrong")


def test_agent_without_commits_counts_as_failed_attempt(world):
    start(world, ("01", "first"))
    world.tool("run_tickets", "demo", "mvp", mode="nocommit")
    assert world.calls() == ["implement", "retry", "retry"]
    assert "I cannot do this ticket." in (world.repo / "features/mvp/tickets/01-first.md").read_text()


def test_live_lock_refuses_a_second_loop(world):
    start(world, ("01", "first"))
    lock = world.root / ".run" / "lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    lock.write_text(json.dumps({"pid": os.getpid(), "project": "other", "feature": "x", "started": "now"}))
    res = world.tool("run_tickets", "demo", "mvp", check=False)
    assert res.returncode == 1 and "already running" in res.stderr
    assert world.calls() == []


def test_loop_refuses_a_feature_that_is_not_building(world):
    world.ticket("01", "first")
    res = world.tool("run_tickets", "demo", "mvp", check=False)
    assert res.returncode == 1 and "not 'building'" in res.stderr


def test_status_reports_blocked_ticket(world):
    start(world, ("01", "first"))
    world.tool("run_tickets", "demo", "mvp", mode="badcheck")
    out = world.tool("status").stdout
    assert "Needs you" in out and "ticket 01" in out
