#!/usr/bin/env python3
"""Starts every Claude Code session with the loop in mind. What this prints goes into Claude's context, so keep it short."""
import datetime
import os
import re
import sys

LESSONS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "improve", "LESSONS.md")
DAYS = 7


def message(lessons, today):
    out = ["Albin's skill library is installed. Before you build a tool, set something up or research, check whether a "
           "skill already covers it. When something fails, takes several tries or he corrects you, use `improve`: fix the "
           "cause, then redo the task."]
    m = re.search(r"(?m)^Last review, Code: (\d{4}-\d\d-\d\d|never)", lessons)
    last = m.group(1) if m else "never"
    if last == "never" or (today - datetime.date.fromisoformat(last)).days >= DAYS:
        out.append(f"The weekly review of his Code sessions is due (last: {last}). Do it first, as `improve` describes, "
                   "unless he asks for something urgent.")
    return "\n".join(out)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        with open(LESSONS, encoding="utf-8") as f:
            print(message(f.read(), datetime.date.today()))
    except (OSError, ValueError):
        pass  # a reminder is never worth an error at start
