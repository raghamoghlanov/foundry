"""Choosing which tickets can start."""
from pathlib import Path

from core.tickets import Ticket, find_ready_tickets


def make_ticket(ticket_id, status, blocked_by=()):
    return Ticket(ticket_id, f"Ticket {ticket_id}", status, list(blocked_by), Path(f"{ticket_id}.md"))


def test_a_ticket_is_ready_only_when_every_blocker_is_done():
    tickets = [
        make_ticket("01", "done"),
        make_ticket("02", "ready-for-agent", blocked_by=["01"]),
        make_ticket("03", "ready-for-agent", blocked_by=["02"]),
        make_ticket("04", "ready-for-human"),
    ]
    assert [ticket.id for ticket in find_ready_tickets(tickets)] == ["02"]
