---
type: policy
---
# Review policy - when a ticket passes

The one home for the pass rule and the caps. Stage 05, stage 06, the runner and unblock all point here.

## Pass rule
A review writes `pass` on line 1 of the ticket's `.review.md` only when both axes are clean:

1. **Standards:** no breach of a rule written in the repo's `CODING_STANDARDS.md` (or another standards file the `code-review` skill finds).
2. **Spec:** no Spec finding of any kind (a requirement or acceptance criterion missing or partial, behaviour nobody asked for, or a requirement implemented wrongly), checked against the ticket and `spec.md`.

Not blocking:
- Smells from the code-review baseline (Mysterious Name, Feature Envy, …). They are judgement calls: list them under Standards, marked "smell".
- Anything tooling already enforces (types, lint, formatting, tests): the runner's `check` covers it.

Otherwise line 1 is `fail: <the most important finding, in one line>`.

## Caps
Values live in `_shared/foundry.toml` under `[caps]`.

| Cap | Default | After it is hit |
|---|---|---|
| `implement_attempts` | 3 | tries to get `check` and `build` green; then `ready-for-human` |
| `review_fix_rounds` | 2 | fix-and-re-review rounds after a failed review; then `ready-for-human` |
| `agent_timeout_min` | 45 | one agent run; a timeout counts as a failed attempt |

A command an agent needed but was not allowed to run also sends the ticket to `ready-for-human`, with the command named in `## Blocked`.
