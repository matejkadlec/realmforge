package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.qa.generated.GeneratedBlockExpectations;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedBlockExpectations.BlockExpectation;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedBlockExpectations.OreExpectation;
import java.util.List;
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
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.ExperienceOrb;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.AbstractCookingRecipe;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.item.crafting.SingleRecipeInput;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.common.Tags;

/**
 * Checks that every block of {@code content/blocks/} is in the game as the content says: registered with its hardness
 * and blast resistance, its block item, its name, its tags and its loot table, and that it drops itself for
 * the right tool and nothing for the wrong one, or as an ore its item and experience ({@link GeneratedBlockExpectations}).
 */
public final class ContentBlockGameTests {
    /** Enough random draws that each outcome of Fortune and of an experience range comes up. */
    private static final int DRAWS = 300;

    private ContentBlockGameTests() {
    }

    @QaGameTest
    public static void contentBlocksAreRegisteredWithTheirProperties(GameTestHelper helper) {
        helper.assertFalse(GeneratedBlockExpectations.BLOCKS.isEmpty(), "no block expectations were generated");
        for (BlockExpectation expected : GeneratedBlockExpectations.BLOCKS) {
            Identifier id = Identifier.parse(expected.id());
            helper.assertTrue(BuiltInRegistries.BLOCK.containsKey(id), "block is not registered: " + id);
            Block block = BuiltInRegistries.BLOCK.getValue(id);
            BlockState state = block.defaultBlockState();
            helper.assertValueEqual(block.defaultDestroyTime(), expected.hardness(), id + " hardness");
            // NeoForge's state-sensitive resistance; no block of ours reads the position or the explosion.
            helper.assertValueEqual(state.getExplosionResistance(helper.getLevel(), BlockPos.ZERO, null),
                    expected.blastResistance(), id + " blast resistance");
            helper.assertValueEqual(state.requiresCorrectToolForDrops(), expected.requiresTool(), id + " needs a tool");
            helper.assertValueEqual(block.getDescriptionId(), expected.translationKey(), id + " translation key");
            helper.assertTrue(Language.getInstance().has(expected.translationKey()), id + ": no en_us name");
            for (String tag : expected.miningTags()) {
                helper.assertTrue(state.is(TagKey.create(Registries.BLOCK, Identifier.parse(tag))), id + " is in " + tag);
            }
            for (String tag : expected.tags()) {
                helper.assertTrue(state.is(TagKey.create(Registries.BLOCK, Identifier.parse(tag))), id + " is in " + tag);
            }
            if (expected.lootTable().isEmpty()) {
                // A kind without an item (the realm portal's portal block): no item, no loot.
                helper.assertFalse(BuiltInRegistries.ITEM.containsKey(id), id + " has no item");
                helper.assertValueEqual(block.getLootTable(), java.util.Optional.empty(), id + " loot table");
                continue;
            }
            Item item = BuiltInRegistries.ITEM.getValue(id);
            helper.assertTrue(item instanceof BlockItem blockItem && blockItem.getBlock() == block,
                    id + " has its block item");
            for (String tag : expected.itemTags()) {
                helper.assertTrue(new ItemStack(item).is(TagKey.create(Registries.ITEM, Identifier.parse(tag))),
                        id + "'s item is in " + tag);
            }
            helper.assertValueEqual(item.getDescriptionId(), expected.translationKey(), id + " item name");
            ResourceKey<LootTable> lootTable =
                    ResourceKey.create(Registries.LOOT_TABLE, Identifier.parse(expected.lootTable()));
            helper.assertValueEqual(block.getLootTable(), java.util.Optional.of(lootTable), id + " loot table");
        }
        helper.succeed();
    }

    /**
     * A block that needs a pickaxe drops itself for one and nothing for a bare hand; a block without an item drops
     * nothing. An ore drops its item ({@link #oresDropWhatTheirContentSays}), and {@link GroveGameTests} breaks a grove's
     * ground and plants.
     */
    @QaGameTest
    public static void contentBlocksDropThemselvesForTheRightTool(GameTestHelper helper) {
        BlockPos pos = helper.absolutePos(new BlockPos(2, 1, 2));
        for (BlockExpectation expected : GeneratedBlockExpectations.BLOCKS) {
            if (!expected.dropsItself()) {
                continue;
            }
            Block block = BuiltInRegistries.BLOCK.getValue(Identifier.parse(expected.id()));
            BlockState state = block.defaultBlockState();
            var withPickaxe = Block.getDrops(state, helper.getLevel(), pos, null, null, new ItemStack(Items.IRON_PICKAXE));
            if (expected.lootTable().isEmpty()) {
                helper.assertTrue(withPickaxe.isEmpty(), expected.id() + " drops nothing, not " + withPickaxe);
                continue;
            }
            helper.assertTrue(withPickaxe.size() == 1 && withPickaxe.get(0).is(block.asItem()),
                    expected.id() + " drops itself for an iron pickaxe, not " + withPickaxe);
            if (expected.requiresTool()) {
                helper.assertTrue(state.requiresCorrectToolForDrops()
                                && !new ItemStack(Items.STICK).isCorrectToolForDrops(state),
                        expected.id() + " needs the right tool");
            }
        }
        helper.succeed();
    }

    /**
     * An ore as a player mines it (RLM-896): a wooden pickaxe gets its item and its experience, a bare hand nothing, and
     * Silk Touch the block without experience. An ore that needs a diamond pickaxe (the gem ores, RLM-898) gives an iron
     * one nothing either.
     */
    @QaGameTest
    public static void aPlayerMinesEveryOre(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        BlockPos pos = helper.absolutePos(new BlockPos(3, 1, 3));
        ServerPlayer player = ApotheosisGameTests.player(helper, "qa-ore-miner");
        player.setGameMode(GameType.SURVIVAL);
        for (BlockExpectation expected : ores(helper)) {
            Block block = BuiltInRegistries.BLOCK.getValue(Identifier.parse(expected.id()));
            Item drop = item(expected.ore().drops());

            Mined withPickaxe = mine(helper, player, block, pos, pickaxe(expected));
            helper.assertTrue(withPickaxe.drops.size() == 1 && withPickaxe.drops.get(0).is(drop)
                            && withPickaxe.drops.get(0).getCount() == 1,
                    expected.id() + " drops one " + drop + ", not " + withPickaxe.drops);
            if (expected.ore().lowestXp() > 0) {
                helper.assertTrue(withPickaxe.experience, expected.id() + " gives experience");
            }
            if (expected.ore().highestXp() == 0) {
                helper.assertFalse(withPickaxe.experience, expected.id() + " gives no experience");
            }

            Mined byHand = mine(helper, player, block, pos, ItemStack.EMPTY);
            helper.assertTrue(byHand.drops.isEmpty() && !byHand.experience,
                    expected.id() + " gives a bare hand nothing, not " + byHand.drops);

            if (expected.miningTags().contains("minecraft:needs_diamond_tool")) {
                Mined withIron = mine(helper, player, block, pos, new ItemStack(Items.IRON_PICKAXE));
                helper.assertTrue(withIron.drops.isEmpty() && !withIron.experience,
                        expected.id() + " gives an iron pickaxe nothing, not " + withIron.drops);
            }

            Mined silkTouch = mine(helper, player, block, pos, enchanted(level, pickaxe(expected), Enchantments.SILK_TOUCH, 1));
            helper.assertTrue(silkTouch.drops.size() == 1 && silkTouch.drops.get(0).is(block.asItem()),
                    expected.id() + " drops itself for Silk Touch, not " + silkTouch.drops);
            helper.assertFalse(silkTouch.experience, expected.id() + " gives no experience for Silk Touch");
        }
        ApotheosisGameTests.logout(player);
        helper.succeed();
    }

    /** Over many draws: Fortune III gives one or more of an ore's item, and the experience fills its range. */
    @QaGameTest
    public static void oresDropWhatTheirContentSays(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        BlockPos pos = helper.absolutePos(new BlockPos(2, 1, 2));
        for (BlockExpectation expected : ores(helper)) {
            OreExpectation ore = expected.ore();
            BlockState state = BuiltInRegistries.BLOCK.getValue(Identifier.parse(expected.id())).defaultBlockState();
            Item drop = item(ore.drops());
            ItemStack plain = pickaxe(expected);
            ItemStack fortune = enchanted(level, pickaxe(expected), Enchantments.FORTUNE, 3);
            int most = 0;
            int lowestXp = Integer.MAX_VALUE;
            int highestXp = Integer.MIN_VALUE;
            for (int draw = 0; draw < DRAWS; draw++) {
                List<ItemStack> drops = Block.getDrops(state, level, pos, null, null, fortune);
                helper.assertTrue(!drops.isEmpty() && drops.stream().allMatch(stack -> stack.is(drop)),
                        expected.id() + " with Fortune III drops at least one " + drop + ", not " + drops);
                most = Math.max(most, drops.stream().mapToInt(ItemStack::getCount).sum());
                int xp = state.getExpDrop(level, pos, null, null, plain);
                lowestXp = Math.min(lowestXp, xp);
                highestXp = Math.max(highestXp, xp);
            }
            helper.assertValueEqual(most, ore.fortune() ? 4 : 1, expected.id() + ": the most Fortune III gives");
            helper.assertValueEqual(lowestXp, ore.lowestXp(), expected.id() + ": its least experience");
            helper.assertValueEqual(highestXp, ore.highestXp(), expected.id() + ": its most experience");
        }
        helper.succeed();
    }

    /** A furnace and a blast furnace make of an ore's block what its content says; every ore is one to other mods too. */
    @QaGameTest
    public static void oresSmeltAndCountAsOres(GameTestHelper helper) {
        for (BlockExpectation expected : ores(helper)) {
            Block block = BuiltInRegistries.BLOCK.getValue(Identifier.parse(expected.id()));
            ItemStack stack = new ItemStack(block);
            // NeoForge's c:ores holds vanilla's ore tags, which our ores join; the gem ores name c:ores themselves.
            helper.assertTrue(block.defaultBlockState().is(Tags.Blocks.ORES) && stack.is(Tags.Items.ORES),
                    expected.id() + " and its item are in c:ores");
            assertCooks(helper, expected, RecipeType.SMELTING, 200);
            assertCooks(helper, expected, RecipeType.BLASTING, 100);
        }
        helper.succeed();
    }

    private static <T extends AbstractCookingRecipe> void assertCooks(GameTestHelper helper, BlockExpectation expected,
            RecipeType<T> type, int ticks) {
        OreExpectation ore = expected.ore();
        SingleRecipeInput input = new SingleRecipeInput(new ItemStack(item(expected.id())));
        T recipe = helper.getLevel().recipeAccess().getRecipeFor(type, input, helper.getLevel())
                .map(RecipeHolder::value).orElse(null);
        String what = expected.id() + " " + type;
        if (ore.smeltsTo().isEmpty()) {
            helper.assertTrue(recipe == null, what + ": makes nothing");
            return;
        }
        helper.assertTrue(recipe != null, what + ": has a recipe");
        helper.assertTrue(recipe.assemble(input).is(item(ore.smeltsTo())), what + ": makes " + ore.smeltsTo());
        helper.assertValueEqual(recipe.experience(), ore.smeltingXp(), what + ": experience");
        helper.assertValueEqual(recipe.cookingTime(), ticks, what + ": ticks");
    }

    private static List<BlockExpectation> ores(GameTestHelper helper) {
        List<BlockExpectation> ores =
                GeneratedBlockExpectations.BLOCKS.stream().filter(expected -> expected.ore() != null).toList();
        helper.assertFalse(ores.isEmpty(), "no ore expectations were generated");
        return ores;
    }

    /** What a player got for mining a block. */
    private record Mined(List<ItemStack> drops, boolean experience) {
    }

    private static Mined mine(GameTestHelper helper, ServerPlayer player, Block block, BlockPos pos, ItemStack tool) {
        ServerLevel level = helper.getLevel();
        level.setBlockAndUpdate(pos, block.defaultBlockState());
        player.setItemInHand(InteractionHand.MAIN_HAND, tool);
        helper.assertTrue(player.gameMode.destroyBlock(pos), "the player broke " + block);
        AABB around = new AABB(pos).inflate(1);
        List<ItemEntity> items = level.getEntitiesOfClass(ItemEntity.class, around);
        List<ExperienceOrb> orbs = level.getEntitiesOfClass(ExperienceOrb.class, around);
        Mined mined = new Mined(items.stream().map(entity -> entity.getItem().copy()).toList(), !orbs.isEmpty());
        items.forEach(ItemEntity::discard);
        orbs.forEach(ExperienceOrb::discard);
        return mined;
    }

    /** The weakest pickaxe that gets the block's drops: a wooden one unless the block has a tool tier. */
    private static ItemStack pickaxe(BlockExpectation expected) {
        boolean tier = expected.miningTags().stream().anyMatch(tag -> tag.startsWith("minecraft:needs_"));
        return new ItemStack(tier ? Items.DIAMOND_PICKAXE : Items.WOODEN_PICKAXE);
    }

    private static ItemStack enchanted(ServerLevel level, ItemStack stack, ResourceKey<Enchantment> enchantment, int rank) {
        stack.enchant(level.registryAccess().lookupOrThrow(Registries.ENCHANTMENT).getOrThrow(enchantment), rank);
        return stack;
    }

    private static Item item(String id) {
        return BuiltInRegistries.ITEM.getValue(Identifier.parse(id));
    }
}
