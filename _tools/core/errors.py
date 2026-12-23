"""The error every tool reports to the owner."""


class FoundryError(Exception):
    """A problem the owner must fix; tools print it and exit 1."""
