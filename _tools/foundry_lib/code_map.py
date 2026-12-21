"""The `## Code map` section of a product repo's AGENTS.md: one table row per module."""
import re
from enum import StrEnum
from pathlib import Path

MAP_SECTION = re.compile(r"^## Code map[ \t]*\n.*?(?=^## |\Z)", re.MULTILINE | re.DOTALL)
RULES_HEADING = re.compile(r"^## Rules[ \t]*$", re.MULTILINE)
ROW_PATH = re.compile(r"^\| *`([^`]+)`", re.MULTILINE)


class CodeMapOutcome(StrEnum):
    """What stage 07 did to the code map, as written in the run log."""
    # The new map is in AGENTS.md.
    UPDATED = "updated"
    # The new map was unusable or broke the repo's checks, so AGENTS.md stays as it was.
    NOT_UPDATED = "not updated"


def extract_code_map(text: str) -> str:
    """The code map section without anything around it, or "" when there is none."""
    section = MAP_SECTION.search(text)
    return section.group().strip() if section else ""


def list_mapped_paths(code_map: str) -> list[str]:
    return ROW_PATH.findall(code_map)


def find_code_map_problem(code_map: str, repo: Path) -> str | None:
    """Why this map cannot be used, or None when it is good."""
    mapped_paths = list_mapped_paths(code_map)
    if not mapped_paths:
        return "the agent wrote no map"
    missing_paths = [path for path in mapped_paths if not (repo / path).exists()]
    if missing_paths:
        return f"it lists paths that do not exist: {', '.join(missing_paths)}"
    return None


def insert_code_map(agents_text: str, code_map: str) -> str:
    """Replace the section, or add it before the rules (else at the end) when there is none yet."""
    current_section = MAP_SECTION.search(agents_text)
    if current_section:
        start, end = current_section.span()
    else:
        rules_heading = RULES_HEADING.search(agents_text)
        start = end = rules_heading.start() if rules_heading else len(agents_text)
    before, after = agents_text[:start].rstrip(), agents_text[end:]
    return f"{before}\n\n{code_map}\n" + (f"\n{after}" if after else "")
