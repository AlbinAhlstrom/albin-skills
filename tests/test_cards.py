"""Run: python3 tests/test_cards.py. Uses a card index of a few cards, no network."""
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugins", "mtg", "skills")
CARDS, BUY = os.path.join(ROOT, "cards", "scripts", "mtgcards.py"), os.path.join(ROOT, "buying", "scripts", "buylist.py")
sys.path.insert(0, os.path.dirname(CARDS))
bad = []


def check(what, ok):
    if not ok:
        bad.append(what)


with tempfile.TemporaryDirectory() as t:
    env = dict(os.environ, MTGCARDS_HOME=t, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")

    def run(script, *args):
        return subprocess.run([sys.executable, script, *args], capture_output=True, text=True, env=env, cwd=t, encoding="utf-8")

    def write(name, text):
        with open(os.path.join(t, name), "w", encoding="utf-8") as f:
            f.write(text)
        return os.path.join(t, name)

    os.environ["MTGCARDS_HOME"] = t
    import mtgcards as mtg
    source = {"Island": "Name:Island\nManaCost:no cost\nTypes:Basic Land Island\nOracle:({T}: Add {U}.)",
              "Sol Ring": "Name:Sol Ring\nManaCost:1\nTypes:Artifact\nOracle:{T}: Add {C}{C}.",
              "Harrow": "Name:Harrow\nManaCost:2 G\nTypes:Instant\nOracle:Search your library for up to two basic land cards."}
    index = {"source": "test", "cards": [mtg.parse(s) for s in source.values()]}
    write("index.json", json.dumps(index))
    write("export.csv", "English Name,Set Name,Set Code,Collector Number,Finish,Quantity\nSol Ring,Beta Set,BBB,10,nonfoil,1\n"
                        "Sol Ring,Alpha Set,AAA,2,nonfoil,1\nIsland,Alpha Set,AAA,12,nonfoil,9\nHarrow,Alpha Set,AAA,3,nonfoil,1\n")
    r = run(CARDS, "index", "export.csv")
    check("index: " + r.stderr[-300:], r.returncode == 0)
    deck = write("landing_party_v3.txt", "2 Sol Ring\n3 Harrow\n5 Island\n")

    # plan-forgotten: the decisions about a deck are printed when it is fetched, and never end up in the saved list
    r = run(CARDS, "show", deck)
    check("show prints the decisions", "Landing Party" in r.stderr and "Turned down" in r.stderr and "Decided" not in r.stdout)
    run(CARDS, "deck", "add", "Ninjas", deck)
    r = run(CARDS, "deck", "export", "Ninjas")
    check("export prints the decisions", "about Ninjas" in r.stderr and r.stdout.startswith("3 Harrow"))
    r = run(CARDS, "show", write("nytt.txt", "1 Harrow\n"))
    check("an unknown deck says so", "No decisions noted" in r.stderr)
    run(CARDS, "deck", "rm", "Ninjas")

    # pick lists follow his boxes: set, then collector number as a number
    out = run(CARDS, "picklist", deck).stdout
    check("picklist order: " + out, out.index("Alpha Set") < out.index("Sol Ring") < out.index("Harrow") < out.index("Island") < out.index("Beta Set"))
    check("picklist shortage", "Not owned: 2 Harrow" in out)
    out = run(CARDS, "picklist", write("en_lada.txt", "1 Sol Ring\n1 Harrow\n")).stdout
    check("picklist opens one box when one is enough", "Beta Set" not in out and "Sol Ring" in out)

    # wrong-language-order: no list without a language, none from misspelled names, none without the collection
    r = run(BUY, deck)
    check("a buy list needs a language", r.returncode != 0 and "--language" in r.stderr and not os.path.exists(os.path.join(t, "cardmarket.txt")))
    r = run(BUY, write("fel.txt", "1 Harow\n"), "--language", "English")
    check("a misspelled card stops the list", r.returncode != 0 and not os.path.exists(os.path.join(t, "cardmarket.txt")))
    r = run(BUY, deck, "--language", "English")
    check("buy list: " + r.stdout + r.stderr[-300:], open(os.path.join(t, "cardmarket.txt"), encoding="utf-8").read() == "2 Harrow\n")
    check("the language step is spelled out", "Language: English" in r.stdout)
    os.remove(os.path.join(t, "collection.db"))
    r = run(BUY, deck, "--language", "English")
    check("no buy list without the collection", r.returncode != 0 and "not loaded" in r.stderr)

print("\n".join(f"WRONG {b}" for b in bad) or "13 checks passed")
sys.exit(bool(bad))
