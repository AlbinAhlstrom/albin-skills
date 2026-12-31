"""Run: python3 tests/test_session_start.py"""
import datetime
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugins", "core", "hooks"))
from session_start import message  # noqa: E402

DAY = datetime.date(2027, 1, 10)
bad = [text for text, due in [("Last review, Code: never", True), ("Last review, Code: 2027-01-03", True),
                              ("Last review, Code: 2027-01-04", False), ("", True)]
       if ("weekly review" in message(text, DAY)) != due]
if len(message("", DAY)) > 800:
    bad.append("too long for every session")
print("\n".join(f"WRONG {b!r}" for b in bad) or "5 checks passed")
sys.exit(bool(bad))
