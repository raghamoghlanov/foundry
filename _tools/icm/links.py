#!/usr/bin/env python3
"""List every relative link and input path that does not resolve. Exit 1 if there are any.

Run from the Foundry root:
    uv run _tools/icm/links.py [ROOT] [--skip FOLDER ...] [--graph FILE]
ROOT defaults to the folder that holds _tools/. Standard library only.

Checks every .md file outside dot-folders, node_modules/, _archive/, _templates/, raw/ and any
folder named with --skip (repeat it for each folder):
  - markdown links [text](path), .md paths in consumes: / produces: frontmatter, and import
    lines such as @AGENTS.md (the one-line pointers CLAUDE.md and GEMINI.md hold).
    Web links, #anchors, {placeholders} and [[wikilinks]] are not checked.
  - backticked paths in list items under an Inputs heading, relative to the file or to ROOT.
    A reference (every-run) input must exist; any other input passes if its folder exists,
    since this run's output may not be made yet.
Fenced code blocks are skipped.

--graph FILE also writes the graph it walked, one JSON object per line: first the root (relative
to FILE), then each file (path, type, title, description, tags) and each link between .md files.
icm-architect's viz.py draws it.
"""
import argparse
import json
import os
import re
import sys
import urllib.parse
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
SKIPPED_FOLDERS = {"node_modules", "_archive", "_templates", "raw"}
FENCE_MARKS = ("```", "~~~")

MARKDOWN_LINK = re.compile(r"\[[^\]]*\]\((<[^>]+>|[^)\s]+)\)")
BACKTICKED_TEXT = re.compile(r"`([^`\s]+)`")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
LIST_ITEM = re.compile(r"\s*[-*]\s")
IMPORT_LINE = re.compile(r"^@(\S+\.md)\s*$")
HOME_OR_ABSOLUTE_PATH = re.compile(r"^(~|/|[A-Za-z]:)")
URL_SCHEME = re.compile(r"^[a-z]+:")
FILE_EXTENSION = re.compile(r"\.\w{1,5}$")
FRONTMATTER_LINKS = re.compile(r"^(?:consumes|produces):\s*(.+)$", re.MULTILINE)
FRONTMATTER_PATH = re.compile(r"[^\s\[\],\"']+\.md\b")


# --- reading a note --------------------------------------------------------------

@dataclass
class Note:
    path: Path
    name: str  # the path relative to the root, as shown in the output
    frontmatter: str
    body: str


def load_note(path: Path, root: Path) -> Note:
    frontmatter, body = split_frontmatter(path.read_text(encoding="utf-8-sig", errors="replace"))
    return Note(path, path.relative_to(root).as_posix(), frontmatter, body)


def split_frontmatter(text: str) -> tuple[str, str]:
    """Return the frontmatter text (empty when there is none) and the body."""
    end = text.find("\n---", 3) if text.startswith("---") else -1
    if end == -1:
        return "", text
    return text[3:end], text[end + 4:]


def read_field(frontmatter: str, name: str) -> str:
    """Read a one-line frontmatter field. Returns an empty string when it is missing."""
    match = re.search(rf"^{name}:\s*(.+)$", frontmatter, re.MULTILINE)
    if not match:
        return ""
    value = match.group(1).strip()
    if not value.startswith(('"', "'")):
        return re.split(r"\s+#", value, maxsplit=1)[0]  # drop a YAML comment
    return unquote(value)


def unquote(value: str) -> str:
    quote = value[0]
    if len(value) == 1 or value[-1] != quote:
        return value
    if quote == "'":
        return value[1:-1]
    try:
        return json.loads(value)  # YAML double quotes allow \u escapes
    except ValueError:
        return value[1:-1]


def find_title(note: Note) -> str:
    title = read_field(note.frontmatter, "title")
    if title:
        return title
    for line in lines_outside_fences(note.body):
        heading = HEADING.match(line)
        if heading and heading.group(1) == "#" and heading.group(2):
            return heading.group(2)
    return note.path.stem


def lines_outside_fences(body: str) -> Iterator[str]:
    open_fence = None
    for line in body.splitlines():
        mark = line.lstrip()[:3]
        if mark in FENCE_MARKS:
            open_fence = fence_after(open_fence, mark)
        elif open_fence is None:
            yield line


def fence_after(open_fence: str | None, mark: str) -> str | None:
    """The fence that is open after a line with this mark. Only the mark that opened a fence closes it."""
    if open_fence is None:
        return mark
    return None if mark == open_fence else open_fence


def lines_with_section(body: str) -> Iterator[tuple[str, str]]:
    """Yield each line that is not a heading, with the lowercase heading it stands under."""
    section = ""
    for line in lines_outside_fences(body):
        heading = HEADING.match(line)
        if heading:
            section = heading.group(2).strip().lower()
        else:
            yield section, line


# --- finding paths in a note -------------------------------------------------------

def find_frontmatter_targets(frontmatter: str) -> list[str]:
    values = " ".join(FRONTMATTER_LINKS.findall(frontmatter))
    return FRONTMATTER_PATH.findall(values)


def find_link_targets(line: str) -> list[str]:
    linked = [target[1:-1] if target.startswith("<") else target for target in MARKDOWN_LINK.findall(line)]
    return find_import_targets(line) + linked


def find_import_targets(line: str) -> list[str]:
    import_line = IMPORT_LINE.match(line.strip())
    if not import_line or HOME_OR_ABSOLUTE_PATH.match(import_line.group(1)):
        return []  # home and absolute paths are not part of this tree
    return [import_line.group(1)]


def find_input_paths(section: str, line: str) -> list[str]:
    if section != "inputs" or not LIST_ITEM.match(line):
        return []
    return [text for text in BACKTICKED_TEXT.findall(line) if looks_like_path(text)]


def looks_like_path(text: str) -> bool:
    has_pattern_character = any(character in text for character in "{}<>*?|")
    if has_pattern_character or URL_SCHEME.match(text):
        return False
    return "/" in text or bool(FILE_EXTENSION.search(text))


def is_outside_tree(target: str) -> bool:
    """Web links, anchors and a template's {placeholders} are not files to check."""
    return bool(URL_SCHEME.match(target)) or target.startswith("#") or "{" in target


# --- checking ----------------------------------------------------------------------

class LinkChecker:
    def __init__(self, root: Path):
        self.root = root
        self.broken: list[str] = []
        self.edges: list[tuple[str, str]] = []
        self.checked_count = 0

    def check_note(self, note: Note) -> None:
        for target in find_frontmatter_targets(note.frontmatter):
            self.check_link(note, target)
        for section, line in lines_with_section(note.body):
            self.check_line(note, section, line)

    def check_line(self, note: Note, section: str, line: str) -> None:
        for target in find_link_targets(line):
            self.check_link(note, target)
        must_exist = "reference" in line.lower()  # every-run inputs must already exist
        for input_path in find_input_paths(section, line):
            self.check_input(note, input_path, must_exist)

    def check_link(self, note: Note, target: str) -> None:
        if is_outside_tree(target):
            return
        self.checked_count += 1
        target_without_anchor = urllib.parse.unquote(target.split("#")[0])
        linked_path = (note.path.parent / target_without_anchor).resolve()
        if not linked_path.exists():
            self.broken.append(f"{note.name}: {target}")
        elif linked_path.suffix == ".md" and linked_path != note.path.resolve():
            self.add_edge(note, linked_path)

    def check_input(self, note: Note, input_path: str, must_exist: bool) -> None:
        self.checked_count += 1
        candidates = [(note.path.parent / input_path).resolve(), (self.root / input_path).resolve()]
        if any(candidate.exists() for candidate in candidates):
            return
        if not must_exist and any(candidate.parent.is_dir() for candidate in candidates):
            return
        self.broken.append(f"{note.name}: input `{input_path}`")

    def add_edge(self, note: Note, linked_path: Path) -> None:
        linked_name = relative_name(linked_path, self.root)
        if linked_name:
            self.edges.append((note.name, linked_name))


def relative_name(path: Path, start: Path) -> str | None:
    """The path relative to start, or None when they are on different Windows drives."""
    try:
        return Path(os.path.relpath(path, start)).as_posix()
    except ValueError:
        return None


# --- the command -------------------------------------------------------------------

def find_note_paths(root: Path, skipped_folders: set[str]) -> list[Path]:
    def is_skipped(path: Path) -> bool:
        folders = path.relative_to(root).parts[:-1]
        return any(folder.startswith(".") or folder in skipped_folders for folder in folders)

    return sorted(path for path in root.rglob("*.md") if not is_skipped(path))


def describe_node(note: Note) -> dict[str, str]:
    return {
        "node": note.name,
        "type": read_field(note.frontmatter, "type"),
        "title": find_title(note),
        "description": read_field(note.frontmatter, "description"),
        "tags": read_field(note.frontmatter, "tags"),
    }


def write_graph(graph_file: Path, root: Path, notes: list[Note], edges: list[tuple[str, str]]) -> None:
    root_name = relative_name(root, graph_file.parent) or root.as_posix()
    unique_edges = dict.fromkeys(edges)
    records = [{"root": root_name}]
    records += [describe_node(note) for note in notes]
    records += [{"edge": edge} for edge in unique_edges]
    with graph_file.open("w", encoding="utf-8", newline="\n") as output:
        for record in records:
            output.write(json.dumps(record, ensure_ascii=False) + "\n")


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("root", nargs="?", type=Path, default=WORKSPACE_ROOT)
    parser.add_argument("--skip", action="append", default=[], metavar="FOLDER")
    parser.add_argument("--graph", type=Path, metavar="FILE")
    return parser.parse_args()


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    arguments = parse_arguments()
    root = arguments.root.resolve()
    note_paths = find_note_paths(root, SKIPPED_FOLDERS.union(arguments.skip))
    notes = [load_note(path, root) for path in note_paths]

    checker = LinkChecker(root)
    for note in notes:
        checker.check_note(note)
    if arguments.graph:
        write_graph(arguments.graph.resolve(), root, notes, checker.edges)

    for broken_link in checker.broken:
        print(broken_link)
    print(f"{len(notes)} files, {checker.checked_count} links and inputs checked, {len(checker.broken)} broken")
    sys.exit(1 if checker.broken else 0)


if __name__ == "__main__":
    main()
