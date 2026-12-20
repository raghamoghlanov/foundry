"""The error every tool reports to the user."""


class FoundryError(Exception):
    """A problem the user must fix; tools print it and exit 1."""
