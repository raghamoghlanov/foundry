---
type: stage
---
# 07_map_code - redraw the code map when a feature is done

One job: bring the `## Code map` section of the product repo's `AGENTS.md` up to date with the code (create it if there is none), so the next agent knows which folder to open and what else a change there touches. You run headless, started by `_tools/run_tickets.py` in `{repo}` after the feature's last ticket merged and `main` passed the repo checks; nobody will answer questions. You change no code.

## Inputs
- Working (this run): `{repo}/AGENTS.md` (the current map, if it has one) and the tracked files (`git ls-files`)
- Working (this run): `{repo}/features/{feature}/spec.md` (what was just built)
- Reference (every run): `{foundry}/_templates/code-map.md`, `{repo}/GLOSSARY.md` (use its terms)

Do NOT load: tickets, reviews, `grill.md`, other features.

## Process
1. Start from the current map. Correct it against the code as it is now, not only against this feature: earlier rows can be stale.
2. One row per module: a source folder, or a single file where that file is a module of its own. Skip tests, generated files, configuration and anything the "Where things live" table already lists.
3. Read enough of each module to fill "What it holds" and "Change it with" from its exports and imports, never from its name alone.
4. Paths are real, relative to the repo root, in backticks, one per row. No globs, no planned files.
5. Do not merge rows to keep the map short. The runner tells the owner when it has outgrown one table.
6. Write the section to `{map_out}` in the shape of `_templates/code-map.md`. Do not edit, commit or stage anything in `{repo}`.

## Outputs
- `{map_out}` (the runner puts it into `{repo}/AGENTS.md` and commits it)

## Check
The runner checks that the section has rows, that every path in it exists, and that `install`, `check` and `build` still pass. If not, it keeps the old map, records why in `run-log.md` and still marks the feature `done`: the code is already merged and green, and the next feature redraws the whole map.
