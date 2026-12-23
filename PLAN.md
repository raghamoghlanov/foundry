# PLAN.md: build plan for Foundry, an ICM software factory

Status: draft, awaiting owner approval. Temporary file: delete it when milestone M6 passes (git keeps it).

Foundry turns a polished idea into a working, private GitHub repository, and later adds features to that repository, through numbered stages that any coding agent can run. It is built with the Interpretable Context Methodology (ICM): folders carry the order, `CONTEXT.md` contracts carry each step, plain files carry all state.

---

## 1. What we are building

| | |
|---|---|
| **Factory** | This repository, renamed `foundry`. The only place the pipeline runs from. Every new project and every new feature starts here. |
| **Product repo** | One repository per project at `/Users/turbodizel/Home/github/<slug>/`, private on GitHub. It holds code plus its own knowledge (ADRs, glossary, specs, tickets), never stage contracts or skills. |
| **Agents** | Claude Code, Codex and Antigravity (`agy` CLI); other agents can be added later as a `[cli.*]` block. `AGENTS.md` is the entry file; `CLAUDE.md` is a one-line pointer. A `GEMINI.md` pointer is added only if M1 shows Antigravity does not read `AGENTS.md` (Gemini CLI itself is deprecated). |
| **Owner** | Approves at four checkpoints by talking to the agent, hears about failures only, unblocks stuck tickets by conversation. Never edits a ticket by hand. |

### The pipeline

| Stage | Skill(s) used | Runs | Produces (in the product repo unless noted) | Check |
|---|---|---|---|---|
| `00_grill_my_idea` | `grill-me` → `grilling` | interactive, cwd foundry | foundry `projects/<slug>/brief.md` | you approve the brief |
| `01_grill_with_docs` | `grill-with-docs` → `grilling` + `domain-modeling` | interactive | new project: creates the repo first. Then `features/<f>/grill.md`, `docs/adr/NNNN-*.md`, `GLOSSARY.md` | you confirm shared understanding |
| `02_scaffold_repository` | none (contract + stack template) | interactive, new projects only | scaffolded code, `CODING_STANDARDS.md`, `docs/agents/commands.md`, CI workflow | `install`, `check`, `build` all green |
| `03_to_spec` | `to-spec` | interactive | `features/<f>/spec.md` | you approve the spec |
| `04_to_tickets` | `to-tickets` | interactive | `features/<f>/tickets/NN-slug.md` | you approve the breakdown |
| `05_implement` | `implement` + `tdd` | headless, one fresh agent per ticket, cwd product repo | code on branch `NN-slug` | runner runs `install`/`check`/`build`; 3 attempts |
| `06_code_review` | `code-review` | headless, fresh agent, right after 05 | `features/<f>/tickets/NN-slug.review.md` (line 1 `pass` / `fail: <why>`) | pass rule below; 2 fix rounds |

- **New project** = 00 → 01 → 02 → 03 → 04 → ticket loop (05/06). The MVP is simply the first feature, `features/mvp/`.
- **New feature** for an existing project = 01 → 03 → 04 → ticket loop (05/06). Started from foundry.
- **Unblock** (`ops/unblock/`) is not a numbered stage: it runs whenever a ticket is `ready-for-human`.

---

## 2. Decisions (settled during the grilling session)

**Structure**
1. The pipeline runs only from Foundry. Product repos carry no stage copies and no skills.
2. Stage outputs land in the product repo, next to the code they describe. Foundry keeps one record per project (`projects/<slug>/`) that points at the repo. This breaks the ICM pipeline default (`stages/NN/output/`) on purpose; the root `CONTEXT.md` says so.
3. Handoffs between stages are files, never the chat transcript, so any agent can resume any stage.
4. One home per fact: feature and ticket status live only in the product repo. Foundry reads them with `_tools/status.py`.

**Skills**

5. Matt Pocock's skills (MIT), pinned to upstream commit `61703f8`, vendored into `foundry/.agents/skills/`. `.claude/skills` is a symlink to it. The `icm-architect` skill is copied there too (real files, not the `~/.agents` symlink).
6. Foundry-specific behaviour goes in stage contracts. Skills are edited only where they conflict with Foundry (list in §6), and every edit is recorded in `.agents/skills/UPSTREAM.md`.

**Repos and git**

7. Product repo created at the start of 01 (the grill writes ADRs into it). Private GitHub remote created then via `gh`.
8. Branch per ticket (`NN-slug`), reviewed as a diff against `main`, merged with `git merge --no-ff` on pass, branch deleted, `main` pushed. A failed ticket's branch is kept.
9. Foundry itself: renamed from `repo-master`, `git init`, private GitHub remote.

**Tickets and statuses**

10. Local markdown tracker in the product repo; GitHub Issues later by swapping `docs/agents/issue-tracker.md` for Matt's GitHub variant.
11. Ticket statuses (Matt's labels, so GitHub migration needs no renames): `ready-for-agent → in-progress → in-review → done`, or `ready-for-human`.
12. Feature status (the stage it is in now): `grilling → scaffolding (new projects only) → spec → tickets → building → done`.
13. Status changes are made only by the runner and by the agent running a stage or the unblock routine, never by hand.

**Checks**

14. Human checkpoints: 00, 01, 03, 04. You approve in chat; the agent advances the status line and commits.
15. Machine checks use the stack's own commands from `docs/agents/commands.md` (keys `install`, `check`, `build`). TypeScript defaults: `pnpm install --frozen-lockfile`, `pnpm check`, `pnpm build`. Never name the script `ci`: `pnpm ci` is a pnpm built-in (clean install), verified on pnpm 12.26.0.
16. Review passes when there is no breach of `CODING_STANDARDS.md` and no Spec finding (missing, wrong, or out-of-scope behaviour). Fowler smells are logged, never fail a review.
17. Caps: 3 implement attempts to get `check`/`build` green, then 2 fix rounds. Hitting either cap sends the ticket to `ready-for-human`.

**Running**

18. One ticket loop (05/06) at a time across all projects (lock file).
19. Each headless agent starts fresh with cwd = product repo; the runner passes the contract, the ticket path and the foundry path. Skills are read by absolute path from foundry.
20. Which CLI does each role is set in `_shared/foundry.toml` (`implement`, `review`). Default: Claude Code for both. Switching the reviewer to Codex is a one-line edit.
21. Permissions: allowlist, not bypass. Claude Code: `--permission-mode acceptEdits` plus `--allowedTools` from the stack's allowlist. Codex: `-s workspace-write` with network enabled for installs. Antigravity: `--mode accept-edits` plus `--sandbox`, with the allowlist passed through `--settings` if its settings support one (checked in M5). A command outside the list leaves the ticket stuck, with the reason; widening the list happens in unblock, with your approval.
22. Notifications: macOS notification plus `features/<f>/run-log.md`, through one `_tools/notify.py`. Telegram is a follow-up.

**Tooling**

23. Foundry's tools are Python, managed by `uv` (a `pyproject.toml` at the foundry root, run as `uv run _tools/<tool>.py`). Third-party packages allowed where they earn it (PyYAML for frontmatter).
24. Templates are copied once; each product repo owns its copy. A sync script is a follow-up.

**Stacks**

25. A stack is a set of technologies per language (TypeScript/Node: pnpm, Turborepo if monorepo, Biome, Prisma, Vitest). Chosen during grilling and recorded as an ADR. The agent scaffolds by current best practice for those technologies. TypeScript/Node is the first stack template; its `CODING_STANDARDS.md` starts as a stub you fill later.

---

## 3. Foundry tree

```
foundry/
├─ AGENTS.md                    entry: identity, boot routine, routing table (<60 lines)
├─ CLAUDE.md                    "@AGENTS.md" (one-line pointer)
├─ CONTEXT.md                   the pipeline on one screen: stages, statuses, handoffs, broken invariants
├─ PLAN.md                      this file (temporary)
├─ CODING_STANDARDS.md          how the code in _tools/ is written
├─ pyproject.toml, uv.lock      uv project for _tools/
├─ .gitignore                   .run/, .venv/
├─ stages/
│  ├─ 00_grill_my_idea/CONTEXT.md
│  ├─ 01_grill_with_docs/CONTEXT.md
│  ├─ 02_scaffold_repository/CONTEXT.md
│  ├─ 03_to_spec/CONTEXT.md
│  ├─ 04_to_tickets/CONTEXT.md
│  ├─ 05_implement/CONTEXT.md
│  └─ 06_code_review/CONTEXT.md
├─ ops/
│  └─ unblock/CONTEXT.md        talk a ready-for-human ticket back to ready-for-agent
├─ projects/                    record library: one folder per project (ignored by git)
│  ├─ _index.md                 generated (uv run _tools/icm/write_index.py projects)
│  └─ <slug>/
│     ├─ CONTEXT.md             record frontmatter: status, repo, remote, stack, created
│     └─ brief.md               00 output
├─ _shared/                     factory reference: stable across runs
│  ├─ foundry.toml              repos_root, roles (implement/review), CLI command templates, caps, timeouts, notify channels
│  ├─ review-policy.md          the pass rule and caps, one home (contracts 05/06 link here)
│  └─ stacks/
│     └─ typescript-node/
│        ├─ STACK.md            technologies, when to pick each, scaffolding guidance, test-DB policy
│        ├─ CODING_STANDARDS.md copied to the product repo in 02 (stub for now)
│        ├─ commands.md         default install/check/build, copied to docs/agents/commands.md
│        └─ allowlist.toml      commands headless agents may run for this stack
├─ _templates/
│  ├─ project/                  CONTEXT.md, brief.md
│  ├─ product-repo/             ICM skeleton stamped in 01
│  │  ├─ AGENTS.md  CLAUDE.md
│  │  ├─ docs/agents/issue-tracker.md   local-markdown tracker (adapted from Matt's)
│  │  ├─ docs/agents/domain.md          single-context layout (from Matt's)
│  │  └─ features/.gitkeep
│  ├─ feature/                  feature.md, grill.md, run-log.md
│  └─ review.md                 review verdict shape (the ticket template lives in the to-tickets skill)
├─ .agents/skills/              vendored skills (see §6) + UPSTREAM.md + LICENSE-mattpocock
├─ .claude/skills -> ../.agents/skills
├─ _tools/
│  ├─ status.py                 boot report across all projects
│  ├─ new_project.py            stamp projects/<slug>/ from _templates/project
│  ├─ create_repo.py            stamp product-repo, git init, first commit, gh repo create --private --push
│  ├─ new_feature.py            stamp features/<f>/ from _templates/feature
│  ├─ set_status.py             change a status line, commit, push (stages and unblock use it)
│  ├─ check_repo.py             run install/check/build from commands.md, write the verdict
│  ├─ run_tickets.py            the ticket loop (05/06)
│  ├─ notify.py                 macOS now, Telegram later
│  ├─ icm/                      links.py, write_index.py: from icm-architect, rewritten for readability
│  ├─ core/                     shared helpers, one topic per file
│  └─ tests/                    pytest for the commands, with a fake agent CLI; icm/ and core/ hold their own tests/
└─ .run/                        gitignored: lock file, scaffold check reports, raw agent transcripts per ticket attempt
```

## 4. Product repo tree

```
<slug>/
├─ AGENTS.md                    routes to: commands, standards, glossary, ADRs, features. States "work is driven from foundry"
├─ CLAUDE.md                    one-line pointer
├─ CODING_STANDARDS.md          from the stack template
├─ GLOSSARY.md                  created lazily by domain-modeling
├─ .github/workflows/ci.yml     runs install + check + build on push
├─ docs/
│  ├─ adr/0001-<slug>.md        Matt's ADR format
│  └─ agents/
│     ├─ issue-tracker.md       where specs and tickets live, frontmatter schema
│     ├─ domain.md              glossary + ADR consumer rules
│     └─ commands.md            install / check / build
├─ features/
│  └─ <feature>/
│     ├─ feature.md             status line
│     ├─ grill.md               01 handoff: decisions, open edges, links to ADRs
│     ├─ spec.md                03
│     ├─ run-log.md             one line per ticket outcome
│     └─ tickets/
│        ├─ 01-<slug>.md        frontmatter: id, title, status, blocked_by
│        └─ 01-<slug>.review.md 06 verdict + Standards / Spec findings
└─ <stack layout>               apps/, packages/, src/ … normal for the stack, not ICM-numbered
```

The product repo is itself an ICM (Record library form): `AGENTS.md` is the catalog, `features/` and `docs/adr/` are shelves, every feature and ticket carries one status line. Its code follows the stack's own conventions.

**Ticket file** (replaces Matt's `**Status:**` body line with frontmatter the runner can parse):

```markdown
---
id: "03"
title: Invoice totals include tax
status: ready-for-agent
blocked_by: ["01", "02"]
---
# 03: Invoice totals include tax

**What to build:** …

- [ ] Acceptance criterion 1

## Stuck        (written by the runner when it gives up)
## Comments       (decisions from unblock conversations)
```

---

## 5. Stage contracts (what each `CONTEXT.md` says)

Each contract follows the ICM stage template: Inputs (working / reference, exact paths), Process, Outputs, Check. `$FOUNDRY` = foundry root, `$REPO` = product repo path from `projects/<slug>/CONTEXT.md`. Contracts stay under ~8k tokens with inputs, except 05/06, which read code (that break is written in their contracts).

**00_grill_my_idea**
- Inputs: your idea (chat), `_templates/project/`, `.agents/skills/grill-me/`.
- Process: `uv run _tools/new_project.py <slug>`; grill until the frontier is empty; write the brief (problem, users, MVP scope, non-goals, project name/slug).
- Output: `projects/<slug>/brief.md`, `CONTEXT.md` status `briefing`.
- Check: you approve → project status `active`, feature `mvp` queued for 01.

**01_grill_with_docs**
- Inputs: `projects/<slug>/brief.md` (new project) or the feature request (chat); `$REPO/GLOSSARY.md`, `$REPO/docs/adr/`, code (existing project); `.agents/skills/grill-with-docs/`.
- Process: new project → `uv run _tools/create_repo.py <slug>` first. Stamp `features/<f>/` from `_templates/feature/` (status `grilling`). Grill; write ADRs and glossary terms as decisions land. New projects must settle the stack here (ADR) and name a stack template under `_shared/stacks/`.
- Output: `features/<f>/grill.md`, ADRs, `GLOSSARY.md`. Commit to `main`, push.
- Check: you confirm shared understanding → status `scaffolding` (new project) or `spec`.

**02_scaffold_repository** (new projects only)
- Inputs: `$REPO/docs/adr/` (stack decisions), `_shared/stacks/<stack>/STACK.md`, `CODING_STANDARDS.md`, `commands.md`.
- Process: if the stack template is missing, draft one and get your approval first (the factory grows). Scaffold with official generators where they exist and current best practice for the chosen technologies. Define the `check` (typecheck + lint + test) and `build` scripts. Copy `CODING_STANDARDS.md`, write `docs/agents/commands.md`, add the CI workflow.
- Output: scaffold committed and pushed.
- Check: `uv run _tools/check_repo.py <slug>` green (3 attempts) → status `spec`. Otherwise stop and tell you.

**03_to_spec**
- Inputs: `features/<f>/grill.md`, `GLOSSARY.md`, ADRs, code; `.agents/skills/to-spec/`.
- Process: synthesize the spec from `grill.md` (not from chat); agree the test seams with you.
- Output: `features/<f>/spec.md`. Commit, push.
- Check: you approve → status `tickets`.

**04_to_tickets**
- Inputs: `features/<f>/spec.md`, ADRs, code; `$REPO/docs/agents/issue-tracker.md`; `.agents/skills/to-tickets/`.
- Process: vertical tracer-bullet slices, each sized for one fresh context, with its blockers named; quiz you on granularity and blockers.
- Output: `features/<f>/tickets/NN-slug.md` (`ready-for-agent`). Commit, push.
- Check: you approve → status `building`; the agent offers to start `uv run _tools/run_tickets.py <slug> <f>` in the background.

**05_implement** (headless, prompt built by the runner)
- Inputs: the ticket, `features/<f>/spec.md`, `CODING_STANDARDS.md`, `docs/agents/commands.md`, ADRs/glossary as needed; `$FOUNDRY/.agents/skills/implement/`, `tdd/`. On a retry: the failing command output. On a fix round: the `review.md` findings.
- Process: TDD at the spec's seams; run `check` often; commit on the ticket branch. Never edit status lines, never push, never merge.
- Output: commits on `NN-slug`.
- Check: the runner (not the agent) runs `install`/`check`/`build`.

**06_code_review** (headless, fresh context)
- Inputs: `git diff --merge-base main` on the ticket branch, the ticket, `spec.md`, `CODING_STANDARDS.md`, `_shared/review-policy.md`; `$FOUNDRY/.agents/skills/code-review/`.
- Process: Matt's two axes (Standards, Spec). Parallel sub-agents where the CLI supports them, otherwise sequential (Standards first). No code changes.
- Output: `tickets/NN-slug.review.md`, line 1 `pass` or `fail: <why>`, then `## Standards` and `## Spec`.
- Check: the runner reads line 1.

**ops/unblock**
- Inputs: `uv run _tools/status.py`, the stuck ticket (`## Stuck`), its `review.md`, the last transcripts in `.run/`.
- Process: explain why it is stuck and propose options; agree a way forward with you. Then the agent records the decision under `## Comments`, adjusts acceptance criteria, writes an ADR if the decision qualifies, widens `allowlist.toml` if you approved a command, and decides keep-branch or reset-branch.
- Output: ticket back to `ready-for-agent`, committed. Offers to restart the loop.

### Boot routine (in `AGENTS.md`)

On every start, any agent runs `uv run _tools/status.py`, then:
1. Any `ready-for-human` ticket → offer `ops/unblock`.
2. Any feature mid-stage → offer to resume the stage its status names.
3. Otherwise ask: new idea (00), new feature for an existing project (01), or continue a loop.

---

## 6. Skills to vendor and edits

From `mattpocock/skills@61703f8`: `productivity/grill-me`, `productivity/grilling`, `engineering/grill-with-docs`, `engineering/domain-modeling` (with `ADR-FORMAT.md`, `GLOSSARY-FORMAT.md`), `engineering/to-spec`, `engineering/to-tickets`, `engineering/implement`, `engineering/tdd` (with `mocking.md`, `tests.md`), `engineering/code-review`. `engineering/setup-matt-pocock-skills` is not vendored; its tracker templates are linked at the pinned commit from `UPSTREAM.md`. Plus `icm-architect` from `~/.agents/skills/icm-architect`. Flattened into `.agents/skills/<name>/`.

| Skill | Edit | Why |
|---|---|---|
| all that say "Call the Skill tool with X" | → "Read and follow `.agents/skills/X/SKILL.md` in foundry" | Skill tool is Claude-Code-only |
| `to-spec` | input is "the conversation **or the grill file you were given**" | handoff by file |
| `to-tickets` | hardcoded `.scratch/<feature>/issues/` → "the path in `docs/agents/issue-tracker.md`"; local template uses frontmatter (`id`, `title`, `status`, `blocked_by`) | Foundry paths; runner parses it |
| `implement` | drop the final "call code-review" step; commit to the current branch only | review runs separately in a fresh context (06) |
| upstream `issue-tracker-local.md` (not vendored) | paths → `features/<f>/spec.md`, `features/<f>/tickets/NN-slug.md`; frontmatter status | becomes the product `docs/agents/issue-tracker.md` template |

`code-review` stays as upstream: the fixed point (`main`), the sequential fallback and the verdict line come from the 06 contract. Each edit is logged in `.agents/skills/UPSTREAM.md` so a later upstream refresh can reapply them.

---

## 7. The runner (`_tools/run_tickets.py`)

```
uv run _tools/run_tickets.py <project> <feature> [--ticket NN]

take .run/lock (refuse if a live loop holds it)
repo ← projects/<project>/CONTEXT.md; require clean main; pull
cmds ← $REPO/docs/agents/commands.md; cfg ← _shared/foundry.toml
loop:
  t ← lowest-numbered ticket with status ready-for-agent and every blocked_by done
  none left → finish
  status in-progress (commit on main); checkout/create branch NN-slug
  for attempt 1..3:                              # implement
      run agent(role=implement, contract 05, ticket, last failure)
      run install, check, build ourselves → green? break
  not green → mark_stuck(t, "check/build", last output); continue
  status in-review
  for round 0..2:                                # review
      run agent(role=review, contract 06) → review.md line 1
      pass → break
      round < 2 → run agent(implement, fix mode, review.md); re-run check/build (red → stuck)
  fail → mark_stuck(t, "review", review.md); continue
  merge --no-ff into main; delete branch; push; status done; run-log line; commit + push
finish: check + build on main; feature done if every ticket done; notify summary; release lock

mark_stuck(t, why, evidence): write ## Stuck, status ready-for-human, run-log line, commit on main, notify
```

- Agent invocation is a template from `foundry.toml`, so adding a CLI is config, not code:

```toml
repos_root = "/Users/turbodizel/Home/github"

[roles]
implement = "claude"
review    = "claude"

[caps]
implement_attempts = 3
review_fix_rounds  = 2
agent_timeout_min  = 45

[cli.claude]
cmd = ["claude", "-p", "{prompt}", "--add-dir", "{foundry}",
       "--permission-mode", "acceptEdits", "--allowedTools", "{allowlist}"]

[cli.codex]
cmd = ["codex", "exec", "-C", "{repo}", "--add-dir", "{foundry}",
       "-s", "workspace-write", "-c", "sandbox_workspace_write.network_access=true", "{prompt}"]

[cli.agy]
cmd = ["agy", "-p", "{prompt}", "--add-dir", "{foundry}",
       "--mode", "accept-edits", "--sandbox", "--settings", "{agy_settings}"]

[notify]
channels = ["macos"]
```

- Only the runner changes ticket status, merges and pushes during the loop. Agents edit code and commit on their branch.
- Raw transcripts go to `.run/logs/<project>/<feature>/<NN>-<step>-<n>.log` for unblock to read.
- Tested with a fake CLI (`[cli.fake]`, a script that makes scripted edits) so the loop, caps, merge and stuck paths are covered by pytest without calling a model.

---

## 8. Build milestones

Each milestone ends at a check. Nothing starts until the previous one passes.

| # | Milestone | Done when |
|---|---|---|
| M0 | **Prerequisites and rename.** Install `uv` (not on this machine yet; system Python is 3.9, `uv` brings 3.12+). Rename `repo-master` → `foundry`, reopen the T3 project at the new path. `git init`, commit `PLAN.md`, `gh repo create foundry --private --source . --push`. | remote shows the first commit |
| M1 | **Skeleton and catalog.** `AGENTS.md`, pointers, root `CONTEXT.md`, folder tree, `foundry.toml`, `pyproject.toml`, `links.py` + `write_index.py` copied. | walk test passes; `uv run _tools/icm/links.py` passes |
| M2 | **Vendor skills.** Fetch `61703f8`, copy the list in §6 plus `icm-architect`, license, `UPSTREAM.md`, apply edits, symlink `.claude/skills`. | no "Skill tool" left in the tree; every edit listed in `UPSTREAM.md` |
| M3 | **Templates and first stack.** `_templates/*`, product-repo skeleton, `_shared/stacks/typescript-node/*`, `review-policy.md`. | stamping a dummy repo by hand passes the product walk test |
| M4 | **Interactive stages and tools.** Contracts 00–04 and `ops/unblock`; `new_project.py`, `create_repo.py`, `check_repo.py`, `status.py`; boot routine in `AGENTS.md`. | pytest green; a cold agent opening foundry follows the boot routine |
| M5 | **Runner.** Contracts 05/06, `run_tickets.py`, `notify.py`, fake-CLI tests for: happy path, check failure ×3, review fail ×2, blocker ordering, lock held. | pytest green |
| M6 | **End-to-end dry run** on a toy idea (e.g. a small TypeScript CLI) with Claude Code, then one ticket reviewed by Codex. Fix the structure where it fails, then delete `PLAN.md`. | toy repo on GitHub with a merged MVP; walk test passes in both repos |

## 9. Follow-ups (not in this build)

1. Telegram notifications (send-only): bot token in macOS Keychain, one `telegram` channel in `notify.py`.
2. Two-way Telegram (unblock by replying): needs a long-running listener.
3. GitHub Issues as tracker: swap `docs/agents/issue-tracker.md`, map frontmatter to labels and native blocking links.
4. Template sync script for existing product repos.
5. Parallel loops (worktrees, per-project locks).
6. More stacks (Python with `uv`, …); fill the TypeScript `CODING_STANDARDS.md`.

## 10. Risks and limits

- **Headless flags drift** between CLI versions. Verified now: Claude Code 2.1.351 (`-p`, `--add-dir`, `--allowedTools`, `--permission-mode`), Codex 0.178.0 (`exec`, `-C`, `--add-dir`, `-s`, `-c`), Antigravity `agy` 1.6.0 (`-p`, `--add-dir`, `--mode`, `--sandbox`, `--settings`, `--print-timeout`). Not verified yet: the Codex network setting and whether `agy --settings` accepts a command allowlist. `foundry.toml` keeps them in one place.
- **Allowlist friction**: early runs will leave tickets stuck on missing commands. Expected; each one is widened once, in unblock.
- **Stacks that need services** (Prisma + a database) need a test-database policy in `STACK.md` (e.g. Docker Postgres or SQLite for tests) before the first such project.
- **Cost and time**: each ticket is at least two fresh agent runs. Ticket size (one fresh context) keeps each bounded; `agent_timeout_min` caps runaways.
- **ICM's limit**: sequential, checked work. Parallel multi-agent work and real-time collaboration are outside it (follow-up 5).
