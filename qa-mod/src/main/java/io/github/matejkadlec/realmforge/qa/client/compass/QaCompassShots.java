package io.github.matejkadlec.realmforge.qa.client.compass;

import io.github.matejkadlec.realmforge.character.Characters;
import io.github.matejkadlec.realmforge.client.screen.Area;
import io.github.matejkadlec.realmforge.client.screen.CharacterCreationScreen;
import io.github.matejkadlec.realmforge.client.screen.CompassScreen;
import io.github.matejkadlec.realmforge.generated.GeneratedItems;
import io.github.matejkadlec.realmforge.generated.GeneratedTexts;
import io.github.matejkadlec.realmforge.qa.RealmforgeQa;
import io.github.matejkadlec.realmforge.qa.mixin.MouseHandlerAccessor;
import io.github.matejkadlec.realmforge.world.compass.CompassComponents;
import io.github.matejkadlec.realmforge.world.compass.CompassTarget;
import io.github.matejkadlec.realmforge.world.compass.WayfarersCompass;
import java.util.ArrayDeque;
import java.util.Deque;
import java.util.function.BooleanSupplier;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.client.input.MouseButtonInfo;
import net.minecraft.network.chat.Component;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RenderFrameEvent;
import net.neoforged.neoforge.common.NeoForge;
import org.lwjgl.glfw.GLFW;

/**
 * Screenshots of the Wayfarer's Compass for an agent (RLM-319), and a run of its real path: with the environment variable
 * {@code REALMFORGE_QA_COMPASS_SHOTS} set, the dev client creates a normal world, uses the compass, picks a group, types
 * into the search, searches with a double click, with Enter and with Find Another as a player would (real clicks, real
 * payloads), saves each state to {@code run/client/screenshots/<value>-compass-<state>.png}, and quits. With the whole
 * pack the window lists every structure mod's places. It logs an error for a click that did not do what it should. It
 * needs no input, so it runs headless under Xvfb (a screen of at least 1920 by 1080).
 */
public final class QaCompassShots {
    static final String ENVIRONMENT_VARIABLE = "REALMFORGE_QA_COMPASS_SHOTS";

    private static final int WINDOW_WIDTH = 1920;
    private static final int WINDOW_HEIGHT = 1080;
    /** At GUI scale 4 this is Minecraft's smallest screen, 320 by 240. */
    private static final int SMALL_WIDTH = 1280;
    private static final int SMALL_HEIGHT = 960;
    /** Ticks between steps: for a screen to open, a payload to come back and a screenshot to be taken. */
    private static final int SETTLE_TICKS = 12;
    /**
     * Frames between steps: a screenshot saves the last frame, which a slow headless client drew many ticks ago, and the
     * pack's Gnetum draws the HUD anew only over several frames.
     */
    private static final int SETTLE_FRAMES = 12;
    /** Frames into a search: the client has heard of it and Gnetum drew it, and a long one still runs. */
    private static final int SEARCHING_FRAMES = 4;
    /** Ticks for the last screenshot to reach the disk before the client quits. */
    private static final int WRITE_TICKS = 40;
    /** Ticks after which a step that waits for something gives up, and the run with it. */
    private static final int STEP_TIMEOUT_TICKS = 3600;

    private record Step(BooleanSupplier ready, int settleTicks, int settleFrames, Runnable action) {
    }

    private final String prefix;
    private final Deque<Step> steps = new ArrayDeque<>();
    private boolean planned;
    private int ticks;
    private int frames;
    private int waited;
    private CompassTarget before;

    private QaCompassShots(String prefix) {
        this.prefix = prefix;
    }

    /** Starts the run when the environment variable is set; a normal dev client is unaffected. */
    public static void registerIfRequested() {
        String prefix = System.getenv(ENVIRONMENT_VARIABLE);
        if (prefix == null || prefix.isBlank()) {
            return;
        }
        QaCompassShots run = new QaCompassShots(prefix.strip());
        NeoForge.EVENT_BUS.addListener(ClientTickEvent.Post.class, event -> run.tick(Minecraft.getInstance()));
        NeoForge.EVENT_BUS.addListener(RenderFrameEvent.Post.class, event -> run.frames++);
        RealmforgeQa.LOGGER.info("Compass screenshots requested ({}): the client will use it and quit", prefix);
    }

    private void tick(Minecraft minecraft) {
        // Planned here: while mods load, as this registers, the client does not exist yet.
        if (!planned) {
            planned = true;
            plan(minecraft);
        }
        ticks++;
        Step step = steps.peek();
        if (step == null || ticks < step.settleTicks() || frames < step.settleFrames()) {
            return;
        }
        if (!step.ready().getAsBoolean()) {
            if (++waited > STEP_TIMEOUT_TICKS) {
                RealmforgeQa.LOGGER.error("Compass screenshots: a step timed out, {} left", steps.size());
                minecraft.stop();
            }
            return;
        }
        steps.remove();
        waited = 0;
        ticks = 0;
        frames = 0;
        step.action().run();
    }

    private void plan(Minecraft minecraft) {
        when(() -> minecraft.screen instanceof TitleScreen && minecraft.getOverlay() == null, () -> {
            minecraft.options.pauseOnLostFocus = false;
            minecraft.options.renderDistance().set(4);
            minecraft.getWindow().setWindowed(WINDOW_WIDTH, WINDOW_HEIGHT);
        });
        then(() -> guiScale(minecraft, 3));
        then(() -> createWorld(minecraft));
        when(() -> minecraft.screen instanceof CharacterCreationScreen, () -> command(minecraft,
                "qa character create realmforge:human realmforge:mage"));
        when(() -> minecraft.screen == null && Characters.exists(minecraft.player), () -> {
            command(minecraft, "clear @s");
            command(minecraft, "give @s " + GeneratedItems.WAYFARERS_COMPASS.getId());
        });
        when(() -> !WayfarersCompass.inHand(minecraft.player).isEmpty(), () -> use(minecraft));
        when(() -> window(minecraft) != null, () -> hover(minecraft, window(minecraft).rowArea(2)));
        then(() -> shot(minecraft, "1-all"));
        then(() -> click(minecraft, window(minecraft).groupArea(1), false));
        then(() -> shot(minecraft, "2-group"));
        then(() -> {
            click(minecraft, window(minecraft).rowArea(0), false);
            click(minecraft, window(minecraft).rowArea(0), true);
            check(minecraft.screen == null, "a double click searches and closes the window");
        });
        when(() -> target(minecraft) != null, () -> {
            check(target(minecraft).goal().wholeGroup(), "the first line searches the whole group");
        });
        then(() -> shot(minecraft, "3-hud-found"));
        then(() -> logTooltip(minecraft));
        then(() -> use(minecraft));
        when(() -> window(minecraft) != null, () -> hover(minecraft, window(minecraft).rowArea(2)));
        then(() -> shot(minecraft, "4-pointed-at"));
        then(() -> {
            before = target(minecraft);
            press(minecraft, GeneratedTexts.GUI_COMPASS_FIND_ANOTHER);
        });
        when(() -> !before.equals(target(minecraft)), () -> {
            check(target(minecraft).found().size() == 2, "Find Another remembers both finds");
        });
        then(() -> shot(minecraft, "5-hud-another"));
        then(() -> use(minecraft));
        when(() -> window(minecraft) != null, () -> click(minecraft, window(minecraft).groupArea(0), false));
        then(() -> search(minecraft).setValue("tower"));
        then(() -> shot(minecraft, "6-typed"));
        then(() -> search(minecraft).setValue("nothing like it"));
        then(() -> shot(minecraft, "7-no-match"));
        then(() -> search(minecraft).setValue("mansion"));
        then(() -> {
            minecraft.screen.keyPressed(new KeyEvent(GLFW.GLFW_KEY_ENTER, 0, 0));
            check(minecraft.screen == null, "Enter searches for what was typed");
        });
        when(() -> target(minecraft).place().getPath().equals("woodland_mansion"), () -> use(minecraft));
        // The rarest place of vanilla's: the search past the nearest takes long enough to see it running.
        when(() -> window(minecraft) != null, () -> press(minecraft, GeneratedTexts.GUI_COMPASS_FIND_ANOTHER));
        steps.add(new Step(() -> true, 0, SEARCHING_FRAMES, () -> shot(minecraft, "8-hud-searching")));
        when(() -> target(minecraft).found().size() == 2, () -> {
        });
        then(() -> shot(minecraft, "9-hud-mansion"));
        then(() -> use(minecraft));
        when(() -> window(minecraft) != null, () -> press(minecraft, GeneratedTexts.GUI_COMPASS_CLEAR));
        when(() -> target(minecraft) == null, () -> guiScale(minecraft, 2));
        then(() -> shot(minecraft, "10-scale-2"));
        then(() -> minecraft.getWindow().setWindowed(SMALL_WIDTH, SMALL_HEIGHT));
        then(() -> guiScale(minecraft, 4));
        then(() -> shot(minecraft, "11-smallest-screen"));
        then(() -> {
        });
        when(() -> ticks >= WRITE_TICKS, () -> {
            RealmforgeQa.LOGGER.info("Compass screenshots: done");
            minecraft.stop();
        });
    }

    private void when(BooleanSupplier ready, Runnable action) {
        steps.add(new Step(ready, SETTLE_TICKS, SETTLE_FRAMES, action));
    }

    private void then(Runnable action) {
        when(() -> true, action);
    }

    private void shot(Minecraft minecraft, String state) {
        Screenshot.grab(minecraft.gameDirectory, prefix + "-compass-" + state + ".png",
                minecraft.getMainRenderTarget(), 1,
                message -> RealmforgeQa.LOGGER.info("Compass screenshot: {}", message.getString()));
    }

    private static void check(boolean holds, String what) {
        if (holds) {
            RealmforgeQa.LOGGER.info("Compass check passed: {}", what);
        } else {
            RealmforgeQa.LOGGER.error("Compass check FAILED: {}", what);
        }
    }

    private static void logTooltip(Minecraft minecraft) {
        Screen.getTooltipFromItem(minecraft, WayfarersCompass.inHand(minecraft.player))
                .forEach(line -> RealmforgeQa.LOGGER.info("Compass tooltip: {}", line.getString()));
    }

    private static void command(Minecraft minecraft, String command) {
        minecraft.player.connection.sendCommand(command);
    }

    private static void use(Minecraft minecraft) {
        minecraft.gameMode.useItem(minecraft.player, InteractionHand.MAIN_HAND);
    }

    private static CompassTarget target(Minecraft minecraft) {
        return WayfarersCompass.inHand(minecraft.player).get(CompassComponents.TARGET);
    }

    /** The compass's open window, or null. */
    private static CompassScreen window(Minecraft minecraft) {
        return minecraft.screen instanceof CompassScreen window ? window : null;
    }

    private static EditBox search(Minecraft minecraft) {
        return minecraft.screen.children().stream().filter(EditBox.class::isInstance).map(EditBox.class::cast)
                .findFirst().orElseThrow();
    }

    private static void press(Minecraft minecraft, String button) {
        Button pressed = minecraft.screen.children().stream().filter(Button.class::isInstance).map(Button.class::cast)
                .filter(each -> each.getMessage().equals(Component.translatable(button))).findFirst().orElseThrow();
        check(pressed.active, button + " can be pressed");
        click(minecraft, new Area(pressed.getX(), pressed.getY(), pressed.getWidth(), pressed.getHeight()), false);
    }

    private static void guiScale(Minecraft minecraft, int scale) {
        minecraft.options.guiScale().set(scale);
        minecraft.resizeGui();
    }

    private static void hover(Minecraft minecraft, Area area) {
        int scale = minecraft.getWindow().getGuiScale();
        MouseHandlerAccessor mouse = (MouseHandlerAccessor) minecraft.mouseHandler;
        mouse.realmforgeQa$setXpos(area.centerX() * scale);
        mouse.realmforgeQa$setYpos((area.y() + area.height() / 2.0) * scale);
    }

    private static void click(Minecraft minecraft, Area area, boolean doubleClick) {
        minecraft.screen.mouseClicked(new MouseButtonEvent(area.centerX(), area.y() + area.height() / 2.0,
                new MouseButtonInfo(GLFW.GLFW_MOUSE_BUTTON_LEFT, 0)), doubleClick);
    }

    private static void createWorld(Minecraft minecraft) {
        String name = "qa-compass-shots-" + System.currentTimeMillis();
        LevelSettings settings = new LevelSettings(name, GameType.CREATIVE,
                new LevelSettings.DifficultySettings(Difficulty.PEACEFUL, false, false), true,
                WorldDataConfiguration.DEFAULT);
        minecraft.createWorldOpenFlows().createFreshLevel(name, settings, new WorldOptions(1L, true, false),
                WorldPresets::createNormalWorldDimensions, minecraft.screen);
    }
}
