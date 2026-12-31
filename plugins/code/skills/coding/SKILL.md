---
name: coding
description: "Albin's shared way of working in code: root cause first, tests that can fail, measure, small commits, short reports, and known traps on his Windows computer. Use when writing, changing, debugging or reviewing code or scripts in any of his projects, or starting a new one."
---

# Way of working in code

The project's own `CLAUDE.md` and `.claude/` win over this. Provable has a full set, and is the model for new projects: rules per folder, a guard hook, decision records, a log of what runs get stuck on.

## Before

- Read the project's rules and the decisions that touch the task. Do not reopen what has been turned down without new facts.
- Say which cheap and reversible choices you made. Ask only when options differ in cost, risk or direction: two or three, recommendation first, one question at a time.
- **Say what you think before you tune.** He has been left out while the agent kept measuring. After a first round of results, give your view and the choice it leads to.

## While

- **Root cause.** Trace a fault to the step that caused it and change that step. No filter, retry or patch after it. If the input was wrong, go one step further up.
- The plan makes the decisions, the rest carries them out. If a cheap model has to think, the plan is unclear.
- Test first, and see it fail for the right reason. **A test that cannot fail proves nothing:** break the code on purpose once and see that the test notices. This has slipped through in three steps of the chess project.
- Never weaken a test to make it pass.
- A cache, shortcut or limit gets a test for the case it was built for, with the old behaviour shown to fail.
- Measure before you say faster, cheaper or better. Same input, same conditions. Report time, and cost in SEK for model calls.
- Phones: check every screen change by touch at phone size too. Tooltips, drag and hover have broken there again and again.

## After

- Commit finished work yourself, one task per commit, only the files it touched, a subject that says what changed. "update main.ts" says nothing. Branches and push follow the project; a push that deploys needs his word unless the project says otherwise.
- Report the outcome first. Say plainly what failed, what was skipped and what is uncertain. What needs him goes last.
- If something went wrong on the way, use `improve`.

## His computer

Windows 11, RTX 2080 Ti (11 GB), 32 GB memory. Git Bash and PowerShell side by side.

- **Scripts go in files.** Heredocs with code in them have failed in Git Bash five times. Write the file, then run it.
- Python on Windows writes CRLF and PowerShell 5 adds a byte-order mark: write with `newline="\n"` and `encoding="utf-8"`.
- Git Bash and PowerShell may find different Node versions. Check with `node -v` in the shell you use.
- Long scratch paths break `cd` and `git clone`. Use a short folder and absolute paths.
- Before you judge a change in the browser, check that the server runs from this folder: an old preview has shown stale code twice.
- `pkill -f` kills its own shell. Find the process id and stop that.
