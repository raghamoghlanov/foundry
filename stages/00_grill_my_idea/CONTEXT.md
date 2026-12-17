# 00_grill_my_idea - turn an idea into a brief

One job: grill the owner's raw idea until it is a brief that stage 01 can build on.

## Inputs
- Working (this run): the owner's idea, from the chat
- Reference (every run): `.agents/skills/grill-me/SKILL.md` (it points to `.agents/skills/grilling/SKILL.md`)
- Reference (every run): `_templates/project/brief.md`

Do NOT load: other projects, product repos, stack templates. Technology choices belong to 01.

## Process
1. Ask for a working name and slug (kebab-case; it becomes the repo name). Run `uv run _tools/new_project.py {slug} --name "{name}" --description "{one line}"`.
2. Grill the idea with the `grilling` skill until its frontier is empty: problem, users, MVP scope, non-goals, constraints.
3. Fill `projects/{slug}/brief.md` section by section from what was settled. Anything left open goes under "Open questions for 01".
4. Show the owner the brief and ask for approval. Edit and re-show until they approve.

## Outputs
- `projects/{slug}/CONTEXT.md` (project record, status `briefing`)
- `projects/{slug}/brief.md`

## Check
The owner approves the brief in chat. Then run `uv run _tools/set_status.py {slug} --project active` (commits the record in Foundry) and go to [01_grill_with_docs](../01_grill_with_docs/CONTEXT.md) with feature `mvp`.
