# Foundry

Foundry is a software factory for coding agents. You bring an idea. Foundry grills it into a brief, opens a private GitHub repository, scaffolds the stack, writes a spec, cuts it into tickets, and then builds, reviews and merges each ticket unattended. After the first release it keeps going: every new feature for that project starts here and runs through the same pipeline.

It is built with the **Interpretable Context Methodology (ICM)**. Numbered folders set the order of work. A `CONTEXT.md` contract tells the agent what to do at each stage. Plain files hold all the state. No orchestration framework or database is involved, and any agent that can read files and run a shell can do the work. Claude Code is the tested agent. Codex and Antigravity are configured but experimental (see [Supported agents](#supported-agents)).

- [Architecture](#architecture)
- [Why ICM](#why-icm)
- [The pipeline](#the-pipeline)
- [How a new project is created and worked on](#how-a-new-project-is-created-and-worked-on)
- [Tools](#tools)
- [Templates](#templates)
- [Shared reference and stacks](#shared-reference-and-stacks)
- [Skills](#skills)
- [How to use](#how-to-use)
- [Working on Foundry itself](#working-on-foundry-itself)
- [Roadmap](#roadmap)
- [License](#license)

---

## Architecture

Foundry splits the work into two kinds of repository.

| | What it is | What it holds |
|---|---|---|
| **Factory** | this repository | stage contracts, skills, templates, stack templates, tools, configuration. Stable across runs. |
| **Product repo** | one repository per project, created by Foundry under `repos_root` (set in [`_shared/foundry.toml`](_shared/foundry.toml)), private on GitHub | the code, plus its own knowledge: ADRs, glossary, feature specs, tickets, reviews, run logs. Never stage contracts or skills. |

The pipeline runs only from Foundry. A product repo knows it is driven from Foundry (its `AGENTS.md` says so) but it carries no copy of the pipeline.

```mermaid
flowchart LR
    owner([Owner]) -- talks to --> agent[Coding agent<br/>in Foundry]
    agent -- reads --> contracts[stages/NN/CONTEXT.md]
    agent -- runs --> tools[_tools/*.py]
    tools -- stamp --> templates[_templates/]
    tools -- create & commit --> repo[(Product repo<br/>features/, docs/adr/, code)]
    tools -- write --> record[projects/slug/]
    runner[run_tickets.py] -- starts fresh headless agents --> repo
    runner -- notifies --> owner
```

<details>
<summary><strong>The context layers</strong></summary>

Every agent session loads a small, predictable stack of files, from general to specific:

| Layer | File | Question it answers |
|---|---|---|
| L0 | [`AGENTS.md`](AGENTS.md) (`CLAUDE.md` points to it) | Where am I, and where do I go given what just happened? |
| L1 | [`CONTEXT.md`](CONTEXT.md) | What is the pipeline, and where does each status live? |
| L2 | `stages/NN_*/CONTEXT.md` | What do I do in this stage: inputs, process, outputs, check? |
| L3 | `_shared/`, `.agents/skills/`, `_templates/` | What rules and recipes apply? (the factory) |
| L4 | `projects/{slug}/`, the product repo | What am I working on? (the project) |

The stage contract (L2) is the control point. Its **Inputs** list names exactly which files to load and its **Do NOT load** line names what to leave out, so what an agent sees at each stage is written down where anyone can read and change it.

</details>

<details>
<summary><strong>Folder map</strong></summary>

| Folder | What it holds |
|---|---|
| [`stages/`](stages/) | the pipeline, `00` to `07`, one `CONTEXT.md` contract each |
| [`ops/unblock/`](ops/unblock/CONTEXT.md) | talking a stuck ticket back into the ticket loop |
| `projects/` | the project records: brief, repo path, status. Kept on this machine, ignored by git |
| [`_shared/`](_shared/) | factory reference: `foundry.toml`, the review policy, stack templates |
| [`_templates/`](_templates/) | blank starters the tools stamp out |
| [`_tools/`](_tools/) | Python scripts, run with `uv run _tools/<name>.py` |
| [`.agents/skills/`](.agents/skills/) | vendored agent skills (`.claude/skills` is a symlink to it) |
| `.run/` | runtime only: the run locks and agent transcripts under `.run/logs/`. Ignored by git |

</details>

<details>
<summary><strong>Where state lives</strong></summary>

All state is frontmatter in markdown files, and each status has exactly one home:

| Thing | Where its status lives | Values |
|---|---|---|
| project | `projects/{slug}/CONTEXT.md` | `briefing` → `active` → `archived` |
| feature | `{repo}/features/{feature}/feature.md` | `grilling` → `scaffolding` (new projects only) → `spec` → `tickets` → `building` → `done` |
| ticket | `{repo}/features/{feature}/tickets/NN-slug.md` | `ready-for-agent` → `in-progress` → `in-review` → `done`, or `ready-for-human` |

A feature's status names the stage it is in now, so `status.py` can always say what comes next. Feature and ticket status changes are commits in the product repo, which makes its git history the audit log.

</details>

---

## Why ICM

ICM ([paper](https://arxiv.org/abs/2603.16021)) replaces orchestration code with structure. Here is what that buys Foundry:

- **You can read the system's state.** Open any folder and you can see where things stand. A feature's `feature.md` tells you its stage, a ticket's frontmatter tells you whether it is waiting, running or stuck, and `run-log.md` tells you what happened. There is no hidden queue or database to inspect.
- **Each stage loads only what it needs.** Every contract lists its inputs and what not to load, so a stage's context stays small (about 8k tokens for the conversational stages). A single prompt covering the whole pipeline would carry 30–50k tokens, most of them irrelevant to the stage at hand.
- **Agents are interchangeable.** The pipeline is markdown and shell commands. `AGENTS.md` is the entry file every major agent reads, and choosing which CLI implements or reviews is a one-line change in `foundry.toml`.
- **Any session can resume any stage.** Stages hand off through files (`brief.md` → `grill.md` → `spec.md` → tickets), never through chat history. Close the session, come back next week with a different agent, and `status.py` tells it where to pick up.
- **Every stage ends at a stage check.** A person approves, a script passes, or a reviewer writes `pass`. A wrong turn is caught before the next stage builds on it.
- **The structure documents itself.** Reading `AGENTS.md`, `CONTEXT.md` and the stage contracts top to bottom explains the whole factory without running anything.
- **Changes stay local.** Changing how specs are written means editing one contract. The review rule has one home ([`review-policy.md`](_shared/review-policy.md)) that stages 05, 06 and unblock all link to.

Foundry breaks a few ICM defaults on purpose, and [`CONTEXT.md`](CONTEXT.md) lists them with the reasons. The main one: stage outputs go into the product repo, next to the code they describe, instead of into `stages/NN/output/`.

---

## The pipeline

| Stage | Job | Runs | Check |
|---|---|---|---|
| [`00_grill_my_idea`](stages/00_grill_my_idea/CONTEXT.md) | turn an idea into a brief | with you, in chat | you approve the brief |
| [`01_grill_with_docs`](stages/01_grill_with_docs/CONTEXT.md) | open the repo, settle decisions as ADRs and glossary terms | with you | you confirm shared understanding |
| [`02_scaffold_repository`](stages/02_scaffold_repository/CONTEXT.md) | scaffold code for the chosen stack (new projects only) | with you | `install`, `check`, `build` pass |
| [`03_to_spec`](stages/03_to_spec/CONTEXT.md) | write the feature spec | with you | you approve the spec |
| [`04_to_tickets`](stages/04_to_tickets/CONTEXT.md) | cut the spec into tracer-bullet tickets | with you | you approve the breakdown |
| [`05_implement`](stages/05_implement/CONTEXT.md) | build one ticket, test-first, on its branch | headless, fresh agent | the runner's repo checks pass |
| [`06_code_review`](stages/06_code_review/CONTEXT.md) | review that ticket's diff cold | headless, fresh agent | `review.md` line 1 says `pass` |
| [`07_map_code`](stages/07_map_code/CONTEXT.md) | redraw the code map in the product repo's `AGENTS.md` | headless, once per feature | every mapped path exists |

- **New project:** 00 → 01 → 02 → 03 → 04 → ticket loop (05/06) → 07. The MVP is the first feature, `features/mvp/`.
- **New feature:** 01 → 03 → 04 → ticket loop (05/06) → 07. Always started from Foundry, never in the product repo.
- **Stuck ticket:** [`ops/unblock`](ops/unblock/CONTEXT.md), whenever a ticket is `ready-for-human`.

You are needed at four points (00, 01, 03, 04) plus unblocking. Everything from 05 on runs without you, and you only hear back through notifications.

---

## How a new project is created and worked on

Here is one project from idea to merged MVP. `{slug}` is the project's kebab-case name, which also becomes the repo name.

<details>
<summary><strong>1. Idea → brief (stage 00)</strong></summary>

You describe the idea. The agent asks for a name and slug and runs `new_project.py`, which stamps `projects/{slug}/` from [`_templates/project/`](_templates/project/). It then grills you with the `grilling` skill on the problem, the users, MVP scope, non-goals and constraints, until nothing is left open, and fills `brief.md`. Technology questions go under "Open questions for 01". When you approve, the project moves to `active`.

</details>

<details>
<summary><strong>2. Brief → repo + decisions (stage 01)</strong></summary>

`create_repo.py` stamps [`_templates/product-repo/`](_templates/product-repo/) into `{repos_root}/{slug}`, runs `git init`, commits, and creates a private GitHub repo with `gh`. `new_feature.py` opens `features/mvp/`. The agent then grills with `grill-with-docs`. As each decision lands it writes an ADR to `docs/adr/` and each domain term to `GLOSSARY.md`. The stack is settled here and recorded both as an ADR and as `stack:` in the project record. The session ends with `features/mvp/grill.md`, the handoff to the spec.

</details>

<details>
<summary><strong>3. Scaffold (stage 02, new projects only)</strong></summary>

The agent scaffolds the repo following the stack template in `_shared/stacks/{stack}/` and the ADRs, using official generators and current stable versions. It copies the stack's `CODING_STANDARDS.md` and `commands.md` in and adds a CI workflow. `check_repo.py` must pass: the required files exist, and `install`, `check` and `build` are green. If no stack template fits, the agent drafts one for you to approve first.

</details>

<details>
<summary><strong>4. Spec and tickets (stages 03, 04)</strong></summary>

The agent writes `features/mvp/spec.md` from `grill.md` (not from the chat) and agrees the test seams with you. It then cuts the spec into vertical-slice tickets, `tickets/NN-slug.md`, each with `status: ready-for-agent` and a `blocked_by` list. When you approve the breakdown, the feature moves to `building`.

</details>

<details>
<summary><strong>5. The ticket loop (stages 05, 06, 07)</strong></summary>

`run_tickets.py` runs in the background and takes each ready ticket, lowest id first:

```mermaid
flowchart TD
    A[ready-for-agent] --> B[in-progress<br/>branch NN-slug]
    B --> C[Fresh agent: stage 05<br/>implement, test-first]
    C --> D{runner: install,<br/>check, build}
    D -- red, attempts left --> C
    D -- green --> E[in-review]
    E --> F[Fresh agent: stage 06<br/>review cold]
    F -- pass --> G[merge --no-ff to main<br/>push, done]
    F -- fail, rounds left --> C
    D -- cap hit --> H[ready-for-human<br/>+ notification]
    F -- cap hit --> H
    H -. ops/unblock .-> A
    G --> I{all tickets done?}
    I -- yes --> J[Fresh agent: stage 07<br/>redraw code map]
    J --> K[feature done]
```

- Each agent starts with a fresh context in the product repo and gets only its contract and the paths it needs.
- Agents never push, merge or change a status. The runner does all of that.
- Agents run from an allowlist, not with permissions bypassed. A command outside the list leaves the ticket stuck, with the command named in it.
- The caps (3 implement attempts, 2 fix rounds, 45 minutes per agent run) live in [`foundry.toml`](_shared/foundry.toml). The pass rule lives in [`review-policy.md`](_shared/review-policy.md).
- Each project runs one loop at a time (`.run/locks/{slug}.json`). Loops in different projects can run in parallel, and share your agent CLI's usage limits. Transcripts go to `.run/logs/{slug}/{feature}/`.

</details>

<details>
<summary><strong>6. Unblock</strong></summary>

When a ticket hits a cap, it becomes `ready-for-human` with a `## Stuck` section and you get a macOS notification. Start a session. The agent reads the ticket, the review and the transcripts, explains what went wrong, and offers two or three ways forward: clarify the ticket, change acceptance criteria, split it, allow a command, or fix it together. You choose by talking. The agent makes the change, records the decision under `## Comments`, requeues the ticket and restarts the loop.

</details>

<details>
<summary><strong>7. Every feature after the MVP</strong></summary>

You ask for a feature, and it runs 01 → 03 → 04 → loop → 07. Stage 01 now works from the existing repo: the code map in its `AGENTS.md` tells the agent which code to open, and the existing ADRs and glossary keep new decisions consistent with old ones.

</details>

<details>
<summary><strong>What ends up in the product repo</strong></summary>

```
{slug}/
├── AGENTS.md                 entry file + code map (redrawn by stage 07)
├── CLAUDE.md                 @AGENTS.md
├── CODING_STANDARDS.md       from the stack template
├── GLOSSARY.md               domain terms, added as they are settled
├── .github/workflows/ci.yml  runs install, check, build
├── docs/
│   ├── adr/NNNN-slug.md      architecture decisions
│   └── agents/
│       ├── commands.md       install / check / build
│       ├── domain.md         how to read glossary and ADRs
│       └── issue-tracker.md  where specs and tickets live
├── features/
│   └── mvp/
│       ├── feature.md        status
│       ├── grill.md          01 → 03 handoff
│       ├── spec.md
│       ├── run-log.md        one line per ticket outcome
│       └── tickets/
│           ├── 01-slug.md
│           └── 01-slug.review.md
└── src/ …                    the stack's own layout
```

</details>

---

## Tools

All tools run on Python 3.12 (pinned in `.python-version`), with `uv run _tools/<name>.py`. Each one's docstring is its `--help`.

<details>
<summary><strong>Pipeline tools</strong></summary>

| Tool | Used in | What it does |
|---|---|---|
| [`status.py`](_tools/status.py) | every session start | reports what needs you (`ready-for-human`), what is running, what is in flight and its next stage, across every project. Read-only. |
| [`new_project.py`](_tools/new_project.py) `<slug>` | 00 | stamps `projects/{slug}/` from the project template and refreshes `projects/_index.md` |
| [`create_repo.py`](_tools/create_repo.py) `<slug> [--no-remote]` | 01 | stamps the product repo template, `git init`, first commit, private GitHub repo via `gh` |
| [`new_feature.py`](_tools/new_feature.py) `<slug> <feature>` | 01 | stamps `features/{feature}/` (status `grilling`), commits and pushes |
| [`check_repo.py`](_tools/check_repo.py) `<slug>` | 02 | checks scaffolded files exist and runs `install`, `check`, `build`. Writes `.run/logs/{slug}/check.md` with line 1 `pass` or `fail: …` |
| [`set_status.py`](_tools/set_status.py) | end of every stage check | changes a project, feature or ticket status. For features and tickets it commits all pending changes on `main` and pushes |
| [`run_tickets.py`](_tools/run_tickets.py) `<slug> <feature> [--ticket NN]` | 05–07 | the ticket loop described above |
| [`notify.py`](_tools/notify.py) `"Title" "Message"` | runner | sends a notification on every channel in `[notify]` (macOS for now) |

</details>

<details>
<summary><strong>ICM structure tools</strong></summary>

These use the standard library only and import nothing from `core`, so they can be copied into any ICM workspace. In Foundry, run them with `uv run` like every other tool.

| Tool | What it does |
|---|---|
| [`icm/links.py`](_tools/icm/links.py) | finds every relative markdown link and every contract input path that does not resolve. Exits 1 if any are broken. `--graph` writes the link graph as JSON lines. |
| [`icm/write_index.py`](_tools/icm/write_index.py) `FOLDER…` | writes `_index.md` in each folder from its notes' frontmatter. Never edit an `_index.md` by hand. |

</details>

<details>
<summary><strong>Shared library</strong></summary>

[`_tools/core/`](_tools/core/) holds code the tools share, one topic per file: `agents` (starting an agent CLI on a stage), `tickets`, `features`, `projects`, `git`, `code_map`, `repo_checks`, `run_lock`, `frontmatter`, `templates`, `config`, and a few smaller helpers. Its tests are in [`_tools/core/tests/`](_tools/core/tests/).

Tests sit next to the code they cover: [`_tools/icm/tests/`](_tools/icm/tests/) for the ICM structure tools, and [`_tools/tests/`](_tools/tests/) for the commands directly in `_tools/`. The command tests run the real tools against a throwaway Foundry with a fake agent CLI. No test calls a model or the network.

</details>

---

## Templates

[`_templates/`](_templates/) holds blank starters. Tools stamp them by filling `{placeholders}`. Each product repo owns its copy after that, so later template changes do not reach existing repos.

<details>
<summary><strong>Template list</strong></summary>

| Template | Stamped by | Becomes |
|---|---|---|
| [`project/CONTEXT.md`](_templates/project/CONTEXT.md) | `new_project.py` | the project record: title, status, repo path, remote, stack |
| [`project/brief.md`](_templates/project/brief.md) | `new_project.py` | the brief skeleton 00 fills: problem, users, MVP scope, non-goals, constraints, open questions |
| [`product-repo/`](_templates/product-repo/) | `create_repo.py` | the starting product repo: `AGENTS.md` (with the "Where things live" table and rules), `CLAUDE.md`, `docs/agents/domain.md`, `docs/agents/issue-tracker.md` (the local markdown ticket format), empty `features/` |
| [`feature/feature.md`](_templates/feature/feature.md) | `new_feature.py` | the feature's status file |
| [`feature/grill.md`](_templates/feature/grill.md) | `new_feature.py` | the 01 → 03 handoff: goal, decisions, scope, open edges, glossary terms |
| [`feature/run-log.md`](_templates/feature/run-log.md) | `new_feature.py` | the table the runner appends ticket outcomes to |
| [`review.md`](_templates/review.md) | read by stage 06 | the review shape: line 1 `pass` or `fail: …`, then Standards, Spec, Summary |
| [`code-map.md`](_templates/code-map.md) | read by stage 07 | the `## Code map` table: path, what it holds, what changes with it |

</details>

---

## Shared reference and stacks

<details>
<summary><strong>Reference files and stacks</strong></summary>

| File | What it holds |
|---|---|
| [`_shared/foundry.toml`](_shared/foundry.toml) | the one home for configuration: `repos_root`, `github_owner`, which CLI plays each role (`implement`, `review`, `map`), caps, the base command allowlist, the CLI command templates for `claude`, `codex` and `agy`, notification channels |
| [`_shared/review-policy.md`](_shared/review-policy.md) | when a ticket passes review (no breach of `CODING_STANDARDS.md`, no Spec finding; smells never fail a review) and what happens when caps are hit |
| `_shared/stacks/{stack}/` | one folder per stack: `STACK.md` (technologies and scaffolding rules), `CODING_STANDARDS.md` and `commands.md` (copied into the product repo), `allowlist.toml` (extra commands headless agents may run) |

The first stack is [`typescript-node`](_shared/stacks/typescript-node/STACK.md): Node LTS, pnpm, strict TypeScript, Biome, Vitest, with Turborepo and Prisma when the ADRs call for them. Stage 02 drafts a new stack folder for you to approve when a project needs one that does not exist yet.

</details>

---

## Skills

[`.agents/skills/`](.agents/skills/) holds the skills the stages follow, read by path so every agent can use them, not only ones with a native skill system.

<details>
<summary><strong>Skill list</strong></summary>

| Skill | Used by |
|---|---|
| `grill-me`, `grilling` | 00 |
| `grill-with-docs`, `domain-modeling` | 01 |
| `to-spec` | 03 |
| `to-tickets` | 04 |
| `implement`, `tdd` (and `codebase-design`, which `tdd` points to) | 05 |
| `code-review` | 06 |
| `icm-architect` | changing Foundry's own structure, drawing a full system map |

Most come from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT), pinned to one commit. Every local edit is listed in [`UPSTREAM.md`](.agents/skills/UPSTREAM.md) so it can be reapplied after an upstream refresh.

</details>

---

## How to use

### Prerequisites

- macOS or Linux. Everything works on both; only notifications are macOS-only for now (on Linux, follow `run-log.md` instead).
- [`uv`](https://docs.astral.sh/uv/getting-started/installation/), which also installs the pinned Python 3.12 for you
- `git`, and the [GitHub CLI](https://cli.github.com/) logged in with `gh auth login`. Foundry uses it to create each project's private product repo.
- A coding agent CLI. [Claude Code](https://docs.claude.com/en/docs/claude-code/setup) is the one to install: check that `claude --version` works and that you are logged in.
- Whatever your stack needs. For `typescript-node`: Node.js LTS and [pnpm](https://pnpm.io/installation).

### Supported agents

| Agent | CLI | Status |
|---|---|---|
| Claude Code | `claude` | tested end to end, and the default for implementing and mapping |
| Codex | `codex` | configured in `foundry.toml`, not yet tested |
| Antigravity | `agy` | the default reviewer; tested on small reviews in a throwaway repo, not yet in a full ticket loop |

Another agent can be added as a `[cli.<name>]` block in `foundry.toml` and named in `[roles]`.

### Setup

```bash
git clone https://github.com/raghamoghlanov/foundry.git
cd foundry
uv sync
```

Then edit [`_shared/foundry.toml`](_shared/foundry.toml):

- `repos_root`: the folder new product repos are created in. It defaults to `~/Home/github`; set it to wherever you keep your repos. A leading `~` is expanded, but any other path must be absolute.
- `github_owner`: leave empty to use the account `gh` is logged in as, or set an org
- `[roles]`: which CLI implements, reviews and maps. `claude` implements and maps, `agy` reviews; set `review` to `claude` if you do not have `agy`.

Check the install with `uv run _tools/status.py`. On a fresh clone it reports no projects.

### Start a session

Open your agent in the Foundry folder and say hello. Following [`AGENTS.md`](AGENTS.md), it runs `status.py` first and then:

1. offers to unblock any `ready-for-human` ticket,
2. offers to resume any feature that is mid-stage,
3. otherwise asks whether you want a **new idea**, a **new feature** for an existing project, or to **continue a ticket loop**.

You never edit tickets or status lines yourself. You talk, the agent changes the files, and each change happens only after you agree in chat.

### Common things to say

| You want to | Say something like |
|---|---|
| start a project | "I have a new idea: …" |
| add a feature | "New feature for `{slug}`: …" |
| see where things stand | "Status?" (or run `uv run _tools/status.py` yourself) |
| restart the loop | "Continue the ticket loop for `{slug}` `{feature}`" |
| fix a stuck ticket | "Let's unblock it" |

### Running the loop yourself

```bash
uv run _tools/run_tickets.py <slug> <feature>             # every ready ticket
uv run _tools/run_tickets.py <slug> <feature> --ticket 03 # just one
```

Follow along in `{repo}/features/{feature}/run-log.md` and the transcripts in `.run/logs/{slug}/{feature}/`.

---

## Working on Foundry itself

- Code in `_tools/` follows [`CODING_STANDARDS.md`](CODING_STANDARDS.md).
- Before committing: `uv run poe check`. It runs `lint`, `links` and `test` in turn; each also runs alone, such as `uv run poe test`. `uv run poe fix` applies Ruff's automatic fixes. The tasks are defined in [`pyproject.toml`](pyproject.toml). GitHub Actions runs the same command on every pull request and every push to `main` ([`ci.yml`](.github/workflows/ci.yml)).
- Changing stages, contracts or folders goes through the [`icm-architect`](.agents/skills/icm-architect/SKILL.md) skill and needs the owner's approval of the new structure.

---

## Roadmap

_Nothing planned yet._

---

## License

Foundry is released under the [MIT License](LICENSE). The vendored skills keep their own MIT licences: [mattpocock/skills](.agents/skills/LICENSE-mattpocock) and [icm-architect](.agents/skills/icm-architect/LICENSE).
