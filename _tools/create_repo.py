"""Create the product repo for a project (start of stage 01, new projects only).

    uv run _tools/create_repo.py <slug> [--no-remote]

Stamps _templates/product-repo, runs git init, commits, and creates a private GitHub repo with gh.
"""
from foundry_lib.command_line import create_parser, run_tool
from foundry_lib.config import ROOT, load_config
from foundry_lib.errors import FoundryError
from foundry_lib.frontmatter import set_fields
from foundry_lib.git import MAIN_BRANCH, commit_all, copy_identity, git
from foundry_lib.processes import run
from foundry_lib.projects import Project, load_project
from foundry_lib.templates import stamp_template


def create_local_repo(project: Project) -> None:
    repo = project.repo
    if repo.exists() and any(repo.iterdir()):
        raise FoundryError(f"{repo} exists and is not empty")
    repo.mkdir(parents=True, exist_ok=True)
    stamp_template(ROOT / "_templates" / "product-repo", repo, {
        "project_name": str(project.fields.get("title", project.slug)),
        "description": str(project.fields.get("description", "")),
        "foundry": str(ROOT),
        "slug": project.slug,
    })
    git(repo, "init", "-q", "-b", MAIN_BRANCH)
    copy_identity(repo)
    commit_all(repo, f"Start {project.slug} from Foundry")


def create_private_remote(project: Project) -> str:
    """Create the GitHub repo, push to it and return its URL."""
    owner = load_config().get("github_owner", "")
    remote_name = f"{owner}/{project.slug}" if owner else project.slug
    run(["gh", "repo", "create", remote_name, "--private", "--source", ".", "--push"], cwd=project.repo)
    return run(["gh", "repo", "view", "--json", "url", "-q", ".url"], cwd=project.repo).stdout.strip()


def main() -> None:
    parser = create_parser(__doc__)
    parser.add_argument("slug")
    parser.add_argument("--no-remote", action="store_true", help="skip creating the GitHub repo")
    arguments = parser.parse_args()

    project = load_project(arguments.slug)
    create_local_repo(project)
    if arguments.no_remote:
        print(f"created {project.repo} (no remote)")
        return
    remote_url = create_private_remote(project)
    set_fields(project.record, remote=remote_url)
    print(f"created {project.repo} and private remote {remote_url}")


if __name__ == "__main__":
    run_tool(main)
