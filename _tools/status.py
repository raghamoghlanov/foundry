"""Report what needs the owner, what is running and what comes next, across every project.

    uv run _tools/status.py

The boot routine in AGENTS.md runs this first. Reads status lines only; changes nothing.
"""
from foundry_lib import feature_dir, lock_holder, main_guard, projects, read_md, tickets

STAGE = {
    "grilling": "stages/01_grill_with_docs",
    "scaffolding": "stages/02_scaffold_repository",
    "spec": "stages/03_to_spec",
    "tickets": "stages/04_to_tickets",
    "building": "the ticket loop (run_tickets.py)",
}


def blocked_reason(path) -> str:
    _, body = read_md(path)
    if "## Blocked" not in body:
        return ""
    after = body.split("## Blocked", 1)[1].strip().splitlines()
    return next((l.strip() for l in after if l.strip() and not l.startswith("#")), "")


def main():
    needs_you, running, in_flight, briefing, idle = [], [], [], [], []
    holder = lock_holder()
    if holder:
        running.append(f"{holder['project']}/{holder['feature']} (pid {holder['pid']}, since {holder['started']})")
    for p in projects():
        status = p.front.get("status")
        if status == "briefing" and not p.repo.exists():
            briefing.append(f"{p.slug}: brief in progress → stages/00_grill_my_idea")
            continue
        if status == "archived":
            continue
        if not (p.repo / "features").is_dir():
            in_flight.append(f"{p.slug}: no repo yet → stages/01_grill_with_docs")
            continue
        active = False
        for fmd in sorted((p.repo / "features").glob("*/feature.md")):
            feature = fmd.parent.name
            fstatus = read_md(fmd)[0].get("status", "?")
            ts = tickets(feature_dir(p, feature))
            for t in ts:
                if t.status == "ready-for-human":
                    needs_you.append(f"{p.slug}/{feature} ticket {t.id} {t.title}: {blocked_reason(t.path) or 'see ticket'}"
                                     f"\n    {t.path}")
            if fstatus != "done":
                active = True
                counts = {}
                for t in ts:
                    counts[t.status] = counts.get(t.status, 0) + 1
                tally = ", ".join(f"{n} {s}" for s, n in counts.items())
                in_flight.append(f"{p.slug}/{feature}: {fstatus} → {STAGE.get(fstatus, '?')}"
                                 + (f" [{tally}]" if tally else ""))
        if not active:
            idle.append(p.slug)

    sections = [("Needs you (ready-for-human)", needs_you), ("Running", running),
                ("In flight", in_flight), ("Briefing", briefing), ("Idle projects", idle)]
    shown = False
    for title, items in sections:
        if items:
            shown = True
            print(f"{title}:")
            for item in items:
                print(f"  - {item}")
    if not shown:
        print("No projects yet. Start with a new idea: stages/00_grill_my_idea.")


if __name__ == "__main__":
    main_guard(main)
