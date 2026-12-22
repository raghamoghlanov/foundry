---
type: stack
install: pnpm install --frozen-lockfile
check: pnpm check
build: pnpm build
---
# Commands

The commands Foundry's runner and stages run in this repo, from the repo root. The frontmatter keys are fixed: `install`, `check`, `build`.

- `install` installs exactly what the lockfile says.
- `check` runs typecheck, lint and tests, and exits non-zero on any failure.
- `build` produces the production build.

Change a command here and in `package.json` together. CI (`.github/workflows/ci.yml`) runs the same three.
