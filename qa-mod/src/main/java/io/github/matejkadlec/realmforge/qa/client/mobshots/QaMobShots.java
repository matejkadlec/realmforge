package io.github.matejkadlec.realmforge.qa.client.mobshots;

import com.geckolib.animation.AnimationController;
import com.geckolib.animation.RawAnimation;
import io.github.matejkadlec.realmforge.generated.GeneratedMobs;
import io.github.matejkadlec.realmforge.generated.GeneratedSpells;
import io.github.matejkadlec.realmforge.mob.custom.CustomMob;
import io.github.matejkadlec.realmforge.mob.custom.CustomMobSpec;
import io.github.matejkadlec.realmforge.mob.custom.SlimeMob;
import io.github.matejkadlec.realmforge.qa.RealmforgeQa;
import io.github.matejkadlec.realmforge.spell.Spell;
import io.github.matejkadlec.realmforge.spell.SpellAim;
import io.github.matejkadlec.realmforge.spell.SpellCaster;
import io.github.matejkadlec.realmforge.spell.Spells;
import io.github.matejkadlec.realmforge.spell.Summons;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.function.Consumer;
import javax.annotation.Nullable;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.server.IntegratedServer;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.common.NeoForge;

/**
 * Screenshots of the custom mobs' models and textures for an agent (RLM-743): with the environment variable {@code
 * REALMFORGE_QA_MOB_SHOTS} set, the dev client creates a fresh superflat creative world from the title screen and puts
 * every custom mob in front of the player's eyes in turn, each of its variants, and saves it to {@code
 * run/client/screenshots/<label>-mob-<mob>[-<variant>]-<view>.png}: standing from the front, from both sides, half
 * turned and from the back, then (the first variant alone, as the others share its model) walking past, swinging its
 * arms for a hit, and casting the spells of {@link #SPELLS} with what forms in its hands; a quadruped (RLM-933) biting,
 * then from its side crouching for a leap and curling up for a roll, each with the lunge after it, and curled up
 * ({@code misc.curled}), and one that lurks (RLM-934) waking up. Then it quits. The poses play
 * at a quarter of the game's speed, so a slow headless client still draws them. {@code REALMFORGE_QA_MOB_SHOTS_MOBS}, a
 * regular expression, takes only the mobs whose ids match. The scene {@code glow} is the Illusioner with Glowing
 * (RLM-1008), in the open and behind a wall, and a glowing slime. The last scene, {@code decoys}, is the test titan among its
 * mirror images (RLM-822), with the HUD, so Neat's cards and Jade's tooltip show whether anything tells them apart; run
 * it with the whole pack. It needs no input ({@code docs/dev-setup.md}, 3.3).
 */
public final class QaMobShots {
    static final String ENVIRONMENT_VARIABLE = "REALMFORGE_QA_MOB_SHOTS";
    static final String MOBS_VARIABLE = "REALMFORGE_QA_MOB_SHOTS_MOBS";

    /** Ticks in the new world before the first mob: chunks, the time of day and the weather settle. */
    private static final int SETTLE_TICKS = 60;
    /** Ticks a mob gets to arrive on the client, or to turn, before it is shot. */
    private static final int TURN_TICKS = 12;
    /** Ticks for the last screenshot to reach the disk before the client quits. */
    private static final int WRITE_TICKS = 40;
    /** The scene of a boss among its decoys, as {@link #MOBS_VARIABLE} names it. */
    private static final String DECOYS = "decoys";
    /** The scene of a glowing mob. */
    private static final String GLOW = "glow";
    private static final int FIELD_OF_VIEW = 70;
    /** How the mob turns to the camera, which looks south: its yaw by the view's name. */
    private static final List<Map.Entry<String, Float>> VIEWS = List.of(Map.entry("front", 180F),
            Map.entry("half", 225F), Map.entry("left", 90F), Map.entry("right", 270F), Map.entry("back", 0F));
    private static final float HALF = 225F;
    private static final float EAST = 270F;
    /** How far away a quadruped stands, in blocks: it is longer than it is tall. */
    private static final double QUADRUPED_DISTANCE = 4;
    private static final RawAnimation CURLED = RawAnimation.begin().thenLoop("misc.curled");
    /** The spells a mob is shot casting, by its id. */
    private static final Map<String, List<String>> SPELLS = Map.of("hewn_chanter", List.of("stoneform"), "hewn_hound",
            List.of("hound_pounce"), "boulder_lurker", List.of("lurker_roll"), "astone", List.of("astone_boulder", "astone_quake"), "illusioner",
            List.of("illusioner_bolt", "illusioner_silence", "illusioner_mirror_images"));
    /** For the spells to aim at; it survives them all. */
    private static final String TARGET = "summon minecraft:villager ~9 ~ ~-1 {NoAI:1b,Silent:1b,Health:1000.0f,"
            + "attributes:[{id:\"minecraft:max_health\",base:1000.0}]}";
    /** Where the target stands from the caster: the way the half-turned mob faces, within 8 blocks, out of the view. */
    private static final String TARGET_SPOT = "~6 ~ ~-3";

    /** One tick of the plan: what happens at it. */
    private record Step(int tick, Runnable action) {
    }

    private enum Stage { TITLE, WORLD, SHOOTING, DONE }

    private final String prefix;
    private final String only;
    private final List<Step> steps = new ArrayList<>();
    private Stage stage = Stage.TITLE;
    private boolean characterCreated;
    private int ticks;
    /** How far down the camera looks, in degrees: at a slime, which is low. */
    private float pitch;
    /** The server's mob that is being shot; only its thread touches it. */
    private volatile @Nullable Mob shown;

    private QaMobShots(String prefix, String only) {
        this.prefix = prefix;
        this.only = only;
    }

    /** Starts the run when the environment variable is set; a normal dev client is unaffected. */
    public static void registerIfRequested() {
        String prefix = System.getenv(ENVIRONMENT_VARIABLE);
        if (prefix == null || prefix.isBlank()) {
            return;
        }
        String only = System.getenv(MOBS_VARIABLE);
        QaMobShots run = new QaMobShots(prefix.strip(), only == null || only.isBlank() ? ".*" : only.strip());
        NeoForge.EVENT_BUS.addListener(ClientTickEvent.Post.class, event -> run.tick(Minecraft.getInstance()));
        RealmforgeQa.LOGGER.info("Mob screenshots requested ({}): the client will create a world and quit", prefix);
    }

    private void tick(Minecraft minecraft) {
        LocalPlayer player = minecraft.player;
        switch (stage) {
            case TITLE -> {
                if (minecraft.screen instanceof TitleScreen) {
                    createWorld(minecraft);
                    stage = Stage.WORLD;
                }
            }
            case WORLD -> {
                if (player == null || minecraft.level == null) {
                    return;
                }
                if (!characterCreated) {
                    // A new world opens character creation (C1), which closes once the player has a character.
                    player.connection.sendCommand("qa character create realmforge:human realmforge:mage");
                    player.connection.sendCommand("clear");
                    characterCreated = true;
                }
                if (minecraft.screen != null) {
                    return;
                }
                keepStill(minecraft, player);
                ticks++;
                if (ticks == 1) {
                    for (String command : List.of("gamerule advance_time false", "gamerule advance_weather false",
                            "gamerule spawn_mobs false", "time set noon", "weather clear", TARGET)) {
                        player.connection.sendCommand(command);
                    }
                } else if (ticks == SETTLE_TICKS) {
                    plan(minecraft);
                    ticks = 0;
                    stage = Stage.SHOOTING;
                }
            }
            case SHOOTING -> {
                if (player == null) {
                    return;
                }
                keepStill(minecraft, player);
                ticks++;
                steps.stream().filter(step -> step.tick() == ticks).forEach(step -> step.action().run());
                if (steps.isEmpty() || ticks == steps.getLast().tick() + WRITE_TICKS) {
                    stage = Stage.DONE;
                    minecraft.stop();
                }
            }
            case DONE -> {
            }
        }
    }

    private void plan(Minecraft minecraft) {
        minecraft.options.fov().set(FIELD_OF_VIEW);
        minecraft.options.hideGui = true;
        minecraft.options.setCameraType(CameraType.FIRST_PERSON);
        int tick = 1;
        for (var holder : GeneratedMobs.ALL) {
            EntityType<? extends CustomMob> type = holder.get();
            String id = BuiltInRegistries.ENTITY_TYPE.getKey(type).getPath();
            if (!id.matches(only)) {
                continue;
            }
            // Far enough for the whole mob: the view is 1.4 times as tall as the distance. The poses raise the arms.
            boolean quadruped = quadruped(minecraft, type);
            double distance = quadruped ? QUADRUPED_DISTANCE : type.getHeight() * 1.5;
            List<String> variants = variants(minecraft, type);
            for (String variant : variants) {
                String name = variant.isEmpty() ? id : id + "-" + variant;
                steps.add(new Step(tick, () -> show(minecraft, type, variant, 0, distance)));
                for (Map.Entry<String, Float> view : VIEWS) {
                    steps.add(new Step(tick + 1, () -> turnShown(minecraft, view.getValue())));
                    tick += TURN_TICKS;
                    steps.add(new Step(tick, () -> shoot(minecraft, name + "-" + view.getKey())));
                }
                tick += 2;
            }
            tick = poses(minecraft, type, id, variants.getFirst(), quadruped ? QUADRUPED_DISTANCE + 1
                    : type.getHeight() * 2, tick);
            if (quadruped) {
                tick = lunge(minecraft, type, id, "crouch", GeneratedSpells.TEST_LUNGE_LEAP, 24, tick);
                tick = lunge(minecraft, type, id, "curl", GeneratedSpells.TEST_ROLL, 36, tick);
                tick = curled(minecraft, type, id, tick);
                if (lurks(minecraft, type)) {
                    tick = waking(minecraft, type, id, tick);
                }
            }
        }
        for (var holder : GeneratedMobs.SLIMES) {
            if (holder.getId().getPath().matches(only)) {
                tick = slime(minecraft, holder.get(), holder.getId().getPath(), tick);
            }
        }
        if (GLOW.matches(only)) {
            tick = glow(minecraft, tick);
        }
        if (DECOYS.matches(only)) {
            decoys(minecraft, tick);
        }
    }

    /** The Illusioner glowing in the open, then behind a stone wall, then a glowing slime; returns the tick after it. */
    private int glow(Minecraft minecraft, int tick) {
        steps.add(new Step(tick, () -> show(minecraft, GeneratedMobs.ILLUSIONER.get(), "", 0, 4)));
        steps.add(new Step(tick + 1, () -> {
            turnShown(minecraft, HALF);
            server(minecraft, QaMobShots::light);
        }));
        tick += TURN_TICKS;
        steps.add(new Step(tick, () -> shoot(minecraft, GLOW + "-open")));
        String wall = "execute as @e[type=realmforge:illusioner,limit=1,sort=nearest] at @s run fill ~-2 ~ ~-1 ~2 ~1 ~-1 ";
        steps.add(new Step(tick + 1, () -> minecraft.player.connection.sendCommand(wall + "stone")));
        tick += 2 * TURN_TICKS;
        steps.add(new Step(tick, () -> shoot(minecraft, GLOW + "-behind-a-wall")));
        steps.add(new Step(tick + 1, () -> minecraft.player.connection.sendCommand(wall + "air")));
        tick += TURN_TICKS;
        steps.add(new Step(tick, () -> show(minecraft, GeneratedMobs.RUBBLE_SLIME.get(), slime -> slime.setSize(2, true),
                0, 4)));
        steps.add(new Step(tick + 1, () -> server(minecraft, QaMobShots::light)));
        tick += TURN_TICKS;
        steps.add(new Step(tick, () -> shoot(minecraft, GLOW + "-slime")));
        return tick + 2;
    }

    private static void light(Mob mob) {
        mob.addEffect(new MobEffectInstance(MobEffects.GLOWING, 1200));
    }

    /**
     * The test titan, at two thirds of its health, between its two decoys; then one of them in the middle in its place,
     * under the crosshair as the titan was; then that one, just hit by the player. Near enough for Jade's tooltip.
     */
    private void decoys(Minecraft minecraft, int tick) {
        double distance = 5;
        steps.add(new Step(tick, () -> {
            minecraft.getWindow().setWindowed(1280, 720);
            minecraft.options.guiScale().set(2);
            minecraft.resizeGui();
            minecraft.options.hideGui = false;
            minecraft.player.connection.sendCommand("tick rate 5");
            show(minecraft, GeneratedMobs.TEST_TITAN.get(), "", 0, distance);
            // It takes its home, which its decoys keep to, only with its AI on.
            server(minecraft, mob -> mob.setNoAi(false));
        }));
        tick += 20;
        steps.add(new Step(tick, () -> server(minecraft, mob -> {
            SpellCaster.cast(mob, Spells.get(mob.registryAccess(), GeneratedSpells.TEST_TITAN_DECOY).orElseThrow(), 1,
                    SpellAim.NONE);
            mob.setNoAi(true);
            mob.setHealth(mob.getMaxHealth() * 2 / 3);
            List<Mob> decoys = Summons.of(mob);
            decoys.forEach(decoy -> decoy.setNoAi(true));
            line(List.of(decoys.getFirst(), mob, decoys.getLast()), mob.position());
        })));
        tick += 2 * TURN_TICKS;
        steps.add(new Step(tick - TURN_TICKS, () -> minecraft.gui.getChat().clearMessages(false)));
        steps.add(new Step(tick, () -> shoot(minecraft, DECOYS + "-titan-in-the-middle")));
        steps.add(new Step(tick + 1, () -> server(minecraft, mob -> {
            List<Mob> decoys = Summons.of(mob);
            // The titan goes to the left, so the middle is where it stands now.
            line(List.of(mob, decoys.getFirst(), decoys.getLast()), mob.position());
        })));
        tick += 2 * TURN_TICKS;
        steps.add(new Step(tick, () -> shoot(minecraft, DECOYS + "-decoy-in-the-middle")));
        steps.add(new Step(tick + 1, () -> server(minecraft, mob -> minecraft.getSingleplayerServer().getPlayerList()
                .getPlayers().getFirst().attack(Summons.of(mob).getFirst()))));
        frames(minecraft, DECOYS + "-burst", tick + 1, 3, 18);
    }

    /** Stands {@code mobs} side by side, 3.5 blocks apart round {@code middle}, facing the camera. */
    private static void line(List<Mob> mobs, Vec3 middle) {
        for (int place = 0; place < mobs.size(); place++) {
            Mob mob = mobs.get(place);
            mob.snapTo(middle.x + 3.5 * (place - 1), middle.y, middle.z, 180F, 0F);
            turn(mob, 180F);
        }
    }

    /** The mob walking past, swinging and casting, from {@code tick} on; returns the first tick after it. */
    private int poses(Minecraft minecraft, EntityType<? extends CustomMob> type, String id, String variant,
            double distance, int tick) {
        steps.add(new Step(tick, () -> {
            minecraft.player.connection.sendCommand("tick rate 5");
            show(minecraft, type, variant, -2, distance);
            // It has to stand on the ground before it finds a way, and nothing of its own may turn it off that way.
            server(minecraft, mob -> {
                mob.setNoAi(false);
                mob.goalSelector.removeAllGoals(goal -> true);
            });
        }));
        tick += TURN_TICKS;
        steps.add(new Step(tick, () -> server(minecraft,
                mob -> mob.getNavigation().moveTo(mob.getX() + 6, mob.getY(), mob.getZ(), 1.0))));
        tick = frames(minecraft, id + "-walk", tick, 6, 24);
        steps.add(new Step(tick, () -> show(minecraft, type, variant, 0, distance)));
        steps.add(new Step(tick + 1, () -> turnShown(minecraft, HALF)));
        tick += TURN_TICKS;
        steps.add(new Step(tick, () -> server(minecraft, mob -> mob.swing(InteractionHand.MAIN_HAND, true))));
        tick = frames(minecraft, id + "-swing", tick, 3, 18);
        for (String spell : SPELLS.getOrDefault(id, List.of())) {
            String caster = "execute as @e[type=realmforge:" + id + ",limit=1,sort=nearest] at @s run ";
            String target = " @e[type=minecraft:villager,limit=1,sort=nearest]";
            steps.add(new Step(tick, () -> {
                minecraft.player.connection.sendCommand(caster + "tp" + target + " " + TARGET_SPOT);
                minecraft.player.connection.sendCommand(caster + "qa spell cast realmforge:" + spell + target);
            }));
            tick = frames(minecraft, id + "-" + spell, tick, 6, 48) + 20;
        }
        steps.add(new Step(tick, () -> minecraft.player.connection.sendCommand("tick rate 20")));
        return tick + 1;
    }

    /** A quadruped from its side casting {@code spell} at a spot 5 blocks ahead, then lunging there. */
    private int lunge(Minecraft minecraft, EntityType<? extends CustomMob> type, String id, String name,
            ResourceKey<Spell> spell, int length, int tick) {
        steps.add(new Step(tick, () -> {
            minecraft.player.connection.sendCommand("tick rate 5");
            show(minecraft, type, "", -3, QUADRUPED_DISTANCE + 2);
            // As it walks: its lunge needs its AI, and nothing of its own may turn it.
            server(minecraft, mob -> {
                mob.setNoAi(false);
                mob.goalSelector.removeAllGoals(goal -> true);
                mob.targetSelector.removeAllGoals(goal -> true);
            });
        }));
        steps.add(new Step(tick + 1, () -> turnShown(minecraft, EAST)));
        tick += TURN_TICKS;
        steps.add(new Step(tick, () -> server(minecraft, mob -> SpellCaster.cast(mob,
                Spells.get(mob.registryAccess(), spell).orElseThrow(), 1, SpellAim.at(mob.position().add(5, 0, 0))))));
        tick = frames(minecraft, id + "-" + name, tick, 2, length);
        steps.add(new Step(tick, () -> minecraft.player.connection.sendCommand("tick rate 20")));
        return tick + 1;
    }

    /** A lurker asleep from the moment it is there ({@code -asleep}), then waking ({@code -wake-t<tick>}). */
    private int waking(Minecraft minecraft, EntityType<? extends CustomMob> type, String id, int tick) {
        steps.add(new Step(tick, () -> {
            show(minecraft, type, mob -> {
            }, 0, QUADRUPED_DISTANCE);
            minecraft.player.connection.sendCommand("tick rate 5");
        }));
        steps.add(new Step(tick + 1, () -> server(minecraft, mob -> {
            turn(mob, HALF);
            mob.setNoAi(false);
        })));
        // As soon as the client has it: it lies curled up already, and does not curl up before the player's eyes.
        steps.add(new Step(tick + 4, () -> shoot(minecraft, id + "-asleep")));
        tick += TURN_TICKS;
        steps.add(new Step(tick, () -> server(minecraft, mob -> ((CustomMob) mob).wakeUp())));
        tick = frames(minecraft, id + "-wake", tick, 2, 30);
        steps.add(new Step(tick, () -> minecraft.player.connection.sendCommand("tick rate 20")));
        return tick + 1;
    }

    private static boolean lurks(Minecraft minecraft, EntityType<? extends CustomMob> type) {
        return type.create(minecraft.level, EntitySpawnReason.COMMAND).spec().lurk().isPresent();
    }

    /** A quadruped curled up, whether it lurks or not: the client alone has it do so. */
    private int curled(Minecraft minecraft, EntityType<? extends CustomMob> type, String id, int tick) {
        steps.add(new Step(tick, () -> show(minecraft, type, "", 0, QUADRUPED_DISTANCE)));
        steps.add(new Step(tick + TURN_TICKS, () -> server(minecraft, mob -> {
            int shownId = mob.getId();
            minecraft.execute(() -> {
                if (minecraft.level.getEntity(shownId) instanceof CustomMob seen) {
                    seen.getAnimatableInstanceCache().<CustomMob>getManagerForId(shownId).addController(
                            new AnimationController<>("QaCurled", test -> test.setAndContinue(CURLED)));
                }
            });
        })));
        tick += TURN_TICKS;
        for (Map.Entry<String, Float> view : VIEWS) {
            steps.add(new Step(tick + 1, () -> turnShown(minecraft, view.getValue())));
            tick += TURN_TICKS;
            steps.add(new Step(tick, () -> shoot(minecraft, id + "-curled-" + view.getKey())));
        }
        return tick + 2;
    }

    private static boolean quadruped(Minecraft minecraft, EntityType<? extends CustomMob> type) {
        return type.create(minecraft.level, EntitySpawnReason.COMMAND).spec().rig() == CustomMobSpec.Rig.QUADRUPED;
    }

    /** A frame every {@code every} ticks for {@code length} ticks after {@code tick}; returns the tick after them. */
    private int frames(Minecraft minecraft, String name, int tick, int every, int length) {
        for (int after = every; after <= length; after += every) {
            String frame = String.format("%s-t%02d", name, after);
            steps.add(new Step(tick + after, () -> shoot(minecraft, frame)));
        }
        return tick + length + 1;
    }

    /** A slime of ours in its three sizes, then the largest by itself: jumping, landing and, hit, breaking apart. */
    private int slime(Minecraft minecraft, EntityType<SlimeMob> type, String id, int tick) {
        for (int size : List.of(4, 2, 1)) {
            double distance = 2 + size / 2.0;
            steps.add(new Step(tick, () -> {
                pitch = (float) Math.toDegrees(Math.atan2(minecraft.player.getEyeHeight() - size * 0.26, distance));
                show(minecraft, type, slime -> slime.setSize(size, true), 0, distance);
            }));
            for (Map.Entry<String, Float> view : VIEWS) {
                steps.add(new Step(tick + 1, () -> turnShown(minecraft, view.getValue())));
                tick += TURN_TICKS;
                steps.add(new Step(tick, () -> shoot(minecraft, id + "-size" + size + "-" + view.getKey())));
            }
            tick += 2;
        }
        steps.add(new Step(tick, () -> {
            minecraft.player.connection.sendCommand("tick rate 5");
            pitch = 0;
            show(minecraft, type, slime -> slime.setSize(4, true), 0, 5);
        }));
        tick += TURN_TICKS;
        // Straight up, as no goal turns it, then down again.
        steps.add(new Step(tick, () -> server(minecraft, mob -> {
            mob.setNoAi(false);
            mob.goalSelector.removeAllGoals(goal -> true);
            mob.targetSelector.removeAllGoals(goal -> true);
            mob.jumpFromGround();
        })));
        tick = frames(minecraft, id + "-jump", tick, 2, 20);
        steps.add(new Step(tick, () -> server(minecraft, mob -> mob.kill((ServerLevel) mob.level()))));
        tick = frames(minecraft, id + "-split", tick, 2, 16);
        steps.add(new Step(tick, () -> {
            minecraft.player.connection.sendCommand("kill @e[type=realmforge:" + id + "]");
            minecraft.player.connection.sendCommand("tick rate 20");
        }));
        return tick + 1;
    }

    /** The variants of {@code type}, or one empty id for a mob of one kind. */
    private static List<String> variants(Minecraft minecraft, EntityType<? extends CustomMob> type) {
        CustomMob mob = type.create(minecraft.level, EntitySpawnReason.COMMAND);
        List<String> ids = mob.spec().variants().stream().map(CustomMobSpec.Variant::id).toList();
        return ids.isEmpty() ? List.of("") : ids;
    }

    /** Puts a new mob {@code east} and {@code south} of the player in the place of the one before, standing still. */
    private void show(Minecraft minecraft, EntityType<? extends CustomMob> type, String variant, double east,
            double south) {
        show(minecraft, type, mob -> {
            if (!variant.isEmpty()) {
                mob.setVariant(variant);
            }
            // One that lurks would lie curled up in every picture.
            mob.setAsleep(false);
        }, east, south);
    }

    /** The same for any mob of ours, {@code prepared} before it stands there. */
    private <T extends Mob> void show(Minecraft minecraft, EntityType<T> type, Consumer<T> prepared, double east,
            double south) {
        double x = minecraft.player.getX() + east;
        double y = minecraft.player.getY();
        double z = minecraft.player.getZ() + south;
        IntegratedServer server = minecraft.getSingleplayerServer();
        server.execute(() -> {
            if (shown != null) {
                shown.discard();
            }
            ServerLevel level = server.overworld();
            T mob = type.create(level, EntitySpawnReason.COMMAND);
            prepared.accept(mob);
            mob.setNoAi(true);
            mob.setSilent(true);
            mob.snapTo(x, y, z, 180F, 0F);
            turn(mob, 180F);
            level.addFreshEntity(mob);
            shown = mob;
        });
    }

    /** Turns the mob that is shown, on the client too: there a standing mob's body follows its head only slowly. */
    private void turnShown(Minecraft minecraft, float yaw) {
        server(minecraft, mob -> {
            turn(mob, yaw);
            int id = mob.getId();
            minecraft.execute(() -> {
                if (minecraft.level.getEntity(id) instanceof Mob seen) {
                    turn(seen, yaw);
                }
            });
        });
    }

    private static void turn(Mob mob, float yaw) {
        mob.setYRot(yaw);
        mob.setYBodyRot(yaw);
        mob.setYHeadRot(yaw);
    }

    /** Runs {@code action} on the mob that is shown, on the server's thread. */
    private void server(Minecraft minecraft, Consumer<Mob> action) {
        minecraft.getSingleplayerServer().execute(() -> {
            if (shown != null) {
                action.accept(shown);
            }
        });
    }

    private void shoot(Minecraft minecraft, String name) {
        Screenshot.grab(minecraft.gameDirectory, prefix + "-mob-" + name + ".png", minecraft.getMainRenderTarget(), 1,
                message -> RealmforgeQa.LOGGER.info("Mob screenshot: {}", message.getString()));
    }

    private static void createWorld(Minecraft minecraft) {
        String name = "qa-mob-shots-" + System.currentTimeMillis();
        // Not peaceful: the custom mobs are monsters, which a peaceful world removes.
        LevelSettings settings = new LevelSettings(name, GameType.CREATIVE,
                new LevelSettings.DifficultySettings(Difficulty.NORMAL, false, false), true,
                WorldDataConfiguration.DEFAULT);
        // createFreshLevel loads the world without the experimental-settings confirmation that the create-world
        // screen shows for our data pack dimensions, so no click is needed.
        minecraft.createWorldOpenFlows().createFreshLevel(name, settings, new WorldOptions(0L, false, false),
                registries -> registries.lookupOrThrow(Registries.WORLD_PRESET)
                        .getOrThrow(WorldPresets.FLAT).value().createWorldDimensions(),
                minecraft.screen);
    }

    /**
     * Holds the player looking level to the south with nothing in the way: no pause on lost focus and a released
     * mouse, so WSLg's broken pointer lock cannot turn the camera.
     */
    private void keepStill(Minecraft minecraft, LocalPlayer player) {
        minecraft.options.pauseOnLostFocus = false;
        if (minecraft.mouseHandler.isMouseGrabbed()) {
            minecraft.mouseHandler.releaseMouse();
        }
        player.setYRot(0);
        player.setXRot(pitch);
        player.yRotO = 0;
        player.xRotO = pitch;
        player.setYHeadRot(0);
        player.yHeadRotO = 0;
        player.setYBodyRot(0);
        player.yBodyRotO = 0;
    }
}
