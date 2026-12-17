"""Create the product repo for a project (start of stage 01, new projects only).

    uv run _tools/create_repo.py <slug> [--no-remote]

Stamps _templates/product-repo, runs git init, commits, and creates a private GitHub repo with gh.
"""
import argparse

from foundry_lib import (ROOT, FoundryError, commit_all, config, copy_identity, git, main_guard, project,
                         run, set_fields, stamp)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    ap.add_argument("--no-remote", action="store_true", help="skip creating the GitHub repo")
    a = ap.parse_args()
    p = project(a.slug)
    repo = p.repo
    if repo.exists() and any(repo.iterdir()):
        raise FoundryError(f"{repo} exists and is not empty")
    repo.mkdir(parents=True, exist_ok=True)
    stamp(ROOT / "_templates" / "product-repo", repo, {
        "project_name": str(p.front.get("title", a.slug)),
        "description": str(p.front.get("description", "")),
        "foundry": str(ROOT),
        "slug": a.slug,
    })
    git(repo, "init", "-q", "-b", "main")
    copy_identity(repo)
    commit_all(repo, f"Start {a.slug} from Foundry")
    if a.no_remote:
        print(f"created {repo} (no remote)")
        return
    owner = config().get("github_owner", "")
    name = f"{owner}/{a.slug}" if owner else a.slug
    run(["gh", "repo", "create", name, "--private", "--source", ".", "--push"], cwd=repo)
    url = run(["gh", "repo", "view", "--json", "url", "-q", ".url"], cwd=repo).stdout.strip()
    set_fields(p.record, remote=url)
    print(f"created {repo} and private remote {url}")


if __name__ == "__main__":
    main_guard(main)
