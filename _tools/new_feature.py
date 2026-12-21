"""Start a feature folder in a product repo (stage 01).

    uv run _tools/new_feature.py <slug> <feature> [--name "Feature name"]

Stamps _templates/feature into {repo}/features/<feature>/ with status grilling, commits and pushes.
"""
from foundry_lib.clock import today
from foundry_lib.command_line import create_parser, run_tool
from foundry_lib.config import ROOT
from foundry_lib.errors import FoundryError
from foundry_lib.features import FeatureStatus
from foundry_lib.git import commit_all, push
from foundry_lib.projects import load_project
from foundry_lib.slugs import check_slug
from foundry_lib.templates import stamp_template


def main() -> None:
    parser = create_parser(__doc__)
    parser.add_argument("slug")
    parser.add_argument("feature")
    parser.add_argument("--name")
    arguments = parser.parse_args()

    project = load_project(arguments.slug)
    feature = check_slug(arguments.feature)
    if not (project.repo / ".git").exists():
        raise FoundryError(f"{project.repo} is not a git repo yet: run create_repo.py first")

    feature_folder = project.repo / "features" / feature
    stamp_template(ROOT / "_templates" / "feature", feature_folder, {
        "feature_name": arguments.name or feature.replace("-", " ").capitalize(),
        "slug": project.slug,
        "date": today(),
    })
    commit_all(project.repo, f"{feature}: start feature", [str(feature_folder)])
    push(project.repo)
    print(f"created {feature_folder} (status {FeatureStatus.GRILLING})")


if __name__ == "__main__":
    run_tool(main)
