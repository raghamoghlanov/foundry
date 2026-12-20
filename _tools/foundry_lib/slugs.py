"""Names that are safe to use as folders, branches and repositories."""
import re

from foundry_lib.errors import FoundryError

KEBAB_CASE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def check_slug(slug: str) -> str:
    if not KEBAB_CASE.match(slug):
        raise FoundryError(f"not a kebab-case slug: {slug!r}")
    return slug
