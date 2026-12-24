---
type: stage
---
# 06_code_review - review one ticket cold

One job: judge one ticket's diff against the coding standards and the spec, and write a verdict. You run headless in a fresh context, started by `_tools/run_tickets.py` in `{repo}` on branch `{branch}`; nobody will answer questions. You change no code.

## Inputs
- Working (this run): the diff `git diff --merge-base main` and commits `git log main..HEAD --oneline` on `{branch}`
- Working (this run): the ticket `{ticket}` and `{repo}/features/{feature}/spec.md`
- Reference (every run): `{repo}/CODING_STANDARDS.md`
- Reference (every run): `{foundry}/.agents/skills/code-review/SKILL.md`, `{foundry}/_shared/review-policy.md`, `{foundry}/_templates/review.md`

Do NOT load: other tickets, `grill.md`, the implementer's transcripts.

## Process
Run each shell command on its own, without `&&`, `;` or pipes: one command outside the allowlist can end the whole run. Read files with your file tools, not the shell.

1. Follow `code-review` with fixed point `main` and the ticket plus `spec.md` as the spec. Run the Standards and Spec axes as parallel sub-agents if you can start them; otherwise run them one after the other, Standards first, finishing each report before starting the next.
2. Apply `_shared/review-policy.md` to decide `pass` or `fail`.
3. Write the review to `{review_out}` in the shape of `_templates/review.md`: line 1 is exactly `pass` or `fail: <the most important finding>`.
4. Do not edit, commit or stage anything in `{repo}`.

## Outputs
- `{review_out}` (the runner commits it next to the ticket as `NN-slug.review.md`)

## Check
The runner reads line 1 of `{review_out}`. `pass` merges the ticket; `fail` sends the review to [05](../05_implement/CONTEXT.md) as mode `fix`, up to the cap in `_shared/review-policy.md`.
