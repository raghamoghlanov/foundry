"""Stage 02's check: the scaffolded files exist and the repo's commands pass."""


def read_verdict(world) -> str:
    return (world.root / ".run" / "logs" / "demo" / "check.md").read_text().splitlines()[0]


def test_missing_scaffolded_files_fail_the_check(world):
    (world.repo / "docs" / "agents" / "commands.md").unlink()

    result = world.run_tool("check_repo", "demo", check=False)

    assert result.returncode == 1
    assert read_verdict(world) == "fail: missing docs/agents/commands.md, CODING_STANDARDS.md"


def test_check_passes_when_files_exist_and_commands_succeed(world):
    (world.repo / "CODING_STANDARDS.md").write_text("# Coding standards\n")

    result = world.run_tool("check_repo", "demo")

    assert result.returncode == 0
    assert read_verdict(world) == "pass"


def test_failing_command_fails_the_check(world):
    (world.repo / "CODING_STANDARDS.md").write_text("# Coding standards\n")
    (world.repo / "BROKEN").touch()

    result = world.run_tool("check_repo", "demo", check=False)

    assert result.returncode == 1
    assert read_verdict(world) == "fail: `test ! -f BROKEN` exited 1"
