"""Changing status lines with set_status.py."""


def test_project_status_changes_without_git(world):
    assert not (world.root / ".git").exists()

    world.run_tool("set_status", "demo", "--project", "active")

    assert "status: active" in (world.root / "projects" / "demo" / "CONTEXT.md").read_text()
    assert "(active)" in (world.root / "projects" / "_index.md").read_text()


def test_an_unknown_status_is_refused_with_the_allowed_values(world):
    result = world.run_tool("set_status", "demo", "--project", "actve", check=False)

    assert result.returncode == 1
    assert "project status must be one of: briefing, active, archived" in result.stderr
    assert "status: briefing" in (world.root / "projects" / "demo" / "CONTEXT.md").read_text()
