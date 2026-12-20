"""Unit tests for the shared helpers."""
from pathlib import Path

import pytest

from foundry_lib.errors import FoundryError
from foundry_lib.frontmatter import read_markdown, set_fields
from foundry_lib.templates import stamp_template
from foundry_lib.tickets import Ticket, find_ready_tickets


def make_ticket(ticket_id, status, blocked_by=()):
    return Ticket(ticket_id, f"Ticket {ticket_id}", status, list(blocked_by), Path(f"{ticket_id}.md"))


def test_set_fields_changes_only_the_named_keys(tmp_path):
    note = tmp_path / "ticket.md"
    note.write_text('---\nid: "01"\ntitle: "A: b"\nstatus: ready-for-agent\nblocked_by: ["02"]\n---\n# 01\n\nbody\n')
    set_fields(note, status="done", remote="https://x/y")
    fields, body = read_markdown(note)
    assert fields == {"id": "01", "title": "A: b", "status": "done", "blocked_by": ["02"], "remote": "https://x/y"}
    assert body == "# 01\n\nbody\n"


def test_a_ticket_is_ready_only_when_every_blocker_is_done():
    tickets = [
        make_ticket("01", "done"),
        make_ticket("02", "ready-for-agent", blocked_by=["01"]),
        make_ticket("03", "ready-for-agent", blocked_by=["02"]),
        make_ticket("04", "ready-for-human"),
    ]
    assert [ticket.id for ticket in find_ready_tickets(tickets)] == ["02"]


def test_stamp_fills_placeholders_and_never_overwrites(tmp_path):
    template = tmp_path / "template"
    destination = tmp_path / "output"
    (template / "folder").mkdir(parents=True)
    (template / "folder" / "note.md").write_text("# {name} {unknown}\n")
    stamp_template(template, destination, {"name": "Demo"})
    assert (destination / "folder" / "note.md").read_text() == "# Demo {unknown}\n"
    with pytest.raises(FoundryError):
        stamp_template(template, destination, {"name": "Demo"})
