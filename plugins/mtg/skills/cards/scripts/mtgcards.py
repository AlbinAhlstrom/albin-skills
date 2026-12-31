#!/usr/bin/env python3
"""Exact Magic card text from Forge's card database (github.com/Card-Forge/forge),
plus a database of the user's collection built from a Mythic Tools CSV export.

Card text
  setup                         fetch/refresh the card data and build the index
  lookup NAME [NAME ...]        full text of each card (all faces)
  search [filters]              find cards by text/type/colour/mana value
  collection EXPORT.csv         join a collection export with the card text
  verify DECK.txt [--commander NAME] [--collection EXPORT.csv | --db [--as-deck NAME]]

Collection database (~/.mtgcards/collection.db)
  index EXPORT.csv              (re)build the collection from a Mythic Tools export, or from the
                                page's stored export.csv or cards.json
  deck add NAME DECK.txt [--open] [--commander NAME] [--note N]   register a deck (blocked by default);
                                adding it again keeps the note and commander you do not give
  deck list | deck show NAME | deck rm NAME | deck block NAME | deck open NAME
  deck export NAME              print the deck as "N Card Name" lines
  deck load FILE                register every deck in a saved db_list answer, or in the page's meta.json
  deck json NAME                print the deck as the document that db_write stores
  show DECK.txt [--commander NAME] [--read]    the decklist to paste into Mythic Tools, or --read: by mana value
  picklist DECK.txt [DECK2.txt ...]            owned cards to fetch, in the order they are sorted in his boxes
  pool [filters]                query owned cards; free = owned minus copies in blocked decks
  overview [--out FILE]         compact markdown overview of the free pool
  webdata OUT_DIR               export.csv, cards.json, meta.json and overview.md for the MTG-samling page
  deckcheck DECK.txt [--arch A] [--theme REGEX]   compare a deck with top tournament decks
  review --colors R             exhaustive review sheet: every free nonland card in the colours, most-played first

Output is never truncated. Long results go to a .md file whose path is printed.
"""
import argparse, csv, datetime, difflib, json, math, os, re, shutil, signal, sqlite3, subprocess, sys, time, unicodedata

HOME = os.environ.get("MTGCARDS_HOME", os.path.expanduser("~/.mtgcards"))
REPO = os.path.join(HOME, "forge")
CARDS = os.path.join(REPO, "forge-gui", "res", "cardsfolder")
INDEX = os.path.join(HOME, "index.json")
DBFILE = os.path.join(HOME, "collection.db")
OUT = os.environ.get("MTGCARDS_OUT", os.getcwd())
MAX_INLINE = 12  # more cards than this -> write a file instead of stdout
COLOR = {"white": "W", "blue": "U", "black": "B", "red": "R", "green": "G"}
SUPERTYPES = {"Legendary", "Basic", "Snow", "World", "Ongoing", "Host", "Elite"}
CARDTYPES = {"Artifact", "Battle", "Conspiracy", "Creature", "Dungeon", "Enchantment", "Instant", "Kindred",
             "Land", "Phenomenon", "Plane", "Planeswalker", "Scheme", "Sorcery", "Tribal", "Vanguard"}
RARITY_RANK = {"common": 1, "uncommon": 2, "rare": 3, "mythic": 4}
BASICS = {"plains", "island", "swamp", "mountain", "forest", "wastes"}
# Official Commander Game Changers: 59 cards, list last changed 2026-12-14.
# The list changes over time: re-check it online before relying on it for a bracket.
GAME_CHANGERS = {
    "Ad Nauseam", "Ancient Tomb", "Aura Shards", "Bolas's Citadel", "Braids, Cabal Minion", "Chrome Mox",
    "Crop Rotation", "Cyclonic Rift", "Demonic Consultation", "Demonic Tutor", "Displacer Kitten",
    "Drannith Magistrate", "Enlightened Tutor", "Entomb", "Farewell", "Field of the Dead", "Fierce Guardianship",
    "Force of Will", "Gaea's Cradle", "Gamble", "Gemstone Caverns", "Gifts Ungiven", "Glacial Chasm",
    "Grand Arbiter Augustin IV", "Grim Monolith", "Griselbrand", "Humility", "Imperial Seal", "Intuition",
    "Jeska's Will", "Lion's Eye Diamond", "Mana Drain", "Mana Vault", "Mishra's Workshop", "Mox Amber",
    "Mox Diamond", "Mox Opal", "Mystical Tutor", "Narset, Parter of Veils", "Natural Order", "Necropotence",
    "Notion Thief", "Opposition Agent", "Orcish Bowmasters", "Rhystic Study", "Seedborn Muse", "Serra's Sanctum",
    "Smothering Tithe", "Survival of the Fittest", "Sylvan Primordial", "Tainted Pact", "Teferi's Protection",
    "Tergrid, God of Fright", "Thassa's Oracle", "The One Ring", "The Tabernacle at Pendrell Vale",
    "Underworld Breach", "Vampiric Tutor", "Worldly Tutor"}
TAGS = ["ramp", "draw", "removal", "wipe", "counter", "bounce", "tutor", "protection", "evasion", "tokens",
        "recursion", "lifegain", "anthem", "counters", "sac-outlet", "aristocrats", "landfall", "spells",
        "graveyard", "blink"]


# ---------------------------------------------------------------- card data

def norm(s):
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = s.replace("Æ", "Ae").replace("æ", "ae")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).strip().lower()


def setup(_=None):
    os.makedirs(HOME, exist_ok=True)
    if os.path.isdir(os.path.join(REPO, ".git")):
        subprocess.run(["git", "-C", REPO, "pull", "-q", "--depth", "1"], check=False)
    else:
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--sparse",
                        "https://github.com/Card-Forge/forge", REPO], check=True)
        subprocess.run(["git", "-C", REPO, "sparse-checkout", "set", "--no-cone",
                        "forge-gui/res/cardsfolder/*"], check=True)
    commit = subprocess.run(["git", "-C", REPO, "log", "-1", "--format=%h %cs"],
                            capture_output=True, text=True).stdout.strip()
    cards = []
    for d, _, fs in os.walk(CARDS):
        for fn in fs:
            if fn.endswith(".txt"):
                with open(os.path.join(d, fn), encoding="utf-8", errors="replace") as f:
                    card = parse(f.read())
                if card:
                    cards.append(card)
    with open(INDEX, "w", encoding="utf-8") as f:
        json.dump({"source": "Card-Forge/forge " + commit, "built": time.strftime("%Y-%m-%d"),
                   "cards": cards}, f)
    print(f"{len(cards)} cards indexed from Card-Forge/forge {commit} -> {INDEX}")


def parse(text):
    faces, cur, mode = [], {}, ""
    for line in text.splitlines():
        if line.strip() == "ALTERNATE":
            faces.append(cur); cur = {}; continue
        k, sep, v = line.partition(":")
        if not sep:
            continue
        if k == "AlternateMode":
            mode = v.strip()
        elif k in ("Name", "ManaCost", "Types", "PT", "Loyalty", "Defense", "Colors"):
            cur[k] = v.strip()
        elif k == "Oracle":
            cur["Oracle"] = v.strip().replace("\\n", "\n")
    faces.append(cur)
    faces = [f for f in faces if f.get("Name")]
    if not faces:
        return None
    full = " // ".join(f["Name"] for f in faces)
    return {"name": faces[0]["Name"], "full": full, "layout": mode or "Normal", "faces": faces,
            "mv": mana_value(faces[0].get("ManaCost", "")), "ci": identity(faces)}


def mana_value(cost):
    mv = 0
    for t in cost.split():
        if t.isdigit():
            mv += int(t)
        elif t in ("X", "Y", "Z", "no", "cost"):
            continue
        elif re.fullmatch(r"2[WUBRG]", t):
            mv += 2
        else:
            mv += 1
    return mv


def identity(faces):
    found = set()
    for f in faces:
        found |= set(re.findall(r"[WUBRG]", f.get("ManaCost", "").replace("no cost", "")))
        for col in f.get("Colors", "").lower().split(","):
            found |= {COLOR.get(col.strip(), "")} - {""}
        for sym in re.findall(r"\{([^}]+)\}", f.get("Oracle", "")):
            found |= set(re.findall(r"[WUBRG]", sym))
    return "".join(c for c in "WUBRG" if c in found)


def load():
    if not os.path.exists(INDEX):
        sys.exit("No card index yet: run `python3 mtgcards.py setup` first.")
    with open(INDEX, encoding="utf-8") as f:
        db = json.load(f)
    byname = {}
    for c in db["cards"]:
        for key in [c["full"], c["name"]] + [f["Name"] for f in c["faces"][1:]]:
            byname.setdefault(norm(key), c)
    return db, byname


def find(name, byname):
    n = norm(name)
    if n in byname:
        return byname[n], []
    front = norm(name.split("//")[0])
    if front in byname:
        return byname[front], []
    return None, difflib.get_close_matches(n, byname.keys(), n=5, cutoff=0.75)


def render(c, count=None):
    head = (f"{count} " if count is not None else "") + c["full"]
    lines = [f"### {head}" + (f"  ({c['layout']})" if c["layout"] != "Normal" else "")]
    for f in c["faces"]:
        stats = " | ".join(x for x in [f.get("ManaCost", "no cost"), f.get("Types", ""),
                                       f.get("PT", ""), ("Loyalty " + f["Loyalty"]) if f.get("Loyalty") else ""] if x)
        if len(c["faces"]) > 1:
            lines.append(f"**{f['Name']}** - {stats}")
        else:
            lines.append(stats)
        lines.append(f.get("Oracle", "(no rules text in the database)"))
    return "\n".join(lines) + "\n"


def emit(title, blocks, footer=""):
    body = f"# {title}\n\n" + "\n".join(blocks) + ("\n" + footer if footer else "")
    if len(blocks) <= MAX_INLINE:
        print(body)
    else:
        slug = re.sub(r"[^a-z0-9]+", "-", norm(title)).strip("-")[:40] or "result"
        path = os.path.join(OUT, f"mtgcards-{slug}.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(body)
        print(f"{len(blocks)} cards -> {path}  (Read the whole file; it is not truncated.)")
        if footer:
            print(footer)


def lookup(a):
    db, byname = load()
    blocks, missing = [], []
    for name in a.names:
        c, close = find(name, byname)
        if c:
            blocks.append(render(c))
        else:
            missing.append(f"- NOT FOUND: {name}" + (f" - close: {', '.join(close)}" if close else ""))
    emit(f"Lookup ({db['source']})", blocks, "\n".join(missing))


def search(a):
    db, byname = load()
    owned = read_collection(a.owned)[0] if a.owned else None
    hits = []
    for c in db["cards"]:
        text = "\n".join(f.get("Oracle", "") for f in c["faces"])
        types = " ".join(f.get("Types", "") for f in c["faces"])
        if a.text and not re.search(a.text, text, re.I): continue
        if a.type and not re.search(a.type, types, re.I): continue
        if a.name and not re.search(a.name, c["full"], re.I): continue
        if a.colors is not None and not set(c["ci"]) <= set(a.colors.upper()): continue
        if a.max_mv is not None and c["mv"] > a.max_mv: continue
        if a.min_mv is not None and c["mv"] < a.min_mv: continue
        if owned is not None and norm(c["full"]) not in owned and norm(c["name"]) not in owned: continue
        hits.append(c)
    hits.sort(key=lambda c: (c["mv"], c["full"]))
    q = " ".join(f"{k}={v}" for k, v in vars(a).items() if v not in (None, False) and k not in ("func", "limit"))
    blocks = [render(c, (owned or {}).get(norm(c["full"])) or (owned or {}).get(norm(c["name"])))
              for c in hits[:a.limit]]
    more = f"\n({len(hits) - a.limit} more not shown; narrow the search or raise --limit)" if len(hits) > a.limit else ""
    emit(f"Search {q}: {len(hits)} hits", blocks, more)


def read_collection(path):
    counts, names = {}, {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            r = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
            n = r.get("english name") or r.get("name") or r.get("card name") or r.get("card")
            q = r.get("count") or r.get("quantity") or r.get("qty") or "1"
            if not n:
                continue
            counts[norm(n)] = counts.get(norm(n), 0) + int(float(q or 1))
            names[norm(n)] = n
    return counts, names


def collection(a):
    db, byname = load()
    counts, names = read_collection(a.export)
    blocks, missing = [], []
    for key in sorted(counts, key=lambda k: names[k].lower()):
        c, close = find(names[key], byname)
        if c:
            blocks.append(render(c, counts[key]))
        else:
            missing.append(f"- NOT FOUND: {counts[key]} {names[key]}" + (f" - close: {', '.join(close)}" if close else ""))
    total = sum(counts.values())
    emit(f"Collection {os.path.basename(a.export)} ({db['source']})", blocks,
         f"{len(counts)} unique / {total} cards; {len(missing)} not found\n" + "\n".join(missing))


def deck_lines(path):
    """(quantity, name) for lines like '4 Name', '4x Name', '• 4 Name – {1}{G}' or '4 Name (SET) 123'."""
    out = []
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            m = re.match(r"\s*[•*-]?\s*(\d+)\s*x?\s+(.+?)\s*$", line)
            if not m or re.fullmatch(r"mana|kort|cards", m.group(2)):
                continue
            name = re.sub(r"\s+\*[A-Z]\*$", "", m.group(2))  # Moxfield foil markers like *F*
            name = re.sub(r"\s+[–-]\s+(\{[^}]+\})+.*$", "", name)
            name = re.sub(r"\s+\([A-Za-z0-9]{2,6}\)(\s+\S+)?$", "", name)
            out.append((int(m.group(1)), name))
    if not out:
        sys.exit(f"No cards found in {path}: write one card per line, like '4 Card Name'")
    return out


def read_decklist(path, byname):
    """Returns ({full name: quantity}, problems)."""
    want, problems = {}, []
    for q, name in deck_lines(path):
        c, close = find(name, byname)
        if not c:
            problems.append(f"- NOT FOUND: {q} {name}" + (f" - close: {', '.join(close)}" if close else ""))
            continue
        want[c["full"]] = want.get(c["full"], 0) + q
    return want, problems


def verify(a):
    db, byname = load()
    decisions(a.as_deck or os.path.splitext(os.path.basename(a.deck))[0], a.commander)
    owned = read_collection(a.collection)[0] if a.collection else None
    con = connect() if a.db else None
    free = free_counts(con, exclude=a.as_deck) if con else None
    blocks, problems, total, seen = [], [], 0, {}
    cmd = None
    if a.commander:
        cmd, close = find(a.commander, byname)
        if not cmd:
            sys.exit(f"Commander not found: {a.commander}" + (f" - close: {', '.join(close)}" if close else ""))
    for q, name in deck_lines(a.deck):
        total += q
        c, close = find(name, byname)
        if not c:
            problems.append(f"- NOT FOUND: {q} {name}" + (f" - close: {', '.join(close)}" if close else ""))
            continue
        seen[c["full"]] = seen.get(c["full"], 0) + q
        if seen[c["full"]] == q:
            blocks.append(render(c, q))
    if cmd and total != 100 or not cmd and total < 60:
        problems.append(f"- SIZE: {total} cards, a full deck has " + ("exactly 100 with the commander" if cmd else "at least 60"))
    if cmd and cmd["full"] not in seen:
        problems.append(f"- COMMANDER MISSING from the list: {cmd['full']}")
    limit = 1 if cmd else 4
    for full, q in seen.items():
        c = byname[norm(full)]
        basic = "Basic" in c["faces"][0].get("Types", "")
        anynumber = "a deck can have" in " ".join(f.get("Oracle", "") for f in c["faces"]).lower()
        if q > limit and not basic and not anynumber:
            problems.append(f"- MORE THAN {limit}: {q} {full}")
        if cmd and not set(c["ci"]) <= set(cmd["ci"]):
            problems.append(f"- OUTSIDE THE COMMANDER'S COLOURS: {full} [{c['ci']}]")
        if owned is not None:
            have = owned.get(norm(full), owned.get(norm(c["name"]), 0))
            if have < q and not basic:
                problems.append(f"- OWN {have}, DECK NEEDS {q}: {full}")
        if free is not None and not basic:
            have, tot = free.get(full, (0, 0))
            if have < q:
                problems.append(f"- FREE {have} (OWN {tot}), DECK NEEDS {q}: {full}")
    emit(f"Verify {os.path.basename(a.deck)} ({db['source']})", blocks,
         f"{total} cards, {len(seen)} unique\n" + ("\n".join(problems) if problems else "No problems found."))


# ---------------------------------------------------------------- collection database

def connect():
    os.makedirs(HOME, exist_ok=True)
    con = sqlite3.connect(DBFILE)
    con.executescript("""
    CREATE TABLE IF NOT EXISTS cards(name TEXT PRIMARY KEY, front TEXT, qty INT, foil INT, mv INT, cost TEXT,
        types TEXT, typ TEXT, sub TEXT, ci TEXT, colors TEXT, text TEXT, pt TEXT, loyalty TEXT, rarity TEXT,
        eur REAL, value REAL, sets TEXT, tags TEXT, kw TEXT, legendary INT, commander INT, gc INT, layout TEXT);
    CREATE TABLE IF NOT EXISTS printings(name TEXT, matched INT, set_code TEXT, set_name TEXT, number TEXT,
        finish TEXT, lang TEXT, qty INT, rarity TEXT, eur REAL, container TEXT);
    CREATE TABLE IF NOT EXISTS decks(name TEXT PRIMARY KEY, blocked INT, format TEXT, added TEXT, note TEXT);
    CREATE TABLE IF NOT EXISTS deck_cards(deck TEXT, card TEXT, qty INT);
    CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
    """)
    if "commander" not in [c[1] for c in con.execute("PRAGMA table_info(decks)")]:
        con.execute("ALTER TABLE decks ADD COLUMN commander TEXT DEFAULT ''")
    return con


def split_types(t):
    words = t.split()
    return ([w for w in words if w in SUPERTYPES], [w for w in words if w in CARDTYPES],
            [w for w in words if w not in SUPERTYPES and w not in CARDTYPES])


def show_cost(cost):
    out = []
    for t in cost.split():
        if t in ("no", "cost"):
            continue
        out.append("{" + (t if len(t) == 1 or t.isdigit() else t[0] + "/" + t[1:]) + "}")
    return "".join(out)


def keywords(c):
    out = set()
    for f in c["faces"]:
        for line in f.get("Oracle", "").split("\n"):
            s = re.sub(r"\([^)]*\)", "", line).strip()
            if not s:
                continue
            m = re.match(r"^([A-Z][A-Za-z' ]{1,30}?) — ", s)
            if m:
                out.add(m.group(1).lower())
                continue
            if s.endswith(".") or ":" in s or len(s) > 70:
                continue
            for i, part in enumerate(s.split(",")):
                part = part.strip().split("—")[0]
                part = re.split(r"\s*(\{|\d|\bX\b| for | from | with | to | as | of )", part)[0].strip()
                words = part.split()
                if not words or len(words) > 3 or not all(re.fullmatch(r"[A-Za-z'\-]+", w) for w in words):
                    continue
                if i == 0 and not words[0][0].isupper():
                    continue
                kw = " ".join(words).lower()
                out.add(kw)
    return sorted(k for k in out if not re.match(r"(equip|enchant|choose|[ivx]+$)", k))


def tag_card(c, kws):
    t = "\n".join(f.get("Oracle", "") for f in c["faces"]).lower()
    _, typ, _ = split_types(c["faces"][0].get("Types", ""))
    land = "Land" in typ
    has = lambda p: re.search(p, t) is not None
    tags = set()
    if not land and (has(r"\badd (\{[^}]+\})+") or has(r"\badd (one|two|three|x) mana") or has(r"\badd an amount of")
                     or (has(r"search your library for (up to \w+ |a |an |two |three )?(basic )?(land|plains|island|swamp|mountain|forest)") and has(r"onto the battlefield"))
                     or has(r"play an additional land|play two additional lands")
                     or has(r"put (a|up to \w+) land cards? from your hand onto the battlefield")
                     or has(r"create (a|an|one|two|three|x|\w+) (tapped )?treasure")):
        tags.add("ramp")
    if has(r"\bdraws? (a|an|one|two|three|four|five|six|seven|x|that many|\d+) (additional )?cards?") \
            or has(r"draws? cards equal to") or has(r"exile the top [^.]*? of your library[^.]*\. [^.]*(you may (play|cast))"):
        tags.add("draw")
    for m in re.finditer(r"\b(destroy|exile) (up to (one|two|three|\w+) )?(another |other )?target ([a-z\- ,]*?)"
                         r"(creature|permanent|planeswalker|artifact|enchantment|battle)s?\b([^.\n]*)", t):
        if "card" not in m.group(5) and not m.group(7).startswith(" you control"):
            tags.add("removal")
    if has(r"deals? (\d+|x|that much|twice that much) damage to (any target|(up to \w+ )?(another |other )?target "
           r"(creature|planeswalker|attacking|blocking|permanent|player or planeswalker|opponent or planeswalker))") \
            or has(r"deals? damage equal to [^.]*? to (any target|(up to \w+ )?(another |other )?target [a-z ]*?creature)") \
            or has(r"target creature[^.]*? gets -(\d+|x)/-(\d+|x)") or has(r"\bfights? (target|another target|up to one target)") \
            or has(r"(target (player|opponent)|each opponent) sacrifices (a|an|one|two|\w+) (\w+ )?(creature|permanent|nonland)") \
            or has(r"target [^.]*?(an opponent controls|you don't control)[^.]*\. (exile|destroy) (that|it\b)"):
        tags.add("removal")
    for m in re.finditer(r"return (up to \w+ )?(another |other )?target ([a-z ]*?)(creature|permanent|artifact|enchantment)s?"
                         r"([^.\n]*?) to (its|their) owners?'s? hands?", t):
        if "you control" not in m.group(5) and "card" not in m.group(3):
            tags.add("bounce")
    if has(r"(destroy|exile) all (other )?([a-z\-]+ )*(creatures|permanents|artifacts|enchantments|planeswalkers)") \
            or has(r"(all|each) (other )?creatures? (gets?|get) -") or has(r"deals? (\d+|x) damage to each (other )?(creature|nonlegendary creature)") \
            or has(r"return all ([a-z\-]+ )*(creatures|permanents) to (their|its) owners?'s? hands?") \
            or has(r"each player sacrifices (all|\w+) (creatures|permanents)") or ("removal" in tags and has(r"\boverload\b")):
        tags.add("wipe")
    if has(r"counter target ([a-z]+ )*(spell|ability)"):
        tags.add("counter")
    for m in re.finditer(r"search your library for ([^.]*?)cards?", t):
        if not re.search(r"\b(land|plains|island|swamp|mountain|forest)\b", m.group(1)):
            tags.add("tutor")
    if has(r"\b(gains?|gain|have|has|get) [^.]*?(hexproof|indestructible|shroud|protection from)") or has(r"phases? out"):
        tags.add("protection")
    if set(kws) & {"flying", "menace", "shadow", "fear", "intimidate", "skulk", "horsemanship"} or has(r"can't be blocked"):
        tags.add("evasion")
    if has(r"create (a|an|one|two|three|four|five|six|x|that many|\d+|a number of|\w+) [^.]*?creature tokens?") \
            or has(r"create [^.]*?token that's a copy"):
        tags.add("tokens")
    if has(r"return [^.]*?cards?[^.]*? from (your|a|any|their) graveyards? to (your hand|the battlefield)") \
            or has(r"(put|return) [^.]*? from (your|a) graveyard onto the battlefield") or has(r"cast [^.]*? from your graveyard"):
        tags.add("recursion")
    if has(r"\byou gain (\d+|x|that much|life|an amount)") or has(r"gains? \d+ life") or "lifelink" in kws:
        tags.add("lifegain")
    if has(r"(creatures|[a-z]+s) you control get \+\d+/\+\d+") or has(r"other [^.]*? you control get \+"):
        tags.add("anthem")
    if has(r"\+1/\+1 counters?"):
        tags.add("counters")
    if has(r"sacrifice (a|another|an) ([a-z]+ )?(creature|permanent|artifact)[^:.\n]*:"):
        tags.add("sac-outlet")
    if has(r"whenever (a|another|one or more) ([a-z]+ )*creatures? (you control )?(dies|die|is put into a graveyard)"):
        tags.add("aristocrats")
    if has(r"\blandfall\b") or has(r"whenever (a|one or more) lands? (you control )?enters?"):
        tags.add("landfall")
    if has(r"whenever you cast (a|an|your first|your second) (instant|sorcery|noncreature)"):
        tags.add("spells")
    if has(r"\bmills?\b|\bsurveil\b") or has(r"from your graveyard"):
        tags.add("graveyard")
    if has(r"exile (another |up to one )?target ([a-z]+ )*(creature|permanent)s? you (control|own)[^.]*\. (then )?return") \
            or has(r"return (it|that card|them|those cards) to the battlefield under (its|their) owners?'?s?'? control"):
        tags.add("blink")
    return sorted(tags)


def euro(r, finish):
    keys = {"foil": "Price (EUR Foil)", "etched": "Price (EUR Etched)"}.get(finish, "Price (EUR)")
    for k in (keys, "Price (EUR)", "Price (EUR Foil)", "Price (EUR Etched)"):
        try:
            v = float(r.get(k) or 0)
        except ValueError:
            v = 0
        if v:
            return v
    return 0.0


def stored_rows(path):
    """Rows from the page's cards.json. It has no collector numbers or containers, only totals per card."""
    for name, qty, foil, *rest in json.load(open(path, encoding="utf-8")):
        base = {"English Name": name, "Rarity": rest[4], "Price (EUR)": str(rest[5] or 0), "Set Code": "/".join(rest[15])}
        if qty - foil:
            yield dict(base, Quantity=str(qty - foil), Finish="nonfoil")
        if foil:
            yield dict(base, Quantity=str(foil), Finish="foil")


def export_rows(path):
    if path.endswith(".json"):
        yield from stored_rows(path)
        return
    with open(path, newline="", encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


def index_cmd(a):
    db_, byname = load()
    con = connect()
    con.execute("DELETE FROM cards"); con.execute("DELETE FROM printings")
    agg, unmatched, rows = {}, [], 0
    for r in export_rows(a.export):
        r = {(k or "").strip(): (v or "").strip() for k, v in r.items()}
        name = r.get("English Name") or r.get("Card Name") or r.get("Name") or ""
        if not name:
            continue
        rows += 1
        q = int(float(r.get("Quantity") or r.get("Count") or 1))
        finish = (r.get("Finish") or "nonfoil").lower()
        rar = (r.get("Rarity") or "").lower()
        eur = euro(r, finish)
        c, _ = find(name, byname)
        con.execute("INSERT INTO printings VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (c["full"] if c else name, 1 if c else 0, r.get("Set Code", "").upper(), r.get("Set Name", ""),
                     r.get("Collector Number", ""), finish, r.get("Language", ""), q, rar, eur, r.get("Container Name", "")))
        if not c:
            unmatched.append(f"{q} {name} ({r.get('Set Code', '')})")
            continue
        e = agg.setdefault(c["full"], {"c": c, "qty": 0, "foil": 0, "rar": "", "eur": 0.0, "value": 0.0, "sets": set()})
        e["qty"] += q
        e["foil"] += q if finish != "nonfoil" else 0
        if RARITY_RANK.get(rar, 0) > RARITY_RANK.get(e["rar"], 0):
            e["rar"] = rar
        e["eur"] = max(e["eur"], eur)
        e["value"] += eur * q
        e["sets"].update(x for x in r.get("Set Code", "").upper().split("/") if x)
    for full, e in agg.items():
        c = e["c"]; f0 = c["faces"][0]
        sup, typ, sub = split_types(f0.get("Types", ""))
        kws = keywords(c)
        text = "\n//\n".join((f"{f['Name']}: " if len(c["faces"]) > 1 else "") + f.get("Oracle", "") for f in c["faces"])
        legendary = int("Legendary" in sup)
        commander = int((legendary and "Creature" in typ) or "can be your commander" in text.lower())
        colors = "".join(x for x in "WUBRG" if x in f0.get("ManaCost", ""))
        con.execute("INSERT INTO cards VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (full, c["name"], e["qty"], e["foil"], c["mv"], show_cost(f0.get("ManaCost", "")),
                     " // ".join(f.get("Types", "") for f in c["faces"]), json.dumps(typ), json.dumps(sub), c["ci"], colors,
                     text, f0.get("PT", ""), f0.get("Loyalty", ""), e["rar"], round(e["eur"], 2), round(e["value"], 2),
                     json.dumps(sorted(e["sets"])), json.dumps(tag_card(c, kws)), json.dumps(kws), legendary, commander,
                     int(full in GAME_CHANGERS or c["name"] in GAME_CHANGERS), c["layout"]))
    meta = {"export": os.path.basename(a.export), "imported": datetime.date.today().isoformat(), "rows": rows,
            "unique": len(agg), "cards": sum(e["qty"] for e in agg.values()),
            "value_eur": round(sum(e["value"] for e in agg.values()), 2), "unmatched": unmatched,
            "card_source": db_["source"]}
    stored = a.export.endswith(".json")
    meta.update({"value_eur": None, "stored": True} if stored else {"path": os.path.abspath(a.export)})
    con.execute("INSERT OR REPLACE INTO meta VALUES ('collection', ?)", (json.dumps(meta),))
    con.commit()
    print(f"Indexed {rows} rows -> {meta['unique']} unique cards, {meta['cards']} cards"
          + (" from the stored collection (no set numbers, boxes or total value)" if stored else f", ~{meta['value_eur']} EUR"))
    if unmatched:
        print("Not matched (usually tokens): " + "; ".join(unmatched))
    stale = [d for (d,) in con.execute("SELECT DISTINCT deck FROM deck_cards")]
    if stale:
        print("Registered decks kept: " + ", ".join(stale) + " (run `deck list` to check shortages)")


def all_cards(con):
    cols = [d[1] for d in con.execute("PRAGMA table_info(cards)")]
    out = []
    for row in con.execute("SELECT * FROM cards"):
        r = dict(zip(cols, row))
        for k in ("typ", "sub", "sets", "tags", "kw"):
            r[k] = json.loads(r[k])
        out.append(r)
    if not out:
        sys.exit("The collection database is empty: run `python3 mtgcards.py index EXPORT.csv` first.")
    return out


def is_basic(name):
    return norm(name).replace("snow-covered ", "") in BASICS


def reserved(con, exclude=None):
    res = {}
    for deck, card, q in con.execute("SELECT dc.deck, dc.card, dc.qty FROM deck_cards dc JOIN decks d ON d.name = dc.deck "
                                     "WHERE d.blocked = 1"):
        if deck != exclude:
            res[card] = res.get(card, 0) + q
    return res


def free_counts(con, exclude=None):
    res = reserved(con, exclude)
    return {name: (qty if is_basic(name) else max(0, qty - res.get(name, 0)), qty)
            for name, qty in con.execute("SELECT name, qty FROM cards")}


def deck_docs(path):
    """Decks from a saved db_list answer (one JSON document per line) or from the page's meta.json."""
    s = open(path, encoding="utf-8").read().strip()
    try:
        return json.loads(s)["decks"]
    except (ValueError, KeyError, TypeError):
        docs = [json.loads(line) for line in s.splitlines() if line.strip().startswith("{")]
        return [dict(d["data"], name=d["id"]) for d in docs if "cards" in (d.get("data") or {})]


DECISIONS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "deckbuilding", "references", "decks.md")
_told = set()


def decisions(*names):
    """Print what he has decided about a deck, and turned down. On stderr, so that a saved list stays clean."""
    asked = [norm(re.sub(r"[_\W]+", " ", n)) for n in names if n]
    if not asked or not os.path.exists(DECISIONS):
        return
    best = None
    for entry in re.findall(r"(?ms)^### (.+?)$\n(.*?)(?=^##|\Z)", open(DECISIONS, encoding="utf-8").read()):
        title, _, other = entry[0].rstrip(")").partition(" (")
        for alias in [title, *other.split(",")]:
            alias = norm(re.sub(r"[_\W]+", " ", alias))
            if alias and any(re.search(rf"\b{re.escape(alias)}\b", n) for n in asked) and (not best or len(alias) > best[0]):
                best = len(alias), title, entry[1].strip()
    if best and best[1] not in _told:
        _told.add(best[1])
        print(f"--- Decided about {best[1]} (deckbuilding/references/decks.md) ---\n{best[2]}\n---", file=sys.stderr)
    elif not best:
        print(f"No decisions noted for {names[0]}. Add an entry to decks.md when something is decided.", file=sys.stderr)


def deck_cmd(a):
    con = connect()
    if a.action in ("add", "show", "export", "json"):
        decisions(a.name)
    if a.action == "load":
        _, byname = load()
        for d in deck_docs(a.name):
            con.execute("DELETE FROM deck_cards WHERE deck = ?", (d["name"],))
            con.execute("INSERT OR REPLACE INTO decks VALUES (?,?,?,?,?,?)",
                        (d["name"], int(bool(d.get("blocked"))), d.get("format") or "", d.get("added") or "",
                         d.get("note") or "", d.get("commander") or ""))
            for q, card in d["cards"]:
                c, _ = find(card, byname)
                con.execute("INSERT INTO deck_cards VALUES (?,?,?)", (d["name"], c["full"] if c else card, q))
        con.commit()
        return deck_cmd(argparse.Namespace(action="list"))
    if a.action == "json":
        row = con.execute("SELECT name, blocked, format, note, added, commander FROM decks WHERE name = ?", (a.name,)).fetchone()
        if not row:
            sys.exit(f"No registered deck '{a.name}'")
        cards = [[q, c] for c, q in con.execute("SELECT card, qty FROM deck_cards WHERE deck = ? ORDER BY card", (a.name,))]
        doc = dict(zip(("name", "blocked", "format", "note", "added"), row), blocked=bool(row[1]), cards=cards)
        print(json.dumps(dict(doc, commander=row[5]) if row[5] else doc, ensure_ascii=False))
        return
    if a.action == "add":
        if not a.file:
            sys.exit("usage: deck add NAME DECK.txt")
        _, byname = load()
        want, problems = read_decklist(a.file, byname)
        old = con.execute("SELECT format, note, commander FROM decks WHERE name = ?", (a.name,)).fetchone() or ("", "", "")
        cmd = find(a.commander, byname)[0] if a.commander else None
        if a.commander and not (cmd and cmd["full"] in want):
            sys.exit(f"The commander {a.commander} is not in {a.file}")
        fmt, note, commander = a.format or old[0], a.note or old[1], cmd["full"] if cmd else old[2]
        con.execute("DELETE FROM deck_cards WHERE deck = ?", (a.name,))
        con.execute("INSERT OR REPLACE INTO decks VALUES (?,?,?,?,?,?)",
                    (a.name, 0 if a.open else 1, fmt, datetime.date.today().isoformat(), note, commander))
        con.executemany("INSERT INTO deck_cards VALUES (?,?,?)", [(a.name, k, v) for k, v in want.items()])
        con.commit()
        print(f"Deck '{a.name}' registered ({'open' if a.open else 'blocked'}): {sum(want.values())} cards, {len(want)} unique")
        if problems:
            print("\n".join(problems))
        deck_report(con, a.name)
    elif a.action == "list":
        for name, blocked, fmt, added in con.execute("SELECT name, blocked, format, added FROM decks ORDER BY name"):
            n = con.execute("SELECT COALESCE(SUM(qty),0) FROM deck_cards WHERE deck = ?", (name,)).fetchone()[0]
            print(f"- {name}: {n} cards, {'blocked' if blocked else 'open'}{', ' + fmt if fmt else ''} (added {added})")
            deck_report(con, name, quiet=True)
    elif a.action == "show":
        deck_report(con, a.name, full=True)
    elif a.action == "export":
        cmd = (con.execute("SELECT commander FROM decks WHERE name = ?", (a.name,)).fetchone() or [""])[0]
        for card, q in con.execute("SELECT card, qty FROM deck_cards WHERE deck = ? ORDER BY card != ?, card", (a.name, cmd)):
            print(f"{q} {card}")
    elif a.action in ("rm", "block", "open"):
        if a.action == "rm":
            con.execute("DELETE FROM deck_cards WHERE deck = ?", (a.name,))
            con.execute("DELETE FROM decks WHERE name = ?", (a.name,))
        else:
            con.execute("UPDATE decks SET blocked = ? WHERE name = ?", (1 if a.action == "block" else 0, a.name))
        con.commit()
        print(f"Deck '{a.name}': {a.action} done")


def deck_report(con, deck, full=False, quiet=False):
    owned = dict(con.execute("SELECT name, qty FROM cards"))
    others = reserved(con, exclude=deck)
    lines, issues = [], []
    for card, q in con.execute("SELECT card, qty FROM deck_cards WHERE deck = ? ORDER BY card", (deck,)):
        have = owned.get(card, 0)
        note = ""
        if not is_basic(card):
            if have < q:
                note = f"OWN {have}"
            elif others.get(card, 0) + q > have:
                note = f"CONFLICT: {others[card]} more in other blocked decks, own {have}"
        if note:
            issues.append(f"  - {q} {card}: {note}")
        if full:
            lines.append(f"{q} {card}" + (f"  [{note}]" if note else ""))
    if full:
        print(f"# {deck}\n" + "\n".join(lines))
    if issues:
        print(f"  {len(issues)} problem(s) in '{deck}':\n" + "\n".join(issues))
    elif not quiet:
        print(f"  '{deck}': every card is owned, no conflicts with other blocked decks.")


PLAY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "playrate.json")
_play = None


def short_name(c):
    return c["full"] if c["layout"].lower() == "split" else c["name"]


def show(a):
    """Print a decklist as lines he can paste into Mythic Tools (default), or grouped by mana value (--read)."""
    _, byname = load()
    decisions(os.path.splitext(os.path.basename(a.deck))[0], a.commander)
    want, problems = read_decklist(a.deck, byname)
    cards = sorted(((byname[norm(n)], q) for n, q in want.items()), key=lambda x: short_name(x[0]).lower())
    cmd = find(a.commander, byname)[0] if a.commander else None
    is_land = lambda c: "Land" in c["faces"][0].get("Types", "").split()
    nonland = [(c, q) for c, q in cards if not is_land(c) and c is not cmd]
    lands = [(c, q) for c, q in cards if is_land(c)]
    if not a.read:
        con = connect()

        def lines(c, q):
            own = con.execute("SELECT set_code, number, SUM(qty) FROM printings WHERE name = ? AND number != '' "
                              "GROUP BY set_code, number ORDER BY MIN(finish != 'nonfoil'), 3 DESC", (c["full"],)).fetchall()
            for code, number, have in own:
                n = min(q, have)
                if n:
                    yield f"{n} {c['name']} ({code}) {number}"
                    q -= n
            if q:
                yield f"{q} {c['name']}"
        for group in ([(cmd, 1)] if cmd else [], nonland, lands):
            if group:
                print("\n".join(l for c, q in group for l in lines(c, q)) + "\n")
    else:
        row = lambda c, q: f"• {q} {short_name(c)}" + (f" – {cost}" if (cost := show_cost(c["faces"][0].get("ManaCost", ""))) else "")
        if cmd:
            print("Commander\n" + row(cmd, 1) + "\n")
        for mv in sorted({c["mv"] for c, _ in nonland}):
            print(f"{mv} mana\n" + "\n".join(row(c, q) for c, q in nonland if c["mv"] == mv) + "\n")
        print(f"{'Lands' if a.english else 'Länder'} ({sum(q for _, q in lands)})\n" + "\n".join(row(c, q) for c, q in lands))
        print(f"\n{sum(want.values())} {'cards' if a.english else 'kort'}")
    if problems:
        print("\n".join(problems))


def number_key(number):
    m = re.match(r"\D*(\d+)(.*)", number or "")
    return (int(m.group(1)), m.group(2)) if m else (10 ** 6, number or "")


def picklist(a):
    """What to fetch from the boxes: one list per set, in collector number order, with as few boxes as possible."""
    _, byname = load()
    con, want, problems = connect(), {}, []
    for path in a.decks:
        got, bad = read_decklist(path, byname)
        problems += bad
        for name, q in got.items():
            want[name] = want.get(name, 0) + q
    if not con.execute("SELECT 1 FROM printings WHERE number != '' LIMIT 1").fetchone():
        sys.exit("The loaded collection has no set numbers. Index the full export (data/export.csv or a new csv) first.")
    owned = {n: con.execute("SELECT set_name, set_code, number, SUM(qty) FROM printings WHERE name = ? "
                            "GROUP BY set_code, number", (n,)).fetchall() for n in want}
    boxes = {p[0][1] for p in owned.values() if len({x[1] for x in p}) == 1}
    fetch, missing = {}, []
    for name, q in sorted(want.items(), key=lambda x: len({p[1] for p in owned[x[0]]})):
        for set_name, code, number, have in sorted(owned[name], key=lambda p: (p[1] not in boxes, -p[3], number_key(p[2]))):
            n = min(q, have)
            if n:
                fetch.setdefault((set_name or code, code), []).append((number_key(number), number, n, name))
                boxes.add(code)
                q -= n
        if q:
            missing.append(f"{q} {name}")
    for (set_name, code), rows in sorted(fetch.items()):
        print(f"{set_name} ({code}), {sum(r[2] for r in rows)}")
        print("\n".join(f"  {number:>5}  {n} {byname[norm(name)]['name']}" for _, number, n, name in sorted(rows)) + "\n")
    if missing:
        print("Not owned: " + ", ".join(sorted(missing)))
    built = {}
    for deck, card in con.execute("SELECT dc.deck, dc.card FROM deck_cards dc JOIN decks d ON d.name = dc.deck WHERE d.blocked = 1"):
        if card in want and not is_basic(card):
            built.setdefault(deck, []).append(byname[norm(card)]["name"])
    for deck, names in sorted(built.items()):
        print(f"May already sit in {deck}: {', '.join(sorted(names))}")
    if problems:
        print("\n".join(problems))


def play_share(name):
    """Share of 60-card tournament decks per format that run the card (see playrate.json source)."""
    global _play
    if _play is None:
        try:
            with open(PLAY, encoding="utf-8") as f:
                _play = json.load(f)["share"]
        except OSError:
            _play = {}
    return _play.get(name, {})


def play_text(name):
    sh = play_share(name)
    parts = [f"{k[:3]} {100 * v:.1f}%" for k, v in sorted(sh.items(), key=lambda kv: -kv[1]) if v >= 0.001]
    return ("played " + ", ".join(parts)) if parts else "not in tournament decks"


def match_card(r, a, free):
    if a.name and not re.search(a.name, r["name"], re.I): return False
    if a.text and not re.search(a.text, r["text"], re.I): return False
    if a.type and not re.search(a.type, r["types"], re.I): return False
    if a.sub and not any(re.fullmatch(a.sub, s, re.I) for s in r["sub"]): return False
    for tg in a.tag or []:
        if not set(tg.split("|")) & set(r["tags"]): return False
    for kw in a.kw or []:
        if not any(re.fullmatch(kw, k, re.I) for k in r["kw"]): return False
    if a.colors is not None:
        allowed = set(a.colors.upper().replace("C", ""))
        if a.exact and set(r["ci"]) != allowed: return False
        if not set(r["ci"]) <= allowed: return False
    if a.min_mv is not None and r["mv"] < a.min_mv: return False
    if a.max_mv is not None and r["mv"] > a.max_mv: return False
    if a.rarity and r["rarity"] not in a.rarity.split(","): return False
    if a.set and a.set.upper() not in r["sets"]: return False
    if a.legendary and not r["legendary"]: return False
    if a.commander and not r["commander"]: return False
    if a.gc and not r["gc"]: return False
    if a.no_lands and "Land" in r["typ"]: return False
    if a.free and free[r["name"]][0] <= 0: return False
    return True


def pool(a):
    unknown = {t for tag in a.tag or [] for t in tag.split("|")} - set(TAGS)
    if unknown:
        sys.exit(f"No such tag: {', '.join(sorted(unknown))}. Tags: {', '.join(TAGS)}")
    con = connect()
    free = free_counts(con)
    rows = [r for r in all_cards(con) if match_card(r, a, free)]
    key = {"name": lambda r: r["name"], "mv": lambda r: (r["mv"], r["name"]), "eur": lambda r: (-r["eur"], r["name"]),
           "qty": lambda r: (-r["qty"], r["name"]),
           "play": lambda r: (-max(play_share(r["name"]).values() or [0]), -r["eur"], r["name"])}[a.sort]
    rows.sort(key=key)
    head = f"Pool {' '.join(sys.argv[2:])}: {len(rows)} cards (free/owned shown; free = not in blocked decks)"
    out = []
    for r in rows[:a.limit]:
        fr, own = free[r["name"]]
        line = (f"- {fr}/{own} {r['name']} {r['cost']} [{r['ci'] or 'C'}] {r['types']}"
                + (f" {r['pt']}" if r["pt"] else "") + f" | {r['rarity']} {r['eur']:.2f}€"
                + (f" | {','.join(r['tags'])}" if r["tags"] else "") + (" | GAME CHANGER" if r["gc"] else "")
                + f" | {play_text(r['name'])}")
        if a.full:
            line += "\n  " + r["text"].replace("\n", "\n  ")
        out.append(line)
    more = f"\n({len(rows) - a.limit} more; narrow the filters or raise --limit)" if len(rows) > a.limit else ""
    body = f"# {head}\n\n" + "\n".join(out) + more
    if getattr(a, "review", False):
        body = (f"# Review sheet: every free nonland card with colour identity within {a.colors!r} ({len(rows)} cards)\n"
                "Most-played in tournaments first, then price. Read every entry and write a verdict under it: IN / MAYBE / OUT "
                "+ one reason tied to the plan card. Cards with tournament play or a high price that end up OUT must be "
                "named with their reason when the deck is presented.\n\n" + "\n".join(o + "\n  Verdict: " for o in out))
        path = a.out or os.path.join(OUT, f"review-{a.colors or 'C'}.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(body)
        print(f"{len(out)} cards -> {path}  (Read the whole file in parts; fill in every verdict.)")
        return
    if len(out) > 40 or a.out:
        path = a.out or os.path.join(OUT, "mtgcards-pool.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(body + "\n")
        print(f"{len(out)} rows -> {path}  (Read the whole file; it is not truncated.)")
    else:
        print(body)


CI_ORDER = ["W", "U", "B", "R", "G", "WU", "WB", "UB", "UR", "BR", "BG", "RG", "WG", "WR", "UG",
            "WUB", "UBR", "BRG", "WRG", "WUG", "WBG", "WUR", "UBG", "WBR", "URG", "WUBRG", ""]


def ci_label(ci):
    return ci or "C"


def overview_text(con):
    meta = json.loads((con.execute("SELECT value FROM meta WHERE key='collection'").fetchone() or ["{}"])[0])
    cards = all_cards(con)
    free = free_counts(con)
    fc = [r for r in cards if free[r["name"]][0] > 0]
    decks = list(con.execute("SELECT name, blocked FROM decks ORDER BY name"))
    L = [f"# Samlingsöversikt",
         f"Export {meta.get('export', '?')} importerad {meta.get('imported', '?')}: {meta.get('unique')} unika kort, "
         f"{meta.get('cards')} kort" + (f", ca {meta['value_eur']} € (Mythic Tools-priser)." if meta.get("value_eur") else "."),
         f"Spärrade lekar: {', '.join(d for d, b in decks if b) or 'inga'}. Lediga (inte i spärrade lekar): "
         f"{len(fc)} unika kort, {sum(free[r['name']][0] for r in fc)} kort. Allt nedan gäller lediga kort.", ""]
    roles = ["ramp", "draw", "removal", "wipe", "counter", "tutor", "protection", "evasion", "tokens", "recursion"]
    L.append("## Färgidentitet × roll (antal unika lediga kort, länder ej medräknade)")
    L.append("| Färg | Kort | Varelser | " + " | ".join(roles) + " |")
    L.append("|" + "---|" * (len(roles) + 3))
    for ci in CI_ORDER:
        sel = [r for r in fc if r["ci"] == ci and "Land" not in r["typ"]]
        if not sel:
            continue
        L.append(f"| {ci_label(ci)} | {len(sel)} | {sum('Creature' in r['typ'] for r in sel)} | "
                 + " | ".join(str(sum(t in r["tags"] for r in sel)) for t in roles) + " |")
    lands = [r for r in fc if "Land" in r["typ"] and not is_basic(r["name"])]
    L.append("")
    L.append("Icke-basiska länder: " + "; ".join(
        f"{ci_label(ci)}: " + ", ".join(f"{r['name']}" + (f" ×{free[r['name']][0]}" if free[r['name']][0] > 1 else "")
                                       for r in sorted(lands, key=lambda r: r["name"]) if r["ci"] == ci)
        for ci in CI_ORDER if any(r["ci"] == ci for r in lands)))
    L.append("")
    L.append("## Commander-kandidater (lediga legendariska varelser), dyrast först")
    for ci in CI_ORDER:
        sel = sorted([r for r in fc if r["commander"] and r["ci"] == ci], key=lambda r: -r["eur"])
        if sel:
            L.append(f"- {ci_label(ci)}: " + ", ".join(r["name"] for r in sel))
    L.append("")
    tribes = {}
    for r in fc:
        if "Creature" in r["typ"] or "Kindred" in r["typ"]:
            for s in r["sub"]:
                tribes[s] = tribes.get(s, 0) + 1
    L.append("## Stammar (varelsetyper med minst 6 lediga kort)")
    L.append(", ".join(f"{k} {v}" for k, v in sorted(tribes.items(), key=lambda kv: (-kv[1], kv[0])) if v >= 6))
    L.append("")
    kwc = {}
    for r in fc:
        for k in r["kw"]:
            kwc[k] = kwc.get(k, 0) + 1
    L.append("## Nyckelord och mekaniker (minst 5 lediga kort)")
    L.append(", ".join(f"{k} {v}" for k, v in sorted(kwc.items(), key=lambda kv: (-kv[1], kv[0])) if v >= 5))
    L.append("")
    tagc = {t: sum(t in r["tags"] for r in fc) for t in TAGS}
    L.append("## Roll-taggar totalt")
    L.append(", ".join(f"{k} {v}" for k, v in tagc.items()))
    L.append("")
    L.append("## Rares och mythics per färgidentitet (lediga, dyrast först; pris är bara en grov styrkeindikator)")
    for ci in CI_ORDER:
        sel = sorted([r for r in fc if r["ci"] == ci and r["rarity"] in ("rare", "mythic")], key=lambda r: -r["eur"])
        if sel:
            L.append(f"- {ci_label(ci)} ({len(sel)}): " + ", ".join(
                r["name"] + (" (M)" if r["rarity"] == "mythic" else "") for r in sel))
    gcs = [r["name"] for r in cards if r["gc"]]
    L.append("")
    L.append("## Game Changers i samlingen: " + (", ".join(gcs) if gcs else "inga"))
    L.append("")
    L.append("## Lekar")
    for d, b in decks:
        n = con.execute("SELECT COALESCE(SUM(qty),0) FROM deck_cards WHERE deck = ?", (d,)).fetchone()[0]
        L.append(f"- {d}: {n} kort, {'spärrad' if b else 'öppen'}")
    return "\n".join(L) + "\n"


def overview(a):
    con = connect()
    text = overview_text(con)
    path = a.out or os.path.join(OUT, "overview.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"Overview ({len(text)} chars) -> {path}  (Read the whole file.)")


def webdata(a):
    con = connect()
    os.makedirs(a.out_dir, exist_ok=True)
    cards = all_cards(con)
    info = json.loads((con.execute("SELECT value FROM meta WHERE key='collection'").fetchone() or ["{}"])[0])
    if info.get("stored") or not os.path.exists(info.get("path", "")):
        sys.exit("Index a real Mythic Tools export first: the stored collection lacks set numbers and boxes.")
    shutil.copy(info["path"], os.path.join(a.out_dir, "export.csv"))
    fields = ["name", "qty", "foil", "mv", "cost", "types", "ci", "rarity", "eur", "tags", "kw", "sub", "typ",
              "legendary", "commander", "gc", "pt", "loyalty", "sets", "text"]
    with open(os.path.join(a.out_dir, "cards.json"), "w", encoding="utf-8") as f:
        f.write("[\n" + ",\n".join(json.dumps([r[k] for k in fields], ensure_ascii=False)
                                    for r in sorted(cards, key=lambda r: r["name"])) + "\n]\n")
    meta = json.loads((con.execute("SELECT value FROM meta WHERE key='collection'").fetchone() or ["{}"])[0])
    decks = []
    for name, blocked, fmt, added, note, cmd in con.execute(
            "SELECT name, blocked, format, added, note, commander FROM decks ORDER BY name"):
        decks.append({"name": name, "blocked": bool(blocked), "format": fmt, "added": added, "note": note, "commander": cmd,
                      "cards": [[q, c] for c, q in con.execute("SELECT card, qty FROM deck_cards WHERE deck = ? ORDER BY card", (name,))]})
    with open(os.path.join(a.out_dir, "meta.json"), "w", encoding="utf-8") as f:
        json.dump({"meta": meta, "fields": fields, "decks": decks}, f, ensure_ascii=False)
    with open(os.path.join(a.out_dir, "overview.md"), "w", encoding="utf-8") as f:
        f.write(overview_text(con))
    print(f"Wrote export.csv, cards.json ({len(cards)} cards), meta.json ({len(decks)} decks) and overview.md -> {a.out_dir}")


BENCH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "benchmarks.json")
CHECK_KEYS = [("lands", "lands"), ("avg", "avg MV (nonland)"), ("creatures", "creatures"), ("instsorc", "instants+sorceries"),
              ("other", "other nonland"), ("removal", "removal (incl. wipes, bounce)"), ("counter", "counterspells"),
              ("wipe", "board wipes"), ("draw", "card draw/selection"), ("ramp", "ramp/fixing"),
              ("cheap_int", "interaction at MV<=2"), ("threats_3plus", "creatures MV>=3"), ("uniq", "distinct nonland cards"),
              ("share34", "share of nonland slots in 3-4 ofs"), ("mv1", "MV 0-1"), ("mv2", "MV 2"), ("mv3", "MV 3"),
              ("mv4", "MV 4"), ("mv5", "MV 5"), ("mv6", "MV 6+")]


def deck_metrics(want, byname):
    """Same metrics as the benchmark study: want = {full name: qty}."""
    cards = []
    for full, q in want.items():
        c = byname[norm(full)]
        kws = keywords(c)
        f0 = c["faces"][0]
        _, typ, sub = split_types(f0.get("Types", ""))
        alltyp = set()
        for f in c["faces"]:
            alltyp |= set(split_types(f.get("Types", ""))[1])
        cards.append((q, {"name": full, "mv": c["mv"], "typ": typ, "sub": sub, "tags": set(tag_card(c, kws)), "kws": kws,
                          "mdfc_land": "Land" in alltyp and "Land" not in typ,
                          "text": "\n".join(f.get("Oracle", "") for f in c["faces"])}))
    nl = [(q, c) for q, c in cards if "Land" not in c["typ"]]
    nn = sum(q for q, _ in nl) or 1
    cnt = lambda pred: sum(q for q, c in nl if pred(c))
    curve = {k: 0 for k in range(1, 7)}
    for q, c in nl:
        curve[min(max(c["mv"], 1), 6)] += q
    m = {"total": sum(q for q, _ in cards), "lands": sum(q for q, c in cards if "Land" in c["typ"]),
         "mdfc": sum(q for q, c in cards if c["mdfc_land"]), "nonland": nn, "avg": sum(q * c["mv"] for q, c in nl) / nn,
         "creatures": cnt(lambda c: "Creature" in c["typ"]),
         "instsorc": cnt(lambda c: "Instant" in c["typ"] or "Sorcery" in c["typ"]),
         "other": cnt(lambda c: not ({"Creature", "Instant", "Sorcery"} & set(c["typ"]))),
         "removal": cnt(lambda c: bool({"removal", "wipe", "bounce"} & c["tags"])),
         "counter": cnt(lambda c: "counter" in c["tags"]), "wipe": cnt(lambda c: "wipe" in c["tags"]),
         "draw": cnt(lambda c: "draw" in c["tags"]), "ramp": cnt(lambda c: "ramp" in c["tags"]),
         "cheap_int": cnt(lambda c: c["mv"] <= 2 and bool({"removal", "counter", "bounce"} & c["tags"])),
         "threats_3plus": cnt(lambda c: "Creature" in c["typ"] and c["mv"] >= 3),
         "uniq": len(nl), "share34": sum(q for q, c in nl if q >= 3) / nn, **{f"mv{k}": v for k, v in curve.items()}}
    return m, cards


def classify(m):
    if m["creatures"] <= 12 and m["removal"] + m["counter"] >= 12:
        return "control"
    if m["ramp"] >= 8 and m["avg"] >= 2.8:
        return "ramp"
    if m["avg"] <= 2.25 and m["creatures"] >= 18:
        return "aggro"
    return "midrange"


def deckcheck(a):
    _, byname = load()
    decisions(os.path.splitext(os.path.basename(a.deck))[0])
    want, problems = read_decklist(a.deck, byname)
    if problems:
        print("\n".join(problems))
    with open(BENCH, encoding="utf-8") as f:
        bench = json.load(f)
    m, cards = deck_metrics(want, byname)
    arch = a.arch or classify(m)
    b = bench["archetypes"][arch]
    L = [f"# Deckcheck {os.path.basename(a.deck)}: {m['total']} cards, archetype {arch} "
         f"({'given' if a.arch else 'auto: ' + bench['classify']})",
         f"Benchmark: {b['n']} top {arch} decks. {bench['source']}", "",
         "| metric | deck | top decks p25 / median / p75 | flag |", "|---|---|---|---|"]
    for k, label in CHECK_KEYS:
        lo, med, hi = b[k]
        v = m[k]
        flag = "LOW" if v < lo else "HIGH" if v > hi else ""
        fmt = (lambda x: f"{x:.2f}") if k in ("avg", "share34") else (lambda x: f"{x:g}")
        L.append(f"| {label} | {fmt(v)} | {fmt(lo)} / {fmt(med)} / {fmt(hi)} | {flag} |")
    exp = 19.4 + 1.53 * m["avg"]
    L += ["", f"Land model from the same decks: lands ≈ 19.4 + 1.53 × avg MV = {exp:.1f} for this deck "
              f"(it runs {m['lands']}{' + ' + str(m['mdfc']) + ' MDFC' if m['mdfc'] else ''}). "
              "For 4-player free-for-all add about 1 land: games run longer and the top of the curve matters more."]
    if a.theme:
        th = [(q, c) for q, c in cards if re.search(a.theme, " ".join(c["sub"]) + " " + " ".join(c["kws"]) + " " + c["name"], re.I)
              or "changeling" in c["kws"]]
        n = sum(q for q, _ in th)
        L.append(f"Theme /{a.theme}/ (type, keyword or name; changelings count): {n} cards: "
                 + ", ".join(f"{q} {c['name']}" for q, c in th))
    odds = lambda k: 1 - (math.comb(60 - k, 9) / math.comb(60, 9) if k <= 60 else 0)
    L += ["", "## Roles (rules-text tags: search aids, read the cards)"]
    for tag in ["removal", "wipe", "bounce", "counter", "draw", "ramp", "protection", "evasion", "tokens", "recursion",
                "anthem", "lifegain"]:
        sel = [(q, c) for q, c in cards if tag in c["tags"] and "Land" not in c["typ"]]
        if sel:
            n = sum(q for q, _ in sel)
            L.append(f"- {tag} {n} (P(≥1 in first 9 cards) {odds(n):.0%}): " + ", ".join(f"{q} {c['name']}" for q, c in sel))
    print("\n".join(L))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(required=True)
    s.add_parser("setup").set_defaults(func=setup)
    x = s.add_parser("lookup"); x.add_argument("names", nargs="+"); x.set_defaults(func=lookup)
    x = s.add_parser("search")
    x.add_argument("--text", help="regex on rules text"); x.add_argument("--type", help="regex on type line")
    x.add_argument("--name", help="regex on name")
    x.add_argument("--colors", help="colour identity must be a subset, e.g. G or GU ('' = colourless)")
    x.add_argument("--max-mv", type=int); x.add_argument("--min-mv", type=int)
    x.add_argument("--owned", metavar="EXPORT.csv", help="only cards in this collection export")
    x.add_argument("--limit", type=int, default=200); x.set_defaults(func=search)
    x = s.add_parser("collection"); x.add_argument("export"); x.set_defaults(func=collection)
    x = s.add_parser("verify"); x.add_argument("deck"); x.add_argument("--collection")
    x.add_argument("--db", action="store_true", help="check free copies in the collection database")
    x.add_argument("--as-deck", help="registered deck name to ignore when counting reservations")
    x.add_argument("--commander", metavar="NAME", help="check a Commander deck: 100 cards, one of each, inside the colours")
    x.set_defaults(func=verify)
    x = s.add_parser("index"); x.add_argument("export"); x.set_defaults(func=index_cmd)
    x = s.add_parser("deck"); x.add_argument("action", choices=["add", "list", "show", "rm", "block", "open", "export", "load", "json"])
    x.add_argument("name", nargs="?"); x.add_argument("file", nargs="?")
    x.add_argument("--open", action="store_true", help="register without blocking its cards")
    x.add_argument("--format"); x.add_argument("--note"); x.add_argument("--commander", metavar="NAME")
    x.set_defaults(func=deck_cmd)
    x = s.add_parser("show"); x.add_argument("deck"); x.add_argument("--commander", metavar="NAME")
    x.add_argument("--read", action="store_true", help="grouped by mana value with costs, instead of lines to paste")
    x.add_argument("--english", action="store_true"); x.set_defaults(func=show)
    x = s.add_parser("picklist"); x.add_argument("decks", nargs="+"); x.set_defaults(func=picklist)
    x = s.add_parser("pool")
    x.add_argument("--name"); x.add_argument("--text"); x.add_argument("--type"); x.add_argument("--sub")
    x.add_argument("--tag", action="append", help="role tag; repeat for AND, use a|b for OR")
    x.add_argument("--kw", action="append", help="keyword/mechanic regex; repeat for AND")
    x.add_argument("--colors"); x.add_argument("--exact", action="store_true")
    x.add_argument("--min-mv", type=int); x.add_argument("--max-mv", type=int)
    x.add_argument("--rarity"); x.add_argument("--set"); x.add_argument("--legendary", action="store_true")
    x.add_argument("--commander", action="store_true"); x.add_argument("--gc", action="store_true")
    x.add_argument("--no-lands", action="store_true"); x.add_argument("--free", action="store_true")
    x.add_argument("--full", action="store_true", help="include rules text")
    x.add_argument("--sort", choices=["name", "mv", "eur", "qty", "play"], default="mv")
    x.add_argument("--limit", type=int, default=400); x.add_argument("--out")
    x.set_defaults(func=pool)
    x = s.add_parser("review", help="exhaustive review sheet of every free nonland card in the given colours")
    x.add_argument("--colors", required=True); x.add_argument("--out")
    x.set_defaults(func=lambda a: pool(argparse.Namespace(name=None, text=None, type=None, sub=None, tag=None, kw=None,
                   colors=a.colors, exact=False, min_mv=None, max_mv=None, rarity=None, set=None, legendary=False,
                   commander=False, gc=False, no_lands=True, free=True, full=True, sort="play", limit=100000,
                   out=a.out, review=True)))
    x = s.add_parser("overview"); x.add_argument("--out"); x.set_defaults(func=overview)
    x = s.add_parser("webdata"); x.add_argument("out_dir"); x.set_defaults(func=webdata)
    x = s.add_parser("deckcheck"); x.add_argument("deck")
    x.add_argument("--arch", choices=["aggro", "midrange", "control", "ramp"])
    x.add_argument("--theme", help="regex for the deck's theme (creature type, keyword or name)")
    x.set_defaults(func=deckcheck)
    a = p.parse_args()
    a.func(a)


if __name__ == "__main__":
    if hasattr(signal, "SIGPIPE"):  # stay quiet when the output is cut with `| head`
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    main()
