package io.github.matejkadlec.realmforge.qa.client.spelltree;

import io.github.matejkadlec.realmforge.character.Characters;
import io.github.matejkadlec.realmforge.character.SpellTrees;
import io.github.matejkadlec.realmforge.client.ClientConfig;
import io.github.matejkadlec.realmforge.client.ClientConfig.TabNames;
import io.github.matejkadlec.realmforge.client.hud.SpellBarHud;
import io.github.matejkadlec.realmforge.client.input.SpellKeys;
import io.github.matejkadlec.realmforge.client.screen.Area;
import io.github.matejkadlec.realmforge.client.screen.CharacterCreationScreen;
import io.github.matejkadlec.realmforge.client.screen.RealmforgeConfigScreen;
import io.github.matejkadlec.realmforge.client.screen.SpellbookLayout;
import io.github.matejkadlec.realmforge.client.screen.SpellbookScreen;
import io.github.matejkadlec.realmforge.client.screen.WindowPlace;
import io.github.matejkadlec.realmforge.generated.GeneratedSpells;
import io.github.matejkadlec.realmforge.qa.RealmforgeQa;
import io.github.matejkadlec.realmforge.qa.mixin.MouseHandlerAccessor;
import io.github.matejkadlec.realmforge.spell.Spell;
import io.github.matejkadlec.realmforge.spell.Spells;
import java.util.ArrayDeque;
import java.util.Deque;
import java.util.function.BooleanSupplier;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.client.input.MouseButtonInfo;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.Difficulty;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.common.NeoForge;
import org.lwjgl.glfw.GLFW;

/**
 * Screenshots of the spellbook's two tabs for an agent (C5, RLM-333; RLM-700), and a run of the window's real path: with
 * the environment variable {@code REALMFORGE_QA_SPELL_TREE_SHOTS} set, the dev client creates a superflat world and a
 * Mage, opens the window with its key, clicks Choose, plans points, takes one back and confirms them as a player would
 * (real clicks on the screen, real payloads to the server, RLM-699), closes it and casts Frostbolt for the HUD's spell
 * bar and cast bar with their icons (A1, RLM-642), repeats it with a Warrior for Bloodthirst's two arrows (rows open by
 * points spent, RLM-631) and lays out the spell bar, saves each state to
 * {@code run/client/screenshots/<value>-spelltree-<state>.png}, and quits. The window is 1920 by 1080, and both tabs are
 * taken at GUI scale 2, 3 and 4, with the tabs' icons and with their names, and once on a screen too small for the book.
 * It logs an error for a click that did not do what it should, as a GameTest's fake player has no client. It needs no
 * input, so it runs headless under Xvfb (a screen of at least 1920 by 1080).
 */
public final class QaSpellTreeShots {
    static final String ENVIRONMENT_VARIABLE = "REALMFORGE_QA_SPELL_TREE_SHOTS";

    private static final int WINDOW_WIDTH = 1920;
    private static final int WINDOW_HEIGHT = 1080;
    /** A window the book does not fit at its GUI scale, so it is drawn smaller. */
    private static final int SMALL_WIDTH = 1280;
    private static final int SMALL_HEIGHT = 720;
    private static final int[] GUI_SCALES = {2, 3, 4};
    /** Ticks between steps: for a screen to open, a payload to come back and a screenshot to be taken. */
    private static final int SETTLE_TICKS = 12;
    /** Ticks for the last screenshot to reach the disk (written on Minecraft's I/O pool) before the client quits. */
    private static final int WRITE_TICKS = 40;
    /** Ticks after which a step that waits for something gives up, and the run with it. */
    private static final int STEP_TIMEOUT_TICKS = 1200;

    private record Step(BooleanSupplier ready, Runnable action) {
    }

    private final String prefix;
    private final Deque<Step> steps = new ArrayDeque<>();
    private boolean planned;
    private int ticks;
    private int waited;
    /** What the cursor points at in the book. */
    private Area pointed = new Area(0, 0, 0, 0);

    private QaSpellTreeShots(String prefix) {
        this.prefix = prefix;
    }

    /** Starts the run when the environment variable is set; a normal dev client is unaffected. */
    public static void registerIfRequested() {
        String prefix = System.getenv(ENVIRONMENT_VARIABLE);
        if (prefix == null || prefix.isBlank()) {
            return;
        }
        QaSpellTreeShots run = new QaSpellTreeShots(prefix.strip());
        NeoForge.EVENT_BUS.addListener(ClientTickEvent.Post.class, event -> run.tick(Minecraft.getInstance()));
        RealmforgeQa.LOGGER.info("Spell tree screenshots requested ({}): the client will play the window and quit",
                prefix);
    }

    private void tick(Minecraft minecraft) {
        // Planned here: while mods load, as this registers, the client does not exist yet.
        if (!planned) {
            planned = true;
            plan(minecraft);
        }
        ticks++;
        Step step = steps.peek();
        if (step == null || ticks < SETTLE_TICKS) {
            return;
        }
        if (!step.ready().getAsBoolean()) {
            if (++waited > STEP_TIMEOUT_TICKS) {
                RealmforgeQa.LOGGER.error("Spell tree screenshots: a step timed out, {} left", steps.size());
                minecraft.stop();
            }
            return;
        }
        steps.remove();
        waited = 0;
        ticks = 0;
        step.action().run();
    }

    private void plan(Minecraft minecraft) {
        when(() -> minecraft.screen instanceof TitleScreen && minecraft.getOverlay() == null, () -> {
            minecraft.options.pauseOnLostFocus = false;
            ClientConfig.TAB_DISPLAY_NAMES.set(TabNames.ICON);
            minecraft.getWindow().setWindowed(WINDOW_WIDTH, WINDOW_HEIGHT);
        });
        then(() -> guiScale(minecraft, 3));
        then(() -> createWorld(minecraft));
        // As for a player: the creation screen opens first, and closes once the character exists.
        when(() -> minecraft.screen instanceof CharacterCreationScreen, () -> command(minecraft,
                "qa character create realmforge:human realmforge:mage"));
        when(() -> minecraft.screen == null && Characters.exists(minecraft.player), QaSpellTreeShots::pressSpellbookKey);
        when(() -> book(minecraft) != null, () -> hover(minecraft, SpellbookLayout.cell(0, 0)));
        then(() -> shot(minecraft, "1-new-mage"));
        // A specialization that comes later has no tree and no button.
        then(() -> click(minecraft, SpellbookLayout.specialization(1)));
        then(() -> hover(minecraft, SpellbookLayout.specialization(1)));
        then(() -> shot(minecraft, "1b-coming-later"));
        then(() -> click(minecraft, SpellbookLayout.BUTTON));
        then(() -> {
            check(SpellTrees.chosen(minecraft.player).isEmpty(), "nothing to choose where a tree comes later");
            click(minecraft, SpellbookLayout.specialization(0));
        });
        then(() -> click(minecraft, SpellbookLayout.BUTTON));
        when(() -> SpellTrees.chosen(minecraft.player).isPresent(), () -> {
            check(rank(minecraft, GeneratedSpells.FROSTBOLT) == 1, "Choose teaches Frostbolt");
            hover(minecraft, SpellbookLayout.cell(0, 1));
        });
        then(() -> shot(minecraft, "2-frost-picked"));
        then(() -> {
            command(minecraft, "advancement grant @s only realmforge:chapter/chapter_1");
            command(minecraft, "qa level 18");
        });
        // RLM-631: 5 points in row 1 open row 2, where Shatter needs Frost Nova first. RLM-699: clicks only plan them.
        when(() -> Characters.level(minecraft.player) == 18, () -> clickCells(minecraft, new int[][] {{0, 1}, {0, 1},
                {0, 2}, {0, 2}, {0, 2}, {1, 0}, {1, 1}, {1, 0}}));
        then(() -> {
            check(rank(minecraft, GeneratedSpells.FROSTBOLT) == 1 && SpellTrees.unspent(minecraft.player) == 17,
                    "clicks spend nothing");
            hover(minecraft, SpellbookLayout.cell(1, 0));
        });
        then(() -> shot(minecraft, "3-frost-planned"));
        // Without Frost Nova's planned rank Shatter's goes too.
        then(() -> click(minecraft, SpellbookLayout.cell(1, 1), GLFW.GLFW_MOUSE_BUTTON_RIGHT));
        then(() -> shot(minecraft, "3b-frost-taken-back"));
        then(() -> click(minecraft, SpellbookLayout.BUTTON));
        when(() -> rank(minecraft, GeneratedSpells.CONE_OF_COLD) == 3, () -> {
            check(rank(minecraft, GeneratedSpells.FROSTBOLT) == 3, "Confirm ranks Frostbolt up twice");
            check(rank(minecraft, GeneratedSpells.FROST_NOVA) == 0 && rank(minecraft, GeneratedSpells.SHATTER) == 0,
                    "the ranks taken back are not spent");
            check(SpellTrees.unspent(minecraft.player) == 12, "Confirm spends the five planned points");
            clickCells(minecraft, new int[][] {{1, 1}, {1, 0}});
        });
        // The plan lives through the other tab and the options screen, but not through the window.
        then(() -> press(minecraft, GLFW.GLFW_KEY_2));
        then(() -> click(minecraft, book(minecraft).tabAreas().getFirst()));
        then(() -> click(minecraft, new Area(SpellbookLayout.GEAR_LEFT + 2, SpellbookLayout.BARS_TOP, 24, 20)));
        when(() -> minecraft.screen instanceof RealmforgeConfigScreen, () -> shot(minecraft, "3c-options"));
        then(() -> minecraft.screen.onClose());
        when(() -> book(minecraft) != null, () -> click(minecraft, SpellbookLayout.BUTTON));
        when(() -> rank(minecraft, GeneratedSpells.SHATTER) == 1, () -> {
            check(rank(minecraft, GeneratedSpells.FROST_NOVA) == 1, "the plan outlives the other tab and the options");
            check(SpellTrees.unspent(minecraft.player) == 10, "seven clicks spend seven of 17 points");
            hover(minecraft, SpellbookLayout.cell(2, 1));
        });
        then(() -> shot(minecraft, "4-frost-confirmed-tooltip"));
        // The HUD with the window closed (A1, RLM-642): the spell bar's icons, and the cast bar's during a cast.
        then(() -> clickCells(minecraft, new int[][] {{0, 1}}));
        then(() -> minecraft.screen.onClose());
        then(() -> command(minecraft, "qa spell cast realmforge:frostbolt"));
        then(() -> shot(minecraft, "4b-hud-cast-bar"));
        then(() -> {
            check(SpellTrees.unspent(minecraft.player) == 10, "closing the window spends nothing");
            command(minecraft, "qa character reset");
        });
        when(() -> minecraft.screen instanceof CharacterCreationScreen, () -> command(minecraft,
                "qa character create realmforge:human realmforge:warrior"));
        when(() -> minecraft.screen == null && Characters.exists(minecraft.player), QaSpellTreeShots::pressSpellbookKey);
        when(() -> book(minecraft) != null,
                () -> click(minecraft, SpellbookLayout.BUTTON));
        when(() -> SpellTrees.chosen(minecraft.player).isPresent(), () -> command(minecraft, "qa level 14"));
        // RLM-631: Slam 5 and Victory Rush 1 open row 2, Rend 3 and Charge 2 row 3; Bloodthirst needs Overpower and
        // Rend.
        when(() -> Characters.level(minecraft.player) == 14, () -> clickCells(minecraft, new int[][] {{0, 1}, {0, 1},
                {0, 1}, {0, 1}, {0, 2}, {1, 1}, {1, 1}, {1, 1}, {1, 0}, {1, 0}, {2, 2}}));
        then(() -> hover(minecraft, SpellbookLayout.cell(2, 2)));
        then(() -> shot(minecraft, "5-arms-arrows-locked"));
        then(() -> clickCells(minecraft, new int[][] {{2, 1}, {2, 2}}));
        then(() -> hover(minecraft, SpellbookLayout.cell(2, 2)));
        everyLook(minecraft, "6-arms-planned");
        then(() -> click(minecraft, SpellbookLayout.BUTTON));
        when(() -> rank(minecraft, GeneratedSpells.BLOODTHIRST) == 1, () -> {
            check(rank(minecraft, GeneratedSpells.REND) == 3 && rank(minecraft, GeneratedSpells.OVERPOWER) == 1,
                    "one Confirm spends a plan over three rows");
            check(SpellTrees.unspent(minecraft.player) == 1, "twelve of 13 points are spent");
            away(minecraft);
        });
        everyLook(minecraft, "7-arms-confirmed");

        then(() -> learn(minecraft, "deep_wounds", "battle_stance", "two_handed_weapon_specialization"));
        then(() -> press(minecraft, GLFW.GLFW_KEY_2));
        // The known spells by name: Battle Stance, Bloodthirst, Charge, Deep Wounds, Overpower, Rend, ...
        then(() -> clickBar(minecraft, 0, 5));
        then(() -> clickBar(minecraft, 2, 0));
        then(() -> {
            check(onBar(minecraft, 5, GeneratedSpells.BATTLE_STANCE), "a click on a spell, then on a slot puts it there");
            check(onBar(minecraft, 0, GeneratedSpells.CHARGE), "a full slot takes the spell too");
            clickBar(minecraft, 1, 7);
        });
        then(() -> {
            check(emptySlot(minecraft, 7), "a passive spell stays off the bar");
            click(minecraft, SpellbookLayout.slot(5));
            click(minecraft, SpellbookLayout.slot(0));
        });
        then(() -> {
            check(onBar(minecraft, 0, GeneratedSpells.BATTLE_STANCE) && onBar(minecraft, 5, GeneratedSpells.CHARGE),
                    "two slots swap their spells");
            click(minecraft, SpellbookLayout.slot(5), GLFW.GLFW_MOUSE_BUTTON_RIGHT);
        });
        then(() -> {
            check(emptySlot(minecraft, 5), "a right click empties a slot");
            click(minecraft, SpellbookLayout.known(1));
            hover(minecraft, SpellbookLayout.known(2));
        });
        everyLook(minecraft, "8-spell-bar");
        then(() -> {
            for (int row = 0; row < 4; row++) {
                minecraft.screen.mouseScrolled(0, 0, 0, -1);
            }
        });
        then(() -> hover(minecraft, SpellbookLayout.slot(8)));
        then(() -> shot(minecraft, "9-spell-bar-scrolled"));
        then(() -> hover(minecraft, book(minecraft).tabAreas().getFirst()));
        then(() -> shot(minecraft, "9b-tab-tooltip"));

        // A screen too small for the book draws it smaller, on both tabs.
        then(() -> minecraft.getWindow().setWindowed(SMALL_WIDTH, SMALL_HEIGHT));
        then(() -> guiScale(minecraft, 3));
        then(() -> hover(minecraft, SpellbookLayout.known(0)));
        then(() -> shot(minecraft, "10-small-screen-bar"));
        then(() -> click(minecraft, book(minecraft).tabAreas().getFirst()));
        then(() -> away(minecraft));
        then(() -> shot(minecraft, "10-small-screen-tree"));
        then(() -> {
        });
        when(() -> ticks >= WRITE_TICKS, () -> {
            RealmforgeQa.LOGGER.info("Spell tree screenshots: done");
            minecraft.stop();
        });
    }

    /** The open tab at each GUI scale, with the tabs' icons and with their names, the mouse where it is in the book. */
    private void everyLook(Minecraft minecraft, String state) {
        for (TabNames names : TabNames.values()) {
            for (int scale : GUI_SCALES) {
                then(() -> {
                    ClientConfig.TAB_DISPLAY_NAMES.set(names);
                    guiScale(minecraft, scale);
                    pointAgain(minecraft);
                });
                then(() -> shot(minecraft, state + "-scale-" + scale + (names == TabNames.TEXT ? "-names" : "")));
            }
        }
        then(() -> {
            ClientConfig.TAB_DISPLAY_NAMES.set(TabNames.ICON);
            guiScale(minecraft, 3);
            pointAgain(minecraft);
        });
    }

    private void when(BooleanSupplier ready, Runnable action) {
        steps.add(new Step(ready, action));
    }

    private void then(Runnable action) {
        when(() -> true, action);
    }

    private void shot(Minecraft minecraft, String state) {
        Screenshot.grab(minecraft.gameDirectory, prefix + "-spelltree-" + state + ".png",
                minecraft.getMainRenderTarget(), 1,
                message -> RealmforgeQa.LOGGER.info("Spell tree screenshot: {}", message.getString()));
    }

    private static void check(boolean holds, String what) {
        if (holds) {
            RealmforgeQa.LOGGER.info("Spell tree check passed: {}", what);
        } else {
            RealmforgeQa.LOGGER.error("Spell tree check FAILED: {}", what);
        }
    }

    private static void learn(Minecraft minecraft, String... spells) {
        for (String spell : spells) {
            command(minecraft, "qa spell learn realmforge:" + spell);
        }
    }

    private static void command(Minecraft minecraft, String command) {
        minecraft.player.connection.sendCommand(command);
    }

    /** The spellbook's key, as the player presses it: the window never opens by itself (RLM-718). */
    private static void pressSpellbookKey() {
        KeyMapping.click(SpellKeys.SPELLBOOK.get().getKey());
    }

    /** The open spellbook, or null while another screen is open. */
    private static SpellbookScreen book(Minecraft minecraft) {
        return minecraft.screen instanceof SpellbookScreen book ? book : null;
    }

    private static int rank(Minecraft minecraft, ResourceKey<Spell> spell) {
        return Spells.knownLevel(minecraft.player, spell).orElse(0);
    }

    private static boolean onBar(Minecraft minecraft, int slot, ResourceKey<Spell> spell) {
        return SpellBarHud.view(minecraft.player).slots().get(slot).key().filter(spell::equals).isPresent();
    }

    private static boolean emptySlot(Minecraft minecraft, int slot) {
        return SpellBarHud.view(minecraft.player).slots().get(slot).key().isEmpty();
    }

    private static void guiScale(Minecraft minecraft, int scale) {
        minecraft.options.guiScale().set(scale);
        minecraft.resizeGui();
    }

    /** Puts the game's cursor on the middle of {@code area} in the book, so the next frame draws its tooltip. */
    private void hover(Minecraft minecraft, Area area) {
        pointed = area;
        pointAgain(minecraft);
    }

    /** Puts the cursor in the fold, where nothing is. */
    private void away(Minecraft minecraft) {
        hover(minecraft, new Area(226, 226, 0, 0));
    }

    /** Moves the cursor back to its place in the book, which a new GUI scale moved on the screen. */
    private void pointAgain(Minecraft minecraft) {
        WindowPlace place = book(minecraft).place();
        int scale = minecraft.getWindow().getGuiScale();
        MouseHandlerAccessor mouse = (MouseHandlerAccessor) minecraft.mouseHandler;
        mouse.realmforgeQa$setXpos(place.screenX(pointed.centerX()) * scale);
        mouse.realmforgeQa$setYpos(place.screenY(pointed.y() + pointed.height() / 2.0) * scale);
    }

    private static void press(Minecraft minecraft, int key) {
        minecraft.screen.keyPressed(new KeyEvent(key, 0, 0));
    }

    private static void click(Minecraft minecraft, Area area) {
        click(minecraft, area, GLFW.GLFW_MOUSE_BUTTON_LEFT);
    }

    private static void click(Minecraft minecraft, Area area, int button) {
        WindowPlace place = book(minecraft).place();
        minecraft.screen.mouseClicked(new MouseButtonEvent(place.screenX(area.centerX()),
                place.screenY(area.y() + area.height() / 2.0), new MouseButtonInfo(button, 0)), false);
    }

    /** Clicks spells of the tree, each {@code {row, column}}, one after another. */
    private static void clickCells(Minecraft minecraft, int[][] cells) {
        for (int[] cell : cells) {
            click(minecraft, SpellbookLayout.cell(cell[0], cell[1]));
        }
    }

    /** Clicks the known spell on {@code row}, then the bar's {@code slot}. */
    private static void clickBar(Minecraft minecraft, int row, int slot) {
        click(minecraft, SpellbookLayout.known(row));
        click(minecraft, SpellbookLayout.slot(slot));
    }

    private static void createWorld(Minecraft minecraft) {
        String name = "qa-spell-tree-shots-" + System.currentTimeMillis();
        LevelSettings settings = new LevelSettings(name, GameType.CREATIVE,
                new LevelSettings.DifficultySettings(Difficulty.PEACEFUL, false, false), true,
                WorldDataConfiguration.DEFAULT);
        minecraft.createWorldOpenFlows().createFreshLevel(name, settings, new WorldOptions(0L, false, false),
                registries -> registries.lookupOrThrow(Registries.WORLD_PRESET)
                        .getOrThrow(WorldPresets.FLAT).value().createWorldDimensions(),
                minecraft.screen);
    }
}
