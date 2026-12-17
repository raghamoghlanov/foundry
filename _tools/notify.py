"""Tell the owner something happened, on every channel in foundry.toml [notify].

    uv run _tools/notify.py "Title" "Message"

Channels: macos (Notification Center). Telegram is a follow-up: add a `telegram` branch here.
"""
import subprocess
import sys

from foundry_lib import config, main_guard


def notify(title: str, message: str) -> None:
    channels = config().get("notify", {}).get("channels", ["macos"])
    if "macos" in channels and sys.platform == "darwin":
        subprocess.run(["osascript", "-e", "on run argv", "-e",
                        "display notification (item 2 of argv) with title (item 1 of argv)",
                        "-e", "end run", title, message], check=False, capture_output=True)


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 1
    notify(sys.argv[1], sys.argv[2])


if __name__ == "__main__":
    main_guard(main)
