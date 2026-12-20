# Vendored skills: where they come from and what Foundry changed

Skills are read by path (`.agents/skills/<name>/SKILL.md`) so any agent can follow them. `.claude/skills` is a symlink to this folder so Claude Code also finds them natively.

## Sources

| Skills | Source | Licence |
|---|---|---|
| `grill-me`, `grilling`, `grill-with-docs`, `domain-modeling`, `to-spec`, `to-tickets`, `implement`, `tdd`, `codebase-design`, `code-review` | `mattpocock/skills` at commit `61703f8f71d668e40369940cc95e0d758d02e67b`, flattened from `skills/<group>/<name>` | MIT, [LICENSE-mattpocock](LICENSE-mattpocock) |
| `icm-architect` | the owner's installed copy (`~/.agents/skills/icm-architect`), copied as real files | MIT, [icm-architect/LICENSE](icm-architect/LICENSE) |

`setup-matt-pocock-skills` is not vendored: stage 01 writes that setup from `_templates/product-repo/docs/agents/`, which was adapted from its templates. For a later move to GitHub Issues, start from its [issue-tracker-github.md](https://github.com/mattpocock/skills/blob/61703f8f71d668e40369940cc95e0d758d02e67b/skills/engineering/setup-matt-pocock-skills/issue-tracker-github.md) at the same commit.

## Local edits

Reapply these after any upstream refresh.

| Skill | Edit | Why |
|---|---|---|
| `grill-me`, `grill-with-docs`, `implement`, `tdd` | "Call the Skill tool with X" → "Read `.agents/skills/X/SKILL.md` in Foundry and follow it" | the Skill tool exists only in Claude Code |
| `implement` | final step "call code-review … commit fixes" → "do not review your own work; stage 06 reviews in a fresh context" | review must run cold, as a separate agent |
| `to-spec` | input may be "the grill summary file you were given" as well as the conversation | stages hand off through files |
| `to-spec`, `to-tickets`, `code-review` | "run `/setup-matt-pocock-skills`" → "read `docs/agents/issue-tracker.md`; stop if missing" | Foundry writes that file in stage 01 |
| `to-tickets` | local path `.scratch/<feature>/issues/` → the path in `issue-tracker.md` (`features/<feature>/tickets/`) | Foundry layout |
| `to-tickets` | local template: `**Status:**` and `**Blocked by:**` lines → YAML frontmatter (`id`, `title`, `status`, `blocked_by`) | the runner parses it; maps to GitHub labels later |
| `code-review` | spec search looks in `features/` instead of `.scratch/` | Foundry layout |

`codebase-design` is vendored only because `tdd` points to it.
