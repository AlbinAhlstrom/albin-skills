"""Run: python3 tests/test_push.py. Lesson old-history-pushed: a push never sends what was removed later."""
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
if os.environ.get("CHECK_PUSH_TEST"):  # check.py runs all tests, also inside this one
    print("skipped")
    sys.exit(0)
bad = []
with tempfile.TemporaryDirectory() as t:
    work, remote = os.path.join(t, "work"), os.path.join(t, "remote.git")
    shutil.copytree(ROOT, work, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    env = dict(os.environ, CHECK_PUSH_TEST="1", PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")

    def git(*args, cwd=work):
        r = subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        return r.stdout.strip()

    def push():
        return subprocess.run([sys.executable, "scripts/check.py", "--push"], cwd=work, env=env, capture_output=True,
                              text=True, encoding="utf-8")

    def write(name, text):
        with open(os.path.join(work, name), "w", encoding="utf-8") as f:
            f.write(text)

    def sent():
        return subprocess.run(["git", "rev-parse", "-q", "--verify", "main"], cwd=remote, capture_output=True, text=True).stdout.strip()

    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", remote], check=True)
    git("init", "-q", "-b", "main")
    git("remote", "add", "origin", remote)
    git("add", "-A")
    git("commit", "-qm", "first")
    r = push()
    first = sent()
    if not first:
        sys.exit("WRONG first push: " + r.stdout[-600:] + r.stderr[-600:])
    if r.returncode or first != git("rev-parse", "HEAD"):
        bad.append("a clean push goes through: " + r.stdout[-300:] + r.stderr[-300:])
    write("secret.md", "x\n")
    if push().returncode == 0 or sent() != first:
        bad.append("uncommitted files stop the push")
    git("add", "-A")
    git("commit", "-qm", "oops")
    git("rm", "-q", "secret.md")
    git("commit", "-qm", "removed again")
    r = push()
    if r.returncode == 0 or "secret.md" not in r.stdout or sent() != first:
        bad.append("a file that was removed later stops the push")
    git("reset", "-q", "--hard", first)
    git("rm", "-q", "tests/test_guard.py")
    write("tests/test_guard2.py", "# heredoc-patch pkill-own-shell\n")
    git("add", "-A")
    git("commit", "-qm", "a file that is already public may go")
    r = push()
    if r.returncode or sent() == first:
        bad.append("removing a public file is allowed: " + r.stdout[-300:])
    git("commit", "-q", "--allow-empty", "-m", "for 19900101-1234")
    if push().returncode == 0:
        bad.append("an identity number in a commit message stops the push")
print("\n".join(f"WRONG {b}" for b in bad) or "5 checks passed")
sys.exit(bool(bad))
