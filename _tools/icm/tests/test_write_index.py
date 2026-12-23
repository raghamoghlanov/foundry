"""Writing _index.md files with write_index.py."""
import subprocess
import sys
from pathlib import Path

INDEX_TOOL = Path(__file__).resolve().parents[1] / "write_index.py"


def run_write_index(*folders):
    return subprocess.run([sys.executable, str(INDEX_TOOL), *map(str, folders)],
                          text=True, encoding="utf-8", capture_output=True)


def test_index_lists_notes_and_records_but_not_routing_files(tmp_path):
    folder = tmp_path / "notes"
    (folder / "record").mkdir(parents=True)
    (folder / "a note.md").write_text("---\ntitle: First\ndescription: What it says\nstatus: done\n---\n# Other\n")
    (folder / "plain.md").write_text("no heading\n")
    (folder / "record" / "CONTEXT.md").write_text("# A record\n")
    (folder / "AGENTS.md").write_text("# Routing\n")

    result = run_write_index(folder)

    assert result.returncode == 0
    assert (folder / "_index.md").read_text().splitlines()[1:] == [
        "# Notes",
        "",
        "- [First](a%20note.md) - What it says (done)",
        "- [plain](plain.md)",
        "- [A record](record/CONTEXT.md)",
    ]


def test_a_missing_folder_is_skipped(tmp_path):
    missing_folder = tmp_path / "missing"

    result = run_write_index(missing_folder)

    assert result.returncode == 0
    assert result.stdout == f"skipped {missing_folder}: no such folder\n"
    assert not missing_folder.exists()
