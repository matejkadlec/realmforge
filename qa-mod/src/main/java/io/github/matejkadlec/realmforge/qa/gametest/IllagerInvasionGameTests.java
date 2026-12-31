package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.mob.MobLevels;
import io.github.matejkadlec.realmforge.mob.MobScaling;
import io.github.matejkadlec.realmforge.stats.EntityLevel;
import io.github.matejkadlec.realmforge.stats.StatsAttachments;
import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.EnumSet;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.OptionalInt;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.raid.Raid;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.Recipe;
import net.minecraft.world.item.crafting.RecipeManager;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.neoforged.neoforge.common.Tags;

/**
 * RLM-875: with Illager Invasion in the pack, raids stay vanilla's (docs/lore/practices.md) and its illagers level like
 * every other hostile mob. RLM-985: its Imbuing Table is off, and its Invoker drops a gem instead of Primal Essence.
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
    private static final int KILLS = 50;
    private static final Identifier GEM = Identifier.fromNamespaceAndPath("apotheosis", "gem");
    private static final Identifier EMERALD = Identifier.withDefaultNamespace("emerald");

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

    /**
     * RLM-985: the Imbuing Table cannot be crafted and is hidden from JEI, while the Hallowed Gem and the Horn of
     * Sight can still be crafted.
     */
    @QaGameTest
    public static void theImbuingTableCannotBeCrafted(GameTestHelper helper) {
        RecipeManager recipes = helper.getLevel().getServer().getRecipeManager();
        helper.assertTrue(recipes.byKey(recipe("imbuing_table")).isEmpty(), "the Imbuing Table's recipe is removed");
        for (String kept : List.of("hallowed_gem", "horn_of_sight")) {
            helper.assertTrue(recipes.byKey(recipe(kept)).isPresent(), kept + " can still be crafted");
        }
        helper.assertTrue(BuiltInRegistries.ITEM.getValue(id("imbuing_table")).getDefaultInstance()
                .is(Tags.Items.HIDDEN_FROM_RECIPE_VIEWERS), "JEI leaves the Imbuing Table out");
        helper.succeed();
    }

    /**
     * RLM-985: every Invoker a player kills drops exactly one Apotheosis gem and its 3 to 5 emeralds, never Primal
     * Essence; one that no player killed drops nothing. The rolls are our table's alone (raw): Apotheosis's loot
     * modifiers now and then add a gem of their own to any monster a player kills.
     */
    @QaGameTest
    public static void theInvokerDropsAGemAndNoPrimalEssence(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-invoker");
        try {
            Mob invoker = (Mob) BuiltInRegistries.ENTITY_TYPE.getValue(id("invoker"))
                    .spawn(level, helper.absolutePos(new BlockPos(2, 1, 2)), EntitySpawnReason.SPAWN_ITEM_USE);
            ResourceKey<LootTable> table = invoker.getLootTable().orElseThrow();
            LootTable loot = level.getServer().reloadableRegistries().getLootTable(table);
            LootParams byPlayer = new LootParams.Builder(level)
                    .withParameter(LootContextParams.THIS_ENTITY, invoker)
                    .withParameter(LootContextParams.ORIGIN, invoker.position())
                    .withParameter(LootContextParams.DAMAGE_SOURCE, level.damageSources().playerAttack(player))
                    .withParameter(LootContextParams.LAST_DAMAGE_PLAYER, player)
                    .create(LootContextParamSets.ENTITY);
            for (int kill = 0; kill < KILLS; kill++) {
                Map<Identifier, Integer> drops = new HashMap<>();
                loot.getRandomItemsRaw(byPlayer, stack -> drops.merge(
                        BuiltInRegistries.ITEM.getKey(stack.getItem()), stack.getCount(), Integer::sum));
                helper.assertValueEqual(drops.keySet(), Set.of(GEM, EMERALD), "what a killed Invoker drops");
                helper.assertValueEqual(drops.get(GEM), 1, "its gems");
                int emeralds = drops.get(EMERALD);
                helper.assertTrue(emeralds >= 3 && emeralds <= 5, "3 to 5 emeralds, not " + emeralds);
            }
            List<ItemStack> unkilled = new ArrayList<>();
            loot.getRandomItemsRaw(new LootParams.Builder(level)
                    .withParameter(LootContextParams.THIS_ENTITY, invoker)
                    .withParameter(LootContextParams.ORIGIN, invoker.position())
                    .withParameter(LootContextParams.DAMAGE_SOURCE, level.damageSources().generic())
                    .create(LootContextParamSets.ENTITY), unkilled::add);
            helper.assertTrue(unkilled.isEmpty(), "without a player's kill it drops nothing, not " + unkilled);
            invoker.discard();
        } finally {
            level.getServer().getPlayerList().remove(player);
        }
        helper.succeed();
    }

    /** RLM-985: a player's killing blow leaves the gem on the ground, now and then with one of Apotheosis's own. */
    @QaGameTest
    public static void aKilledInvokerLeavesItsGem(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-invoker-kill");
        try {
            Mob invoker = (Mob) BuiltInRegistries.ENTITY_TYPE.getValue(id("invoker"))
                    .spawn(level, helper.absolutePos(new BlockPos(2, 1, 2)), EntitySpawnReason.SPAWN_ITEM_USE);
            invoker.hurtServer(level, level.damageSources().playerAttack(player), 100_000);
            helper.assertTrue(invoker.isDeadOrDying(), "the blow killed it, health " + invoker.getHealth());
            List<ItemEntity> drops = level.getEntitiesOfClass(ItemEntity.class, invoker.getBoundingBox().inflate(3));
            helper.assertTrue(drops.stream()
                    .anyMatch(drop -> BuiltInRegistries.ITEM.getKey(drop.getItem().getItem()).equals(GEM)),
                    "a gem on the ground");
            drops.forEach(ItemEntity::discard);
        } finally {
            level.getServer().getPlayerList().remove(player);
        }
        helper.succeed();
    }

    private static Identifier id(String path) {
        return Identifier.fromNamespaceAndPath(MOD, path);
    }

    private static ResourceKey<Recipe<?>> recipe(String path) {
        return ResourceKey.create(Registries.RECIPE, id(path));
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
