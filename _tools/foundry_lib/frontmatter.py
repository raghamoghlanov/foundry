"""Read and change the YAML frontmatter at the top of a markdown file."""
import re
from pathlib import Path

import yaml

from foundry_lib.errors import FoundryError

OPENING_MARK = "---\n"
CLOSING_MARK = "\n---"
NEEDS_QUOTES = re.compile(r"[:#\[\]{},&*!|>'\"%@`]")


def read_markdown(path: Path) -> tuple[dict, str]:
    """Return the frontmatter fields and the body. A file without frontmatter has no fields."""
    text = path.read_text(encoding="utf-8")
    parts = _split_frontmatter(text)
    if parts is None:
        return {}, text
    frontmatter, rest = parts
    fields = yaml.safe_load(frontmatter) or {}
    body = rest.removeprefix(CLOSING_MARK).lstrip("\n")
    return fields, body


def set_fields(path: Path, **fields: object) -> None:
    """Change frontmatter fields in place, keeping every other line as written."""
    parts = _split_frontmatter(path.read_text(encoding="utf-8"))
    if parts is None:
        raise FoundryError(f"{path} has no frontmatter")
    frontmatter, rest = parts
    lines = frontmatter.split("\n")
    for name, value in fields.items():
        _set_line(lines, name, value)
    path.write_text(OPENING_MARK + "\n".join(lines) + rest, encoding="utf-8")


def _split_frontmatter(text: str) -> tuple[str, str] | None:
    """Split into the frontmatter and everything from the closing mark on, or None without frontmatter."""
    if not text.startswith(OPENING_MARK):
        return None
    start = len(OPENING_MARK)
    end = text.find(CLOSING_MARK, start)
    if end == -1:
        return None
    return text[start:end], text[end:]


def _set_line(lines: list[str], name: str, value: object) -> None:
    """Replace the line that holds the field, or add one at the end."""
    new_line = f"{name}: {_format_value(value)}"
    for line_number, line in enumerate(lines):
        if line.startswith(f"{name}:"):
            lines[line_number] = new_line
            return
    lines.append(new_line)


def _format_value(value: object) -> str:
    if isinstance(value, list):
        return "[" + ", ".join(f'"{item}"' for item in value) + "]"
    text = str(value)
    has_outer_spaces = text != text.strip()
    if text == "" or has_outer_spaces or NEEDS_QUOTES.search(text):
        return _quote(text)
    return text


def _quote(text: str) -> str:
    escaped = text.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'
