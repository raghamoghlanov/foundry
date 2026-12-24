"""Launching an agent CLI, without the ticket loop around it."""
from core.agents import AgentLauncher, AgentTask
from core.projects import Project
from core.tickets import Ticket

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


def _launcher_for(tmp_path, cli):
    config = {
        "roles": {"review": "agent"},
        "caps": {"agent_timeout_min": 1},
        "allow": {"commands": ["git diff", "ls"]},
        "cli": {"agent": cli},
    }
    project = Project("demo", tmp_path / "CONTEXT.md", {"repo": str(tmp_path)})
    return AgentLauncher(config, project, "mvp")


def test_allowlist_expands_to_the_tools_and_one_argument_per_command(tmp_path):
    cli = {"cmd": ["claude", "--allowedTools", "{allowlist}"], "tools": ["Read"], "allow_rule": "Bash({command}:*)"}

    command = _launcher_for(tmp_path, cli)._build_command("review", "the prompt")

    assert command == ["claude", "--allowedTools", "Read", "Bash(git diff:*)", "Bash(ls:*)"]


def test_allow_settings_expands_to_one_settings_json_with_every_command(tmp_path):
    cli = {"cmd": ["agy", "-p", "{prompt}", "--settings", "{allow_settings}"], "allow_rule": "command({command})"}

    command = _launcher_for(tmp_path, cli)._build_command("review", "the prompt")

    assert command == ["agy", "-p", "the prompt", "--settings",
                       '{"permissions": {"allow": ["command(git diff)", "command(ls)"]}}']
