"""Project records: one folder per project under projects/."""
import sys
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from foundry_lib.config import ROOT
from foundry_lib.errors import FoundryError
from foundry_lib.frontmatter import read_markdown
from foundry_lib.processes import run
from foundry_lib.slugs import check_slug

PROJECTS_FOLDER = ROOT / "projects"


class ProjectStatus(StrEnum):
    """The `status` field in a project record."""
    # The idea is being turned into a brief (stage 00); the owner has not approved it yet.
    BRIEFING = "briefing"
    # The brief is approved and features can be built.
    ACTIVE = "active"
    # The project is over; status.py leaves it out of its report.
    ARCHIVED = "archived"


@dataclass
class Project:
    slug: str
    record: Path
    fields: dict

    @property
    def repo(self) -> Path:
        return Path(self.fields.get("repo", "")).expanduser()

    @property
    def logs(self) -> Path:
        return ROOT / ".run" / "logs" / self.slug

    @property
    def status(self) -> str | None:
        return self.fields.get("status")


def load_project(slug: str) -> Project:
    record = PROJECTS_FOLDER / check_slug(slug) / "CONTEXT.md"
    if not record.exists():
        raise FoundryError(f"no project record at {record.relative_to(ROOT)}")
    return _read_record(record)


def load_all_projects() -> list[Project]:
    return [_read_record(record) for record in sorted(PROJECTS_FOLDER.glob("*/CONTEXT.md"))]


def reindex_projects() -> None:
    """Regenerate projects/_index.md with the ICM index script."""
    run([sys.executable, str(ROOT / "_tools" / "icm" / "write_index.py"), "projects"], cwd=ROOT)


def _read_record(record: Path) -> Project:
    fields, _ = read_markdown(record)
    return Project(slug=record.parent.name, record=record, fields=fields)
