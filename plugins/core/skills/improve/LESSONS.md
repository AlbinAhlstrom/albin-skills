# Lessons

Mistakes worth remembering, and how often they came back. `improve` says when to write here.

- **First time:** fix the skill, script or instruction. `Guard: none` is fine.
- **Second time:** text was not enough. Build a guard. `stops` means the mistake cannot happen, and a test in `tests/` proves it. `helps` means there is a tool or reminder that still has to be used. `none, because …` only if nothing can be built.
- **Again, with only `helps`:** turn it into `stops`, or say why not.

Last review, chats: 2026-12-31
Last review, Code: never

## heredoc-patch
- Seen: 5 (chess steps 4, 7, 11, 13, 18; Oct 2026)
- What: scripts sent through a bash heredoc failed on backticks and quotes, or hung waiting for input. It was written down each time and happened again.
- Fix: `coding`, scripts go in files
- Guard: stops, plugins/code/hooks/guard.py

## forge-rebuilt
- Seen: 4 (Magic chats, Nov–Dec 2026)
- What: Forge and a new runner were set up from scratch in chat after chat.
- Fix: `simulation`
- Guard: helps, plugins/mtg/skills/simulation/scripts/sim.py

## pkill-own-shell
- Seen: 3 (chess step 24 twice, 28 Dec 2026 once)
- What: `pkill -f` matched its own command line and killed the session's shell.
- Fix: `coding`
- Guard: stops, plugins/code/hooks/guard.py

## vacuous-test
- Seen: 3 (chess steps 3a, 5, 23)
- What: tests passed without testing anything. Found by reading them, not by running them.
- Fix: `coding`, break the code once and see the test fail
- Guard: none, because it takes judgment. Mutation testing is worth trying in the next project.

## stale-dev-server
- Seen: 2 (chess steps 13, 18)
- What: the browser showed old code from a server in another folder, so changes looked as if they had not worked.
- Fix: `coding`, check the folder first
- Guard: none, because it depends on the project's own dev server. Give new projects a start script that prints its folder and fails if the port is taken.

## touch-breaks
- Seen: 5 (chess steps 50, 80, 81, 82, 94)
- What: tooltips, drag and panels worked with a mouse and broke on phones.
- Fix: `coding`, check by touch at phone size
- Guard: none, because the test belongs in the project. Suggest a touch test at 390 px width in chess.

## card-from-memory
- Seen: 4 (four Magic chats, Nov–Dec 2026)
- What: card text, colour or cost stated from memory and wrong.
- Fix: `cards`, look up every card
- Guard: helps, plugins/mtg/skills/cards/scripts/mtgcards.py

## good-card-missed
- Seen: 2 (Cool but Rude; Phlage)
- What: a strong candidate was never considered, because candidates were picked from a skimmed list.
- Fix: `deckbuilding`, a verdict for every candidate
- Guard: helps, plugins/mtg/skills/cards/scripts/mtgcards.py

## plan-forgotten
- Seen: 2 (Ninjas; Landing Party tokens, 30 Dec 2026)
- What: a new build ignored a plan or a decision from an earlier chat.
- Fix: the card script prints the deck's decisions every time it is fetched
- Guard: helps, plugins/mtg/skills/cards/scripts/mtgcards.py

## wrong-language-order
- Seen: 2 (Japanese box, Cardmarket cart redone; Dec 2026)
- What: cards in other languages, because no language was set before the wizard ran.
- Fix: `buying`
- Guard: stops, plugins/mtg/skills/buying/scripts/buylist.py

## weak-evidence-buy
- Seen: 2 (Cardmarket list, Dec 2026)
- What: dear cards on the buy list had less support than a plain netdeck, and precon cards looked popular only because they came in the box.
- Fix: `buying`, evidence for every card
- Guard: helps, plugins/mtg/skills/buying/scripts/buylist.py

## silent-simulation
- Seen: 1 (Dec 2026)
- What: he waited without knowing how far a simulation had come.
- Fix: `simulation`, progress after the first game and every fifth, live page for long runs
- Guard: helps, plugins/mtg/skills/simulation/scripts/sim.py

## built-before-looking
- Seen: 2 (this system, Dec 2026)
- What: started building before existing solutions, his own included, had been checked. Provable already had half of this system.
- Fix: `improve`, and a reminder at the start of every Claude Code session
- Guard: helps, plugins/core/hooks/session_start.py

## tuned-without-talking
- Seen: 1 (chess step 21)
- What: "You didn't really talk to me about what you thought at all."
- Fix: `coding`, say what you think after the first round
- Guard: none

## salesy-text
- Seen: 2 (messages and texts, Nov–Dec 2026)
- What: drafts that sold, explained or asked too much.
- Fix: `writing`
- Guard: none, because it is a matter of tone. His corrections are in the skill as examples.

## old-history-pushed
- Seen: 1 (this repo, 31 Dec 2026)
- What: text was removed from the files, but an earlier commit still held it and went out with the first push.
- Fix: `improve`, push through the check script
- Guard: stops, scripts/check.py
