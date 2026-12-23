"""Stamping out a template folder."""
import pytest

from core.errors import FoundryError
from core.templates import stamp_template


def test_stamp_fills_placeholders_and_never_overwrites(tmp_path):
    template = tmp_path / "template"
    destination = tmp_path / "output"
    (template / "folder").mkdir(parents=True)
    (template / "folder" / "note.md").write_text("# {name} {unknown}\n")
    stamp_template(template, destination, {"name": "Demo"})
    assert (destination / "folder" / "note.md").read_text() == "# Demo {unknown}\n"
    with pytest.raises(FoundryError):
        stamp_template(template, destination, {"name": "Demo"})
