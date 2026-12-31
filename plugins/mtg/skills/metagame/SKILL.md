---
name: metagame
description: "Tournament data for Magic: which cards and decks are played, win rates, new archetypes, best decks per format. Use for \"mest spelade\", \"meta\", \"turnering\", \"proffs\", \"bästa leken i Standard/Modern\", or when a deck needs real decklists as evidence."
---

# Tournament data

Load `cards` for card text. Answer from decklists, not from articles about them, when he asks what is played.

## Decklists: MTGODecklistCache

GitHub `Jiliac/MTGODecklistCache` holds MTGO and melee.gg events as JSON, updated daily. The full repository is large, so take only the months you need:

```
git clone -q --depth 1 --filter=blob:none --no-checkout https://github.com/Jiliac/MTGODecklistCache mtgo
cd mtgo && git ls-tree -r --name-only HEAD | grep -E '^Tournaments/.*/2026/(11|12)/' > want.txt
git sparse-checkout init --no-cone && git sparse-checkout set --stdin < want.txt && git checkout -q
```

- Each file has `Tournament` and `Decks`, with `Mainboard` and `Sideboard` lists. Melee files also have rounds, which give win rates.
- **MTGO events appear twice.** Remove duplicates on the trailing event number in the address, otherwise counts are too high.
- Check one event against the official numbers before trusting a count. magic.gg publishes them for the World Championship and Pro Tours.
- Card names differ from Forge for two-faced cards: match on the front name.

## Other sources

- melee.gg for paper events, mtggoldfish.com for shares and prices. mtgdecks.net refuses automated reading.
- Bans: Wizards' own announcement. Lists from before the latest one may hold banned cards.
- `cards/references/playrate.json` has play rates for June–November 2026. Rebuild it from the repository above when it is over three months old.

## Say how sure it is

- Give events, decks and dates behind every number. Say from which rank a list is mostly chance.
- "Pro" events are few. Say so if you widen to MTGO and larger paper events.
- A deck that wins in Forge is not proven: elves did there and lost in real events. Search for the idea among real lists before calling it new.
- For a new archetype he wants something unusual and fun that still wins, with cards that stay legal after the next rotation.
