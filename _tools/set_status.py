"""Change a status line and commit it, with every pending change, in one step.

    uv run _tools/set_status.py <slug> --project <status>
    uv run _tools/set_status.py <slug> <feature> <status> [-m "message"]
    uv run _tools/set_status.py <slug> <feature> --ticket <NN> <status> [-m "message"]

Stages call this when the owner approves a check; unblock calls it to requeue a ticket.
Project status commits in Foundry; feature and ticket status commit on the product repo's main and push.
"""
from pathlib import Path

from foundry_lib.command_line import create_parser, run_tool
from foundry_lib.config import ROOT
from foundry_lib.errors import FoundryError
from foundry_lib.features import FEATURE_STATUSES, find_feature_folder
from foundry_lib.frontmatter import set_fields
from foundry_lib.git import commit_all, current_branch, push
from foundry_lib.projects import PROJECT_STATUSES, Project, load_project, reindex_projects
from foundry_lib.tickets import TICKET_STATUSES, Ticket, load_tickets, normalize_ticket_id


def check_status(kind: str, status: str, allowed_statuses: tuple[str, ...]) -> None:
    if status not in allowed_statuses:
        raise FoundryError(f"{kind} status must be one of {allowed_statuses}")


def find_ticket(feature_folder: Path, ticket_id: str) -> Ticket:
    for ticket in load_tickets(feature_folder):
        if ticket.id == normalize_ticket_id(ticket_id):
            return ticket
    raise FoundryError(f"no ticket {ticket_id} in {feature_folder}/tickets")


def set_project_status(project: Project, status: str, message: str | None) -> None:
    check_status("project", status, PROJECT_STATUSES)
    set_fields(project.record, status=status)
    reindex_projects()
    commit_all(ROOT, message or f"projects/{project.slug}: {status}",
               [str(project.record.parent), "projects/_index.md"])
    print(f"{project.slug}: project {status}")


def set_feature_status(feature_folder: Path, status: str) -> str:
    """Write the status and return the default commit message."""
    check_status("feature", status, FEATURE_STATUSES)
    set_fields(feature_folder / "feature.md", status=status)
    return f"{feature_folder.name}: {status}"


def set_ticket_status(feature_folder: Path, ticket_id: str, status: str) -> str:
    """Write the status and return the default commit message."""
    check_status("ticket", status, TICKET_STATUSES)
    ticket = find_ticket(feature_folder, ticket_id)
    set_fields(ticket.path, status=status)
    return f"{feature_folder.name}: ticket {ticket.id} {status}"


def main() -> None:
    parser = create_parser(__doc__)
    parser.add_argument("slug")
    parser.add_argument("feature_and_status", nargs="*", help="<feature> <status>")
    parser.add_argument("--project", metavar="STATUS")
    parser.add_argument("--ticket", metavar="NN")
    parser.add_argument("-m", "--message")
    arguments = parser.parse_intermixed_args()  # --ticket NN may stand between <feature> and <status>
    project = load_project(arguments.slug)

    if arguments.project:
        set_project_status(project, arguments.project, arguments.message)
        return

    if len(arguments.feature_and_status) != 2:
        raise FoundryError("give <feature> <status>")
    feature, status = arguments.feature_and_status
    feature_folder = find_feature_folder(project, feature)
    if current_branch(project.repo) != "main":
        raise FoundryError(f"{project.repo} is not on main")

    if arguments.ticket:
        default_message = set_ticket_status(feature_folder, arguments.ticket, status)
    else:
        default_message = set_feature_status(feature_folder, status)
    message = arguments.message or default_message
    commit_all(project.repo, message)
    push(project.repo)
    print(message)


if __name__ == "__main__":
    run_tool(main)
