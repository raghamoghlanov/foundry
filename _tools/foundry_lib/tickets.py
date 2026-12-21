"""Tickets of a feature: features/<feature>/tickets/NN-slug.md."""
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from foundry_lib.frontmatter import read_markdown

REVIEW_SUFFIX = ".review.md"


class TicketStatus(StrEnum):
    """The `status` field in a ticket's frontmatter."""
    # Waiting for the runner, which starts it once every ticket in blocked_by is done.
    READY_FOR_AGENT = "ready-for-agent"
    # An agent is writing the code (stage 05) and the runner is checking it.
    IN_PROGRESS = "in-progress"
    # install, check and build pass; an agent is reviewing the code (stage 06).
    IN_REVIEW = "in-review"
    # The agents could not finish; the ticket's ## Blocked section says why. The owner unblocks it.
    READY_FOR_HUMAN = "ready-for-human"
    # The review passed and the branch is merged into main.
    DONE = "done"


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
    done_ids = {ticket.id for ticket in tickets if ticket.status == TicketStatus.DONE}
    return [ticket for ticket in tickets
            if ticket.status == TicketStatus.READY_FOR_AGENT and done_ids.issuperset(ticket.blocked_by)]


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
