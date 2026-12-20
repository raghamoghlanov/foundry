"""Copy the blank starters in _templates/ and fill in their placeholders."""
import shutil
from pathlib import Path

from foundry_lib.errors import FoundryError

IGNORED_FILES = {".DS_Store"}


def stamp_template(template: Path, destination: Path, values: dict[str, str]) -> list[Path]:
    """Copy a template folder into destination, filling {name} placeholders. Never overwrites."""
    written = []
    for source in _template_files(template):
        target = destination / source.relative_to(template)
        if target.exists():
            raise FoundryError(f"refusing to overwrite {target}")
        target.parent.mkdir(parents=True, exist_ok=True)
        _stamp_file(source, target, values)
        written.append(target)
    return written


def _template_files(template: Path) -> list[Path]:
    return sorted(path for path in template.rglob("*")
                  if not path.is_dir() and path.name not in IGNORED_FILES)


def _stamp_file(source: Path, target: Path, values: dict[str, str]) -> None:
    try:
        text = source.read_text(encoding="utf-8")
    except UnicodeDecodeError:  # an image or another binary file has no placeholders
        shutil.copy2(source, target)
        return
    for name, value in values.items():
        text = text.replace("{" + name + "}", value)
    target.write_text(text, encoding="utf-8")
