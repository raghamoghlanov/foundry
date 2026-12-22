---
type: stage
---
# 05_implement - build one ticket on its branch

One job: make one ticket's acceptance criteria true, test-first, in commits on the ticket branch. You run headless, started by `_tools/run_tickets.py` in `{repo}` on branch `{branch}`; nobody will answer questions.

## Inputs
- Working (this run): the ticket `{ticket}`
- Working (this run): `{repo}/features/{feature}/spec.md`
- Working (retry or fix): `{evidence}`: the failing command output (mode `retry`) or the failed review (mode `fix`)
- Reference (every run): `{repo}/CODING_STANDARDS.md`, `{repo}/docs/agents/commands.md`, `{repo}/docs/agents/domain.md`
- Reference (every run): `{foundry}/.agents/skills/implement/SKILL.md`, `{foundry}/.agents/skills/tdd/SKILL.md`
- Reference (every run): `{foundry}/_shared/review-policy.md` (what the review after you will check)

Do NOT load: other tickets, other features, `grill.md`, earlier review files of other tickets.

## Process
1. Read the ticket and state its id and title. In mode `retry` or `fix`, read `{evidence}` first and fix exactly what it names.
2. Follow `implement` and `tdd`: tests at the spec's seams, typecheck and single test files often, the full `check` command once at the end.
3. Commit on `{branch}` with messages that start `{ticket_id}: `. Leave no uncommitted changes.
4. Never edit any status line, `feature.md`, `run-log.md` or review file. Never push, merge, rebase, reset or switch branches: the runner does all of that.
5. If you cannot finish (a command you need is not allowed, the ticket contradicts the spec or an ADR), stop and say why in one paragraph as your final message. The runner records it.

## Outputs
- Commits on `{branch}`

## Check
The runner, not you, runs `install`, `check` and `build` from `docs/agents/commands.md`. Green moves the ticket to review ([06](../06_code_review/CONTEXT.md)); red comes back to you as mode `retry`, up to the cap in `_shared/review-policy.md`.
