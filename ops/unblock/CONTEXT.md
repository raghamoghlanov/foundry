---
type: op
---
# unblock - talk a stuck ticket back into the ticket loop

One job: understand why a ticket is `ready-for-human`, agree a way forward with the owner, and requeue it. The owner only talks; you make every change.

## Inputs
- Working (this run): the output of `uv run _tools/status.py`
- Working (this run): the ticket `{repo}/features/{feature}/tickets/NN-slug.md` (its `## Stuck` section) and `NN-slug.review.md` if present
- Working (this run): the newest transcripts in `.run/logs/{slug}/{feature}/` for that ticket
- Working (this run): `{repo}/features/{feature}/spec.md`
- Reference (every run): `_shared/review-policy.md`

Do NOT load: other tickets' transcripts, other projects.

## Process
1. Explain in plain words what failed and why, and propose two or three ways forward (clarify the ticket, change acceptance criteria, split it, allow a command, fix something by hand together).
2. Agree one with the owner. Then make the changes yourself:
   - record the decision under `## Comments` in the ticket (date, what was decided, why);
   - adjust acceptance criteria or split the ticket if agreed;
   - write an ADR if the decision qualifies (`.agents/skills/domain-modeling/ADR-FORMAT.md`);
   - add a command to `_shared/stacks/{stack}/allowlist.toml` only with the owner's explicit yes, and commit Foundry;
   - keep the ticket branch `NN-slug` to continue from it, or delete it (`git -C {repo} branch -D NN-slug`) to start clean.
3. Move the `## Stuck` section under `## Comments` as history.

## Outputs
- The updated ticket, any ADR, any allowlist change

## Check
The owner agrees the ticket is ready. Then run `uv run _tools/set_status.py {slug} {feature} --ticket NN ready-for-agent -m "{feature}: ticket NN unblocked"` and offer to restart the loop: `uv run _tools/run_tickets.py {slug} {feature}`.
