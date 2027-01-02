package io.github.matejkadlec.realmforge.qa.client.rooms;

import io.github.matejkadlec.realmforge.qa.RealmforgeQa;
import io.github.matejkadlec.realmforge.qa.room.QaRoom;
import io.github.matejkadlec.realmforge.qa.room.QaRooms;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.attribute.FileTime;
import java.util.ArrayDeque;
import java.util.Collection;
import java.util.Deque;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Pattern;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.Difficulty;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RenderFrameEvent;
import net.neoforged.neoforge.common.NeoForge;

/**
 * Screenshots of the hand-designed rooms from inside, for the agent that designs them (RLM-781): with the environment
 * variable {@code REALMFORGE_QA_ROOM_SHOTS} set to a room, a folder or a file of {@code art/rooms} (several with
 * commas between), the dev client creates a fresh world from the title screen, shows each room as
 * {@code /qa room show} does and saves every view of {@link QaRoom#allViews()} without the HUD to
 * {@code run/client/screenshots/<room>-<view>.png}: from the doorway at a player's eyes, from the middle to the four
 * sides, from every corner, straight up, the cameras the room's script names, and one from above with the ceiling off
 * and night vision on. {@code REALMFORGE_QA_ROOM_SHOTS_VIEWS}, a regular expression, takes only the views whose names
 * it finds something in. Then it quits.
 *
 * <p>{@code REALMFORGE_QA_ROOM_SHOTS_WATCH}, a number of minutes, keeps it open instead: it shoots a room again as soon
 * as {@code rf rooms build} wrote it anew, and quits when none changed for that long. So a round of building and
 * looking takes seconds, not a start of the game.
 */
public final class QaRoomShots {
    static final String ENVIRONMENT_VARIABLE = "REALMFORGE_QA_ROOM_SHOTS";
    static final String VIEWS_VARIABLE = "REALMFORGE_QA_ROOM_SHOTS_VIEWS";
    static final String WATCH_VARIABLE = "REALMFORGE_QA_ROOM_SHOTS_WATCH";
    /** The seed a room's own chance tables draw its chests and barrels from, 0 unless set. */
    static final String SEED_VARIABLE = "REALMFORGE_QA_ROOM_SHOTS_SEED";

    /** Ticks a room gets to reach the client before its first view. */
    private static final int ROOM_TICKS = 40;
    /** Ticks and drawn frames a view gets at least before its shot: the camera is there and its chunks are built. */
    private static final int VIEW_TICKS = 8;
    private static final int VIEW_FRAMES = 6;
    /** The same for the first view of a room, whose chunks the renderer has not seen yet. */
    private static final int FIRST_VIEW_TICKS = 40;
    private static final int FIRST_VIEW_FRAMES = 25;
    /**
     * Ticks in a row the renderer has nothing to do and draws the same number of chunk sections: its queue is also
     * empty for a moment before it finds out about a section it has not built, which leaves a hole in the picture.
     */
    private static final int IDLE_TICKS = 4;
    private static final int FIRST_IDLE_TICKS = 20;
    /** Ticks after which a view is shot even if the renderer still reports work, or has nothing of the room yet. */
    private static final int VIEW_LIMIT = 200;
    /** Ticks for the last screenshot to reach the disk before the client quits. */
    private static final int WRITE_TICKS = 40;
    private static final int WINDOW_WIDTH = 1280;
    private static final int WINDOW_HEIGHT = 720;

    /** Ticks between two looks at the rooms' files while watching them. */
    private static final int WATCH_TICKS = 20;

    private enum Stage { TITLE, WORLD, ROOM, VIEW, LAST, WATCH, DONE }

    private record Shot(QaRoom room, QaRoom.View view) {
        boolean above() {
            return view.name().equals(QaRoom.ABOVE);
        }
    }

    private final String wanted;
    /** The rooms' files with the time each or its cameras were last written, as they were when last shot. */
    private Map<Path, FileTime> written;
    private Deque<Shot> shots;
    private Stage stage = Stage.TITLE;
    private Shot shot;
    private boolean firstView;
    private int ticks;
    private int frames;
    private int idle;
    private int sections;
    /** Views shot before the client had anything of their room. */
    private int missed;
    private float yaw;
    private float pitch;

    private QaRoomShots(String wanted) {
        this.wanted = wanted;
        this.written = written(wanted);
        this.shots = shots(rooms(wanted).values());
    }

    /** Starts the run when the environment variable is set; a normal dev client is unaffected. */
    public static void registerIfRequested() {
        String wanted = System.getenv(ENVIRONMENT_VARIABLE);
        if (wanted == null || wanted.isBlank()) {
            return;
        }
        QaRoomShots[] run = new QaRoomShots[1];
        NeoForge.EVENT_BUS.addListener(ClientTickEvent.Post.class, event -> {
            Minecraft minecraft = Minecraft.getInstance();
            // The rooms are read once the registries are complete, on the title screen.
            if (run[0] == null && minecraft.screen instanceof TitleScreen) {
                run[0] = new QaRoomShots(wanted);
            }
            if (run[0] != null) {
                run[0].tick(minecraft);
            }
        });
        NeoForge.EVENT_BUS.addListener(RenderFrameEvent.Post.class, event -> {
            if (run[0] != null) {
                run[0].frames++;
            }
        });
        RealmforgeQa.LOGGER.info("Room screenshots requested ({}): the client will create a world and quit", wanted);
    }

    /** The rooms the variable names, by name. */
    private static Map<String, Path> rooms(String wanted) {
        Map<String, Path> rooms = new LinkedHashMap<>();
        for (String part : wanted.split(",")) {
            QaRoom.files().forEach((name, file) -> {
                if (matches(part.strip(), name, file)) {
                    rooms.put(name, file);
                }
            });
        }
        return rooms;
    }

    private static Deque<Shot> shots(Collection<Path> files) {
        String views = System.getenv(VIEWS_VARIABLE);
        Pattern pattern = Pattern.compile(views == null ? "" : views);
        Deque<Shot> shots = new ArrayDeque<>();
        for (Path file : files) {
            QaRoom room = QaRoom.read(file);
            room.allViews().stream().filter(view -> pattern.matcher(view.name()).find())
                    .forEach(view -> shots.add(new Shot(room, view)));
        }
        RealmforgeQa.LOGGER.info("Room screenshots: {} view(s) of {}", shots.size(), files);
        return shots;
    }

    private static Map<Path, FileTime> written(String wanted) {
        Map<Path, FileTime> times = new LinkedHashMap<>();
        for (Path file : rooms(wanted).values()) {
            try {
                // A build writes only what changed: a moved camera or cut changes the .json alone.
                FileTime time = Files.getLastModifiedTime(file);
                Path views = QaRoom.viewsOf(file);
                FileTime seen = Files.isRegularFile(views) ? Files.getLastModifiedTime(views) : time;
                times.put(file, seen.compareTo(time) > 0 ? seen : time);
            } catch (IOException e) {
                throw new UncheckedIOException(e);
            }
        }
        return times;
    }

    private static long seed() {
        String seed = System.getenv(SEED_VARIABLE);
        return seed == null || seed.isBlank() ? 0 : Long.parseLong(seed.strip());
    }

    private static int watchMinutes() {
        String minutes = System.getenv(WATCH_VARIABLE);
        return minutes == null || minutes.isBlank() ? 0 : Integer.parseInt(minutes.strip());
    }

    /** Whether {@code wanted} names a room, its folder, or its file by any ending of its path. */
    private static boolean matches(String wanted, String name, Path file) {
        Path path = Path.of(wanted.endsWith(".py") ? wanted.substring(0, wanted.length() - 3) + ".nbt" : wanted);
        return wanted.equals(name) || file.endsWith(path) || file.getParent().endsWith(path);
    }

    private void tick(Minecraft minecraft) {
        ticks++;
        switch (stage) {
            case TITLE -> {
                minecraft.getWindow().setWindowed(WINDOW_WIDTH, WINDOW_HEIGHT);
                createWorld(minecraft);
                next(Stage.WORLD);
            }
            case WORLD -> {
                LocalPlayer player = minecraft.player;
                if (player == null || minecraft.level == null) {
                    ticks = 0;
                    return;
                }
                if (ticks == 1) {
                    // A new world opens character creation (C1), which closes once the player has a character.
                    command(player, "qa character create realmforge:human realmforge:mage");
                }
                if (ticks > 20 && minecraft.screen == null) {
                    minecraft.options.hideGui = true;
                    nextShot(minecraft, player);
                }
            }
            case ROOM -> {
                keepStill(minecraft, minecraft.player);
                if (ticks == ROOM_TICKS / 2) {
                    command(minecraft.player, "gamemode spectator");
                }
                if (ticks >= ROOM_TICKS) {
                    view(minecraft, minecraft.player);
                }
            }
            case VIEW -> {
                keepStill(minecraft, minecraft.player);
                minecraft.gui.getChat().clearMessages(false);
                int drawnSections = minecraft.levelRenderer.countRenderedSections();
                // A renderer without the room has nothing to do either, and draws the same number of sections: none.
                boolean there = drawnSections > 0 && hasChunks(minecraft, shot.room());
                idle = there && minecraft.levelRenderer.hasRenderedAllSections() && drawnSections == sections
                        ? idle + 1 : 0;
                sections = drawnSections;
                boolean drawn = ticks >= (firstView ? FIRST_VIEW_TICKS : VIEW_TICKS)
                        && frames >= (firstView ? FIRST_VIEW_FRAMES : VIEW_FRAMES)
                        && idle >= (firstView ? FIRST_IDLE_TICKS : IDLE_TICKS);
                if (drawn || ticks >= VIEW_LIMIT) {
                    if (!there) {
                        missed++;
                        RealmforgeQa.LOGGER.error("Room screenshot {}-{}: the client had not drawn the room after {}"
                                + " ticks, so the picture shows none of it", shot.room().name(), shot.view().name(),
                                ticks);
                    }
                    grab(minecraft);
                    firstView = false;
                    nextShot(minecraft, minecraft.player);
                }
            }
            case LAST -> {
                if (ticks >= WRITE_TICKS) {
                    if (missed > 0) {
                        RealmforgeQa.LOGGER.error("Room screenshots: {} view(s) show no room, take them again", missed);
                    } else {
                        RealmforgeQa.LOGGER.info("Room screenshots: every view is saved");
                    }
                    missed = 0;
                    next(watchMinutes() > 0 ? Stage.WATCH : Stage.DONE);
                    if (stage == Stage.DONE) {
                        minecraft.stop();
                    }
                }
            }
            case WATCH -> {
                if (ticks % WATCH_TICKS != 0) {
                    return;
                }
                Map<Path, FileTime> now = written(wanted);
                List<Path> changed = now.keySet().stream()
                        .filter(file -> !now.get(file).equals(written.get(file))).toList();
                if (!changed.isEmpty()) {
                    written = now;
                    shot = null;
                    shots = shots(changed);
                    nextShot(minecraft, minecraft.player);
                } else if (ticks >= watchMinutes() * 60 * 20) {
                    next(Stage.DONE);
                    minecraft.stop();
                }
            }
            case DONE -> {
            }
        }
    }

    /** Whether every chunk of a shown room has reached the client. */
    private static boolean hasChunks(Minecraft minecraft, QaRoom room) {
        return ChunkPos.rangeClosed(ChunkPos.containing(QaRooms.ORIGIN),
                ChunkPos.containing(QaRooms.ORIGIN.offset(room.size()).offset(-1, -1, -1)))
                .allMatch(chunk -> minecraft.level.getChunkSource().hasChunk(chunk.x(), chunk.z()));
    }

    private void next(Stage next) {
        stage = next;
        ticks = 0;
        frames = 0;
        idle = 0;
    }

    /** Goes on to the next view: at once in the same room, after showing it for a new one or without its ceiling. */
    private void nextShot(Minecraft minecraft, LocalPlayer player) {
        Shot last = shot;
        shot = shots.poll();
        if (shot == null) {
            next(Stage.LAST);
            return;
        }
        if (last != null && last.room() == shot.room() && last.above() == shot.above()) {
            view(minecraft, player);
            return;
        }
        command(player, "qa room show " + shot.room().name() + " seed " + seed() + (shot.above() ? " open" : ""));
        command(player, shot.above() ? "effect give @s minecraft:night_vision infinite 0 true"
                : "effect clear @s minecraft:night_vision");
        firstView = true;
        next(Stage.ROOM);
    }

    private void view(Minecraft minecraft, LocalPlayer player) {
        QaRoom.View view = shot.view();
        minecraft.options.fov().set(view.fov());
        Vec3 look = view.at().subtract(view.eye());
        double flat = Math.hypot(look.x, look.z);
        // Straight up or down has no direction of its own: north is up in the picture.
        yaw = flat < 1.0E-3 ? 180 : (float) Math.toDegrees(Math.atan2(-look.x, look.z));
        pitch = (float) -Math.toDegrees(Math.atan2(look.y, flat));
        Vec3 feet = Vec3.atLowerCornerOf(QaRooms.ORIGIN).add(view.eye()).subtract(0, QaRoom.EYES, 0);
        command(player, String.format(Locale.ROOT, "tp @s %.3f %.3f %.3f", feet.x, feet.y, feet.z));
        next(Stage.VIEW);
    }

    private void grab(Minecraft minecraft) {
        String name = shot.room().name() + "-" + shot.view().name() + ".png";
        Screenshot.grab(minecraft.gameDirectory, name, minecraft.getMainRenderTarget(), 1,
                message -> RealmforgeQa.LOGGER.info("Room screenshot: {}", message.getString()));
    }

    private static void command(LocalPlayer player, String command) {
        player.connection.sendCommand(command);
    }

    private static void createWorld(Minecraft minecraft) {
        String name = "qa-room-shots-" + System.currentTimeMillis();
        LevelSettings settings = new LevelSettings(name, GameType.CREATIVE,
                new LevelSettings.DifficultySettings(Difficulty.PEACEFUL, false, false), true,
                WorldDataConfiguration.DEFAULT);
        minecraft.createWorldOpenFlows().createFreshLevel(name, settings, new WorldOptions(0L, false, false),
                registries -> registries.lookupOrThrow(Registries.WORLD_PRESET)
                        .getOrThrow(WorldPresets.FLAT).value().createWorldDimensions(),
                minecraft.screen);
    }

    /** Holds the camera where the view looks, with no pause on lost focus and a released mouse (as QaPortalShots). */
    private void keepStill(Minecraft minecraft, LocalPlayer player) {
        minecraft.options.pauseOnLostFocus = false;
        if (minecraft.mouseHandler.isMouseGrabbed()) {
            minecraft.mouseHandler.releaseMouse();
        }
        player.setYRot(yaw);
        player.setXRot(pitch);
        player.yRotO = yaw;
        player.xRotO = pitch;
        player.setYHeadRot(yaw);
        player.yHeadRotO = yaw;
    }
}
