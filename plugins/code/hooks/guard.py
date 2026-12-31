#!/usr/bin/env python3
"""Stops shell commands that have gone wrong more than once. See LESSONS.md in the repo for each case.

Runs before every shell command in Claude Code (hooks do not run in ordinary chats). Exit code 2 blocks the call and
shows the reason to Claude. A new rule needs a lesson that came back, a pattern, and a line in tests/test_guard.py.
"""
import json
import re
import sys

HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n(.*?)\n\s*\2\b", re.S)


def without_heredocs(command):
    return HEREDOC.sub("", command)


def reason(command, windows):
    """Why the command must not run, or None."""
    bare = without_heredocs(command)
    if re.search(r"(?m)(?:^|[;&|(]|\bsudo\s)\s*pkill\b[^|;&\n]*\s-\w*f", bare):
        return ("pkill -f also matches the shell that runs it, so it kills your own session (lesson pkill-own-shell). "
                "Find the process id first, `pgrep -af '[n]ame'`, and kill that id.")
    if windows:
        for quote, _, body in HEREDOC.findall(command):
            if "`" in body or "${" in body or body.count("\n") > 15:
                return ("Heredocs with code in them keep failing in Git Bash (lesson heredoc-patch). Write the script to a "
                        "file with the Write tool and run the file.")
    if re.search(r"(?:^|[;&]\s*)cat\s*>\s*\S+\s*(?:$|[;&\n])", bare) and not HEREDOC.search(command):
        return ("`cat > file` with no input waits forever (lesson heredoc-patch). Use the Write tool.")
    return None


def main():
    try:
        call = json.load(sys.stdin)
    except ValueError:
        return 0  # never stand in the way because of a broken call
    if call.get("tool_name") != "Bash":
        return 0
    why = reason(str(call.get("tool_input", {}).get("command", "")), sys.platform == "win32")
    if why:
        print(why, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
