---
type: pipeline
---
# Foundry - the pipeline

Grill the idea, open the repo, scaffold it, specify a feature, cut it into tickets, then build and review each ticket unattended and map the finished code.

| Stage | Job | Check |
|---|---|---|
| `00_grill_my_idea` | turn an idea into a brief | owner approves |
| `01_grill_with_docs` | open the repo, settle decisions as ADRs | owner confirms shared understanding |
| `02_scaffold_repository` | scaffold code for the chosen stack | `install`, `check`, `build` pass |
| `03_to_spec` | write the feature spec | owner approves |
| `04_to_tickets` | cut the spec into tickets | owner approves |
| `05_implement` | build one ticket on its branch | the runner's repo checks pass |
| `06_code_review` | review that ticket cold | `review.md` line 1 says `pass` |
| `07_map_code` | redraw the code map in the repo's `AGENTS.md`, once per finished feature | every mapped path exists |

- **New project:** 00 → 01 → 02 → 03 → 04 → ticket loop (05/06) → 07. The MVP is the first feature, `features/mvp/`.
- **New feature:** 01 → 03 → 04 → ticket loop (05/06) → 07. Always started here, never in the product repo.
- **Stuck ticket:** [ops/unblock](ops/unblock/CONTEXT.md), whenever a ticket is `ready-for-human`.

Each stage's own `CONTEXT.md` holds its inputs, process, outputs and check.

## Factory and project
- Factory (stable, every run): `_shared/`, `_templates/`, `.agents/skills/`, the stage contracts.
- Project (new each run): `projects/{slug}/` here (ignored by git), and everything a stage writes into `{repo}`.

## Status

| Thing | Where its status lives | Values |
|---|---|---|
| project | `projects/{slug}/CONTEXT.md` frontmatter | `briefing` → `active` → `archived` |
| feature | `{repo}/features/{feature}/feature.md` frontmatter | `grilling` → `scaffolding` (new projects only) → `spec` → `tickets` → `building` → `done` |
| ticket | `{repo}/features/{feature}/tickets/NN-slug.md` frontmatter | `ready-for-agent` → `in-progress` → `in-review` → `done`, or `ready-for-human` |

A feature's status names the stage it is in now. `uv run _tools/status.py` reads all of them; nothing else stores a copy.

## Invariants broken on purpose
- **A failed 07 stage check does not hold the feature.** The code is already merged and green; the old map stays and the next feature redraws it.
- **Stage outputs live in the product repo, not in `stages/NN/output/`.** ADRs, specs and tickets belong next to the code they describe, and the next stage reads them there. Stage folders hold only their contract.
- **05, 06 and 07 exceed the ~8k-token stage budget.** Implementing, reviewing and mapping must read code. Their contracts keep the non-code inputs small.
- **Status changes are commits in another repo.** The product repo's git history is the audit log for every status line.
