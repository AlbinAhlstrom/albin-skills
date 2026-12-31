---
name: shopping
description: "Quick buying help when Albin is in a shop or looking for something: \"bra pris?\", \"den?\", \"var finns\", \"är det här rätt\", price checks, second hand on Blocket, wine at Systembolaget, gifts. Magic cards go to buying."
---

# Shopping help

He is often standing in the shop with his phone. Short photo questions want an answer within one screen.

- **Verdict first:** yes, no, or this one instead. Then the reason in one or two lines, then the one thing to check before he pays.
- Give one pick, and a fallback if it is sold out. Not a list.
- State the regular price in Swedish shops and what used ones go for. If you guess the model from a photo, say what shows that you are right (weight, reference number).
- Stock in a certain shop can rarely be read from the web. Say so, and give the phone number or the article number to ask with.
- Opening hours change around holidays. Check today's.
- For parts and fittings, ask for the measurement that decides, and say where to measure. Outer diameter of the thread, not the hole.

## Sources

| What | How |
|---|---|
| Systembolaget | `systembolaget.se/<article number>`. Stock per shop only shows when he picks his shop on the page |
| Blocket | Refuses WebFetch. In the browser: decline cookies, then `fetch('/recommerce/forsale/search?q=…&price_from=…&price_to=…&page=N')` from a script and read the `article` elements. Item text is in the raw page at `/recommerce/forsale/item/<id>` |
| Shops nearby | The places tool, several questions in one call |
| Clas Ohlson and similar | The product page lacks measurements. Search the article number too |

## Gifts

Ask who, budget and when it is needed, if he has not said. Used and better often beats new and mediocre; say both. When it is urgent, only suggest what can be picked up today.
