# Deckbuilding framework

Read this before building or reviewing a deck. Sections: 1 plan card, 2 targets by archetype, 3 land count, 4 density, 5 consistency, 6 a job for every card, 7 curve, 8 four-player games, 9 before you show the deck, 10 Commander.

The numbers in 2–5 are for 60 cards and come from `benchmarks.json` in the `cards` skill (1,022 top Standard and Pioneer decks from melee.gg, June–November 2026). The four-player adjustments in section 8 are judgment, not data: say so when you use them.

## 1. Plan card first

Write this before picking a single card, and show it to the user with the list:

- **Goal**: how the deck wins and roughly when (e.g. "drain every opponent with Elf enter-triggers while trading creatures; win turns 7–9").
- **Speed archetype**: aggro, midrange, control or ramp. It sets every target below. A theme (tribe, mechanic) sits on top of an archetype; it is not one.
- **Win routes**: at least two (board damage, drain, one big threat, alternate engine).
- **Enablers**: cards that make the plan possible (tribe members, mana for the top end, evasion for sneak).
- **Payoffs**: cards that reward the plan (lords, drain triggers, cost reducers).
- **Interaction**: what the deck must answer (fliers, big creatures, enchantments, combo pieces) and with what.
- **Card flow**: how it refuels (draw, card selection, recursion, value from enter-triggers).
- **Mana**: colours, land count, fixing, ramp.

## 2. Targets by archetype (top decks: p25 / median / p75)

| | aggro | midrange | control | ramp |
|---|---|---|---|---|
| lands | 22 / 22 / 23 | 22 / 24 / 25 | 21 / 25 / 26 | 24 / 26 / 26 |
| avg MV of nonland cards | 1.84 / 2.00 / 2.14 | 2.33 / 2.59 / 3.23 | 2.46 / 2.94 / 3.23 | 2.89 / 2.97 / 3.12 |
| creatures | 21 / 22 / 26 | 14 / 17 / 23 | 1 / 4 / 10 | 20 / 24 / 27 |
| instants + sorceries | 5 / 9 / 12 | 6 / 10 / 17 | 23 / 27 / 28 | 4 / 4 / 6 |
| removal (incl. wipes, bounce) | 5 / 7 / 8 | 5 / 9 / 13 | 14 / 16 / 18 | 1 / 2 / 6 |
| board wipes | 0 | 0 / 0 / 1 | 2 / 3 / 4 | 0 |
| card draw / selection | 6 / 8 / 10 | 4 / 8 / 11 | 8 / 11 / 15 | 0 / 1 / 5 |
| ramp / fixing | 0 / 0 / 4 | 0 / 4 / 7 | 0 / 2 / 4 | 10 / 14 / 16 |
| interaction at MV ≤ 2 | 3 / 5 / 10 | 3 / 6 / 9 | 9 / 12 / 16 | 0 / 1 / 2 |
| curve medians MV 1 / 2 / 3 / 4 / 5 / 6+ | 14 / 15 / 3 / 2 / 0 / 0 | 10 / 9 / 7 / 4 / 1 / 0 | 8 / 11 / 7 / 3 / 1 / 4 | 9 / 7 / 7 / 7 / 0 / 3 |

Classification used by `deckcheck`: control ≤12 creatures and ≥12 removal + counters; ramp ≥8 ramp and avg MV ≥2.8; aggro avg MV ≤2.25 and ≥18 creatures; otherwise midrange. Pass `--arch` when the plan card says otherwise.

## 3. Land count

- Model from the same decks: **lands ≈ 19.4 + 1.53 × average MV of the nonland cards**. It explains only about a third of the variation (R² 0.32), so treat it as a starting point.
- Median lands by average MV: 1.5–2.0 → 22, 2.0–2.5 → 23, 2.5–3.0 → 24, 3.0–3.5 → 25.
- Landcyclers and modal double-faced lands count as about half a land each (judgment).
- 4-player free-for-all: add about one land (section 8).

## 4. Density from draw odds

Chance of at least one copy among the first 9 cards (opening hand plus two draws on the play), 60-card deck:

| copies | 2 | 3 | 4 | 6 | 8 | 10 | 12 | 16 | 20 |
|---|---|---|---|---|---|---|---|---|---|
| P(≥1 in 9 cards) | 28% | 39% | 49% | 64% | 75% | 83% | 89% | 95% | 98% |

- Something the plan needs by turn 3 (early plays, tribe members, evasion for sneak): 12–16+ copies.
- A role the deck needs most games (removal, card draw, the main payoff): 8–10.
- A specific card you want sometimes: 3–4. A one-of is a bonus, never the plan.
- Count by function, not by name: three different 2-mana removal spells are one role with 3 copies.

## 5. Consistency

Top decks run a median of 13 distinct nonland cards, 6 four-ofs, and 78% of their nonland slots in 3–4-ofs. From a collection without many playsets, keep the same shape by grouping cards that do the same job and counting the group as one card. More than ~20 distinct nonland cards means the deck has no repeatable plan.

## 6. Every card has a job

Give each nonland card one primary role: threat, enabler, payoff, interaction, card flow or mana. Then check that the counts per role meet the targets and the plan card. Cut cards that fill no role or only a role that is already full. Cards that fill two roles (removal on a body, draw on a threat) are worth a slot above their raw power.

## 7. Curve by turn

- Ask "what do I do on turns 1–4?" in every deck. Count plays per mana value, not just creatures.
- Aggro: about 29 nonland cards at MV ≤ 2; nothing above 4.
- Midrange: early interaction and creatures at 1–3, threats at 3–4, a few top-end cards.
- Control: 12+ interaction at MV ≤ 2, card draw, few threats that each win alone.
- Ramp: ramp at 1–2, then 4s, then 6s; little at 5. Cut cheap interaction for ramp.
- Count alternative costs (sneak, convoke, affinity) and cycling as the mana you will actually pay.

## 8. 4-player free-for-all (judgment, not data)

Only for decks meant for his group's four-player table. Several of his decks are for duels: check the memory note.

- About one more land than the benchmark: games run longer and the top end matters more.
- More card flow than the median: you face three opponents' threats.
- Prefer effects that hit **each opponent** (drain, discard, damage): they scale by three.
- Prefer flexible and mass removal over narrow answers; counterspells protect only you from one of three players.
- Pure aggro is weaker: attacking one player leaves you open to two, and fast decks become the target. Lean midrange.
- Resilience matters: recursion, protection and threats that come back.
- Keep decks fun to face: no lock pieces unless the group agrees. Infinite combos are fine, but tell him which ones the deck has.

## 9. Before you show the deck

- Name every card with tournament play (0.5% or more in any format) or a high price that ended up OUT, with the reason. Missing a strong card silently is the failure the full review exists to prevent.
- Show the plan card, the list and the deckcheck summary together.

## 10. Commander

Albin has chosen the Command Zone podcast's template: 38 lands, 10 ramp, 12 card advantage, 12 targeted disruption, 6 mass disruption and about 30 plan cards. The sum is above 99 because some cards fill two roles. Count every card's roles, compare with the template and explain each gap.

- Sections 1, 6 and 8 apply as they are. The archetype table and the land model in 2–5 do not: they describe 60-card decks.
- Check that the commander's ability works where you count on it. Most do nothing from the command zone.
- He wants to take the steps himself in some rebuilds. Then give tips and alternatives for the step he is on, not a finished list.
