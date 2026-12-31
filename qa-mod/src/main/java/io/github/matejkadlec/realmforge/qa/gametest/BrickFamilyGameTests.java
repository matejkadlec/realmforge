package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.Realmforge;
import java.util.Arrays;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.CraftingInput;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.item.crafting.SingleRecipeInput;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SlabBlock;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.WallBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.SlabType;
import net.minecraft.world.level.block.state.properties.WallSide;

/**
 * The Bricks family of the custom stones (RLM-619): in the game, every recipe vanilla has for Stone Bricks works for
 * each of Undervault's stones, at the crafting table, the stonecutter and the furnace, and the stairs, slab and wall
 * behave as vanilla's. {@link ContentBlockGameTests} checks every member's properties and drops.
 */
public final class BrickFamilyGameTests {
    private static final List<String> STONES = List.of("vaultstone", "coreslate", "siltstone", "mottlestone");

    private BrickFamilyGameTests() {
    }

    @QaGameTest
    public static void everyStoneHasTheStoneBricksRecipes(GameTestHelper helper) {
        for (String stone : STONES) {
            Item rock = item(stone);
            Item bricks = item(stone + "_bricks");
            Item stairs = item(stone + "_brick_stairs");
            Item slab = item(stone + "_brick_slab");
            Item wall = item(stone + "_brick_wall");
            Item chiseled = item("chiseled_" + stone + "_bricks");
            Item mossy = item("mossy_" + stone + "_bricks");
            assertMade(helper, crafted(helper, 2, rock, rock, rock, rock), bricks, 4);
            assertMade(helper, crafted(helper, 3, bricks, null, null, bricks, bricks, null, bricks, bricks, bricks),
                    stairs, 4);
            assertMade(helper, crafted(helper, 3, bricks, bricks, bricks), slab, 6);
            assertMade(helper, crafted(helper, 3, bricks, bricks, bricks, bricks, bricks, bricks), wall, 6);
            assertMade(helper, crafted(helper, 1, slab, slab), chiseled, 1);
            assertMade(helper, crafted(helper, 2, bricks, Items.VINE), mossy, 1);
            assertMade(helper, crafted(helper, 2, bricks, Items.MOSS_BLOCK), mossy, 1);

            SingleRecipeInput furnace = new SingleRecipeInput(new ItemStack(bricks));
            ItemStack smelted = helper.getLevel().recipeAccess()
                    .getRecipeFor(RecipeType.SMELTING, furnace, helper.getLevel())
                    .map(recipe -> recipe.value().assemble(furnace)).orElse(ItemStack.EMPTY);
            assertMade(helper, smelted, item("cracked_" + stone + "_bricks"), 1);

            Map<Item, Integer> fromBricks = Map.of(stairs, 1, slab, 2, wall, 1, chiseled, 1);
            helper.assertValueEqual(cut(helper, bricks), fromBricks, "what the stonecutter cuts from " + bricks);
            Map<Item, Integer> fromStone = Map.of(bricks, 1, stairs, 1, slab, 2, wall, 1, chiseled, 1);
            helper.assertValueEqual(cut(helper, rock), fromStone, "what the stonecutter cuts from " + rock);
        }
        helper.succeed();
    }

    @QaGameTest
    public static void stairsSlabsAndWallsBehaveAsVanillas(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        BlockPos west = new BlockPos(1, 1, 2);
        BlockPos east = new BlockPos(2, 1, 2);
        for (String stone : STONES) {
            Block slab = block(stone + "_brick_slab");
            Block wall = block(stone + "_brick_wall");
            helper.assertTrue(slab instanceof SlabBlock && wall instanceof WallBlock
                    && block(stone + "_brick_stairs") instanceof StairBlock, stone + ": vanilla's block classes");

            BlockState twoSlabs = slab.defaultBlockState().setValue(SlabBlock.TYPE, SlabType.DOUBLE);
            int dropped = Block.getDrops(twoSlabs, level, helper.absolutePos(west), null, null,
                    new ItemStack(Items.IRON_PICKAXE)).stream().mapToInt(ItemStack::getCount).sum();
            helper.assertValueEqual(dropped, 2, "slabs a double " + slab + " drops");

            // Walls of two stones side by side join, which they do by vanilla's tag.
            Block other = block(STONES.get((STONES.indexOf(stone) + 1) % STONES.size()) + "_brick_wall");
            helper.setBlock(west, other);
            helper.setBlock(east, wall.defaultBlockState()
                    .updateShape(level, level, helper.absolutePos(east), Direction.WEST, helper.absolutePos(west),
                            other.defaultBlockState(), level.getRandom()));
            helper.assertValueEqual(helper.getBlockState(east).getValue(WallBlock.WEST), WallSide.LOW,
                    "the side of " + wall + " towards " + other);
        }
        helper.succeed();
    }

    private static Item item(String id) {
        return BuiltInRegistries.ITEM.getOptional(Realmforge.id(id)).orElseThrow();
    }

    private static Block block(String id) {
        return BuiltInRegistries.BLOCK.getOptional(Realmforge.id(id)).orElseThrow();
    }

    /** What the crafting table makes of the grid, {@code width} wide, rows from the top; null is an empty slot. */
    private static ItemStack crafted(GameTestHelper helper, int width, Item... grid) {
        List<ItemStack> stacks = Arrays.stream(grid)
                .map(item -> item == null ? ItemStack.EMPTY : new ItemStack(item)).toList();
        CraftingInput input = CraftingInput.of(width, grid.length / width, stacks);
        return helper.getLevel().recipeAccess().getRecipeFor(RecipeType.CRAFTING, input, helper.getLevel())
                .map(recipe -> recipe.value().assemble(input)).orElse(ItemStack.EMPTY);
    }

    /** Everything of ours the stonecutter offers for the item, with its amounts. */
    private static Map<Item, Integer> cut(GameTestHelper helper, Item from) {
        SingleRecipeInput input = new SingleRecipeInput(new ItemStack(from));
        return helper.getLevel().recipeAccess().recipeMap()
                .getRecipesFor(RecipeType.STONECUTTING, input, helper.getLevel())
                .map(RecipeHolder::value).map(recipe -> recipe.assemble(input))
                .filter(made -> id(made.getItem()).getNamespace().equals(Realmforge.MOD_ID))
                .collect(Collectors.toMap(ItemStack::getItem, ItemStack::getCount));
    }

    private static Identifier id(Item item) {
        return BuiltInRegistries.ITEM.getKey(item);
    }

    private static void assertMade(GameTestHelper helper, ItemStack made, Item item, int count) {
        helper.assertTrue(made.is(item) && made.getCount() == count,
                "the recipe makes " + count + " " + id(item) + ", not " + made);
    }
}
