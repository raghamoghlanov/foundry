"""Stamp a project record from _templates/project (stage 00).

    uv run _tools/new_project.py <slug> [--name "Project name"] [--description "One line"]
"""
import argparse
from pathlib import Path

from foundry_lib import ROOT, FoundryError, check_slug, config, main_guard, reindex_projects, stamp, today


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    ap.add_argument("--name")
    ap.add_argument("--description", default="")
    a = ap.parse_args()
    slug = check_slug(a.slug)
    dest = ROOT / "projects" / slug
    if dest.exists():
        raise FoundryError(f"projects/{slug} already exists")
    repo = Path(config()["repos_root"]).expanduser() / slug
    if repo.exists():
        raise FoundryError(f"{repo} already exists: pick another slug")
    name = a.name or slug.replace("-", " ").title()
    stamp(ROOT / "_templates" / "project", dest,
          {"project_name": name, "description": a.description, "repo": str(repo), "date": today(), "slug": slug})
    reindex_projects()
    print(f"created projects/{slug}/ (status briefing); repo will be {repo}")


if __name__ == "__main__":
    main_guard(main)
