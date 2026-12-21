"""Stamp a project record from _templates/project (stage 00).

    uv run _tools/new_project.py <slug> [--name "Project name"] [--description "One line"]
"""
from pathlib import Path

from foundry_lib.clock import today
from foundry_lib.command_line import create_parser, run_tool
from foundry_lib.config import ROOT, load_config
from foundry_lib.errors import FoundryError
from foundry_lib.projects import PROJECTS_FOLDER, ProjectStatus, reindex_projects
from foundry_lib.slugs import check_slug
from foundry_lib.templates import stamp_template


def main() -> None:
    parser = create_parser(__doc__)
    parser.add_argument("slug")
    parser.add_argument("--name")
    parser.add_argument("--description", default="")
    arguments = parser.parse_args()

    slug = check_slug(arguments.slug)
    record_folder = PROJECTS_FOLDER / slug
    if record_folder.exists():
        raise FoundryError(f"projects/{slug} already exists")
    repo = Path(load_config()["repos_root"]).expanduser() / slug
    if repo.exists():
        raise FoundryError(f"{repo} already exists: pick another slug")

    stamp_template(ROOT / "_templates" / "project", record_folder, {
        "project_name": arguments.name or slug.replace("-", " ").title(),
        "description": arguments.description,
        "repo": str(repo),
        "date": today(),
        "slug": slug,
    })
    reindex_projects()
    print(f"created projects/{slug}/ (status {ProjectStatus.BRIEFING}); repo will be {repo}")


if __name__ == "__main__":
    run_tool(main)
