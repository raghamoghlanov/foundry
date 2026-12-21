"""Changing status lines with set_status.py."""


def test_project_status_changes_without_git(world):
    assert not (world.root / ".git").exists()

    world.run_tool("set_status", "demo", "--project", "active")

    assert "status: active" in (world.root / "projects" / "demo" / "CONTEXT.md").read_text()
    assert "(active)" in (world.root / "projects" / "_index.md").read_text()
