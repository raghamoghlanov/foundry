"""Start a feature folder in a product repo (stage 01).

    uv run _tools/new_feature.py <slug> <feature> [--name "Feature name"]

Stamps _templates/feature into {repo}/features/<feature>/ with status grilling, commits and pushes.
"""
import argparse

from foundry_lib import ROOT, FoundryError, check_slug, commit_all, main_guard, project, push, stamp, today


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    ap.add_argument("feature")
    ap.add_argument("--name")
    a = ap.parse_args()
    p = project(a.slug)
    feature = check_slug(a.feature)
    if not (p.repo / ".git").exists():
        raise FoundryError(f"{p.repo} is not a git repo yet: run create_repo.py first")
    dest = p.repo / "features" / feature
    name = a.name or feature.replace("-", " ").capitalize()
    stamp(ROOT / "_templates" / "feature", dest,
          {"feature_name": name, "slug": a.slug, "date": today()})
    commit_all(p.repo, f"{feature}: start feature", [str(dest)])
    push(p.repo)
    print(f"created {dest} (status grilling)")


if __name__ == "__main__":
    main_guard(main)
