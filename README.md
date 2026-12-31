# albin-skills

What Claude should know about working with me, and how it gets better at it. Two weaknesses are behind it: Claude does not know what happened in other chats, and it repeats mistakes that nobody has written down.

This repo is the source. A push reaches every chat and Claude Code by itself.

| Plugin | Skill | What it is for |
|---|---|---|
| `core` | `improve` | Turns feedback and failures into permanent changes. Holds the lessons log. Weekly review |
| | *hook* | Reminds each Claude Code session of all this, and says when the review is due |
| | `sparring` | Thinks and argues, builds nothing until I say "kör" |
| `mtg` | `cards` | Card text, rules, my collection and the deck register |
| | `deckbuilding` | From plan to finished list. Holds what I have decided per deck |
| | `simulation` | Plays decks in Forge, with live results |
| | `buying` | Buy lists, Cardmarket, boxes |
| | `metagame` | Tournament data |
| `personal` | `writing` | My voice, and my method for rhymes |
| | `invoicing` | RUT invoices |
| | `shopping` | Price checks and finding things |
| `code` | `coding` | Shared way of working, traps on my computer |
| | *hook* | Stops shell commands that have failed more than once. Only in Claude Code |

## Four kinds of memory

| Kind | Where | Loaded |
|---|---|---|
| How to do things | `SKILL.md` and `references/` | When the topic comes up |
| What was decided or turned down, and why | Next to the project: `decks.md`, or the code project's own repo | The card script prints it whenever a deck is fetched |
| Mistakes, and how often they came back | [`LESSONS.md`](plugins/core/skills/improve/LESSONS.md) | When improving |
| Guards | Scripts, hooks and tests | By themselves. Some *stop* a mistake, others only *help*, and the log says which |

Short facts about me, and rules for every chat, are in Claude's own memory.

## The loop

1. Something goes wrong, takes too long or has to be researched, or I say what I think.
2. The cause is fixed in one place, then the task is done again with the fix.
3. The mistake is noted in the lessons log. If it was there already, text was not enough and a guard is built.
4. Every change is one commit. "Ångra" reverts it.
5. Once a week, before anything else, Claude goes through what was missed: chats in a chat, Code sessions in Claude Code.

## Rules for the repo

- A rule lives in one place. English names, my own words as triggers.
- What only makes up for a weakness in today's model goes under `## Workaround` in its skill, so it can be tested and deleted when a new model comes. `python3 scripts/check.py` lists where they are.
- Push with `python3 scripts/check.py --push`. It checks the files and every commit that would be sent.
- The repo is public. Nothing about other people, my work, health or money. Git keeps it forever.
- No `version` in `plugin.json`: then every push counts as an update.
