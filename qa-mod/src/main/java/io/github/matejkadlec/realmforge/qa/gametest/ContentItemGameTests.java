package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.character.StatPoints;
import io.github.matejkadlec.realmforge.generated.GeneratedBlocks;
import io.github.matejkadlec.realmforge.generated.GeneratedItems;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedItemExpectations;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedItemExpectations.ItemExpectation;
import io.github.matejkadlec.realmforge.world.compass.WayfarersCompass;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.locale.Language;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.ItemLore;
import net.minecraft.world.item.crafting.CraftingInput;
import net.minecraft.world.item.crafting.CraftingRecipe;
import net.minecraft.world.item.crafting.Recipe;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.item.crafting.RecipeManager;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.block.Blocks;

/**
 * Checks that every item defined in {@code content/items/} is in the game exactly as the content says,
 * using expectations generated from the same YAML ({@link GeneratedItemExpectations}), and that a vanilla recipe
 * {@code content/recipes/} replaces makes its item the new way, and the Signet of the Undervault is crafted.
 *
 * <p>Coordinates are relative to the template's corner: its stone floor is at y = 0.
 */
public final class ContentItemGameTests {
    /** The item tag of every item {@code use}, as the core mod reads it. */
    private static final List<TagKey<Item>> USE_TAGS =
            List.of(StatPoints.UNLEARN_ITEMS, WayfarersCompass.COMPASSES);

    private ContentItemGameTests() {
    }

    @QaGameTest
    public static void contentItemsAreRegisteredWithTheirProperties(GameTestHelper helper) {
        helper.assertFalse(GeneratedItemExpectations.ITEMS.isEmpty(), "no item expectations were generated");
        for (ItemExpectation expected : GeneratedItemExpectations.ITEMS) {
            Identifier id = Identifier.parse(expected.id());
            helper.assertTrue(BuiltInRegistries.ITEM.containsKey(id), "item is not registered: " + id);
            Item item = BuiltInRegistries.ITEM.getValue(id);
            helper.assertValueEqual(new ItemStack(item).getMaxStackSize(), expected.maxStackSize(), id + " max stack size");
            helper.assertValueEqual(item.getDescriptionId(), expected.translationKey(), id + " translation key");
            if (!expected.useTag().isEmpty()) {
                assertUseTag(helper, id, item, Identifier.parse(expected.useTag()));
            }
        }
        helper.succeed();
    }

    /**
     * The item carries the tag of its use, and the core mod reads that tag: the generator's tag path and the mod's
     * {@code TagKey} cannot drift apart without this failing.
     */
    private static void assertUseTag(GameTestHelper helper, Identifier id, Item item, Identifier tag) {
        helper.assertTrue(USE_TAGS.stream().anyMatch(key -> key.location().equals(tag)),
                id + " has the use tag " + tag + ", which the core mod does not read");
        helper.assertTrue(new ItemStack(item).is(TagKey.create(Registries.ITEM, tag)),
                id + " is not in its use tag " + tag);
    }

    @QaGameTest
    public static void contentItemsAreListedInTheirCreativeTabs(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        CreativeModeTabs.tryRebuildTabContents(level.enabledFeatures(), true, level.registryAccess());
        for (ItemExpectation expected : GeneratedItemExpectations.ITEMS) {
            Item item = BuiltInRegistries.ITEM.getValue(Identifier.parse(expected.id()));
            for (String tabId : expected.creativeTabs()) {
                CreativeModeTab tab = BuiltInRegistries.CREATIVE_MODE_TAB.getValue(Identifier.parse(tabId));
                helper.assertTrue(tab != null, "unknown creative tab " + tabId);
                boolean listed = tab.getDisplayItems().stream().anyMatch(stack -> stack.is(item));
                helper.assertTrue(listed, expected.id() + " is not listed in creative tab " + tabId);
            }
        }
        helper.succeed();
    }

    /**
     * Copying the Netherite Upgrade Smithing Template takes Vaultstone instead of netherrack (Matěj, 2026-10-25,
     * RLM-447): our data pack replaces vanilla's recipe under its own id, so 7 diamonds, 1 Vaultstone and 1 template
     * make 2 templates, and netherrack in Vaultstone's place makes nothing.
     */
    @QaGameTest
    public static void copyingTheNetheriteTemplateTakesVaultstone(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        RecipeManager recipes = level.getServer().getRecipeManager();
        CraftingInput withVaultstone = templateCopy(GeneratedBlocks.VAULTSTONE_ITEM.get());
        Optional<RecipeHolder<CraftingRecipe>> recipe = recipes.getRecipeFor(RecipeType.CRAFTING, withVaultstone, level);
        helper.assertTrue(recipe.isPresent(), "7 diamonds, 1 Vaultstone and 1 template make a recipe");
        ResourceKey<Recipe<?>> vanillaId = ResourceKey.create(Registries.RECIPE,
                Identifier.withDefaultNamespace("netherite_upgrade_smithing_template"));
        helper.assertValueEqual(recipe.get().id(), vanillaId, "the recipe that copies the template");
        ItemStack made = recipe.get().value().assemble(withVaultstone);
        helper.assertTrue(made.is(Items.NETHERITE_UPGRADE_SMITHING_TEMPLATE) && made.getCount() == 2,
                "the copy makes 2 templates, not " + made);
        helper.assertTrue(recipes.getRecipeFor(RecipeType.CRAFTING, templateCopy(Items.NETHERRACK), level).isEmpty(),
                "netherrack no longer copies the template");
        helper.succeed();
    }

    /** Vanilla's shape of the template copy, with {@code middle} under the template. */
    private static CraftingInput templateCopy(Item middle) {
        return CraftingInput.of(3, 3, List.of(
                new ItemStack(Items.DIAMOND), new ItemStack(Items.NETHERITE_UPGRADE_SMITHING_TEMPLATE),
                new ItemStack(Items.DIAMOND),
                new ItemStack(Items.DIAMOND), new ItemStack(middle), new ItemStack(Items.DIAMOND),
                new ItemStack(Items.DIAMOND), new ItemStack(Items.DIAMOND), new ItemStack(Items.DIAMOND)));
    }

    /**
     * Done when of RLM-824: the Stone Signet Shard in the middle, 4 diamonds on the sides and 4 stone in the corners
     * make one Signet of the Undervault (Matěj, 2026-10-24, RLM-395). A twin's shard in the middle makes nothing, and
     * neither do the diamonds and the stone in each other's places.
     */
    @QaGameTest
    public static void theSignetOfTheUndervaultIsCraftedAroundItsShard(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        RecipeManager recipes = level.getServer().getRecipeManager();
        Item shard = GeneratedItems.STONE_SIGNET_SHARD.get();
        CraftingInput grid = signetGrid(Items.STONE, Items.DIAMOND, shard);
        Optional<RecipeHolder<CraftingRecipe>> recipe = recipes.getRecipeFor(RecipeType.CRAFTING, grid, level);
        helper.assertTrue(recipe.isPresent(), "the shard, 4 diamonds and 4 stone make a recipe");
        ItemStack made = recipe.get().value().assemble(grid);
        helper.assertTrue(made.is(GeneratedItems.UNDERVAULT_SIGNET.get()) && made.getCount() == 1,
                "the recipe makes 1 Signet of the Undervault, not " + made);
        helper.assertTrue(recipes.getRecipeFor(RecipeType.CRAFTING,
                signetGrid(Items.STONE, Items.DIAMOND, GeneratedItems.SUN_SIGNET_SHARD.get()), level).isEmpty(),
                "another realm's shard makes nothing");
        helper.assertTrue(recipes.getRecipeFor(RecipeType.CRAFTING,
                signetGrid(Items.DIAMOND, Items.STONE, shard), level).isEmpty(),
                "diamonds in the corners and stone on the sides make nothing");
        helper.succeed();
    }

    /** A signet's shape: {@code corner} in the corners, {@code side} on the sides and {@code middle} in the middle. */
    private static CraftingInput signetGrid(Item corner, Item side, Item middle) {
        return CraftingInput.of(3, 3, List.of(
                new ItemStack(corner), new ItemStack(side), new ItemStack(corner),
                new ItemStack(side), new ItemStack(middle), new ItemStack(side),
                new ItemStack(corner), new ItemStack(side), new ItemStack(corner)));
    }

    /** Done when of RLM-824: the Stone Signet Shard has its name, its flavor line, and lava does not take it. */
    @QaGameTest
    public static void theStoneSignetShardHasItsNameAndFlavorLine(GameTestHelper helper) {
        ItemStack shard = GeneratedItems.STONE_SIGNET_SHARD.toStack();
        helper.assertValueEqual(shard.getHoverName().getString(), "Stone Signet Shard", "the shard's name");
        String flavor = "item.realmforge.stone_signet_shard.flavor";
        helper.assertTrue(Language.getInstance().has(flavor), "the flavor line has an en_us text");
        List<String> lines = shard.getOrDefault(DataComponents.LORE, ItemLore.EMPTY).lines().stream()
                .map(Component::getString).toList();
        helper.assertValueEqual(lines, List.of(Language.getInstance().getOrDefault(flavor)), "the shard's tooltip lines");
        helper.assertTrue(shard.has(DataComponents.DAMAGE_RESISTANT), "fire and lava do not take the shard");
        helper.succeed();
    }

    /** The test item behaves like a normal item in the world: a hopper picks it up and moves it into a chest. */
    @QaGameTest
    public static void testItemMovesThroughHopperIntoChest(GameTestHelper helper) {
        BlockPos chest = new BlockPos(2, 1, 2);
        BlockPos hopper = chest.above();
        helper.setBlock(chest, Blocks.CHEST);
        helper.setBlock(hopper, Blocks.HOPPER); // default state faces down, into the chest
        helper.spawnItem(GeneratedItems.TEST_ITEM.get(), 2.5f, 3.5f, 2.5f);
        helper.succeedWhen(() -> helper.assertContainerContains(chest, GeneratedItems.TEST_ITEM.get()));
    }
}
