---
type: stage
---
# 04_to_tickets - cut the spec into tickets

One job: break the approved spec into tracer-bullet tickets, each small enough for one fresh agent, with its blockers named.

## Inputs
- Working (this run): `{repo}/features/{feature}/spec.md`, `{repo}/AGENTS.md` (its code map says which code to open), `{repo}/docs/adr/`, the code
- Reference (every run): `.agents/skills/to-tickets/SKILL.md`, `{repo}/docs/agents/issue-tracker.md`

Do NOT load: `grill.md` (the spec supersedes it), other features.

## Process
1. Follow `to-tickets`: draft vertical slices, quiz the owner on granularity and blockers, iterate until approved.
2. Write one file per ticket at `{repo}/features/{feature}/tickets/NN-slug.md` with frontmatter `id`, `title`, `status: ready-for-agent`, `blocked_by`, numbered blockers first.
3. Run `uv run _tools/status.py` and confirm the tickets appear with no unknown statuses.

## Outputs
- `{repo}/features/{feature}/tickets/NN-slug.md`, one per ticket

## Check
The owner approves the breakdown. Then run `uv run _tools/set_status.py {slug} {feature} building` (commits, pushes) and offer to start the ticket loop in the background: `uv run _tools/run_tickets.py {slug} {feature}`. The owner hears back only through notifications.
