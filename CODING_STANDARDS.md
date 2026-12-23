---
type: policy
---
# Coding standards

## Naming
- No single-character names, for variables, parameters or comprehensions. Write `[ticket for ticket in tickets if ticket.status == TicketStatus.DONE]`, not `[t for t in ts if t.status == TicketStatus.DONE]`.
- Names say what a thing is, in full words: `feature_folder`, not `fdir`.

## Fixed values
- A value that is one of a fixed set (a status, a mode, a verdict) is a `StrEnum`, in the file that owns its topic. A comment above each member says what it means.
- One fixed value used in several places is a named constant, such as `MAIN_BRANCH`.
- Tests write the raw strings, so they fail when an enum's value changes by accident.

## Control flow
`if` statements and loops are fine; deep nesting and long chains are not.
- Never nest loops three deep.
- Avoid nesting loops two deep. Prefer moving the inner loop into a named function; keep it only when that would be harder to read.
- Avoid stacking many `if` / `elif` statements, nested or in a row. Prefer early returns, a lookup table or a named function. One or two simple conditions are fine.

## Modules and boundaries
- One command per file in `_tools/`; the ICM structure tools (links, indexes) sit in `_tools/icm/`. Its docstring says what it does and how to run it, and doubles as its `--help`.
- Code that several tools share goes in `_tools/core/`, one topic per file: a file holds only closely related functions. Put a helper in the file that owns its topic, or start a new one.
- Import from the file that owns the function (`from core.tickets import load_tickets`). `core/__init__.py` re-exports nothing.
- In `core`, a leading underscore marks a function or method used only inside its own file.
- The tools in `_tools/icm/` use the standard library only and import nothing from `core`, so they can go back into any ICM workspace unchanged. In Foundry they run with `uv run`, like every other tool.

## Functions
- Type hints on every parameter and return value, except in tests.
- A docstring when the name and types do not already say it: what comes back, or why.

## Errors
- Raise `FoundryError` for a problem the owner must fix, with a message that says what is wrong and where. `run_tool` prints it and exits 1.
- Let unexpected errors crash with their traceback. Never catch a bare `Exception`.

## Testing
- Tests sit in a `tests/` folder next to the code they cover: `_tools/core/tests/`, `_tools/icm/tests/`, and `_tools/tests/` for the commands directly in `_tools/`. One test file per topic or tool.
- `uv run pytest` and `uv run ruff check` pass, and `uv run _tools/icm/links.py` reports 0 broken.
- Every behaviour change or bug fix comes with a test that fails without it.
- A test of a command in `_tools/` runs the real command on a throwaway Foundry with the fake agent CLI. Tests never call a model, GitHub or the network.

## Dependencies
- Prefer the standard library. Add a package only where it earns its place, as PyYAML does for frontmatter, and ask the owner first.
