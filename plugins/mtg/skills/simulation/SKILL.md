---
name: simulation
description: "Plays Magic decks against each other in Forge and reports win rates: duels, four-player games, Commander pods. Use for \"simulera\", \"testa i Forge\", \"hur ofta vinner\", \"hur stark är\", or when a test would settle a deck question."
---

# Test decks in Forge

`scripts/sim.py` in this skill's folder does everything: it fetches and builds Forge, plays, and reports. Never build Forge by hand or write a new runner. Home-made simulators have given wrong answers.

## When

- Concrete proposals come first. Do not open with a simulation.
- Check the deck's `note` in the register. Measure again only if the list has changed, the old run was small, or he asks.
- Run one without asking only if it takes about five minutes at most, which means duels. Otherwise say what it would answer and how long it takes, and let him decide.
- Forge cannot judge a single card swap: one card moves the win rate by a few points, which takes over a thousand games to see. Argue from the card text and the plan, and test packages of changes.

## How

```
S=<this skill's folder>/scripts/sim.py
python3 "$S" run A.txt B.txt --games 20 --out RUN
python3 "$S" run A.txt B.txt C.txt D.txt --commander --out RUN
python3 "$S" run A.txt "precon:Vampiric Bloodlust" --commander
python3 "$S" report RUN --cards A
```

- The first run also builds Forge: about 3 minutes, once per session.
- Put his deck first. Take decks from the register with `deck export NAME` in `cards`. For Commander the first line must be the commander; the run prints which card it took.
- `precons REGEX` lists the ready-made Commander decks. His usual opponents: Vampiric Bloodlust, Multiverse Reforged, Dance of the Elements.
- `--ai smart` is the default, `fast` a rough first look, `max` Forge's strongest for a final check.
- A run that was cut off continues with the same `--out`.

| 20 games on two cores | fast | smart | max |
|---|---|---|---|
| Duel, 60 cards | 1 min | 3 min | 7 min |
| Four players, Commander | 15 min | 15 min | 50 min |

## He always sees the results live

He has asked for this: waiting without knowing is like waiting for a bus that may take five minutes or two hours.

1. Before the start: how many games, which level, how long.
2. Run it in the background and keep the turn going. Each line of output has games done, score so far and time left.
3. **Over five minutes:** use his page **Magic-simulering live**, slug `55e1fd5d-01d8-4eb4-a6a6-6e2199b30a22`. `RUN/live.json` is rewritten after every game and is already in the page's format. Add `start` (now, in milliseconds) and store it with `db_write` `set` on `runs/<short name>`, link the page, then `merge` the newest `live.json` about every other minute. Add `prev` with an earlier run's `res` to compare versions. The page's "25 % is even" line only fits four players.
4. **Under five minutes:** a short status in the chat after the first game and about every fifth.
5. Do not end the reply before the run is done. In a cloud chat, background work stops a few minutes after it.

## Reading the result

First pass: 20 games. Report, then stop. Go on only if he wants to.

| Games | Margin in a duel | Margin at a four-player table |
|---|---|---|
| 20 | ±22 points | ±19 |
| 50 | ±14 | ±12 |
| 100 | ±10 | ±8 |
| 400 | ±5 | ±4 |

- Give wins, games and margin together, never a bare percentage.
- Compare versions against the same opponents, at the same level and with the same `--seed`. Only `fast` plays the same games again from the same seed.
- Read at least two logs before you explain a result, and check that the cards the deck is about were cast (`report --cards`).
- Forge's AI plays worse than a person. It holds commanders back, seldom casts cantrips, misses most combos and never casts some cards (No Admittance). It overrates Multiverse Reforged. Elves won half their games here and far fewer in real tournaments.
- Write the result in the deck's `note` in the register, with date and number of games.
