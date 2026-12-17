"""Run a product repo's install, check and build commands and record the verdict (stage 02's check).

    uv run _tools/check_repo.py <slug>

Writes projects/<slug>/check.md: line 1 is `pass` or `fail: <why>`. Exit code 0 on pass, 1 on fail.
"""
import argparse

from foundry_lib import commands, main_guard, now, project, run


def tail(text: str, n: int = 60) -> str:
    lines = text.strip().splitlines()
    return "\n".join(lines[-n:])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    a = ap.parse_args()
    p = project(a.slug)
    cmds = commands(p.repo)
    verdict, parts = "pass", []
    for key in ("install", "check", "build"):
        res = run(cmds[key], cwd=p.repo, check=False, shell=True)
        ok = res.returncode == 0
        parts.append(f"## {key}: `{cmds[key]}` → {'ok' if ok else f'exit {res.returncode}'}\n\n```\n{tail(res.stdout + res.stderr)}\n```")
        if not ok:
            verdict = f"fail: `{cmds[key]}` exited {res.returncode}"
            break
    out = p.record.parent / "check.md"
    out.write_text(f"{verdict}\n# Scaffold check: {a.slug}\n\nRun {now()} in `{p.repo}`.\n\n" + "\n\n".join(parts) + "\n",
                   encoding="utf-8")
    print(verdict)
    return 0 if verdict == "pass" else 1


if __name__ == "__main__":
    main_guard(main)
