package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.mob.MobLevels;
import io.github.matejkadlec.realmforge.mob.MobScaling;
import io.github.matejkadlec.realmforge.stats.EntityLevel;
import io.github.matejkadlec.realmforge.stats.StatsAttachments;
import java.lang.reflect.Field;
import java.util.Arrays;
import java.util.EnumSet;
import java.util.List;
import java.util.OptionalInt;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.raid.Raid;

/**
 * RLM-875: with Illager Invasion in the pack, raids stay vanilla's (docs/lore/practices.md) and its illagers level like
 * every other hostile mob.
 */
public final class IllagerInvasionGameTests {
    private static final String MOD = "illagerinvasion";
    private static final Set<Raid.RaiderType> VANILLA = EnumSet.of(Raid.RaiderType.VINDICATOR, Raid.RaiderType.EVOKER,
            Raid.RaiderType.PILLAGER, Raid.RaiderType.WITCH, Raid.RaiderType.RAVAGER);
    /** The raiders the mod adds: its own nine and vanilla's illusioner. */
    private static final int ADDED_RAIDERS = 10;
    private static final List<String> MOBS = List.of("alchemist", "archivist", "basher", "firecaller", "inquisitor",
            "invoker", "marauder", "necromancer", "provoker", "sorcerer", "surrendered");
    private static final int PLAYER_LEVEL = 10;

    private IllagerInvasionGameTests() {
    }

    /**
     * The mod adds its illagers to {@link Raid.RaiderType} and fills their waves from its server config, which the
     * dev runs copy from {@code pack/config/}: no wave of a raid holds one of them.
     */
    @QaGameTest
    public static void raidWavesHoldOnlyVanillasRaiders(GameTestHelper helper) throws ReflectiveOperationException {
        Field waves = Raid.RaiderType.class.getDeclaredField("spawnsPerWaveBeforeBonus");
        waves.setAccessible(true);
        int added = 0;
        for (Raid.RaiderType type : Raid.RaiderType.values()) {
            int[] spawns = (int[]) waves.get(type);
            boolean empty = Arrays.stream(spawns).allMatch(count -> count == 0);
            helper.assertValueEqual(empty, !VANILLA.contains(type),
                    type + "'s waves are empty: " + Arrays.toString(spawns));
            added += VANILLA.contains(type) ? 0 : 1;
        }
        helper.assertValueEqual(added, ADDED_RAIDERS, "raiders Illager Invasion adds");
        helper.succeed();
    }

    /** Each of the mod's mobs, next to a level 10 player, gets a level near the player's and the health of it. */
    @QaGameTest
    public static void everyMobHasALevelNearThePlayers(GameTestHelper helper) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-illagers");
        try {
            player.setData(StatsAttachments.LEVEL, new EntityLevel(PLAYER_LEVEL));
            for (String name : MOBS) {
                EntityType<?> type = BuiltInRegistries.ENTITY_TYPE
                        .getOptional(Identifier.fromNamespaceAndPath(MOD, name)).orElse(null);
                helper.assertTrue(type != null, "the pack has " + MOD + ":" + name);
                Entity entity = type.spawn(helper.getLevel(), helper.absolutePos(new BlockPos(2, 1, 2)),
                        EntitySpawnReason.SPAWN_ITEM_USE);
                helper.assertTrue(entity instanceof Mob, name + " is a mob");
                assertLeveled(helper, name, (Mob) entity);
                entity.discard();
            }
        } finally {
            helper.getLevel().getServer().getPlayerList().remove(player);
        }
        helper.succeed();
    }

    private static void assertLeveled(GameTestHelper helper, String name, Mob mob) {
        OptionalInt level = MobLevels.level(mob);
        helper.assertTrue(level.isPresent(), name + " has a level");
        helper.assertTrue(Math.abs(level.getAsInt() - PLAYER_LEVEL) <= 3,
                name + "'s level " + level.getAsInt() + " is near the player's " + PLAYER_LEVEL);
        double expected = mob.getAttributeBaseValue(Attributes.MAX_HEALTH)
                * MobScaling.at(helper.getLevel().registryAccess(), level.getAsInt()).health();
        helper.assertTrue(Math.abs(mob.getMaxHealth() - expected) < 0.01,
                name + "'s maximum health " + mob.getMaxHealth() + " is its level's, " + expected);
        helper.assertTrue(Math.abs(mob.getHealth() - mob.getMaxHealth()) < 0.01,
                name + " has all of its health: " + mob.getHealth());
    }
}
