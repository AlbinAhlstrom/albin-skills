---
name: cards
description: "Magic card facts and Albin's collection: exact card text, rules, prices, what he owns, what is free, registered decks. Use for every question about a card, \"samling\" or \"äger jag\", when he attaches an export (csv from Mythic Tools), and together with every other Magic skill."
---

# Cards and collection

Never state what a Magic card does, costs or how it interacts from memory. Look it up first, every time, in the same turn. Memory may only suggest what to search for.

## Rules

1. **Look up every card you mention**: his cards, cards you suggest cutting, purchase candidates and opponents' cards. "Well-known" cards are no exception.
2. **All faces count** on double-faced, split and adventure cards.
3. **Find candidates by searching**, not from memory: `pool` for his own cards, `search` for all cards. Judge the hits on their actual text.
4. **Show the text in the reply** for every card you recommend adding or buying, and for any card whose exact wording an argument depends on. For a whole decklist, say that all cards were verified and give the source line (`Card-Forge/forge <commit> <date>`).
5. **Interactions and rules**: quote the exact words the conclusion rests on. If it also depends on rules beyond the printed text, check rulings with an MTG connector or the web (scryfall.com, the Comprehensive Rules) and say what you checked. If you could not check it, say so.
6. **Prices and availability** are never from memory. Use a connector, the web, or the Mythic Tools prices in the collection (say they come from his export and its date). Give source and date.
7. **Card not found** (new spoiler, typo): show the close matches. If it is still missing, try the web, and mark the card unverified until confirmed.
8. Every count, colour split and "do I own X" comes from the database. Tokens in the export are expected to be unmatched; report any other unmatched name.

## Setup, once per session

`S` is the absolute path of `scripts/mtgcards.py` in this skill's folder. Run it from there, do not copy it. It uses Forge's card database (about 34,000 cards, updated almost daily) and needs git and GitHub access. Forge has no prices, rulings or legality.

```
python3 "$S" setup
```

## Cards

```
python3 "$S" lookup "Mossborn Hydra" "Genesis Device"
python3 "$S" search --text "landfall" --type creature --colors G --max-mv 3
```

- `--text`, `--type` and `--name` are case-insensitive regular expressions. `--colors` keeps cards whose colour identity is a subset (`G`, `GU`, `''` for colourless). `--min-mv`, `--max-mv` and `--limit` narrow the hits.
- More than 12 cards go to a `mtgcards-*.md` file. Read all of it.
- If an MTG or Scryfall connector exists in the session, use it for rulings, prices and legality.

## His collection

**MTG-samling** is his private page: https://claude.ai/artifact/NxNYfK9TULcijoczsPdPuE, slug `b1cb18ea-4b9a-483c-9449-f9b510d4c4ed` (otherwise `list_artifacts`, query "MTG-samling"). It holds the last import as files under `data/` and the deck register in its database, collection `decks`. The local database lasts only for this session.

### Load it at the start of a collection or deck session

1. Run `setup`.
2. Get the collection. The first that applies:
   - He attached an export: `python3 "$S" index EXPORT.csv` without being asked. It is now the current collection. Store it, see below.
   - Otherwise fetch it from the page with `read_file` and `paths: ["data/export.csv"]`, which saves it as a file instead of printing it, and index that. If the page has no such file, take `data/cards.json` the same way. It lacks set numbers and boxes. Tell him the import date (`db_get` on `meta/collection`) and ask for a new export only if he has got cards since then.
3. Get the register: `db_list` on `decks` with `as_file: true`, then `python3 "$S" deck load FILE`. It prints shortages and conflicts between decks.
4. Before proposing decks: `python3 "$S" overview`, and read the whole file.

### Queries

```
python3 "$S" pool --free --colors WB --tag removal --max-mv 3
python3 "$S" pool --free --commander --colors WUBRG --sort eur
python3 "$S" pool --free --kw sneak --full
python3 "$S" pool --free --tag ramp --tag draw            # both
python3 "$S" pool --free --tag "removal|wipe" --no-lands  # either
```

- "Free" means owned minus copies in blocked decks. Blocked decks are off-limits for other decks unless he says otherwise. Basic lands are never short.
- Lines read `free/owned Name {cost} [identity] type | rarity price | tags | tournament play`. Play rate is the share of 60-card tournament decks from June–November 2026 that run the card (`references/playrate.json`). It is a power signal, not proof of fit. Newer cards look unplayed, and Modern rates reflect a different card pool.
- More filters: `--name`, `--text`, `--type`, `--sub Elf`, `--exact`, `--rarity mythic,rare`, `--set ECL`, `--legendary`, `--gc`, `--sort name|mv|eur|qty|play`. `--full` adds the rules text. Over 40 rows go to a file.
- Tags: ramp, draw, removal, wipe, counter, bounce, tutor, protection, evasion, tokens, recursion, lifegain, anthem, counters, sac-outlet, aristocrats, landfall, spells, graveyard, blink. They come from patterns in the rules text and are search aids, not facts: read the card before recommending it, and search the text for what the tags miss.
- For lists that need colour, set number or box, query `~/.mtgcards/collection.db` (SQLite, tables `cards` and `printings`).

### The register

It is the only record of which lists exist, so write to it in the same turn a list is agreed, changed or physically built. Do not wait for the word "final": lists that never got it had to be dug out of old chats.

- `blocked` is true when the deck is physically built or its cards are promised to it, otherwise false.
- `note` holds status, date and test results in a few words, for example "Byggd 22 dec. 12/60 i fyrspelare, Forge."
- `python3 "$S" deck add NAME DECK.txt --note "…"`, with `--open` when not blocked and `--commander "NAME"` for a Commander deck. Then `deck json NAME` prints the document. Store it with `db_write` `set` on `decks/NAME`, with `ifVersion` when the deck already exists. The page shows it at once.
- `deck list | show | export | block | open | rm NAME` work on the local copy only. `export` puts the commander first, which `simulation` needs.
- Deck files hold one card per line: `4 Card Name`, with or without `(SET) 123`. The reading layout with "•" works too.

### Write out a list

- `python3 "$S" show DECK.txt [--commander "NAME"]` prints lines he can paste into Mythic Tools, with set and collector number, commander first, lands last and alphabetical. This is what he means by a deck list. Give it in a code block.
- `--read` groups by mana value with costs, for reading.
- `python3 "$S" picklist DECK.txt [DECK2.txt …]` prints what to fetch. His cards are sorted by set, one box per set, in collector number order, so the list follows that and opens as few boxes as possible. It needs the full export, not `cards.json`.

### After a new export

`python3 "$S" webdata OUT_DIR`, then `publish_files` to the slug in mode `patch` with the four files as `data/export.csv`, `data/cards.json`, `data/meta.json` and `data/overview.md` (`base_version` from `get_artifact`), and `db_write` `merge` on `meta/collection` (with `ifVersion`) with the new date and totals. Send `index.html` only when the page itself must change.

## Game Changers and brackets

The script flags the official list of 14 December 2026 (59 cards). Bracket 3 allows three, none of them permanent fast mana. Bracket 4 allows six, at most three of them fast mana. Both change, so check online before stating a deck's bracket.

## Workaround

For weaknesses in the model, not facts. Test them when a new model comes and delete what is no longer needed.

- Never slice rules text in your own code (no `[:200]`). When a result is written to a file, read the entire file before relying on it.
- Never count cards by eye, and never read an export into the conversation.
