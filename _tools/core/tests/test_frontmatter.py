"""Reading and changing a note's frontmatter."""
from core.frontmatter import read_markdown, set_fields


def test_set_fields_changes_only_the_named_keys(tmp_path):
    note = tmp_path / "ticket.md"
    note.write_text('---\nid: "01"\ntitle: "A: b"\nstatus: ready-for-agent\nblocked_by: ["02"]\n---\n# 01\n\nbody\n')
    set_fields(note, status="done", remote="https://x/y")
    fields, body = read_markdown(note)
    assert fields == {"id": "01", "title": "A: b", "status": "done", "blocked_by": ["02"], "remote": "https://x/y"}
    assert body == "# 01\n\nbody\n"
