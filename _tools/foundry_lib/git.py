"""The git operations Foundry's tools need."""
from pathlib import Path

from foundry_lib.config import ROOT
from foundry_lib.processes import run

MAIN_BRANCH = "main"  # the branch every product repo merges into


def git(repo: Path, *arguments: str, check: bool = True) -> str:
    return run(["git", *arguments], cwd=repo, check=check).stdout.strip()


def current_branch(repo: Path) -> str:
    return git(repo, "rev-parse", "--abbrev-ref", "HEAD")


def has_uncommitted_changes(repo: Path) -> bool:
    return bool(git(repo, "status", "--porcelain"))


def commit_all(repo: Path, message: str, paths: list[str] | None = None) -> bool:
    """Stage paths (or everything) and commit. Returns False when there was nothing to commit."""
    git(repo, "add", *(paths or ["-A"]))
    staged_changes = run(["git", "diff", "--cached", "--quiet"], cwd=repo, check=False)
    if staged_changes.returncode == 0:
        return False
    git(repo, "commit", "-q", "-m", message)
    return True


def has_remote(repo: Path) -> bool:
    return bool(git(repo, "remote", check=False))


def push(repo: Path, branch: str = MAIN_BRANCH) -> None:
    """Push to origin. A repo without a remote is left alone."""
    if has_remote(repo):
        git(repo, "push", "-q", "origin", branch)


def copy_identity(repo: Path) -> None:
    """Give a new repo the same git author as Foundry when no global identity exists."""
    for setting in ("user.name", "user.email"):
        if git(repo, "config", setting, check=False):
            continue
        foundry_value = git(ROOT, "config", setting, check=False)
        if foundry_value:
            git(repo, "config", setting, foundry_value)
