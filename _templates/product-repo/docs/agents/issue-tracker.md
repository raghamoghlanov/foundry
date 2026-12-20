# Issue tracker: local markdown

Specs and tickets for this repo live as markdown files under `features/`. Adapted from Matt Pocock's `issue-tracker-local.md` for Foundry.

## Layout
- One feature per directory: `features/<feature-slug>/`
- Feature status: `features/<feature-slug>/feature.md`, frontmatter `status:`
- Grill summary (input to the spec): `features/<feature-slug>/grill.md`
- The spec: `features/<feature-slug>/spec.md`
- Tickets: one file per ticket at `features/<feature-slug>/tickets/<NN>-<slug>.md`, numbered from `01` in dependency order (blockers first). Never one combined file.
- Review verdicts: `features/<feature-slug>/tickets/<NN>-<slug>.review.md`
- Run log: `features/<feature-slug>/run-log.md`

## Ticket file

```markdown
---
id: "03"
title: Invoice totals include tax
status: ready-for-agent
blocked_by: ["01", "02"]
---
# 03: Invoice totals include tax

**What to build:** the end-to-end behaviour, from the user's perspective.

- [ ] Acceptance criterion 1
```

- `status` is one of `ready-for-agent`, `in-progress`, `in-review`, `ready-for-human`, `done`.
- `blocked_by` lists ticket ids; `[]` means it can start immediately. A ticket is unblocked when every listed ticket is `done`.
- When Foundry's runner gives up on a ticket it adds a `## Blocked` section. Decisions from unblock conversations go under `## Comments` at the bottom.

## When a skill says "publish to the issue tracker"
Write the file at the path above, creating directories as needed. A spec needs no label.

## When a skill says "fetch the relevant ticket"
Read the file at the referenced path.

## Moving to GitHub Issues later
Replace this file with Matt Pocock's [issue-tracker-github.md](https://github.com/mattpocock/skills/blob/61703f8f71d668e40369940cc95e0d758d02e67b/skills/engineering/setup-matt-pocock-skills/issue-tracker-github.md), and map: `status` → the label of the same name, `blocked_by` → native blocking links, `## Comments` → issue comments.
