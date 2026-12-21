"""Report what needs the owner, what is running and what comes next, across every project.

    uv run _tools/status.py

The boot routine in AGENTS.md runs this first. Reads status lines only; changes nothing.
"""
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from foundry_lib.command_line import run_tool
from foundry_lib.features import FeatureStatus, list_feature_folders, read_feature_status
from foundry_lib.frontmatter import read_markdown
from foundry_lib.projects import Project, ProjectStatus, load_all_projects
from foundry_lib.run_lock import read_lock_holder
from foundry_lib.tickets import Ticket, TicketStatus, load_tickets

NEXT_STEP_BY_FEATURE_STATUS = {
    FeatureStatus.GRILLING: "stages/01_grill_with_docs",
    FeatureStatus.SCAFFOLDING: "stages/02_scaffold_repository",
    FeatureStatus.SPEC: "stages/03_to_spec",
    FeatureStatus.TICKETS: "stages/04_to_tickets",
    FeatureStatus.BUILDING: "the ticket loop (run_tickets.py)",
}


@dataclass
class Report:
    needs_owner: list[str] = field(default_factory=list)
    running: list[str] = field(default_factory=list)
    in_flight: list[str] = field(default_factory=list)
    briefing: list[str] = field(default_factory=list)
    idle: list[str] = field(default_factory=list)

    def sections(self) -> dict[str, list[str]]:
        """The sections that have something to show, in the order to show them."""
        all_sections = {
            f"Needs you ({TicketStatus.READY_FOR_HUMAN})": self.needs_owner,
            "Running": self.running,
            "In flight": self.in_flight,
            "Briefing": self.briefing,
            "Idle projects": self.idle,
        }
        return {title: items for title, items in all_sections.items() if items}


def find_blocked_reason(ticket: Ticket) -> str:
    """The first line of text under the ticket's ## Blocked heading."""
    _, body = read_markdown(ticket.path)
    _, _, blocked_section = body.partition("## Blocked")
    for line in blocked_section.strip().splitlines():
        if line.strip() and not line.startswith("#"):
            return line.strip()
    return "see ticket"


def describe_blocked_ticket(feature_name: str, ticket: Ticket) -> str:
    return f"{feature_name} ticket {ticket.id} {ticket.title}: {find_blocked_reason(ticket)}\n    {ticket.path}"


def describe_feature(feature_name: str, status: str, tickets: list[Ticket]) -> str:
    description = f"{feature_name}: {status} → {NEXT_STEP_BY_FEATURE_STATUS.get(status, '?')}"
    if not tickets:
        return description
    ticket_counts = Counter(ticket.status for ticket in tickets)
    tally = ", ".join(f"{count} {ticket_status}" for ticket_status, count in ticket_counts.items())
    return f"{description} [{tally}]"


def report_running_loop(report: Report) -> None:
    holder = read_lock_holder()
    if holder:
        report.running.append(
            f"{holder['project']}/{holder['feature']} (pid {holder['pid']}, since {holder['started']})")


def report_project(report: Report, project: Project) -> None:
    if project.status == ProjectStatus.BRIEFING and not project.repo.exists():
        report.briefing.append(f"{project.slug}: brief in progress → stages/00_grill_my_idea")
        return
    if project.status == ProjectStatus.ARCHIVED:
        return
    if not (project.repo / "features").is_dir():
        report.in_flight.append(f"{project.slug}: no repo yet → stages/01_grill_with_docs")
        return
    feature_statuses = [report_feature(report, project, folder) for folder in list_feature_folders(project)]
    if all(status == FeatureStatus.DONE for status in feature_statuses):
        report.idle.append(project.slug)


def report_feature(report: Report, project: Project, feature_folder: Path) -> str:
    """Add one feature to the report and return its status."""
    feature_name = f"{project.slug}/{feature_folder.name}"
    status = read_feature_status(feature_folder) or "?"
    tickets = load_tickets(feature_folder)
    report.needs_owner.extend(describe_blocked_ticket(feature_name, ticket)
                              for ticket in tickets if ticket.status == TicketStatus.READY_FOR_HUMAN)
    if status != FeatureStatus.DONE:
        report.in_flight.append(describe_feature(feature_name, status, tickets))
    return status


def print_report(report: Report) -> None:
    sections = report.sections()
    if not sections:
        print("No projects yet. Start with a new idea: stages/00_grill_my_idea.")
    for title, items in sections.items():
        print(f"{title}:")
        for item in items:
            print(f"  - {item}")


def main() -> None:
    report = Report()
    report_running_loop(report)
    for project in load_all_projects():
        report_project(report, project)
    print_report(report)


if __name__ == "__main__":
    run_tool(main)
