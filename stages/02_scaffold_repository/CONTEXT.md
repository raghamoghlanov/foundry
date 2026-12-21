# 02_scaffold_repository - scaffold code for the stack

One job: turn the empty product repo into a working skeleton of the chosen stack, with green `install`, `check` and `build`. New projects only.

## Inputs
- Working (this run): `{repo}/docs/adr/` (the stack decisions), `projects/{slug}/CONTEXT.md` (`stack:`)
- Reference (every run): `_shared/stacks/{stack}/STACK.md`, `_shared/stacks/{stack}/CODING_STANDARDS.md`, `_shared/stacks/{stack}/commands.md`

Do NOT load: other stacks, other projects, the feature's grill notes beyond what the ADRs say.

## Process
1. If `_shared/stacks/{stack}/` does not exist, draft `STACK.md`, `CODING_STANDARDS.md`, `commands.md` and `allowlist.toml` for it, modelled on `_shared/stacks/typescript-node/`, and get the owner's approval before scaffolding. Commit them in Foundry.
2. Scaffold in `{repo}` following `STACK.md` and the ADRs: official generators where they exist, current stable versions looked up now.
3. Copy `CODING_STANDARDS.md` to `{repo}/` and `commands.md` to `{repo}/docs/agents/commands.md`. Add the CI workflow `STACK.md` describes.
4. Run `uv run _tools/check_repo.py {slug}`: it fails if a file from step 3 that `{repo}/AGENTS.md` lists is missing, or if `install`, `check` or `build` fails. On a fail, fix and rerun, at most 3 times.

## Outputs
- The scaffold in `{repo}`, plus `{repo}/CODING_STANDARDS.md`, `{repo}/docs/agents/commands.md`, `{repo}/.github/workflows/ci.yml`
- `projects/{slug}/check.md` (written by `check_repo.py`)

## Check
`projects/{slug}/check.md` line 1 is `pass`. Then run `uv run _tools/set_status.py {slug} mvp spec -m "mvp: scaffold"` (commits the scaffold and pushes) and commit `projects/{slug}/` in Foundry. After 3 failing runs, stop and show the owner `check.md`.
