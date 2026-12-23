"""Where this Foundry lives and what its foundry.toml says."""
import os
import tomllib
from pathlib import Path

DEFAULT_ROOT = Path(__file__).resolve().parents[2]
ROOT = Path(os.environ.get("FOUNDRY_ROOT", DEFAULT_ROOT))
CONFIG_FILE = ROOT / "_shared" / "foundry.toml"


def load_config() -> dict:
    return tomllib.loads(CONFIG_FILE.read_text(encoding="utf-8"))
