package io.github.matejkadlec.realmforge.qa.client.spellshots;

import io.github.matejkadlec.realmforge.qa.RealmforgeQa;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;
import java.util.stream.Stream;
import javax.annotation.Nullable;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.common.NeoForge;

/**
 * Screenshots of spell projectiles, of what forms in a caster's hands and of the arms' cast animations for an agent
 * (RLM-639, RLM-640, RLM-641): with the environment variable {@code REALMFORGE_QA_SPELL_SHOTS} set, the dev client
 * creates a fresh superflat creative world from the title screen and a Human Mage in it (a Human Warrior for his
 * scenes, which come first), builds a wall 8 blocks ahead, and casts each of {@link #SCENES} along the player's look:
 * at a villager 5 blocks ahead, at the wall, Frostbolt and Fireball forming in the player's hands (seen from beside the
 * player, and through their eyes at a field of view of 70 and of 110), an interrupted cast fading, a bolt that kills, a
 * Hewn Chanter's Stoneform, which forms in its hands, and the arms' animations: an instant spell's push (Ice Barrier),
 * the release at the end of a Frostbolt and Arcane Missiles' channel, each from beside the player and through their
 * eyes, and the Warrior's weapon moves with their trails (RLM-444), from ahead of the player too. It saves frames of
 * each scene to {@code run/client/screenshots/<label>-<scene>-t<tick>.png} and quits. Without the HUD, so the models,
 * their materials, the trails and the bursts are in the frame, but for the animations seen through the eyes, where the
 * HUD shows that an instant spell has no cast bar. With {@code REALMFORGE_QA_SPELL_SHOTS_SCENES} set, only the scenes
 * whose names start with it run ({@code animation} for the arms' animations and {@code swing} for the weapon moves,
 * which play at a quarter of the game's speed, so a slow headless client still draws every tick of them). It needs no
 * input, so it also runs in WSL, where mouse look does not work ({@code docs/dev-setup.md}, 3.3).
 */
public final class QaSpellShots {
    static final String ENVIRONMENT_VARIABLE = "REALMFORGE_QA_SPELL_SHOTS";
    /** Names the scenes to run by the start of their names; all of them without it. */
    static final String SCENES_VARIABLE = "REALMFORGE_QA_SPELL_SHOTS_SCENES";

    /** Ticks in the new world before the first scene: chunks, the time of day and the weather settle. */
    private static final int SETTLE_TICKS = 60;
    /** Ticks a scene's setup gets before its cast: a summoned mob arrives on the client. */
    private static final int SETUP_TICKS = 30;
    /** Ticks for the last screenshot to reach the disk (written on Minecraft's I/O pool) before the client quits. */
    private static final int WRITE_TICKS = 40;

    /** How the names of the Warrior's scenes start. */
    private static final String SWING = "swing-";

    /**
     * The character that casts, with the commands that make the player one. The Warrior's scenes come first: a Mage's
     * starting wand locks every shield for minutes ({@code item/TwoHandedGear}).
     */
    private enum Caster {
        WARRIOR("warrior", List.of("qa spell learn realmforge:slam", "qa spell learn realmforge:reckless_strike",
                "qa spell learn realmforge:shield_bash", "qa resource rage autofill true")),
        MAGE("mage", List.of("qa spell learn realmforge:test_twin_frost", "qa spell learn realmforge:test_twin_fire",
                "qa spell learn realmforge:arcane_missiles", "qa spell learn realmforge:frostbolt",
                "qa spell learn realmforge:fireball", "qa spell learn realmforge:ice_barrier",
                "qa spell resource mana 1000"));

        /** Create the character, in a world whose player has none. */
        private final List<String> create;
        /** Raise its level and teach it its scenes' spells. */
        private final List<String> teach;

        Caster(String characterClass, List<String> spells) {
            create = List.of("qa character create realmforge:human realmforge:" + characterClass, "clear");
            teach = Stream.concat(Stream.of("qa level 18"), spells.stream()).toList();
        }
    }

    /** The armor stands the still cameras look through: one per {@link View} but the player's own. */
    private static final int STILL_CAMERAS = 3;

    /** Where a scene is seen from. */
    private enum View {
        /** A still camera 4 blocks beside the flight, looking across it. */
        FLIGHT,
        /** A still camera 2 blocks from the player, looking at their hands. */
        HANDS,
        /** A still camera 3 blocks ahead of the player and above them, looking down at them: a swing's whole arc. */
        FRONT,
        /** Through the player's eyes. */
        EYES
    }

    /**
     * One cast and its frames.
     *
     * @param name the scene's part of the file names
     * @param setup commands that prepare it, run {@link #SETUP_TICKS} before the cast
     * @param cast the command that casts
     * @param frames how many ticks after the cast frames are saved
     * @param every a frame every this many ticks
     * @param view where it is seen from
     * @param fov the field of view, in degrees
     * @param cancelAt the tick after the cast at which the cast is cancelled, or 0 for a cast that runs out
     * @param hud whether the HUD shows: the spell bar and, during a cast, the cast bar
     */
    private record Scene(String name, List<String> setup, String cast, int frames, int every, View view, int fov,
            int cancelAt, boolean hud) {
        Scene(String name, List<String> setup, String cast, int frames, boolean firstPerson) {
            this(name, setup, cast, frames, 1, firstPerson ? View.EYES : View.FLIGHT, 70, 0);
        }

        Scene(String name, List<String> setup, String cast, int frames, int every, View view, int fov, int cancelAt) {
            this(name, setup, cast, frames, every, view, fov, cancelAt, false);
        }

        /**
         * A scene of the arms' animation (RLM-641): from the camera on the hands, or through the eyes with the HUD.
         * The game runs at a quarter of its speed for it ({@link #SLOW}): a headless client draws only a few frames a
         * second, fewer than the ticks of a half-second animation, so at full speed most of its frames would repeat.
         */
        static Scene animation(String name, String cast, int frames, int every, boolean eyes) {
            return new Scene("animation-" + name + (eyes ? "-eyes" : "-hands"), List.of(NO_MOBS, SLOW), cast, frames,
                    every, eyes ? View.EYES : View.HANDS, 70, 0, eyes);
        }

        /**
         * A scene of a Warrior spell's weapon move and its trail (RLM-444), slowed down as the arms' animations are:
         * the Human Warrior with {@code main} and {@code off} in hand.
         */
        static Scene swing(String name, String spell, String main, String off, View view) {
            return new Scene(SWING + name + "-" + view.name().toLowerCase(Locale.ROOT),
                    List.of(NO_MOBS, SLOW, "item replace entity @s weapon.mainhand with " + main,
                            "item replace entity @s weapon.offhand with " + off),
                    "qa spell cast realmforge:" + spell, 13, 1, view, 70, 0);
        }

        /** Who casts in it. */
        Caster caster() {
            return name.startsWith(SWING) ? Caster.WARRIOR : Caster.MAGE;
        }
    }

    private static final String VILLAGER = "summon minecraft:villager ~ ~ ~5 {NoAI:1b,Silent:1b,Rotation:[180.0f,0.0f]}";
    /** Out of the frame, without the puff a killed mob leaves behind for a scene after it. */
    private static final String NO_MOBS =
            "tp @e[type=!minecraft:player,type=!minecraft:armor_stand,distance=..24] ~ ~ ~-200";
    private static final String FROSTBOLT = "qa spell cast realmforge:frostbolt";
    private static final String FIREBALL = "qa spell cast realmforge:fireball";
    private static final String ICE_BARRIER = "qa spell cast realmforge:ice_barrier";
    /** A quarter of the game's speed, for the scenes of the arms' animations, and its normal speed again. */
    private static final String SLOW = "tick rate 5";
    private static final String FULL_SPEED = "tick rate 20";
    private static final String SWORD = "minecraft:iron_sword";
    private static final String KATANA = "realmforge:iron_katana";
    private static final String AXE = "minecraft:iron_axe";
    private static final String SHIELD = "minecraft:shield";
    private static final String NOTHING = "minecraft:air";
    private static final String CHANTER =
            "summon realmforge:hewn_chanter ~2 ~ ~3 {NoAI:1b,Silent:1b,Rotation:[0.0f,0.0f]}";

    private static final List<Scene> SCENES = List.of(
            // The Warrior's weapon moves and their trails (RLM-444), 10 ticks each: Slam from left to right, with a
            // two-handed weapon too, Reckless Strike's stab, Shield Bash with the shield in either hand.
            Scene.swing("slam", "slam", SWORD, NOTHING, View.HANDS),
            Scene.swing("slam", "slam", SWORD, NOTHING, View.FRONT),
            Scene.swing("slam", "slam", SWORD, NOTHING, View.EYES),
            Scene.swing("slam-two-handed", "slam", KATANA, NOTHING, View.HANDS),
            Scene.swing("slam-two-handed", "slam", KATANA, NOTHING, View.FRONT),
            Scene.swing("slam-two-handed", "slam", KATANA, NOTHING, View.EYES),
            Scene.swing("stab", "reckless_strike", SWORD, SHIELD, View.HANDS),
            Scene.swing("stab", "reckless_strike", SWORD, SHIELD, View.FRONT),
            Scene.swing("stab", "reckless_strike", SWORD, SHIELD, View.EYES),
            Scene.swing("stab-axe", "reckless_strike", AXE, NOTHING, View.EYES),
            Scene.swing("bash", "shield_bash", SWORD, SHIELD, View.HANDS),
            Scene.swing("bash", "shield_bash", SWORD, SHIELD, View.FRONT),
            Scene.swing("bash", "shield_bash", SWORD, SHIELD, View.EYES),
            Scene.swing("bash-main-hand", "shield_bash", SHIELD, NOTHING, View.FRONT),
            Scene.swing("bash-main-hand", "shield_bash", SHIELD, NOTHING, View.EYES),
            new Scene("frost-creature", List.of(NO_MOBS, VILLAGER), "qa spell cast realmforge:test_twin_frost", 16,
                    false),
            new Scene("fire-creature", List.of(), "qa spell cast realmforge:test_twin_fire", 16, false),
            new Scene("frost-wall", List.of(NO_MOBS), "qa spell cast realmforge:test_twin_frost", 18, false),
            new Scene("fire-wall", List.of(NO_MOBS), "qa spell cast realmforge:test_twin_fire", 18, false),
            new Scene("arcane-wall", List.of(NO_MOBS), "qa spell cast realmforge:arcane_missiles", 40, false),
            new Scene("frost-first-person", List.of(NO_MOBS), "qa spell cast realmforge:test_twin_frost", 14, true),
            // Forming (RLM-640): a 1.5 s cast grows cube by cube in the hands, then leaves them.
            new Scene("forming-frost-hands", List.of(NO_MOBS), FROSTBOLT, 40, 2, View.HANDS, 70, 0),
            new Scene("forming-fire-hands", List.of(NO_MOBS), FIREBALL, 40, 2, View.HANDS, 70, 0),
            new Scene("forming-frost-eyes-fov70", List.of(NO_MOBS), FROSTBOLT, 36, 2, View.EYES, 70, 0),
            new Scene("forming-frost-eyes-fov110", List.of(NO_MOBS), FROSTBOLT, 36, 2, View.EYES, 110, 0),
            new Scene("forming-frost-flight", List.of(NO_MOBS), FROSTBOLT, 44, 2, View.FLIGHT, 70, 0),
            // The fire ball is wider than the ice chunk (RLM-441): how much of the caster's own view it takes, and
            // its flight.
            new Scene("forming-fire-eyes-fov70", List.of(NO_MOBS), FIREBALL, 36, 2, View.EYES, 70, 0),
            new Scene("forming-fire-eyes-fov110", List.of(NO_MOBS), FIREBALL, 36, 2, View.EYES, 110, 0),
            new Scene("forming-fire-flight", List.of(NO_MOBS), FIREBALL, 44, 2, View.FLIGHT, 70, 0),
            new Scene("forming-interrupted", List.of(NO_MOBS), FROSTBOLT, 30, 1, View.HANDS, 70, 18),
            new Scene("forming-interrupted-eyes", List.of(NO_MOBS), FROSTBOLT, 30, 1, View.EYES, 70, 18),
            new Scene("arcane-hands", List.of(NO_MOBS), "qa spell cast realmforge:arcane_missiles", 34, 2, View.HANDS,
                    70, 0),
            new Scene("frost-kill", List.of(NO_MOBS, VILLAGER.replace("NoAI:1b", "NoAI:1b,Health:1.0f")), FROSTBOLT,
                    44, 1, View.FLIGHT, 70, 0),
            new Scene("stone-forming", List.of(NO_MOBS, CHANTER, VILLAGER.replace("~ ~ ~5", "~2 ~ ~7")),
                    "execute as @e[type=realmforge:hewn_chanter,limit=1] run qa spell cast realmforge:stoneform "
                            + "@e[type=minecraft:villager,limit=1,sort=nearest]", 44, false),
            // Status effects (RLM-754): the stone a petrified mob and player are drawn in, and a silenced player's bar.
            new Scene("status-petrified-mob", List.of(NO_MOBS, VILLAGER),
                    "effect give @e[type=minecraft:villager,distance=..16] realmforge:petrified 10", 20, 10, View.FLIGHT,
                    40, 0),
            new Scene("status-petrified-player", List.of(NO_MOBS), "effect give @s realmforge:petrified 3", 20, 10,
                    View.HANDS, 90, 0),
            new Scene("status-silenced-before", List.of(NO_MOBS), "effect clear @s", 20, 10, View.EYES, 70, 0, true),
            new Scene("status-silenced", List.of(NO_MOBS), "effect give @s realmforge:silenced 10", 20, 10, View.EYES,
                    70, 0, true),
            // The arms' animations (RLM-641). An instant spell's push: 10 ticks, with no cast bar.
            Scene.animation("instant", ICE_BARRIER, 16, 1, false),
            Scene.animation("instant", ICE_BARRIER, 16, 1, true),
            // The release: Frostbolt's 30-tick cast completes, and the hands push as the bolt leaves.
            Scene.animation("release", FROSTBOLT, 42, 1, false),
            Scene.animation("release", FROSTBOLT, 42, 1, true),
            // A channel's held pose: Arcane Missiles' 1.5 s.
            Scene.animation("channel", "qa spell cast realmforge:arcane_missiles", 40, 2, false),
            Scene.animation("channel", "qa spell cast realmforge:arcane_missiles", 40, 2, true));

    private enum Stage { TITLE, WORLD, SCENES, DONE }

    private final String prefix;
    private final List<Scene> scenes;
    private Stage stage = Stage.TITLE;
    private int ticksInWorld;
    /** Who the player is, null before the first character. */
    @Nullable
    private Caster caster;
    private int scene;
    private int sceneTicks;

    private QaSpellShots(String prefix, String only) {
        this.prefix = prefix;
        this.scenes = SCENES.stream().filter(scene -> scene.name().startsWith(only)).toList();
    }

    /** Starts the run when the environment variable is set; a normal dev client is unaffected. */
    public static void registerIfRequested() {
        String prefix = System.getenv(ENVIRONMENT_VARIABLE);
        if (prefix == null || prefix.isBlank()) {
            return;
        }
        String only = System.getenv(SCENES_VARIABLE);
        QaSpellShots run = new QaSpellShots(prefix.strip(), only == null ? "" : only.strip());
        if (run.scenes.isEmpty()) {
            RealmforgeQa.LOGGER.warn("Spell screenshots: no scene's name starts with {}", only);
            return;
        }
        NeoForge.EVENT_BUS.addListener(ClientTickEvent.Post.class, event -> run.tick(Minecraft.getInstance()));
        RealmforgeQa.LOGGER.info("Spell screenshots requested ({}, {} scenes): the client will create a world and quit",
                prefix, run.scenes.size());
    }

    private void tick(Minecraft minecraft) {
        switch (stage) {
            case TITLE -> {
                if (minecraft.screen instanceof TitleScreen) {
                    createWorld(minecraft);
                    stage = Stage.WORLD;
                }
            }
            case WORLD -> {
                LocalPlayer player = minecraft.player;
                if (player == null || minecraft.level == null) {
                    return;
                }
                if (caster == null) {
                    // A new world opens character creation (C1), which closes once the player has a character.
                    caster = scenes.getFirst().caster();
                    caster.create.forEach(player.connection::sendCommand);
                }
                if (minecraft.screen != null) {
                    return;
                }
                ticksInWorld++;
                keepStill(minecraft, player);
                if (ticksInWorld == 1) {
                    for (String command : List.of("gamerule advance_time false", "gamerule advance_weather false",
                            "time set noon", "weather clear", "fill ~-4 ~ ~8 ~6 ~5 ~8 minecraft:stone",
                            // The camera beside the flight: 4 blocks to the player's right, looking back across it.
                            "summon minecraft:armor_stand ~-4 ~ ~4.5 {Invisible:1b,NoGravity:1b,"
                                    + "Rotation:[-90.0f,0.0f]}",
                            // The camera on the hands: 2 blocks to the player's right and a little ahead, looking
                            // back at them.
                            "summon minecraft:armor_stand ~-2 ~ ~1.6 {Invisible:1b,NoGravity:1b,"
                                    + "Rotation:[-120.0f,8.0f]}",
                            // The camera ahead of the player: 3 blocks away and 1.4 above the eyes. It stands in the
                            // line of fire, so it is a marker, which no projectile hits and whose eyes are at its feet.
                            "summon minecraft:armor_stand ~ ~2.98 ~3 {Invisible:1b,NoGravity:1b,Marker:1b,"
                                    + "Rotation:[180.0f,28.0f]}")) {
                        player.connection.sendCommand(command);
                    }
                    caster.teach.forEach(player.connection::sendCommand);
                } else if (ticksInWorld == SETTLE_TICKS) {
                    stage = Stage.SCENES;
                }
            }
            case SCENES -> {
                LocalPlayer player = minecraft.player;
                if (player == null) {
                    return;
                }
                keepStill(minecraft, player);
                Scene current = scenes.get(scene);
                // Without the HUD, but where a scene asks for it: the spell bar would cover the flight. With it, the
                // commands' own chat lines go, or they would cover the hands.
                minecraft.options.hideGui = !current.hud();
                if (current.hud()) {
                    minecraft.gui.getChat().clearMessages(false);
                }
                sceneTicks++;
                if (sceneTicks == 1) {
                    if (caster != current.caster()) {
                        caster = current.caster();
                        player.connection.sendCommand("qa character reset");
                        player.connection.sendCommand(FULL_SPEED);
                        caster.create.forEach(player.connection::sendCommand);
                        caster.teach.forEach(player.connection::sendCommand);
                    }
                    current.setup().forEach(player.connection::sendCommand);
                    player.connection.sendCommand("qa spell reset");
                    player.connection.sendCommand("qa spell resource mana 1000");
                    minecraft.options.fov().set(current.fov());
                    minecraft.options.setCameraType(CameraType.FIRST_PERSON);
                    minecraft.setCameraEntity(current.view() == View.EYES ? player : camera(player, current.view()));
                } else if (sceneTicks == SETUP_TICKS) {
                    player.connection.sendCommand(current.cast());
                } else if (sceneTicks > SETUP_TICKS && sceneTicks <= SETUP_TICKS + current.frames()) {
                    int tick = sceneTicks - SETUP_TICKS;
                    if (tick == current.cancelAt()) {
                        player.connection.sendCommand("qa spell cancel");
                    }
                    if (tick % current.every() == 0) {
                        String name = String.format("%s-%s-t%02d.png", prefix, current.name(), tick);
                        Screenshot.grab(minecraft.gameDirectory, name, minecraft.getMainRenderTarget(), 1,
                                message -> RealmforgeQa.LOGGER.info("Spell screenshot: {}", message.getString()));
                    }
                } else if (sceneTicks > SETUP_TICKS + current.frames() + 10) {
                    sceneTicks = 0;
                    scene++;
                    if (scene == scenes.size()) {
                        stage = Stage.DONE;
                        ticksInWorld = 0;
                    }
                }
            }
            case DONE -> {
                if (++ticksInWorld == WRITE_TICKS) {
                    minecraft.stop();
                }
            }
        }
    }

    /**
     * The armor stand the still camera of {@code view} looks through, from the nearest to the player to the farthest:
     * on the hands, ahead of the player, beside the flight; the player while they have not arrived.
     */
    private static Entity camera(LocalPlayer player, View view) {
        List<ArmorStand> stands = player.level().getEntitiesOfClass(ArmorStand.class,
                player.getBoundingBox().inflate(8.0));
        if (stands.size() != STILL_CAMERAS) {
            RealmforgeQa.LOGGER.warn("Spell screenshots: {} armor stands for the {} still cameras", stands.size(),
                    STILL_CAMERAS);
            return player;
        }
        stands.sort(Comparator.comparingDouble(player::distanceToSqr));
        return stands.get(switch (view) {
            case HANDS -> 0;
            case FRONT -> 1;
            default -> 2;
        });
    }

    private static void createWorld(Minecraft minecraft) {
        String name = "qa-spell-shots-" + System.currentTimeMillis();
        LevelSettings settings = new LevelSettings(name, GameType.CREATIVE,
                new LevelSettings.DifficultySettings(Difficulty.PEACEFUL, false, false), true,
                WorldDataConfiguration.DEFAULT);
        // createFreshLevel loads the world without the experimental-settings confirmation that the create-world
        // screen shows for our data pack dimensions, so no click is needed.
        minecraft.createWorldOpenFlows().createFreshLevel(name, settings, new WorldOptions(0L, false, false),
                registries -> registries.lookupOrThrow(Registries.WORLD_PRESET)
                        .getOrThrow(WorldPresets.FLAT).value().createWorldDimensions(),
                minecraft.screen);
    }

    /**
     * Holds the player looking level to the south with nothing in the way: no pause on lost focus, no screen, and a
     * released mouse, so WSLg's broken pointer lock cannot turn the camera.
     */
    private static void keepStill(Minecraft minecraft, LocalPlayer player) {
        minecraft.options.pauseOnLostFocus = false;
        if (minecraft.mouseHandler.isMouseGrabbed()) {
            minecraft.mouseHandler.releaseMouse();
        }
        player.setYRot(0);
        player.setXRot(0);
        player.yRotO = 0;
        player.xRotO = 0;
        player.setYHeadRot(0);
        player.yHeadRotO = 0;
        player.setYBodyRot(0);
        player.yBodyRotO = 0;
    }
}
