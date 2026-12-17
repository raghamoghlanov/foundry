fail: {one line: the most important finding; or replace this whole line with: pass}
# Review: {NN} {title}

Diff: `git diff --merge-base main` on branch `{branch}`. Policy: Foundry's `_shared/review-policy.md`.

## Standards
{Each finding: file and hunk, the rule broken (file + rule), hard or judgement call. Smells are listed here, marked "smell", and never fail the review.}

## Spec
{Each finding: missing or partial requirement, behaviour not asked for, or wrong implementation, quoting the spec or acceptance-criterion line.}

## Summary
{Findings per axis and the worst issue within each axis.}
