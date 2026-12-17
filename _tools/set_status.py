"""Change a status line and commit it, with every pending change, in one step.

    uv run _tools/set_status.py <slug> --project <status>
    uv run _tools/set_status.py <slug> <feature> <status> [-m "message"]
    uv run _tools/set_status.py <slug> <feature> --ticket <NN> <status> [-m "message"]

Stages call this when the owner approves a check; unblock calls it to requeue a ticket.
Project status commits in Foundry; feature and ticket status commit on the product repo's main and push.
"""
import argparse

from foundry_lib import (FEATURE_STATUSES, PROJECT_STATUSES, ROOT, TICKET_STATUSES, FoundryError, commit_all,
                         feature_dir, git, main_guard, project, push, reindex_projects, set_fields, tickets)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    ap.add_argument("args", nargs="*", help="<status> | <feature> <status>")
    ap.add_argument("--project", metavar="STATUS")
    ap.add_argument("--ticket", metavar="NN")
    ap.add_argument("-m", "--message")
    a = ap.parse_args()
    p = project(a.slug)

    if a.project:
        if a.project not in PROJECT_STATUSES:
            raise FoundryError(f"project status must be one of {PROJECT_STATUSES}")
        set_fields(p.record, status=a.project)
        reindex_projects()
        commit_all(ROOT, a.message or f"projects/{a.slug}: {a.project}", [str(p.record.parent), "projects/_index.md"])
        print(f"{a.slug}: project {a.project}")
        return

    if len(a.args) != 2:
        raise FoundryError("give <feature> <status>")
    feature, status = a.args
    fdir = feature_dir(p, feature)
    if git(p.repo, "rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise FoundryError(f"{p.repo} is not on main")
    if a.ticket:
        if status not in TICKET_STATUSES:
            raise FoundryError(f"ticket status must be one of {TICKET_STATUSES}")
        match = [t for t in tickets(fdir) if t.id == a.ticket.zfill(2)]
        if not match:
            raise FoundryError(f"no ticket {a.ticket} in {fdir}/tickets")
        set_fields(match[0].path, status=status)
        msg = a.message or f"{feature}: ticket {match[0].id} {status}"
    else:
        if status not in FEATURE_STATUSES:
            raise FoundryError(f"feature status must be one of {FEATURE_STATUSES}")
        set_fields(fdir / "feature.md", status=status)
        msg = a.message or f"{feature}: {status}"
    commit_all(p.repo, msg)
    push(p.repo)
    print(msg)


if __name__ == "__main__":
    main_guard(main)
