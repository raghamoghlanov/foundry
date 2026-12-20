"""Tickets of a feature: features/<feature>/tickets/NN-slug.md."""
from dataclasses import dataclass
from pathlib import Path

from foundry_lib.frontmatter import read_markdown

TICKET_STATUSES = ("ready-for-agent", "in-progress", "in-review", "ready-for-human", "done")
REVIEW_SUFFIX = ".review.md"


@dataclass
class Ticket:
    id: str
    title: str
    status: str
    blocked_by: list[str]
    path: Path

    @property
    def branch(self) -> str:
        return self.path.stem

    @property
    def review_path(self) -> Path:
        return self.path.with_name(self.path.stem + REVIEW_SUFFIX)


def normalize_ticket_id(ticket_id: str | int) -> str:
    """Ticket ids have at least two digits: 1 becomes "01"."""
    return str(ticket_id).zfill(2)


def load_tickets(feature_folder: Path) -> list[Ticket]:
    return [_read_ticket(path) for path in sorted((feature_folder / "tickets").glob("*.md"))
            if not path.name.endswith(REVIEW_SUFFIX)]


def find_ready_tickets(tickets: list[Ticket]) -> list[Ticket]:
    """The tickets an agent can start now: ready, with every blocker done."""
    done_ids = {ticket.id for ticket in tickets if ticket.status == "done"}
    return [ticket for ticket in tickets
            if ticket.status == "ready-for-agent" and done_ids.issuperset(ticket.blocked_by)]


def _read_ticket(path: Path) -> Ticket:
    fields, _ = read_markdown(path)
    id_from_file_name = path.name.split("-", 1)[0]
    return Ticket(
        id=normalize_ticket_id(fields.get("id", id_from_file_name)),
        title=str(fields.get("title", path.stem)),
        status=str(fields.get("status", "")),
        blocked_by=[normalize_ticket_id(blocker) for blocker in fields.get("blocked_by") or []],
        path=path,
    )
