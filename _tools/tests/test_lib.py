"""Unit tests for the shared helpers."""
from pathlib import Path

import pytest

from foundry_lib import FoundryError, Ticket, frontier, read_md, set_fields, stamp


def test_set_fields_changes_only_the_named_keys(tmp_path):
    f = tmp_path / "t.md"
    f.write_text('---\nid: "01"\ntitle: \"A: b\"\nstatus: ready-for-agent\nblocked_by: ["02"]\n---\n# 01\n\nbody\n')
    set_fields(f, status="done", remote="https://x/y")
    front, body = read_md(f)
    assert front == {"id": "01", "title": "A: b", "status": "done", "blocked_by": ["02"], "remote": "https://x/y"}
    assert body == "# 01\n\nbody\n"


def test_frontier_needs_every_blocker_done():
    t = lambda i, s, b=(): Ticket(i, i, s, list(b), Path(f"{i}.md"))
    ts = [t("01", "done"), t("02", "ready-for-agent", ["01"]), t("03", "ready-for-agent", ["02"]),
          t("04", "ready-for-human")]
    assert [x.id for x in frontier(ts)] == ["02"]


def test_stamp_fills_placeholders_and_never_overwrites(tmp_path):
    src = tmp_path / "tpl"
    (src / "a").mkdir(parents=True)
    (src / "a" / "x.md").write_text("# {name} {unknown}\n")
    stamp(src, tmp_path / "out", {"name": "Demo"})
    assert (tmp_path / "out" / "a" / "x.md").read_text() == "# Demo {unknown}\n"
    with pytest.raises(FoundryError):
        stamp(src, tmp_path / "out", {"name": "Demo"})
