---
name: deckbuilding
description: "Builds and revises Albin's Magic decks, 60 cards and Commander: new decks, swaps, upgrades, mana bases, pick lists. Use for \"bygg en lek\", \"vad ska jag byta ut\", \"uppgradera\", \"skriv ut listan\", \"plocka fram\", or when a deck is judged or compared."
---

# Build and revise decks

Load `cards` first. It has the card rules, the collection and the register. `S` below is its script, `../cards/scripts/mtgcards.py` counted from this skill's folder.

## 1. Start from what exists

- `python3 "$S" deck export NAME` prints the list, and with it the deck's entry from `references/decks.md`: the plan, what he has decided and what he has turned down. For a new deck, read the taste section there. Never suggest something he turned down without saying what has changed.
- Take the newest list he confirmed: the register first, then past chats (search the deck's name), with its test results and any agreed buy list.
- Never improvise a new version of a deck that already has a plan. Say in one line which list and date you start from.
- Scale the work to the question. A new deck or a rework takes every step below. For a single swap, look up the cards that could fill that role and compare them, and skip the full review.

## 2. Plan before cards

Read `references/deckbuilding.md` and follow it: plan card, targets, land model, density, a job for every card, curve, the four-player adjustments and Commander. Show the plan card with the list. If the plan is unclear, settle it before choosing cards: he has asked for this when lists felt unfocused.

## 3. Go through every candidate

- `python3 "$S" review --colors <deck colours>` lists every free nonland card. Give each one a written verdict (IN / MAYBE / OUT and the reason, tied to the plan card). Picking from a skimmed list has dropped good cards. Targeted searches are only a cross-check.
- Lands get the same review: `python3 "$S" pool --free --type Land --colors <deck colours> --full`. Build the mana base from that list first. A land whose colour identity reaches outside the deck goes in only when no listed land does the job, with the reason written down. Re-check it when the card that needed it is cut.
- For precon-based decks, read human upgrade guides (EDHREC, Draftsim) and check combos on commanderspellbook.com before adding ideas of your own.

## 4. Swaps

- Each swap names the card out, the card in and how it serves the plan. If an earlier test or something he said speaks against it, say so in the same line.
- Suggest few at a time. When seven cards change at once, nobody can tell which one helped.
- Compare a newly found card with the top of the curve too, not only with cards at the same cost.

## 5. Check the list

- `python3 "$S" deckcheck DECK.txt [--arch aggro|midrange|control|ramp] [--theme REGEX]` for 60 cards: explain every LOW or HIGH as intended, or fix it.
- `python3 "$S" verify DECK.txt --db`, with `--as-deck NAME` for a deck already in the register and `--commander "NAME"` for Commander (100 cards, one of each, inside the colours). Fix every problem it reports.
- Every land taps for a colour the deck uses, and no free on-colour land was left out for an off-colour one.

## 6. Present it

- Lists and pick lists come from the script, see "Write out a list" in `cards`.
- What to buy is a list of its own, made with `buying`.
- Show the rules text of every card that is new to the deck.

## 7. Save it

In the same turn: the agreed list goes to the register, as `cards` describes. A decision, a changed plan or something he turned down goes to `references/decks.md`, with the reason and the date, saved the way `improve` says.
