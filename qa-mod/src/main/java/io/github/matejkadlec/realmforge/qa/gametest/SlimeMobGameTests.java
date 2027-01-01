package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.character.Leveling;
import io.github.matejkadlec.realmforge.generated.GeneratedMobs;
import io.github.matejkadlec.realmforge.mob.MobLevels;
import io.github.matejkadlec.realmforge.mob.MobScaling;
import io.github.matejkadlec.realmforge.mob.custom.SlimeMob;
import io.github.matejkadlec.realmforge.mob.custom.SlimeMobSpec;
import io.github.matejkadlec.realmforge.qa.combat.SoundLog;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedMobExpectations;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedMobExpectations.SlimeExpectation;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.OptionalInt;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.locale.Language;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.TagKey;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * RLM-350's Done when: the slimes of {@code content/mobs/} (archetype {@code slime}, the Rubble Slime) are registered
 * as their YAML says, split in three sizes that keep the level, and only the smallest drops its loot; they sound as
 * their YAML says and break apart at once. {@link RealmSpawnGameTests} checks where the Rubble Slime spawns.
 */
public final class SlimeMobGameTests {
    private static final double TOLERANCE = 1e-4;
    /** Each size that spawns, with its share of the largest's health, damage and speed, which are vanilla's. */
    private static final Map<Integer, double[]> SHARES = Map.of(4, new double[] {1, 1, 1}, 2,
            new double[] {0.25, 0.5, 2.0 / 3}, 1, new double[] {0.0625, 0.25, 0.5});
    private static final BlockPos MIDDLE = new BlockPos(4, 1, 4);

    private SlimeMobGameTests() {
    }

    @QaGameTest(template = QaGameTests.PLATFORM_9X9)
    public static void slimesMatchTheirContent(GameTestHelper helper) {
        helper.assertValueEqual(GeneratedMobs.SLIMES.size(), GeneratedMobExpectations.SLIMES.size(),
                "a registration per slime");
        for (SlimeExpectation expected : GeneratedMobExpectations.SLIMES) {
            String id = expected.id();
            EntityType<SlimeMob> type = type(helper, id);
            helper.assertValueEqual(type.getDescriptionId(), expected.descriptionId(), id + " translation key");
            helper.assertTrue(Language.getInstance().has(type.getDescriptionId()), id + " has no name");
            helper.assertValueEqual(type.getCategory(), MobCategory.MONSTER, id + " category");
            helper.assertFalse(type.isAllowedInPeaceful(), id + " stays away on Peaceful");
            helper.assertValueEqual(type.getDefaultLootTable().map(key -> key.identifier().toString()).orElse("none"),
                    expected.lootTable(), id + " loot table");
            for (String tag : expected.tags()) {
                helper.assertTrue(BuiltInRegistries.ENTITY_TYPE.wrapAsHolder(type)
                        .is(TagKey.create(Registries.ENTITY_TYPE, Identifier.parse(tag))), id + " is not in #" + tag);
            }
            SHARES.forEach((size, shares) -> {
                SlimeMob slime = spawn(helper, type, size);
                String what = id + " of size " + size;
                assertClose(helper, slime.getBbWidth(), expected.width() * size, what + " width");
                assertClose(helper, slime.getBbHeight(), expected.height() * size, what + " height");
                for (var attribute : List.of(
                        Map.entry(Attributes.MAX_HEALTH, expected.maxHealth() * shares[0]),
                        Map.entry(Attributes.ATTACK_DAMAGE, expected.attackDamage() * shares[1]),
                        Map.entry(Attributes.MOVEMENT_SPEED, expected.movementSpeed() * shares[2]),
                        Map.entry(Attributes.ARMOR, expected.armor()),
                        Map.entry(Attributes.FOLLOW_RANGE, expected.followRange()),
                        Map.entry(Attributes.KNOCKBACK_RESISTANCE, expected.knockbackResistance()))) {
                    assertClose(helper, slime.getAttributeBaseValue(attribute.getKey()), attribute.getValue(),
                            what + " " + attribute.getKey().getRegisteredName());
                }
                assertClose(helper, slime.getHealth(), slime.getMaxHealth(), what + " has full health");
                slime.discard();
            });
            SlimeMob slime = spawn(helper, type, 1);
            SlimeMobSpec.Sounds sounds = slime.spec().sounds();
            slime.discard();
            assertSound(helper, sounds.hurt(), expected.hurtSound(), id + " hurt sound");
            assertSound(helper, sounds.death(), expected.deathSound(), id + " death sound");
            assertSound(helper, sounds.split(), expected.splitSound(), id + " split sound");
            assertSound(helper, sounds.jump(), expected.jumpSound(), id + " jump sound");
            assertSound(helper, sounds.land(), expected.landSound(), id + " landing sound");
            assertSound(helper, sounds.attack(), expected.attackSound(), id + " attack sound");
            helper.assertValueEqual(slime.spec().particles().toString(), expected.deathParticles(), id + " particles");
            helper.assertTrue(BuiltInRegistries.BLOCK.containsKey(slime.spec().particles()),
                    id + " bursts into the particles of no block");
        }
        helper.succeed();
    }

    /**
     * A large slime that dies is gone the tick after, in two to four of the middle size, each of those in the smallest,
     * and the smallest in nothing; every one has the first one's level, with its scaling, and full health.
     */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9, timeoutTicks = 100)
    public static void slimesSplitInThreeSizesOfOneLevel(GameTestHelper helper) {
        int level = 7;
        EntityType<SlimeMob> type = GeneratedMobs.RUBBLE_SLIME.get();
        SlimeMob large = spawn(helper, type, 4);
        MobLevels.setLevel(large, level);
        // Without AI they stay where they split, and a split hands that on.
        large.setNoAi(true);
        large.kill(helper.getLevel());
        helper.startSequence().thenIdle(3).thenExecute(() -> {
            List<SlimeMob> middle = split(helper, type, large, 2, 1, level);
            middle.forEach(slime -> slime.kill(helper.getLevel()));
            helper.runAfterDelay(3, () -> {
                List<SlimeMob> small = split(helper, type, middle.getFirst(), 1, middle.size(), level);
                small.forEach(slime -> slime.kill(helper.getLevel()));
            });
        }).thenIdle(8).thenExecute(() -> helper.assertTrue(around(helper, type).isEmpty(),
                "the smallest leave nothing")).thenSucceed();
    }

    /** What is left of {@code parents} slimes like {@code parent}: two to four of {@code size} each, at {@code level}. */
    private static List<SlimeMob> split(GameTestHelper helper, EntityType<SlimeMob> type, SlimeMob parent, int size,
            int parents, int level) {
        helper.assertTrue(parent.isRemoved() && parent.getRemovalReason() == Entity.RemovalReason.KILLED,
                "a slime that dies breaks apart: its body is gone at once");
        List<SlimeMob> slimes = around(helper, type);
        helper.assertTrue(slimes.size() >= 2 * parents && slimes.size() <= 4 * parents,
                parents + " slime(s) split into " + slimes.size());
        MobScaling scaling = MobScaling.at(helper.getLevel().registryAccess(), level);
        for (SlimeMob slime : slimes) {
            helper.assertValueEqual(slime.getSize(), size, "the size of a slime that split off");
            helper.assertValueEqual(MobLevels.level(slime), OptionalInt.of(level), "its level");
            assertClose(helper, slime.getMaxHealth(),
                    slime.getAttributeBaseValue(Attributes.MAX_HEALTH) * scaling.health(), "its maximum health");
            assertClose(helper, slime.getHealth(), slime.getMaxHealth(), "its health");
        }
        return slimes;
    }

    /** The smallest drops its YAML's loot, each drop as often as its chance; a larger one drops nothing of its own. */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9)
    public static void onlyTheSmallestSlimeDropsItsLoot(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        DamageSource source = level.damageSources().generic();
        for (SlimeExpectation expected : GeneratedMobExpectations.SLIMES) {
            helper.assertFalse(expected.loot().isEmpty(), expected.id() + " drops something");
            ResourceKey<LootTable> table = ResourceKey.create(Registries.LOOT_TABLE,
                    Identifier.parse(expected.lootTable()));
            for (int size : SHARES.keySet()) {
                SlimeMob slime = spawn(helper, type(helper, expected.id()), size);
                CustomMobGameTests.rollLoot(helper, slime, source, table, size == 1 ? expected.loot() : List.of(), 0,
                        expected.id() + " of size " + size);
                slime.discard();
            }
        }
        helper.succeed();
    }

    /** The smallest gives no kill XP, so a split is no farm, and a larger one a quarter of a normal mob's, as a slime. */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9)
    public static void slimesGiveKillXpByTheirSize(GameTestHelper helper) {
        for (int size : SHARES.keySet()) {
            SlimeMob slime = spawn(helper, GeneratedMobs.RUBBLE_SLIME.get(), size);
            assertClose(helper, Leveling.killXpMultiplier(helper.getLevel().registryAccess(), slime),
                    size == 1 ? 0 : 0.25, "the kill XP multiplier of size " + size);
            slime.discard();
        }
        helper.succeed();
    }

    /** It sounds like stone: as it jumps and lands by itself, as it is hurt, and as it splits or, the smallest, dies. */
    @QaGameTest(template = QaGameTests.PLATFORM_9X9, timeoutTicks = 200)
    public static void slimesSoundAsTheirYamlSays(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        long start = level.getGameTime();
        SlimeMob jumping = spawn(helper, GeneratedMobs.RUBBLE_SLIME.get(), 2);
        SlimeMobSpec.Sounds sounds = jumping.spec().sounds();
        Vec3 middle = helper.absoluteVec(Vec3.atBottomCenterOf(MIDDLE));
        helper.startSequence().thenWaitUntil(() -> {
            assertHeard(helper, middle, start, sounds.jump());
            assertHeard(helper, middle, start, sounds.land());
        }).thenExecute(() -> {
            jumping.discard();
            for (int size : List.of(1, 2)) {
                long now = level.getGameTime();
                SlimeMob slime = spawn(helper, GeneratedMobs.RUBBLE_SLIME.get(), size);
                slime.setNoAi(true);
                slime.hurtServer(level, level.damageSources().generic(), 0.1F);
                assertHeard(helper, middle, now, sounds.hurt());
                slime.invulnerableTime = 0;
                slime.hurtServer(level, level.damageSources().generic(), Float.MAX_VALUE);
                assertHeard(helper, middle, now, size == 1 ? sounds.death() : sounds.split());
            }
        }).thenSucceed();
    }

    /** Its touch hurts a player and sounds; the smallest's does not hurt, as vanilla's. */
    @QaGameTest
    public static void slimesHurtWhatTheyTouchButTheSmallest(GameTestHelper helper) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-slime-touch");
        try {
            player.setGameMode(GameType.SURVIVAL);
            // A fake player's client never reports that it loaded, which keeps the player invulnerable.
            player.connection.markClientLoaded();
            long start = helper.getLevel().getGameTime();
            for (int size : List.of(1, 4)) {
                SlimeMob slime = GeneratedMobs.RUBBLE_SLIME.get().spawn(helper.getLevel(), player.blockPosition(),
                        EntitySpawnReason.COMMAND);
                slime.setSize(size, true);
                float before = player.getHealth();
                slime.playerTouch(player);
                helper.assertValueEqual(player.getHealth() < before, size == 4, "size " + size + " hurts");
                slime.discard();
            }
            assertHeard(helper, player.position(), start, GeneratedMobs.RUBBLE_SLIME.get()
                    .create(helper.getLevel(), EntitySpawnReason.COMMAND).spec().sounds().attack());
        } finally {
            player.level().getServer().getPlayerList().remove(player);
        }
        helper.succeed();
    }

    private static void assertHeard(GameTestHelper helper, Vec3 where, long since, Optional<Identifier> sound) {
        List<Identifier> heard = SoundLog.near(helper.getLevel(), where, 8, since);
        helper.assertTrue(sound.isPresent() && heard.contains(sound.get()), sound + " is not in " + heard);
    }

    private static List<SlimeMob> around(GameTestHelper helper, EntityType<SlimeMob> type) {
        return new ArrayList<>(helper.getLevel().getEntities(type,
                new AABB(helper.absolutePos(MIDDLE)).inflate(6), Entity::isAlive));
    }

    private static EntityType<SlimeMob> type(GameTestHelper helper, String id) {
        return GeneratedMobs.SLIMES.stream().filter(type -> type.getId().toString().equals(id)).findFirst()
                .orElseThrow(() -> helper.assertionException(id + " is not one of GeneratedMobs.SLIMES")).get();
    }

    private static SlimeMob spawn(GameTestHelper helper, EntityType<SlimeMob> type, int size) {
        SlimeMob slime = helper.spawn(type, MIDDLE);
        slime.setSize(size, true);
        return slime;
    }

    /** A sound the spec names is the expected one and a registered sound event; "" expects none. */
    private static void assertSound(GameTestHelper helper, Optional<Identifier> sound, String want, String what) {
        helper.assertValueEqual(sound.map(Identifier::toString).orElse(""), want, what);
        sound.ifPresent(id -> helper.assertTrue(BuiltInRegistries.SOUND_EVENT.containsKey(id),
                what + ": " + id + " is no registered sound event"));
    }

    private static void assertClose(GameTestHelper helper, double got, double want, String what) {
        helper.assertTrue(Math.abs(got - want) <= TOLERANCE * Math.max(1, Math.abs(want)),
                what + ": expected " + want + ", got " + got);
    }
}
