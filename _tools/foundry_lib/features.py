"""Feature folders inside a product repo: features/<feature>/feature.md."""
from enum import StrEnum
from pathlib import Path

from foundry_lib.errors import FoundryError
from foundry_lib.frontmatter import read_markdown
from foundry_lib.projects import Project
from foundry_lib.slugs import check_slug


class FeatureStatus(StrEnum):
    """The `status` field in feature.md. Each value but the last names the work that comes next."""
    # The owner is being questioned about the feature (stage 01).
    GRILLING = "grilling"
    # The repo needs its stack, commands and coding standards (stage 02).
    SCAFFOLDING = "scaffolding"
    # The spec is being written, until the owner approves it (stage 03).
    SPEC = "spec"
    # The spec is being split into tickets, until the owner approves the breakdown (stage 04).
    TICKETS = "tickets"
    # The ticket loop may run: it implements, reviews and merges the tickets, then maps the code (stages 05 to 07).
    BUILDING = "building"
    # Every ticket is merged and main passes the repo checks.
    DONE = "done"


def find_feature_folder(project: Project, feature: str) -> Path:
    folder = project.repo / "features" / check_slug(feature)
    if not (folder / "feature.md").exists():
        raise FoundryError(f"no feature at {folder}/feature.md")
    return folder


def list_feature_folders(project: Project) -> list[Path]:
    return [feature_file.parent for feature_file in sorted((project.repo / "features").glob("*/feature.md"))]


def read_feature_status(feature_folder: Path) -> str | None:
    fields, _ = read_markdown(feature_folder / "feature.md")
    return fields.get("status")
