---
type: stack
---
# Stack: TypeScript on Node.js

Read by stage 02 to scaffold a new repo, and by stage 01 when choosing technologies. Each choice below that a project makes is recorded as an ADR in 01; 02 follows the ADRs, and this file fills the gaps.

## Technologies

| Concern | Use | When |
|---|---|---|
| Runtime | Node.js, current Active LTS | always |
| Package manager | pnpm (with a committed lockfile) | always |
| Language | TypeScript, `strict: true` | always |
| Lint and format | Biome (one tool for both) | always |
| Tests | Vitest | always |
| Monorepo | pnpm workspaces + Turborepo | only if 01 decided on a monorepo (ADR) |
| Database access | Prisma | only if 01 decided on a relational database (ADR) |

Anything else (web framework, UI library, queue, auth) is decided in 01 and recorded as an ADR before 02 runs.

## Scaffolding rules
1. Prefer the official generator for a framework the ADRs name (e.g. its `create-*` command) over hand-written boilerplate; then bring it in line with this file.
2. Use the current stable major of each tool, looked up at scaffold time, never a remembered version.
3. Define these `package.json` scripts at the root; the runner depends on them:
   - `check`: typecheck, lint and test, failing on any error (monorepo: `turbo run check`).
   - `build`: production build (monorepo: `turbo run build`).
   - Never name a script `ci`: `pnpm ci` is pnpm's own clean-install command and would never run it.
4. Ship one passing test so `check` proves the test runner is wired.
5. Keep Biome off markdown (`"files": { "includes": ["**", "!**/*.md"] }`): Foundry rewrites tickets and logs, and their formatting must never fail `check`.
6. Add `.github/workflows/ci.yml` that runs `install`, `check` and `build` from `docs/agents/commands.md` on every push and pull request.
7. Copy [CODING_STANDARDS.md](CODING_STANDARDS.md) to the repo root and [commands.md](commands.md) to `docs/agents/commands.md`, adjusting commands only if the ADRs require it.

## Test database
A project with a database needs a test-database policy before its first ticket: decide it in 01 (ADR). Default proposal: PostgreSQL in Docker Compose for local runs and as a CI service, with each test run using a fresh schema. Tests must not depend on a developer's local data.

## Unattended agents
The commands agents may run in this stack are in [allowlist.toml](allowlist.toml).
