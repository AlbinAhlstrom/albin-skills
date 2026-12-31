#!/usr/bin/env python3
"""Turn decks into a buy list for Cardmarket: what is missing when all of them are built at the same time.

  buylist.py DECK.txt [DECK2.txt ...] --language English [--extra STAPLES.txt] [--evidence FILE.tsv] [--out DIR]

--language is required on purpose. An order had to be redone because the wants list had no language set.
--evidence holds one card per line: name <tab> price in euro <tab> share of similar decks that play it, in percent.
Copies already promised to other built decks in the register do not count as owned.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "cards", "scripts"))
import mtgcards as mtg  # noqa: E402

ROWS = 150  # Cardmarket's limit per wants list, from its help page. Longer lists are split.
RULES = [(10, 50), (3, 30)]  # above this price in euro, at least this share of similar decks should play the card


def evidence(path, byname):
    out = {}
    for number, line in enumerate(open(path, encoding="utf-8-sig"), 1):
        if not line.strip():
            continue
        try:
            name, eur, share = line.rstrip("\n").split("\t")
            card, _ = mtg.find(name, byname)
            out[card["full"]] = float(eur.replace(",", ".")), float(share.replace(",", ".").rstrip("%"))
        except (ValueError, TypeError):
            sys.exit(f"{path}, line {number}: expected name <tab> euro <tab> percent, got {line.strip()!r}")
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("decks", nargs="+")
    p.add_argument("--language", required=True, help="the only language he accepts, normally English")
    p.add_argument("--extra", action="append", default=[], help="cards wanted on top of what the decks need")
    p.add_argument("--evidence")
    p.add_argument("--out", default=".")
    a = p.parse_args()
    _, byname = mtg.load()
    con = mtg.connect()
    if not con.execute("SELECT 1 FROM cards LIMIT 1").fetchone():
        sys.exit("The collection is not loaded, so owned cards would be bought again. Load it as the cards skill says.")
    names = {os.path.splitext(os.path.basename(d))[0] for d in a.decks}
    want, extra, problems = {}, {}, []
    for path, total in [(d, want) for d in a.decks] + [(e, extra) for e in a.extra]:
        got, bad = mtg.read_decklist(path, byname)
        problems += [f"{path}: {b.lstrip('- ')}" for b in bad]
        for card, q in got.items():
            total[card] = total.get(card, 0) + q
    if problems:
        sys.exit("No list was written. Fix these names first:\n" + "\n".join(problems))
    reserved = {}
    for deck, card, q in con.execute("SELECT dc.deck, dc.card, dc.qty FROM deck_cards dc JOIN decks d ON d.name = dc.deck "
                                     "WHERE d.blocked = 1"):
        if deck not in names:
            reserved[card] = reserved.get(card, 0) + q
    owned = dict(con.execute("SELECT name, qty FROM cards"))
    buy = {}
    for card in {*want, *extra}:
        if mtg.is_basic(card):
            continue
        missing = max(0, want.get(card, 0) - max(0, owned.get(card, 0) - reserved.get(card, 0))) + extra.get(card, 0)
        if missing:
            buy[card] = missing
    if not buy:
        print("Nothing to buy: he owns every card.")
        return
    known = evidence(a.evidence, byname) if a.evidence else {}
    os.makedirs(a.out, exist_ok=True)
    rows = sorted(buy.items(), key=lambda x: x[0].lower())
    files = []
    for start in range(0, len(rows), ROWS):
        name = "cardmarket.txt" if len(rows) <= ROWS else f"cardmarket-{start // ROWS + 1}.txt"
        files.append(os.path.join(a.out, name))
        with open(files[-1], "w", encoding="utf-8", newline="\n") as f:
            f.writelines(f"{q} {card}\n" for card, q in rows[start:start + ROWS])
    print(f"{sum(buy.values())} cards, {len(buy)} different: {', '.join(files)}")
    print(f"Tell him, in this order: paste the list, then Bulk Modification > select all > Language: {a.language}, "
          "check that it shows on a few rows, and only then run the Shopping Wizard.")
    if known:
        priced = sum(known[c][0] * q for c, q in buy.items() if c in known)
        print(f"About {priced:.2f} EUR before shipping for the {sum(c in known for c in buy)} cards with a price")
        weak = [(known[c][0], known[c][1], limit, c) for c in buy if c in known
                for price, limit in RULES if known[c][0] > price and known[c][1] < limit]
        seen = set()
        for eur, share, limit, card in sorted(weak, reverse=True):
            if card not in seen:
                print(f"! {card}: {eur:.2f} EUR, but only {share:.0f} % play it (want {limit} %). Drop it or give the reason.")
            seen.add(card)
    unpriced = sorted(c for c in buy if c not in known)
    if unpriced:
        print(f"No price or evidence for {len(unpriced)} cards: {', '.join(unpriced[:12])}{' …' if len(unpriced) > 12 else ''}")


if __name__ == "__main__":
    main()
