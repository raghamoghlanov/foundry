"""Tell the owner something happened, on every channel in foundry.toml [notify].

    uv run _tools/notify.py "Title" "Message"

Channels: macos (Notification Center). Telegram is a follow-up: add a `telegram` branch to notify().
"""
import subprocess
import sys

from foundry_lib.command_line import run_tool
from foundry_lib.config import load_config

MACOS_NOTIFICATION_SCRIPT = """on run argv
display notification (item 2 of argv) with title (item 1 of argv)
end run"""


def notify(title: str, message: str) -> None:
    channels = load_config().get("notify", {}).get("channels", ["macos"])
    if "macos" in channels and sys.platform == "darwin":
        notify_macos(title, message)


def notify_macos(title: str, message: str) -> None:
    subprocess.run(["osascript", "-e", MACOS_NOTIFICATION_SCRIPT, title, message],
                   check=False, capture_output=True)


def main() -> int | None:
    if len(sys.argv) != 3:
        print(__doc__)
        return 1
    title, message = sys.argv[1:]
    notify(title, message)


if __name__ == "__main__":
    run_tool(main)
