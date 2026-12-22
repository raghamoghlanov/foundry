---
type: stage
---
# 03_to_spec - write the feature spec

One job: turn the grill summary into a spec the owner approves.

## Inputs
- Working (this run): `{repo}/features/{feature}/grill.md`
- Working (this run): `{repo}/AGENTS.md` (its code map says which code to open), `{repo}/GLOSSARY.md`, `{repo}/docs/adr/`, the code
- Reference (every run): `.agents/skills/to-spec/SKILL.md`, `{repo}/docs/agents/issue-tracker.md`

Do NOT load: the chat history of stage 01 (`grill.md` is the handoff), other features, tickets.

## Process
1. If `grill.md` is missing or still holds template placeholders, stop and say so.
2. Follow `to-spec`, using `grill.md` as "the conversation". Agree the test seams with the owner as the skill says.
3. Write `{repo}/features/{feature}/spec.md` and show it to the owner.

## Outputs
- `{repo}/features/{feature}/spec.md`

## Check
The owner approves the spec. Then run `uv run _tools/set_status.py {slug} {feature} tickets` (commits on `main`, pushes) and go to [04_to_tickets](../04_to_tickets/CONTEXT.md).
