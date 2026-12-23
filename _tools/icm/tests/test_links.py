"""Checking a small workspace with links.py."""
import json
import subprocess
import sys
from pathlib import Path

LINKS_TOOL = Path(__file__).resolve().parents[1] / "links.py"


def run_links(root, *arguments):
    return subprocess.run([sys.executable, str(LINKS_TOOL), str(root), *arguments],
                          text=True, encoding="utf-8", capture_output=True)


def test_links_that_resolve_or_leave_the_tree_pass(tmp_path):
    (tmp_path / "target.md").write_text("# Target\n")
    (tmp_path / "note.md").write_text(
        "[good](target.md#part) [web](https://example.invalid) [anchor](#here) [blank]({slug}/a.md)\n"
        "```\n[inside a fence](missing.md)\n```\n")

    result = run_links(tmp_path)

    assert result.returncode == 0
    assert result.stdout == "2 files, 1 links and inputs checked, 0 broken\n"


def test_broken_links_imports_and_frontmatter_paths_are_listed(tmp_path):
    (tmp_path / "note.md").write_text(
        "---\nconsumes: [missing-source.md]\n---\n@MISSING.md\n[bad](missing-link.md)\n")

    result = run_links(tmp_path)

    assert result.returncode == 1
    assert result.stdout.splitlines() == [
        "note.md: missing-source.md",
        "note.md: MISSING.md",
        "note.md: missing-link.md",
        "1 files, 3 links and inputs checked, 3 broken",
    ]


def test_only_a_reference_input_must_already_exist(tmp_path):
    (tmp_path / "output").mkdir()
    (tmp_path / "CONTEXT.md").write_text(
        "## Inputs\n- this run: `output/draft.md`\n- reference: `output/rules.md`\n")

    result = run_links(tmp_path)

    assert result.returncode == 1
    assert result.stdout.splitlines()[:-1] == ["CONTEXT.md: input `output/rules.md`"]


def test_a_skipped_folder_is_not_checked(tmp_path):
    (tmp_path / "drafts").mkdir()
    (tmp_path / "drafts" / "note.md").write_text("[bad](missing.md)\n")

    assert run_links(tmp_path).returncode == 1
    assert run_links(tmp_path, "--skip", "drafts").returncode == 0


def test_graph_holds_the_root_the_notes_and_their_links(tmp_path):
    (tmp_path / "first.md").write_text("---\ntype: guide\n---\n# First\n[next](second.md)\n")
    (tmp_path / "second.md").write_text("# Second\n")
    graph_file = tmp_path / "graph.jsonl"

    run_links(tmp_path, "--graph", str(graph_file))

    records = [json.loads(line) for line in graph_file.read_text(encoding="utf-8").splitlines()]
    assert records == [
        {"root": "."},
        {"node": "first.md", "type": "guide", "title": "First", "description": "", "tags": ""},
        {"node": "second.md", "type": "", "title": "Second", "description": "", "tags": ""},
        {"edge": ["first.md", "second.md"]},
    ]
