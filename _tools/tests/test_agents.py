"""Launching an agent CLI, without the ticket loop around it."""
from foundry_lib.agents import AgentLauncher, AgentTask
from foundry_lib.projects import Project
from foundry_lib.tickets import Ticket

HANGING_AGENT = ["sh", "-c", "echo 'café: first words'; echo 'a warning' >&2; exec sleep 30"]


def test_a_timed_out_agent_leaves_a_readable_transcript(tmp_path):
    config = {
        "roles": {"implement": "hanging"},
        "caps": {"agent_timeout_min": 0.02},
        "cli": {"hanging": {"cmd": HANGING_AGENT}},
    }
    project = Project("demo", tmp_path / "CONTEXT.md", {"repo": str(tmp_path)})
    ticket = Ticket("01", "First", "in-progress", [], tmp_path / "01-first.md")
    transcript = tmp_path / "transcript.log"

    output = AgentLauncher(config, project, "mvp").run(AgentTask("implement", "implement", ticket), transcript)

    assert output == "café: first words\na warning\n\n[timed out after 0.02 min]"
    assert "(exit 124)" in transcript.read_text(encoding="utf-8")
