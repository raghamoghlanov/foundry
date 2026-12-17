"""Shared helpers for Foundry's tools: config, frontmatter, templates, git, tickets."""
from __future__ import annotations

import datetime as dt
import os
import re
import shutil
import subprocess
import tomllib
from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(os.environ.get("FOUNDRY_ROOT", Path(__file__).resolve().parent.parent))
CONFIG = ROOT / "_shared" / "foundry.toml"
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TICKET_STATUSES = ("ready-for-agent", "in-progress", "in-review", "ready-for-human", "done")
FEATURE_STATUSES = ("grilling", "scaffolding", "spec", "tickets", "building", "done")
PROJECT_STATUSES = ("briefing", "active", "archived")


class FoundryError(Exception):
    """A problem the user must fix; tools print it and exit 1."""


def config() -> dict:
    return tomllib.loads(CONFIG.read_text(encoding="utf-8"))


def today() -> str:
    return dt.date.today().isoformat()


def now() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M")


def check_slug(slug: str) -> str:
    if not SLUG.match(slug):
        raise FoundryError(f"not a kebab-case slug: {slug!r}")
    return slug


# --- frontmatter ---------------------------------------------------------------

def read_md(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            front = yaml.safe_load(text[4:end]) or {}
            return front, text[end + 4:].lstrip("\n")
    return {}, text


def _render(value) -> str:
    if isinstance(value, list):
        return "[" + ", ".join(f'"{v}"' for v in value) + "]"
    s = str(value)
    if s == "" or re.search(r"[:#\[\]{},&*!|>'\"%@`]", s) or s != s.strip():
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return s


def set_fields(path: Path, **fields) -> None:
    """Change frontmatter keys in place, keeping every other line as written."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n") or text.find("\n---", 4) == -1:
        raise FoundryError(f"{path} has no frontmatter")
    end = text.find("\n---", 4)
    lines = text[4:end].split("\n")
    for key, value in fields.items():
        line = f"{key}: {_render(value)}"
        for i, old in enumerate(lines):
            if re.match(rf"^{re.escape(key)}:", old):
                lines[i] = line
                break
        else:
            lines.append(line)
    path.write_text("---\n" + "\n".join(lines) + text[end:], encoding="utf-8")


# --- templates -----------------------------------------------------------------

def stamp(template: Path, dest: Path, values: dict[str, str]) -> list[Path]:
    """Copy a template folder into dest, filling {key} placeholders. Never overwrites."""
    written = []
    for src in sorted(template.rglob("*")):
        if src.is_dir() or src.name == ".DS_Store":
            continue
        target = dest / src.relative_to(template)
        if target.exists():
            raise FoundryError(f"refusing to overwrite {target}")
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            text = src.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            shutil.copy2(src, target)
        else:
            for key, value in values.items():
                text = text.replace("{" + key + "}", value)
            target.write_text(text, encoding="utf-8")
        written.append(target)
    return written


# --- projects, features, tickets -----------------------------------------------

@dataclass
class Project:
    slug: str
    record: Path
    front: dict

    @property
    def repo(self) -> Path:
        return Path(self.front.get("repo", "")).expanduser()


def project(slug: str) -> Project:
    record = ROOT / "projects" / check_slug(slug) / "CONTEXT.md"
    if not record.exists():
        raise FoundryError(f"no project record at {record.relative_to(ROOT)}")
    return Project(slug, record, read_md(record)[0])


def projects() -> list[Project]:
    out = []
    for record in sorted((ROOT / "projects").glob("*/CONTEXT.md")):
        out.append(Project(record.parent.name, record, read_md(record)[0]))
    return out


def feature_dir(p: Project, feature: str) -> Path:
    d = p.repo / "features" / check_slug(feature)
    if not (d / "feature.md").exists():
        raise FoundryError(f"no feature at {d}/feature.md")
    return d


@dataclass
class Ticket:
    id: str
    title: str
    status: str
    blocked_by: list[str]
    path: Path

    @property
    def slug(self) -> str:
        return self.path.stem

    @property
    def review_path(self) -> Path:
        return self.path.with_name(self.path.stem + ".review.md")


def tickets(fdir: Path) -> list[Ticket]:
    out = []
    for path in sorted((fdir / "tickets").glob("*.md")):
        if path.name.endswith(".review.md"):
            continue
        front, _ = read_md(path)
        tid = str(front.get("id", path.name.split("-", 1)[0])).zfill(2)
        blocked = [str(b).zfill(2) for b in (front.get("blocked_by") or [])]
        out.append(Ticket(tid, str(front.get("title", path.stem)), str(front.get("status", "")), blocked, path))
    return out


def frontier(ts: list[Ticket]) -> list[Ticket]:
    done = {t.id for t in ts if t.status == "done"}
    return [t for t in ts if t.status == "ready-for-agent" and all(b in done for b in t.blocked_by)]


def commands(repo: Path) -> dict[str, str]:
    path = repo / "docs" / "agents" / "commands.md"
    if not path.exists():
        raise FoundryError(f"missing {path}")
    front, _ = read_md(path)
    missing = [k for k in ("install", "check", "build") if not front.get(k)]
    if missing:
        raise FoundryError(f"{path} lacks {', '.join(missing)}")
    return {k: str(front[k]) for k in ("install", "check", "build")}


# --- processes -----------------------------------------------------------------

def run(cmd: list[str] | str, cwd: Path, check: bool = True, timeout: float | None = None,
        shell: bool = False) -> subprocess.CompletedProcess:
    res = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, timeout=timeout, shell=shell)
    if check and res.returncode != 0:
        shown = cmd if isinstance(cmd, str) else " ".join(cmd)
        raise FoundryError(f"`{shown}` failed in {cwd}:\n{res.stdout}{res.stderr}".rstrip())
    return res


def git(repo: Path, *args: str, check: bool = True) -> str:
    return run(["git", *args], cwd=repo, check=check).stdout.strip()


def commit_all(repo: Path, message: str, paths: list[str] | None = None) -> bool:
    """Stage paths (or everything) and commit. Returns False when there was nothing to commit."""
    git(repo, "add", *(paths or ["-A"]))
    if run(["git", "diff", "--cached", "--quiet"], cwd=repo, check=False).returncode == 0:
        return False
    git(repo, "commit", "-q", "-m", message)
    return True


def has_remote(repo: Path) -> bool:
    return bool(git(repo, "remote", check=False))


def push(repo: Path, branch: str = "main") -> None:
    if has_remote(repo):
        git(repo, "push", "-q", "origin", branch)


def main_guard(fn):
    """Run a tool's main(), turning FoundryError into a clean message and exit code 1."""
    import sys

    try:
        code = fn()
    except FoundryError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)
    sys.exit(code or 0)


def reindex_projects() -> None:
    """Regenerate projects/_index.md with the ICM index script."""
    import sys

    run([sys.executable, str(ROOT / "_tools" / "index.py"), "projects"], cwd=ROOT)


def copy_identity(repo: Path) -> None:
    """Give a new repo the same git author as Foundry when no global identity exists."""
    for key in ("user.name", "user.email"):
        if not git(repo, "config", key, check=False):
            value = git(ROOT, "config", key, check=False)
            if value:
                git(repo, "config", key, value)


# --- the run lock ----------------------------------------------------------------

LOCK = ROOT / ".run" / "lock"


def lock_holder() -> dict | None:
    """The live loop holding the lock, or None. A lock left by a dead process is ignored."""
    import json

    if not LOCK.exists():
        return None
    try:
        info = json.loads(LOCK.read_text())
        os.kill(int(info["pid"]), 0)
    except (ValueError, KeyError, ProcessLookupError, PermissionError, OSError):
        return None
    return info
