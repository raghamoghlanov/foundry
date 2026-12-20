"""Feature folders inside a product repo: features/<feature>/feature.md."""
from pathlib import Path

from foundry_lib.errors import FoundryError
from foundry_lib.frontmatter import read_markdown
from foundry_lib.projects import Project
from foundry_lib.slugs import check_slug

FEATURE_STATUSES = ("grilling", "scaffolding", "spec", "tickets", "building", "done")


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
