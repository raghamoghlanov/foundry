---
type: router
---
# Foundry

An ICM software factory: it turns a polished idea into a private GitHub repository, then keeps adding features to it, one numbered stage at a time. The pipeline is in [CONTEXT.md](CONTEXT.md).

## On every start
1. Run `uv run _tools/status.py`.
2. Any ticket `ready-for-human` → offer [unblock](ops/unblock/CONTEXT.md) first.
3. Any feature mid-stage → offer to resume the stage its status names (table below).
4. Otherwise ask: a new idea (00), a new feature for an existing project (01), or continue a ticket loop.

## Where things live

| Folder | What it holds |
|---|---|
| `stages/` | the pipeline, 00 to 07, one contract each |
| `ops/unblock/` | talking a stuck ticket back into the ticket loop |
| `projects/` | the project records: brief, repo path, status (index: `projects/_index.md`). Kept on this machine, not in git |
| `_shared/` | factory reference: `foundry.toml`, review policy, stack templates |
| `_templates/` | blank starters the tools stamp out |
| `_tools/` | scripts, run with `uv run _tools/<name>.py`; ICM structure tools are in `icm/` (`links.py` checks every link, `write_index.py` writes `_index.md` files); shared helpers are in `foundry_lib/`, one topic per file |
| `.agents/skills/` | vendored skills; `UPSTREAM.md` lists every local edit |

## Route by what just happened

| If | Go to | Stop at |
|---|---|---|
| the owner has a new idea | [00_grill_my_idea](stages/00_grill_my_idea/CONTEXT.md) | owner approves the brief |
| brief approved, or a new feature for a project | [01_grill_with_docs](stages/01_grill_with_docs/CONTEXT.md) | owner confirms shared understanding |
| feature status `scaffolding` | [02_scaffold_repository](stages/02_scaffold_repository/CONTEXT.md) | `check_repo.py` passes |
| feature status `spec` | [03_to_spec](stages/03_to_spec/CONTEXT.md) | owner approves the spec |
| feature status `tickets` | [04_to_tickets](stages/04_to_tickets/CONTEXT.md) | owner approves the breakdown |
| feature status `building` | `uv run _tools/run_tickets.py {slug} {feature}` in the background ([05](stages/05_implement/CONTEXT.md), [06](stages/06_code_review/CONTEXT.md), then [07](stages/07_map_code/CONTEXT.md)) | the runner's notification |
| a ticket is `ready-for-human` | [unblock](ops/unblock/CONTEXT.md) | ticket back to `ready-for-agent` |
| changing Foundry's own structure (stages, contracts, folders) | [icm-architect](.agents/skills/icm-architect/SKILL.md) | owner approves the structure, `uv run _tools/icm/links.py` reports 0 broken |
| the runner says a code map has outgrown one table | [icm-architect](.agents/skills/icm-architect/SKILL.md), System map form, in `{repo}` | owner approves the map |
| asked for status | `uv run _tools/status.py` | report what it prints |

## Rules
- Nothing moves on until the current stage check passes.
- The owner never edits tickets or status lines. Stages, the runner and unblock change them, after the owner agrees in chat.
- In contracts, `{foundry}` is this folder and `{repo}` is the product repo path in `projects/{slug}/CONTEXT.md`.
- Skills are read from `.agents/skills/<name>/SKILL.md` by path, so every agent can follow them.
- Talking about Foundry or changing its files: use the terms in [GLOSSARY.md](GLOSSARY.md), and add a new term there once the owner settles it.
- Changing anything in `_tools/`: follow [CODING_STANDARDS.md](CODING_STANDARDS.md).
