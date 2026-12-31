#!/usr/bin/env python3
"""Play Magic decks against each other in Forge, without graphics.

  sim.py setup [--update]                  fetch and build Forge (minutes the first time, then instant)
  sim.py precons [REGEX]                   list the ready-made Commander decks that ship with Forge
  sim.py run DECK DECK [DECK DECK] [...]   play, then print the result
      --games N        number of games in total (default 20)
      --commander      Commander rules; the first card in each file is the commander
      --ai LEVEL       fast (rules of thumb), smart (tries a few lines), max (Forge's strongest)
      --timeout S      a game longer than this counts as a draw
      --out DIR        where logs and results go; an existing DIR is continued, not restarted.
                       DIR/live.json is rewritten after every game: progress, score and time left
      --seed N         same seed, same draws
  sim.py report DIR [--cards DECK]         print a finished or interrupted run again

DECK is a text file with lines like "4 Card Name" or "4 Card Name (SET) 123", or precon:NAME.
"""
import argparse, collections, glob, json, math, os, re, shutil, signal, subprocess, sys, threading, time

HOME = os.environ.get("FORGE_SIM_HOME", os.path.expanduser("~/.forge-sim"))
SRC, JAR, CLS = (os.path.join(HOME, x) for x in ("forge", "forge.jar", "cls"))
HERE = os.path.dirname(os.path.abspath(__file__))
# Only what headless games need. The full repository is several times larger.
NEEDED = ["/pom.xml", "/checkstyle.xml", "/forge-core/", "/forge-game/", "/forge-ai/", "/forge-gui/pom.xml",
          "/forge-gui/src/", "/forge-gui/release-files/", "/forge-gui-desktop/",
          "/forge-gui/res/quest/commanderprecons/"] + [
          f"/forge-gui/res/{d}/" for d in ("ai", "blockdata", "cardsfolder", "defaults", "editions", "effects",
                                           "formats", "languages", "lists", "setlookup", "tokenscripts")]
PRECONS = os.path.join(SRC, "forge-gui", "res", "quest", "commanderprecons")
AI = {"fast": ("Default", "off"), "smart": ("Default", "on"), "max": ("Hardest", "max")}


def sh(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def commit():
    r = subprocess.run(["git", "-C", SRC, "log", "-1", "--format=%h %cs"], capture_output=True, text=True)
    return r.stdout.strip()


def setup(update=False):
    stamp = os.path.join(HOME, "BUILD")
    have = open(stamp).read().strip() if os.path.exists(stamp) else ""
    if have and os.path.exists(JAR) and not update:
        compile_runner()
        print(f"Forge is ready: {have}")
        return
    for tool in ("git", "java", "javac", "mvn"):
        if not shutil.which(tool):
            sys.exit(f"{tool} is missing in this environment")
    t0 = time.time()
    os.makedirs(HOME, exist_ok=True)
    if not os.path.isdir(os.path.join(SRC, ".git")):
        sh(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--sparse",
            "https://github.com/Card-Forge/forge", SRC])
    else:
        sh(["git", "-C", SRC, "checkout", "-q", "--", "pom.xml"])
        sh(["git", "-C", SRC, "pull", "-q", "--depth", "1"])
    sh(["git", "-C", SRC, "sparse-checkout", "set", "--no-cone"] + NEEDED)
    if have == commit() and os.path.exists(JAR):
        print(f"Already the newest version: {have}")
        return
    # Maven refuses to start when a listed module is missing on disk, so drop the ones not fetched.
    pom = os.path.join(SRC, "pom.xml")
    s = open(pom).read()
    a = s.index("<modules>")
    b = s.index("</modules>", a)
    keep = [l for l in s[a:b].split("\n")
            if not (m := re.search(r"<module>(.+?)</module>", l)) or os.path.isdir(os.path.join(SRC, m.group(1)))]
    open(pom, "w").write(s[:a] + "\n".join(keep) + s[b:])
    print(f"Fetched {commit()} in {time.time() - t0:.0f} s. Building, a few minutes ...", flush=True)
    log = os.path.join(HOME, "build.log")
    with open(log, "w") as f:
        r = subprocess.run(["mvn", "-B", "-ntp", "-q", "-pl", "forge-gui-desktop", "-am", "install", "-DskipTests",
                            "-Dcheckstyle.skip"], cwd=SRC, stdout=f, stderr=subprocess.STDOUT)
    jars = glob.glob(os.path.join(SRC, "forge-gui-desktop", "target", "*-jar-with-dependencies.jar"))
    if r.returncode or not jars:
        sys.exit(f"The build failed, see {log}:\n" + "".join(open(log).readlines()[-15:]))
    shutil.copy(jars[0], JAR)
    compile_runner(force=True)
    open(stamp, "w").write(commit())
    print(f"Forge {commit()} built in {time.time() - t0:.0f} s")


def compile_runner(force=False):
    src, cls = os.path.join(HERE, "Sim.java"), os.path.join(CLS, "forge", "view", "Sim.class")
    if force or not os.path.exists(cls) or os.path.getmtime(cls) < os.path.getmtime(src):
        os.makedirs(CLS, exist_ok=True)
        r = subprocess.run(["javac", "-nowarn", "-d", CLS, "-cp", JAR, src], capture_output=True, text=True)
        if r.returncode:
            sys.exit("Sim.java does not match this Forge version:\n" + r.stderr)


# ------------------------------------------------------------------ decks

def read_deck(path, commander):
    """Return (name, commander or None, {card: count})."""
    if path.startswith("precon:"):
        want = path[7:].lower()
        hits = [f for f in glob.glob(os.path.join(PRECONS, "*.dck")) if want in os.path.basename(f).lower()]
        if len(hits) != 1:
            sys.exit(f"{path}: {len(hits)} matches " + ", ".join(os.path.basename(h) for h in hits[:8]))
        return re.sub(r"\W+", "_", os.path.basename(hits[0])[:-4]).strip("_"), None, hits[0]
    cards, cmd = collections.OrderedDict(), None
    for line in open(path, encoding="utf-8"):
        line = line.strip().lstrip("•").strip()
        if re.match(r"(?i)(sideboard|sidbräda|maybe)", line):
            break
        m = re.match(r"(\d+)\s*x?\s+(.+?)(?:\s+[–-]\s+\{.*)?(?:\s+\([A-Z0-9]{2,6}\)(?:\s+\S+)?)?(?:\s+\*\w+\*)*$", line)
        if not m:
            continue
        n, name = int(m.group(1)), m.group(2).strip().replace("’", "'")
        cards[name] = cards.get(name, 0) + n
        if commander and cmd is None:
            cmd = name
    size, want = sum(cards.values()), 100 if commander else 60
    if size != want:
        print(f"! {path} has {size} cards, expected {want}")
    return re.sub(r"\W+", "_", os.path.splitext(os.path.basename(path))[0]).strip("_"), cmd, cards


def write_dck(name, cmd, cards, out):
    dst = os.path.join(out, name + ".dck")
    if isinstance(cards, str):
        s = open(cards, encoding="utf-8").read()
        s = re.sub(r"(?m)^Name=.*$", "Name=" + name, s, count=1)
    else:
        main = [f"{n - (c == cmd)} {c}" for c, n in cards.items() if n - (c == cmd) > 0]
        s = f"[metadata]\nName={name}\n" + (f"[Commander]\n1 {cmd}\n" if cmd else "") + "[Main]\n" + "\n".join(main) + "\n"
    open(dst, "w", encoding="utf-8").write(s)
    return dst, sum(int(x) for x in re.findall(r"(?m)^(\d+) ", s.split("[Sideboard]")[0]))


# ------------------------------------------------------------------ playing

def run(a):
    setup()
    out = os.path.abspath(a.out or time.strftime("sim_%m%d_%H%M%S"))
    os.makedirs(os.path.join(out, "dck"), exist_ok=True)
    decks, sizes = [], {}
    for d in a.decks:
        name, cmd, cards = read_deck(d, a.commander)
        while name in sizes:
            name += "_2"
        path, sizes[name] = write_dck(name, cmd, cards, os.path.join(out, "dck"))
        decks.append((name, path))
        if cmd:
            print(f"{name}: commander {cmd}")
    done = {r["game"] for r in results(out)}
    todo = [g for g in range(a.games) if g not in done]
    json.dump({"decks": [n for n, _ in decks], "commander": a.commander, "ai": a.ai, "forge": commit()},
              open(os.path.join(out, "run.json"), "w"))
    if not todo:
        return report(out)
    profile, mc = AI[a.ai]
    table = len(decks) > 2
    timeout = a.timeout or (240 if not table else 1200 if a.ai == "max" else 600)
    mem = free_mb()
    # A process uses more than one core while it warms up, so a short run of quick games is fastest with half as many.
    cores = os.cpu_count() or 1
    short = not table and a.ai == "fast" and len(todo) <= 30
    workers = a.workers or max(1, min(cores // 2 if short else cores, len(todo), mem // 1500))
    heap = max(1000, min(2500, int(mem * 0.8 / workers)))
    lock, t0, problems = threading.Lock(), time.time(), []
    res = open(os.path.join(out, "results.tsv"), "a")
    count = [0]
    live(out, a.games, workers, "kör")
    print(f"{len(todo)} games, {workers} at a time. First result within a few minutes, then a line every fifth game.", flush=True)

    def work(w):
        games = ",".join(str(g) for g in todo[w::workers])
        p = subprocess.Popen(
            ["java", f"-Xmx{heap}m", *os.environ.get("SIM_JAVA", "-XX:+UseParallelGC").split(), "-cp", CLS + os.pathsep + JAR,
             "forge.view.Sim", out, "Commander" if a.commander else "Constructed", games, str(timeout), mc, profile,
             str(a.seed)] + [p for _, p in decks],
            cwd=os.path.join(SRC, "forge-gui"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        tail = collections.deque(maxlen=15)
        for line in p.stdout:
            f = line.rstrip("\n").split("\t")
            if f[0] == "DECK" and int(f[2]) != sizes.get(f[1]):
                with lock:
                    problems.append(f"{f[1]}: Forge read {f[2]} of {sizes.get(f[1])} cards")
                p.kill()
            elif f[0] == "UNKNOWN":
                with lock:
                    problems.append(f"{f[1]}: Forge does not know the card {f[2]}")
            elif f[0] == "RES":
                with lock:
                    res.write("\t".join(f[1:]) + "\n")
                    res.flush()
                    count[0] += 1
                    n, el = count[0], time.time() - t0
                    live(out, a.games, workers, "kör")
                    if n == 1 or n % 5 == 0 or n == len(todo):
                        # The first games end before the slow ones, so early estimates count a full round of workers.
                        left = (len(todo) - n) * el / max(1, n if n >= workers else 1) / (1 if n >= workers else workers)
                        score = collections.Counter(r["winner"] for r in results(out))
                        print(f"{n}/{len(todo)} games, " + (f"about {max(1, round(left / 60))} min left. " if n < len(todo) else "done. ")
                              + ", ".join(f"{d} {score[d]}" for d in sizes), flush=True)
            else:
                tail.append(line)
        if p.wait() and not problems:
            problems.append("worker stopped:\n" + "".join(tail))

    ts = [threading.Thread(target=work, args=(w,)) for w in range(workers)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    res.close()
    live(out, a.games, workers, "stoppad" if problems else "klar")
    if problems:
        sys.exit("Nothing was played. " + "\n".join(sorted(set(problems))))
    report(out)


def live(out, total, workers, state):
    """The run as one document, in the shape his page "Magic-simulering live" reads. The first deck is his."""
    meta, rs, now = json.load(open(os.path.join(out, "run.json"))), results(out), int(time.time() * 1000)
    ours, *others = meta["decks"]
    letters = {}
    for d in others:
        letters[d] = next(c for c in d.upper() + "ABCDEFGHIJK"
                          if c.isalpha() and c.isascii() and c != "W" and c not in letters.values())
    doc = {"name": f"{ours} mot {len(others)} " + ("lek" if len(others) == 1 else "lekar"), "deck": ours, "total": total,
           "res": "".join("W" if r["winner"] == ours else letters.get(r["winner"], "=") for r in rs),
           "names": {l: d for d, l in letters.items()}, "workers": workers, "state": state, "upd": now, "live": "",
           "avg": round(sum(r["ms"] for r in rs) / len(rs) / 1000) if rs else 60}
    tmp = os.path.join(out, "live.json.tmp")
    json.dump(doc, open(tmp, "w", encoding="utf-8"), ensure_ascii=False)
    os.replace(tmp, os.path.join(out, "live.json"))


def free_mb():
    try:
        return int(re.search(r"MemAvailable:\s+(\d+)", open("/proc/meminfo").read()).group(1)) // 1024
    except (OSError, AttributeError):
        return 8000


# ------------------------------------------------------------------ results

def results(out):
    f, rows = os.path.join(out, "results.tsv"), {}
    if os.path.exists(f):
        for l in open(f):
            x = l.rstrip("\n").split("\t")
            if len(x) == 5:
                rows[int(x[0])] = {"game": int(x[0]), "winner": x[1], "turns": int(x[2]), "ms": int(x[3]), "end": x[4]}
    return [rows[g] for g in sorted(rows)]


def wilson(k, n, z=1.96):
    if not n:
        return 0, 1
    p = k / n
    mid, half = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (mid - half) / (1 + z * z / n), (mid + half) / (1 + z * z / n)


def report(out, cards=None):
    meta, rs = json.load(open(os.path.join(out, "run.json"))), results(out)
    if not rs:
        sys.exit("No finished games")
    decks, n = meta["decks"], len(rs)
    fair = 1 / len(decks)
    starts, first_out = collections.Counter(), collections.Counter()
    start_wins = 0
    for r in rs:
        t = open(os.path.join(out, f"game_{r['game']:04d}.log"), encoding="utf-8").read()
        m = re.search(r"(?m)^Turn: Turn 1 \((.+?)\)", t)
        if m:
            starts[m.group(1)] += 1
            start_wins += m.group(1) == r["winner"]
        lost = re.findall(r"(?m)^Game Outcome: (\S+) has lost", t) or re.findall(r"(?m)(\S+) has lost", t)
        if len(decks) > 2 and lost:
            first_out[lost[0]] += 1
    print(f"\n{n} games, AI level {meta['ai']}, Forge {meta['forge']}, fair share {fair:.0%}")
    for d in sorted(decks, key=lambda d: -sum(r["winner"] == d for r in rs)):
        k = sum(r["winner"] == d for r in rs)
        lo, hi = wilson(k, n)
        verdict = "above chance" if lo > fair else "below chance" if hi < fair else "could be chance"
        print(f"  {d:<28} {k:>3} wins  {k / n:4.0%}  (95%: {lo:.0%}-{hi:.0%}, {verdict})  started {starts[d]}")
    draws = [r for r in rs if r["winner"] == "-"]
    bad = collections.Counter(r["end"] for r in draws)
    print(f"  Turns {sum(r['turns'] for r in rs) / n:.1f} on average, {sum(r['ms'] for r in rs) / n / 1000:.0f} s per game, "
          f"first player won {start_wins}/{n}" + (f", no winner: {dict(bad)}" if draws else ""))
    print(f"  Logs: {out}")
    if cards:
        card_table(out, rs, cards)


def card_table(out, rs, deck):
    """Wins in the games where the deck cast each card, against what its overall win rate predicts."""
    deck = next((d for d in json.load(open(os.path.join(out, "run.json")))["decks"] if deck.lower() in d.lower()), deck)
    cast, won, wins = collections.Counter(), collections.Counter(), sum(r["winner"] == deck for r in rs)
    for r in rs:
        t = open(os.path.join(out, f"game_{r['game']:04d}.log"), encoding="utf-8").read()
        for c in set(re.findall(r"(?m)^Add To Stack: " + re.escape(deck) + r" cast (.+?)(?: targeting .*)?$", t)):
            cast[c] += 1
            won[c] += r["winner"] == deck
    listed = [re.sub(r"\|.*", "", l.split(" ", 1)[1].strip()) for l in open(os.path.join(out, "dck", deck + ".dck"))
              if re.match(r"\d+ ", l)]
    least = max(3, len(rs) // 10)
    print(f"\n{deck}: games where the card was cast, wins, and the wins its {wins / len(rs):.0%} win rate predicts"
          + ("\n  Under 50 games: use this to see what gets cast, not to rank cards" if len(rs) < 50 else ""))
    for c in sorted((c for c in cast if cast[c] >= least), key=lambda c: won[c] - cast[c] * wins / len(rs), reverse=True):
        print(f"  {c:<40} cast in {cast[c]:>3}  won {won[c]:>3}  expected {cast[c] * wins / len(rs):4.1f}")
    print(f"  Cast in fewer than {least} games: " + ", ".join(sorted(c for c in cast if cast[c] < least)))
    never = [c for c in listed if not any(c.split(" // ")[0] in x or x in c for x in cast)]
    print("  Never cast (lands are played, not cast): " + ", ".join(never))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("setup"); x.add_argument("--update", action="store_true")
    x = s.add_parser("precons"); x.add_argument("regex", nargs="?", default="")
    x = s.add_parser("run"); x.add_argument("decks", nargs="+")
    x.add_argument("--games", type=int, default=20); x.add_argument("--commander", action="store_true")
    x.add_argument("--ai", choices=AI, default="smart"); x.add_argument("--timeout", type=int)
    x.add_argument("--out"); x.add_argument("--seed", type=int, default=1); x.add_argument("--workers", type=int)
    x = s.add_parser("report"); x.add_argument("dir"); x.add_argument("--cards")
    a = p.parse_args()
    if a.cmd == "setup":
        setup(a.update)
    elif a.cmd == "precons":
        setup()
        for f in sorted(os.listdir(PRECONS)):
            if f.endswith(".dck") and re.search(a.regex, f, re.I):
                print(f[:-4])
    elif a.cmd == "run":
        if len(a.decks) < 2:
            sys.exit("At least two decks are needed")
        run(a)
    else:
        report(os.path.abspath(a.dir), a.cards)


if __name__ == "__main__":
    if hasattr(signal, "SIGPIPE"):  # stay quiet when the output is cut with `| head`
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    main()
