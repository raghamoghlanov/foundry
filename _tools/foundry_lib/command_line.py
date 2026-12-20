"""What every tool's command line has in common."""
import argparse
import sys
from collections.abc import Callable

from foundry_lib.errors import FoundryError


def create_parser(description: str) -> argparse.ArgumentParser:
    """A parser whose --help shows the tool's docstring as written."""
    return argparse.ArgumentParser(description=description, formatter_class=argparse.RawDescriptionHelpFormatter)


def run_tool(main: Callable[[], int | None]) -> None:
    """Run a tool's main(), turning FoundryError into a clean message and exit code 1."""
    try:
        exit_code = main()
    except FoundryError as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(1)
    sys.exit(exit_code or 0)
