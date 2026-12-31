"""Run: python3 tests/test_guard.py. Lessons heredoc-patch and pkill-own-shell: the commands that really went wrong."""
import json, os, subprocess, sys

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugins", "code", "hooks", "guard.py")
sys.path.insert(0, os.path.dirname(HOOK))
from guard import reason  # noqa: E402

TICKS = "python3 - <<'EOF'\nprint(`x`)\nEOF"
LONG = "python3 <<EOF\n" + "x = 1\n" * 20 + "EOF"
CASES = [  # command, on Windows?, blocked?
    ("pkill -f g_fel", False, True), ("cd x && pkill -9 -f vite", True, True), ("pkill node", False, False),
    ("pgrep -af '[v]ite'", False, False), ('git commit -m "never use pkill -f"', False, False), ("ls\npkill -f a", False, True), ("sudo pkill -f a", False, True),
    (TICKS, True, True), (TICKS, False, False), (LONG, True, True), (LONG, False, False),
    ("cat <<EOF > a.txt\nhej\nEOF", True, False), ("cat > a.txt", False, True), ("cat > a.txt\nls", True, True),
    ("echo hi | cat > a.txt", False, False), ("cat > a.txt < b.txt", False, False), ("cat a.txt > b.txt", True, False),
    ("cat > a.txt <<'E'\nhej\nE", False, False), ("git log --format=%s | head", True, False),
]
bad = [(c, w, e) for c, w, e in CASES if bool(reason(c, w)) != e]
bad += [(c, "names no lesson") for c, w, e in CASES if e and not any(
    f"lesson {name}" in reason(c, w) for name in ("heredoc-patch", "pkill-own-shell"))]
for payload, want in [({"tool_name": "Bash", "tool_input": {"command": "pkill -f x"}}, 2),
                      ({"tool_name": "Bash", "tool_input": {"command": "ls"}}, 0), ({"tool_name": "Write"}, 0), (None, 0)]:
    text = json.dumps(payload) if payload else "not json"
    r = subprocess.run([sys.executable, HOOK], input=text, capture_output=True, text=True)
    if r.returncode != want or bool(r.stderr) != (want == 2):
        bad.append((text, r.returncode, r.stderr))
print("\n".join(f"WRONG {b}" for b in bad) or f"{len(CASES) + 4} cases passed")
sys.exit(bool(bad))
