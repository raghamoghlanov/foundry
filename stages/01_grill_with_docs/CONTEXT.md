---
type: stage
---
# 01_grill_with_docs - settle decisions as docs

One job: grill one feature until it is understood, writing ADRs and glossary terms into the product repo as decisions land.

## Inputs
- Working (new project): `projects/{slug}/brief.md`, feature `mvp`
- Working (new feature): the owner's feature request, from the chat; `{repo}/AGENTS.md` (its code map says which code to open), `{repo}/GLOSSARY.md`, `{repo}/docs/adr/` and the code
- Reference (every run): `.agents/skills/grill-with-docs/SKILL.md` (it points to `grilling` and `domain-modeling`)
- Reference (every run): `_templates/feature/grill.md`
- Reference (new project): `_shared/stacks/` (the stack templates that exist)

Do NOT load: other projects, other features' tickets, stage 02+ contracts.

## Process
1. New project only: run `uv run _tools/create_repo.py {slug}` (stamps the repo, makes the private GitHub remote).
2. Agree a feature slug (`mvp` for a new project). Run `uv run _tools/new_feature.py {slug} {feature} --name "{name}"`.
3. Grill with `grill-with-docs`, working in `{repo}`: ADRs go to `{repo}/docs/adr/`, terms to `{repo}/GLOSSARY.md`, as they are settled.
4. New project only: settle the stack and record it as an ADR. Name the stack template it uses (folder under `_shared/stacks/`) and write it into the project record with `stack: {name}` in `projects/{slug}/CONTEXT.md`. If no template fits, say so: 02 drafts one.
5. Write `{repo}/features/{feature}/grill.md` from what was settled. Show it to the owner.

## Outputs
- `{repo}/features/{feature}/grill.md`
- `{repo}/docs/adr/NNNN-*.md`, `{repo}/GLOSSARY.md` (only when something qualifies)

## Check
The owner confirms you share the same understanding. Then run `uv run _tools/set_status.py {slug} {feature} scaffolding` for a new project, or `... {feature} spec` for a new feature. It commits the docs on `main` and pushes.
