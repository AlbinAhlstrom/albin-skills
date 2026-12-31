#!/usr/bin/env python3
"""Checks the repo before every push. Exit code 1 means: do not push.

  check.py          check the files
  check.py --push   check the files and every commit that would be sent, then push to main. Always push this way.

The limits keep the system small: names and descriptions are loaded into every chat, a SKILL.md only when it is used.
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_LINES = 120              # per SKILL.md
MAX_DESCRIPTION = 420        # characters per skill
MAX_ALL_DESCRIPTIONS = 5000  # characters for all skills together, about 1,250 tokens in every chat
REVIEW_DAYS = 7
PRIVATE = {"identity number": r"\b(?:19|20)?\d{6}[-+]\d{4}\b", "phone number": r"\b(?:\+46|0)7\d[\d -]{7,}\b",
           "key": r"\b(?:sk|ghp|github_pat|glpat|xox[abp])[-_][A-Za-z0-9_-]{16,}",
           "street address": r"\b[A-ZÅÄÖ][a-zåäö]+(?:\s[A-ZÅÄÖa-zåäö]+)?(?:gatan|vägen| väg| gata)\s\d+\b"}
errors, notes = [], []


def rel(path):
    return os.path.relpath(path, ROOT).replace(os.sep, "/")


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def files():
    for folder, dirs, names in os.walk(ROOT):
        dirs[:] = sorted(d for d in dirs if d not in (".git", "__pycache__"))
        for name in sorted(names):
            yield os.path.join(folder, name)


def check_manifests():
    market = json.loads(read(".claude-plugin", "marketplace.json"))
    listed = {p["name"]: p for p in market["plugins"]}
    folders = sorted(os.listdir(os.path.join(ROOT, "plugins")))
    if sorted(listed) != folders:
        errors.append(f"marketplace.json lists {sorted(listed)}, but plugins/ holds {folders}")
    for name in folders:
        manifest = json.loads(read("plugins", name, ".claude-plugin", "plugin.json"))
        if manifest["name"] != name:
            errors.append(f"plugins/{name}: plugin.json says name {manifest['name']}")
        if "version" in manifest or "version" in listed.get(name, {}):
            errors.append(f"plugins/{name}: remove 'version', otherwise a push is not seen as an update")


def check_skills():
    total, seen, names = 0, {}, []
    triggers = read("tests", "triggers.md")
    for path in files():
        if os.path.basename(path) != "SKILL.md":
            continue
        folder, text = os.path.dirname(path), read(rel(path))
        m = re.match(r"---\nname: (.+)\ndescription: (.+)\n---\n", text)
        if not m:
            errors.append(f"{rel(path)}: must start with name and description, one line each")
            continue
        name, desc = m.group(1).strip(), m.group(2).strip()
        try:
            desc = json.loads(desc) if desc.startswith('"') else desc
        except ValueError:
            errors.append(f"{rel(path)}: the quoted description is not valid")
        if name in names:
            errors.append(f"{rel(path)}: the name {name} is used twice")
        names.append(name)
        if name != os.path.basename(folder) or not re.fullmatch(r"[a-z0-9-]{1,64}", name):
            errors.append(f"{rel(path)}: name is {name}, folder is {os.path.basename(folder)}")
        if len(desc) > MAX_DESCRIPTION or "<" in desc:
            errors.append(f"{rel(path)}: description has {len(desc)} characters (max {MAX_DESCRIPTION}) or contains '<'")
        if not re.search(rf"\| .*\b{re.escape(name)}\b", triggers):
            errors.append(f"tests/triggers.md: no phrase for {name}")
        total += len(desc) + len(name)
        lines = text.count("\n")
        if lines > MAX_LINES:
            errors.append(f"{rel(path)}: {lines} lines (max {MAX_LINES}). Remove something or move it to references/")
        for ref in set(re.findall(r"`((?:\.\./)?(?:[\w-]+/)?(?:references|scripts)/[\w./-]+)`", text)):
            here = os.path.normpath(os.path.join(folder, ref))
            if not os.path.exists(here) and (ref.startswith(("references/", "scripts/")) and not os.path.exists(os.path.join(ROOT, ref))
                                             or not any(p.replace(os.sep, "/").endswith("/" + ref.lstrip("./")) for p in files())):
                errors.append(f"{rel(path)}: refers to {ref}, which does not exist")
        for line in text.splitlines():
            line = line.strip(" -")
            if len(line) > 60 and seen.setdefault(line, path) != path:
                errors.append(f"{rel(path)}: repeats a line from {rel(seen[line])}: {line[:60]}…")
        workaround = " + workaround" if re.search(r"(?m)^## Workaround", text) else ""
        notes.append(f"  {name:<14} {lines:>3} lines, description {len(desc)}{workaround}")
    if total > MAX_ALL_DESCRIPTIONS:
        errors.append(f"All descriptions together: {total} characters (max {MAX_ALL_DESCRIPTIONS})")
    notes.append(f"  Loaded into every chat: {total} characters, about {total // 4} tokens")


def check_lessons():
    text = read("plugins", "core", "skills", "improve", "LESSONS.md")
    tests = "".join(read("tests", t) for t in os.listdir(os.path.join(ROOT, "tests")) if t.endswith(".py"))
    for half in ("chats", "Code"):
        m = re.search(rf"(?m)^Last review, {half}: (\d{{4}}-\d\d-\d\d|never)$", text)
        if not m:
            errors.append(f"LESSONS.md: the line 'Last review, {half}: YYYY-MM-DD' is missing")
        elif m.group(1) == "never" or (datetime.date.today() - datetime.date.fromisoformat(m.group(1))).days >= REVIEW_DAYS:
            notes.append(f"  Weekly review of {half} is due (last: {m.group(1)})")
    weak = []
    for block in re.split(r"(?m)^## ", text)[1:]:
        name = block.split("\n", 1)[0].strip()
        fields = dict(re.findall(r"(?m)^- (Seen|What|Fix|Guard): (.+)$", block))
        if len(fields) != 4 or not (count := re.match(r"\d+", fields["Seen"])):
            errors.append(f"LESSONS.md, {name}: needs Seen (a number first), What, Fix and Guard")
            continue
        guard = fields["Guard"].strip()
        back = int(count.group()) > 1
        if guard.startswith("none"):
            if back and not guard.startswith("none, because "):
                errors.append(f"LESSONS.md, {name}: has come back, so it needs a guard or 'none, because …'")
            continue
        kind, _, path = guard.partition(", ")
        if kind not in ("stops", "helps") or not os.path.isfile(os.path.join(ROOT, path)):
            errors.append(f"LESSONS.md, {name}: write 'stops, FILE' or 'helps, FILE' with a file that exists, not '{guard}'")
        elif kind == "stops" and name not in tests:
            errors.append(f"LESSONS.md, {name}: says 'stops', but no test in tests/ names it")
        elif kind == "helps" and back:
            weak.append(name)
    notes.append(f"  Came back and only have help: {', '.join(weak) or 'none'}")


def check_files():
    for path in files():
        if path.endswith(".json"):
            try:
                json.loads(read(rel(path)))
            except ValueError as e:
                errors.append(f"{rel(path)}: {e}")
        if path.endswith(".py"):
            try:
                compile(read(rel(path)), path, "exec")
            except SyntaxError as e:
                errors.append(f"{rel(path)}: line {e.lineno}: {e.msg}")
        if path.endswith((".md", ".json", ".txt")) and "references/playrate" not in rel(path):
            for what, pattern in PRIVATE.items():
                if m := re.search(pattern, read(rel(path))):
                    errors.append(f"{rel(path)}: looks like a {what}: {m.group()[:6]}… Private data stays out of git")


def check_commands():
    for test in sorted(os.listdir(os.path.join(ROOT, "tests"))):
        if test.startswith("test_") and test.endswith(".py"):
            r = subprocess.run([sys.executable, os.path.join(ROOT, "tests", test)], capture_output=True, text=True)
            if r.returncode:
                errors.append(f"tests/{test}:\n{(r.stdout + r.stderr).strip()}")
    if shutil.which("claude"):
        r = subprocess.run(["claude", "plugin", "validate", ROOT], capture_output=True, text=True)
        if r.returncode:
            errors.append("claude plugin validate:\n" + (r.stdout + r.stderr).strip())
    else:
        notes.append("  claude is not installed here, so Anthropic's validator was not run")


def git(*args):
    return subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True, encoding="utf-8")


def check_history():
    """A push sends every commit, not just the files as they are now. Lesson old-history-pushed."""
    if git("status", "--porcelain").stdout.strip():
        errors.append("Commit first: what was checked here is not what would be pushed")
    git("fetch", "-q", "origin")
    known = git("rev-parse", "-q", "--verify", "origin/main").returncode == 0
    public = set(git("ls-tree", "-r", "--name-only", "origin/main").stdout.splitlines()) if known else set()
    now = set(git("ls-tree", "-r", "--name-only", "HEAD").stdout.splitlines())
    for commit in git("rev-list", "HEAD", *(["^origin/main"] if known else [])).stdout.split():
        gone = set(git("ls-tree", "-r", "--name-only", commit).stdout.splitlines()) - now - public
        if gone:
            errors.append(f"Commit {commit[:7]} holds files that were removed later: {', '.join(sorted(gone)[:4])}. "
                          "They would be readable forever. Rebuild the commits without them")
        diff = git("show", "--format=", commit, "--", ".", ":!*/playrate.json", ":!tests").stdout
        added = git("log", "-1", "--format=%B", commit).stdout + "\n".join(l for l in diff.splitlines() if l.startswith("+"))
        for what, pattern in PRIVATE.items():
            if re.search(pattern, added):
                errors.append(f"Commit {commit[:7]} looks like it holds a {what}")


checks = [check_manifests, check_skills, check_lessons, check_files, check_commands]
for check in checks + ([check_history] if "--push" in sys.argv[1:] else []):
    check()
print("\n".join(notes))
print("\n".join("ERROR " + e for e in errors) if errors else "All checks passed")
if "--push" in sys.argv[1:] and not errors:
    pushed = git("push", "origin", "HEAD:main")
    print("Pushed " + git("log", "-1", "--format=%h %s").stdout.strip() if pushed.returncode == 0 else pushed.stderr)
    sys.exit(pushed.returncode)
sys.exit(bool(errors))
