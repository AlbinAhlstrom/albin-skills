package forge.view;

import java.io.File;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.Collections;
import java.util.EnumSet;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

import forge.GuiDesktop;
import forge.StaticData;
import forge.deck.Deck;
import forge.deck.io.DeckSerializer;
import forge.game.Game;
import forge.game.GameEndReason;
import forge.game.GameLogEntry;
import forge.game.GameRules;
import forge.game.GameType;
import forge.game.Match;
import forge.game.player.RegisteredPlayer;
import forge.gui.GuiBase;
import forge.item.PaperCard;
import forge.model.FModel;
import forge.player.GamePlayerUtil;
import forge.util.MyRandom;

/**
 * Plays independent AI games. Each game is a new match, so the first player is drawn at random. Forge's own
 * "sim" mode reuses one match and lets a non-winner start, which favours the weaker deck. Seats rotate per game.
 *
 * Args: outDir format gameNumbers(0,2,4) timeoutSec mc(off|on|max) profile seed deck.dck [deck.dck ...]
 */
public class Sim {
    public static void main(String[] a) throws Exception {
        System.setProperty("java.awt.headless", "true");
        GuiBase.setInterface(new GuiDesktop());
        FModel.initialize(null, null);

        final File out = new File(a[0]);
        final GameType type = GameType.valueOf(a[1]);
        final String[] games = a[2].split(",");
        final int timeout = Integer.parseInt(a[3]);
        final String mc = a[4], profile = a[5];
        final long seed = Long.parseLong(a[6]);
        final List<Deck> decks = new ArrayList<>();
        boolean unknown = false;
        for (int i = 7; i < a.length; i++) {
            useForgeNames(new File(a[i]));
            final Deck d = DeckSerializer.fromFile(new File(a[i]));
            decks.add(d);
            System.out.println("DECK\t" + d.getName() + "\t" + d.getAllCardsInASinglePool().countAll());
            // Forge replaces a card it does not know with a blank one and plays on.
            for (Map.Entry<PaperCard, Integer> e : d.getAllCardsInASinglePool()) {
                if (e.getKey().getRules().isUnsupported()) {
                    System.out.println("UNKNOWN\t" + d.getName() + "\t" + e.getKey().getName());
                    unknown = true;
                }
            }
        }
        if (unknown) {
            System.exit(2);
        }
        System.out.println("READY");
        System.out.flush();

        for (String number : games) {
            final int g = Integer.parseInt(number);
            MyRandom.setRandom(new Random(seed + g));
            final GameRules rules = new GameRules(type);
            rules.setAppliedVariants(EnumSet.of(type));
            final List<RegisteredPlayer> seats = new ArrayList<>();
            for (int i = 0; i < decks.size(); i++) {
                final Deck d = decks.get((i + g) % decks.size());
                final RegisteredPlayer rp = type == GameType.Commander ? RegisteredPlayer.forCommander(d) : new RegisteredPlayer(d);
                rp.setPlayer(GamePlayerUtil.createAiPlayer(d.getName(), i, profile));
                seats.add(rp);
            }
            final Match match = new Match(rules, seats, "Sim");
            final Game game = match.createGame();
            game.setNoGUIUser();
            game.AI_FLAT_MONTE_CARLO = !"off".equals(mc);
            game.AI_FLAT_MONTE_CARLO_MAX = "max".equals(mc);

            final long t0 = System.currentTimeMillis();
            String end = "ok";
            try {
                TimeLimitedCodeBlock.runWithTimeout(() -> match.startGame(game), timeout, TimeUnit.SECONDS);
            } catch (TimeoutException e) {
                end = "timeout";
            } catch (Throwable e) {
                end = "error:" + e.getClass().getSimpleName();
            }
            if (!"ok".equals(end) || !game.isGameOver()) {
                game.setGameOver(GameEndReason.Draw);
            }
            final long ms = System.currentTimeMillis() - t0;
            final boolean draw = !"ok".equals(end) || game.getOutcome() == null || game.getOutcome().isDraw();
            final String winner = draw ? "-" : game.getOutcome().getWinningLobbyPlayer().getName();
            final int turns = game.getOutcome() == null ? 0 : game.getOutcome().getLastTurnNumber();

            final List<GameLogEntry> log = new ArrayList<>(game.getGameLog().getLogEntries(null));
            Collections.reverse(log);
            try (PrintWriter w = new PrintWriter(new File(out, String.format("game_%04d.log", g)), StandardCharsets.UTF_8)) {
                for (GameLogEntry e : log) {
                    w.println(e);
                }
            }
            System.out.println("RES\t" + g + "\t" + winner + "\t" + turns + "\t" + ms + "\t" + end);
            System.out.flush();
        }
        System.exit(0);
    }

    /** Forge knows real split cards as "Fire // Ice", but every other two-part card by its front name only. */
    private static void useForgeNames(File deck) throws Exception {
        final List<String> lines = new ArrayList<>();
        for (String line : Files.readAllLines(deck.toPath())) {
            final int parts = line.indexOf(" // ");
            if (parts > 0 && StaticData.instance().getCommonCards().getCard(line.substring(line.indexOf(' ') + 1)) == null) {
                line = line.substring(0, parts);
            }
            lines.add(line);
        }
        Files.write(deck.toPath(), lines);
    }
}
