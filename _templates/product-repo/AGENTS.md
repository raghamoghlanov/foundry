# {project_name}

{description}

Work on this repo is driven from Foundry at `{foundry}`. New features start there, not here.

## Where things live

| Path | What it holds |
|---|---|
| `docs/agents/commands.md` | the `install`, `check` and `build` commands (added in stage 02) |
| `CODING_STANDARDS.md` | how code here is written (added in stage 02) |
| `GLOSSARY.md` | domain terms (created when the first term is settled) |
| `docs/adr/` | architecture decisions, `NNNN-slug.md` |
| `docs/agents/issue-tracker.md` | where specs and tickets live, and the ticket format |
| `docs/agents/domain.md` | how to read the glossary and ADRs before changing code |
| `features/` | one folder per feature: status, grill summary, spec, tickets, run log |

## Rules
- Run `check` and `build` from `docs/agents/commands.md` before every commit.
- Follow `CODING_STANDARDS.md`, respect the ADRs, use the glossary's terms.
- Feature and ticket status lines are changed only by Foundry's stages and runner.
- The source tree follows the stack's own conventions; this file and `docs/` are the map.
