---
name: buying
description: "Buying Magic cards for Albin: buy lists, Cardmarket and Alphaspel orders, which singles, boxes or precons are worth it, checking a cart or seller. Use for \"köplista\", \"Cardmarket\", \"varukorg\", \"vilken box\", \"värt att köpa\"."
---

# Buy Magic cards

Load `cards` first, for prices and what he owns. Never place an order, and never click anything that pays.

## Make the list

```
python3 <this skill's folder>/scripts/buylist.py DECK.txt … --language English [--extra STAPLES.txt] [--evidence cards.tsv] --out DIR
```

- It counts what is missing when all the decks are built at the same time, leaves out what he owns, splits at 150 rows and stops on misspelled names. Do not work it out by hand.
- Cards he agreed to buy are not owned until they are in his export.
- **Evidence for every card.** Over 10 €, about half of all decks with the same commander or plan should play it, 3–10 € about a third. Otherwise drop it or say why it still belongs. He rejected a list whose dear cards had weaker support than a plain netdeck. No single card at 50 USD or more in the 60-card decks.
- Staples in several copies are welcome (Sol Ring, Arcane Signet, Command Tower): he wants to build from cards at home.
- He does not care about foil or condition. He does care about language: **English only**.

## Evidence and prices

The shell cannot reach these sites; use WebFetch or the browser.

| What | Where |
|---|---|
| Share of decks per commander | `json.edhrec.com/pages/commanders/<slug>.json`, add `/upgraded.json` for bracket 3 |
| Combos | commanderspellbook.com |
| Prices, legality, all printings | Scryfall API from a browser tab, `prices.eur` is Cardmarket's trend for that printing |
| Human upgrade guides | EDHREC precon pages, Draftsim |

- The trend price is for the cheapest copy in any language. English-only costs more, so say that the sum is a floor.
- A precon's own cards look popular because they came in the box. Discount them.

## On Cardmarket

Cardmarket stops automated browsers, so he clicks and sends screenshots or the wizard's PDF.

1. New wants list, paste. 2. **Bulk Modification, select all, Language: English.** Check that it shows on a few rows. 3. Shopping Wizard, "Reduce Price". 4. He sends the result, you compare sellers over the whole purchase before anything goes in the cart. 5. Fill up from sellers already in the cart ("Seller's Articles on My Wants List"): it saves a whole shipping fee.

Before he pays, check every row: language, duplicates of what he owns, and small orders whose shipping costs more than the cards.

Paying into Cardmarket by bank transfer: the recipient's address is Cardmarket's own, not the bank's, and the reference stands alone in its field. Let him read the account number from Cardmarket's page.

## Boxes and precons

- Judge a box by which cards he lacks: count per rarity and set in his collection. A set he has opened two boxes of gives little, whatever its average value.
- "Hit rate" for him means cards that are playable in many future decks, not resale value.
- Say plainly when singles are the better buy. They usually are. A box is for the fun of opening it.
- Check the language of the box in the seller's text and picture. One turned out to be Japanese.
- He likes to pick up in a shop in Stockholm rather than wait for mail.
