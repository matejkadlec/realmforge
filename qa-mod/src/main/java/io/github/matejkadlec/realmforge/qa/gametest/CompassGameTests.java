package io.github.matejkadlec.realmforge.qa.gametest;

import com.mojang.authlib.GameProfile;
import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.generated.GeneratedItems;
import io.github.matejkadlec.realmforge.loot.LootContainers;
import io.github.matejkadlec.realmforge.qa.RealmforgeQa;
import io.github.matejkadlec.realmforge.world.WorldRegistries;
import io.github.matejkadlec.realmforge.world.compass.CompassComponents;
import io.github.matejkadlec.realmforge.world.compass.CompassGoal;
import io.github.matejkadlec.realmforge.world.compass.CompassTarget;
import io.github.matejkadlec.realmforge.world.compass.WayfarersCompass;
import io.github.matejkadlec.realmforge.world.compass.WorldStructure;
import io.github.matejkadlec.realmforge.world.compass.net.CompassSearchingPayload;
import io.github.matejkadlec.realmforge.world.compass.net.OpenCompassPayload;
import java.util.ArrayList;
import java.util.List;
import java.util.Objects;
import java.util.Optional;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Registry;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.gametest.framework.GameTestSequence;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.RandomizableContainer;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.CraftingInput;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;

/**
 * RLM-319 (architecture 13.5, 15.7): the Wayfarer's Compass finds a place of every group, in the wilds
 * ({@link WildsDimension}), which are generated as Overworld is, and in Undervault; and the first loot container a player
 * opens outside a village holds the compass. That every structure of the pack has an entry to be found by is checked
 * against the mods' jars ({@code tools/tests/test_world_structures.py}).
 */
public final class CompassGameTests {
    private static final ResourceKey<Level> UNDERVAULT =
            ResourceKey.create(Registries.DIMENSION, Realmforge.id("stone"));
    /** A search takes up to some hundred ticks; the chunks it looks into are generated from nothing. */
    private static final int SEARCH_TICKS = 2000;
    private static final ResourceKey<LootTable> THREE_DIAMONDS =
            ResourceKey.create(Registries.LOOT_TABLE, RealmforgeQa.id("test/three_diamonds"));
    /** 27 stacks of one diamond. */
    private static final ResourceKey<LootTable> FULL_CHEST =
            ResourceKey.create(Registries.LOOT_TABLE, RealmforgeQa.id("test/full_chest"));

    private CompassGameTests() {
    }

    /** One group after another: what the needle points at is a structure of that group, which really starts there. */
    @QaGameTest(timeoutTicks = 12 * SEARCH_TICKS)
    public static void theCompassFindsAPlaceOfEveryGroupInOverworldsTerrain(GameTestHelper helper) {
        ServerPlayer player = wayfarer(helper, WildsDimension.LEVEL, "qa-compass-g");
        Registry<WorldStructure> places =
                helper.getLevel().registryAccess().lookupOrThrow(WorldRegistries.WORLD_STRUCTURE);
        List<Identifier> groups = helper.getLevel().registryAccess().lookupOrThrow(WorldRegistries.STRUCTURE_GROUP)
                .keySet().stream().sorted().toList();
        GameTestSequence sequence = helper.startSequence();
        for (Identifier group : groups) {
            CompassGoal goal = CompassGoal.group(group);
            sequence.thenExecute(() -> WayfarersCompass.search(player, goal, false))
                    .thenWaitUntil(() -> assertPointsAt(helper, player, goal))
                    .thenExecute(() -> helper.assertValueEqual(
                            Objects.requireNonNull(places.getValue(target(player).place())).group(), group,
                            "the group of the place found"));
        }
        sequence.thenExecute(() -> leave(player)).thenSucceed();
    }

    /** Every chapter 1 quest's place, by its own name: vanilla's locator misses those of Dungeons Enhanced. */
    @QaGameTest(timeoutTicks = 12 * SEARCH_TICKS)
    public static void theCompassFindsPlacesOfEveryStructureMod(GameTestHelper helper) {
        ServerPlayer player = wayfarer(helper, WildsDimension.LEVEL, "qa-compass-m");
        GameTestSequence sequence = helper.startSequence();
        for (String place : List.of("catacombs", "spider_cave", "large_dungeon", "tower_of_the_undead",
                "illager_hideout", "pillager_outpost", "illusioner_tower", "undead_crypt", "tome_tower")) {
            CompassGoal goal = CompassGoal.place(Realmforge.id(place));
            sequence.thenExecute(() -> WayfarersCompass.search(player, goal, false))
                    .thenWaitUntil(() -> assertPointsAt(helper, player, goal));
        }
        sequence.thenExecute(() -> leave(player)).thenSucceed();
    }

    /** Vanilla sets these onto the ground only as it places their blocks; the line under the crosshair names a height. */
    @QaGameTest(timeoutTicks = 7 * SEARCH_TICKS)
    public static void theCompassKnowsTheHeightOfWhatIsNotPlacedYet(GameTestHelper helper) {
        ServerPlayer player = wayfarer(helper, WildsDimension.LEVEL, "qa-compass-h");
        GameTestSequence sequence = helper.startSequence();
        for (String place : List.of("shipwreck", "ocean_ruin", "buried_treasure", "igloo", "desert_pyramid",
                "jungle_temple", "witch_hut")) {
            CompassGoal goal = CompassGoal.place(Realmforge.id(place));
            sequence.thenExecute(() -> WayfarersCompass.search(player, goal, false))
                    .thenWaitUntil(() -> assertPointsAt(helper, player, goal))
                    .thenExecute(() -> {
                        BlockPos found = target(player).position().pos();
                        // Carved and shaped, without the trees that count as ground later.
                        int ground = player.level().getChunk(found.getX() >> 4, found.getZ() >> 4, ChunkStatus.CARVERS)
                                .getHeight(Heightmap.Types.OCEAN_FLOOR_WG, found.getX(), found.getZ());
                        helper.assertTrue(Math.abs(found.getY() - ground) <= 2,
                                place + " is found at y " + found.getY() + ", the ground there is at y " + ground);
                    });
        }
        sequence.thenExecute(() -> leave(player)).thenSucceed();
    }

    @QaGameTest(timeoutTicks = 2 * SEARCH_TICKS)
    public static void theCompassFindsUndervaultsFossils(GameTestHelper helper) {
        ServerPlayer player = wayfarer(helper, UNDERVAULT, "qa-compass-u");
        CompassGoal goal = CompassGoal.place(Realmforge.id("fossil"));
        helper.startSequence()
                .thenExecute(() -> {
                    use(helper, player);
                    helper.assertValueEqual(QaPlayers.sentPayloads(player, OpenCompassPayload.class),
                            List.of(new OpenCompassPayload(List.of(goal.id()))), "the places the window offers here");
                    WayfarersCompass.search(player, goal, false);
                })
                .thenWaitUntil(() -> assertPointsAt(helper, player, goal))
                .thenExecute(() -> leave(player))
                .thenSucceed();
    }

    /** "Find Another" passes over what was found; Clear lets the needle turn aimlessly again. */
    @QaGameTest(timeoutTicks = 4 * SEARCH_TICKS)
    public static void findAnotherPassesOverWhatWasFound(GameTestHelper helper) {
        ServerPlayer player = wayfarer(helper, WildsDimension.LEVEL, "qa-compass-a");
        CompassGoal goal = CompassGoal.place(Realmforge.id("mineshaft"));
        List<CompassTarget> found = new ArrayList<>();
        helper.startSequence()
                .thenExecute(() -> WayfarersCompass.search(player, goal, false))
                .thenWaitUntil(() -> assertPointsAt(helper, player, goal))
                .thenExecute(() -> {
                    found.add(target(player));
                    QaPlayers.sentPayloads(player, CompassSearchingPayload.class);
                    WayfarersCompass.search(player, goal, true);
                })
                .thenWaitUntil(() -> helper.assertFalse(target(player).equals(found.getFirst()), "nothing new yet"))
                .thenExecute(() -> {
                    helper.assertValueEqual(QaPlayers.sentPayloads(player, CompassSearchingPayload.class),
                            List.of(new CompassSearchingPayload(Optional.of(goal)),
                                    new CompassSearchingPayload(Optional.empty())),
                            "what the client hears of the search");
                    assertPointsAt(helper, player, goal);
                    List<Long> chunks = target(player).found();
                    helper.assertValueEqual(chunks.size(), 2, "the finds the compass remembers");
                    helper.assertValueEqual(chunks.getFirst(), found.getFirst().found().getFirst(), "the first find");
                    helper.assertTrue(distance(player, chunks.get(0)) <= distance(player, chunks.get(1)),
                            "the nearer one is found first");
                    WayfarersCompass.clear(player);
                    ItemStack compass = WayfarersCompass.inHand(player);
                    helper.assertFalse(compass.has(CompassComponents.TARGET)
                            || compass.has(DataComponents.LODESTONE_TRACKER), "a cleared compass points nowhere");
                    leave(player);
                })
                .thenSucceed();
    }

    /** What a changed client may ask for: nothing of it starts a search. */
    @QaGameTest
    public static void theServerRefusesWhatCannotBeFound(GameTestHelper helper) {
        ServerPlayer player = wayfarer(helper, WildsDimension.LEVEL, "qa-compass-r");
        QaPlayers.sentPayloads(player, CompassSearchingPayload.class);
        for (CompassGoal goal : List.of(CompassGoal.place(Realmforge.id("no_such_place")),
                CompassGoal.group(Realmforge.id("no_such_group")), CompassGoal.place(Realmforge.id("dungeons")),
                CompassGoal.place(Realmforge.id("fossil")))) {
            WayfarersCompass.search(player, goal, false);
        }
        player.getInventory().clearContent();
        WayfarersCompass.search(player, CompassGoal.place(Realmforge.id("mineshaft")), false);
        WayfarersCompass.clear(player);
        helper.assertValueEqual(QaPlayers.sentPayloads(player, CompassSearchingPayload.class), List.of(),
                "the searches started");
        leave(player);
        helper.succeed();
    }

    @QaGameTest
    public static void theCompassIsCraftedRoundAVanillaCompass(GameTestHelper helper) {
        List<Item> grid = List.of(Items.CHISELED_STONE_BRICKS, Items.ROTTEN_FLESH, Items.CHISELED_STONE_BRICKS,
                Items.BONE, Items.COMPASS, Items.SPIDER_EYE,
                Items.CHISELED_STONE_BRICKS, Items.ENDER_PEARL, Items.CHISELED_STONE_BRICKS);
        CraftingInput input = CraftingInput.of(3, 3, grid.stream().map(ItemStack::new).toList());
        ItemStack made = helper.getLevel().recipeAccess().getRecipeFor(RecipeType.CRAFTING, input, helper.getLevel())
                .map(recipe -> recipe.value().assemble(input)).orElse(ItemStack.EMPTY);
        helper.assertTrue(made.is(GeneratedItems.WAYFARERS_COMPASS.get()) && made.getCount() == 1,
                "the recipe makes " + made);
        helper.succeed();
    }

    /** Each player's first container holds one, whatever its table, and no later one does. */
    @QaGameTest
    public static void aPlayersFirstLootContainerHoldsTheCompass(GameTestHelper helper) {
        ServerPlayer first = QaPlayers.loginOnPlatform(helper, "qa-compass-l1");
        ServerPlayer second = QaPlayers.loginOnPlatform(helper, "qa-compass-l2");
        ResourceKey<LootTable> village = vanilla("chests/village/village_weaponsmith");
        helper.assertValueEqual(compassesIn(helper, village, first), 0, "compasses in a village's chest");
        helper.assertValueEqual(compassesIn(helper, vanilla("entities/zombie"), first), 0,
                "compasses in loot that is no container's");
        helper.assertValueEqual(compassesIn(helper, THREE_DIAMONDS, null), 0, "compasses in a container nobody opens");
        helper.assertValueEqual(compassesIn(helper, THREE_DIAMONDS, first), 1, "compasses in the first container");
        helper.assertValueEqual(compassesIn(helper, THREE_DIAMONDS, first), 0, "compasses in the second container");
        helper.assertValueEqual(compassesIn(helper, vanilla("chests/simple_dungeon"), second), 1,
                "compasses in another player's first container");
        leave(first);
        leave(second);
        helper.succeed();
    }

    /** A container that its own loot fills leaves the compass to the next: a chest with 27 stacks, a pot with one. */
    @QaGameTest
    public static void aFullContainerLeavesTheCompassToTheNext(GameTestHelper helper) {
        ServerPlayer player = QaPlayers.loginOnPlatform(helper, "qa-compass-f");
        helper.assertValueEqual(compassesIn(helper, FULL_CHEST, player), 0, "compasses in a chest that is full");
        // Lootr's pot, which every loot pot of the world becomes: a right-click throws out what it rolled for the player.
        BlockPos at = new BlockPos(1, 1, 1);
        helper.setBlock(at, BuiltInRegistries.BLOCK.getValue(
                Identifier.fromNamespaceAndPath(LootContainers.LOOTR, "decorated_pot")));
        BlockPos pot = helper.absolutePos(at);
        helper.assertTrue(helper.getLevel().getBlockEntity(pot) instanceof RandomizableContainer, "Lootr has a pot");
        ((RandomizableContainer) helper.getLevel().getBlockEntity(pot)).setLootTable(THREE_DIAMONDS);
        player.gameMode.useItemOn(player, helper.getLevel(), ItemStack.EMPTY, InteractionHand.MAIN_HAND,
                new BlockHitResult(Vec3.atCenterOf(pot), Direction.UP, pot, false));
        helper.assertItemEntityCountIs(Items.DIAMOND, at, 3.0, 3);
        helper.assertItemEntityCountIs(GeneratedItems.WAYFARERS_COMPASS.get(), at, 3.0, 0);
        helper.assertValueEqual(compassesIn(helper, THREE_DIAMONDS, player), 1, "compasses in the chest after them");
        leave(player);
        helper.succeed();
    }

    /** A container in a village never counts, whatever its loot table: village mods bring tables of their own. */
    @QaGameTest(timeoutTicks = 3 * SEARCH_TICKS)
    public static void aVillagesContainersNeverHoldTheCompass(GameTestHelper helper) {
        ServerPlayer player = wayfarer(helper, WildsDimension.LEVEL, "qa-compass-v");
        CompassGoal goal = CompassGoal.place(Realmforge.id("village"));
        helper.startSequence()
                .thenExecute(() -> WayfarersCompass.search(player, goal, false))
                .thenWaitUntil(() -> assertPointsAt(helper, player, goal))
                .thenExecute(() -> {
                    BlockPos inVillage = target(player).position().pos();
                    helper.assertValueEqual(compassesIn(player.level(), THREE_DIAMONDS, player,
                            Vec3.atCenterOf(inVillage)), 0, "compasses in a container of a village");
                    helper.assertValueEqual(compassesIn(player.level(), THREE_DIAMONDS, player,
                            Vec3.atCenterOf(inVillage.above(200))), 1, "compasses in a container above the village");
                    leave(player);
                })
                .thenSucceed();
    }

    /** The needle follows the target, whose chunk holds a start of a structure that stands for the place. */
    private static void assertPointsAt(GameTestHelper helper, ServerPlayer player, CompassGoal goal) {
        CompassTarget target = target(player);
        helper.assertTrue(target != null && target.goal().equals(goal), "no " + goal.id() + " found yet");
        helper.assertValueEqual(target.position().dimension(), player.level().dimension(), "its dimension");
        ItemStack compass = WayfarersCompass.inHand(player);
        helper.assertValueEqual(Objects.requireNonNull(compass.get(DataComponents.LODESTONE_TRACKER)).target(),
                Optional.of(target.position()), "where the needle points");
        ChunkPos chunk = ChunkPos.unpack(target.found().getLast());
        ChunkAccess access = player.level().getChunk(chunk.x(), chunk.z(), ChunkStatus.STRUCTURE_STARTS);
        Registry<Structure> structures = player.level().registryAccess().lookupOrThrow(Registries.STRUCTURE);
        ResourceKey<WorldStructure> place = ResourceKey.create(WorldRegistries.WORLD_STRUCTURE, target.place());
        helper.assertTrue(access.getAllStarts().entrySet().stream().anyMatch(start -> start.getValue().isValid()
                        && structures.wrapAsHolder(start.getKey()).is(WorldStructure.structures(place))),
                "no " + target.place() + " starts in chunk " + chunk);
    }

    private static CompassTarget target(ServerPlayer player) {
        return WayfarersCompass.inHand(player).get(CompassComponents.TARGET);
    }

    private static double distance(ServerPlayer player, long chunk) {
        return Math.hypot(ChunkPos.unpack(chunk).x() - player.chunkPosition().x(),
                ChunkPos.unpack(chunk).z() - player.chunkPosition().z());
    }

    private static void use(GameTestHelper helper, ServerPlayer player) {
        QaPlayers.sentPayloads(player, OpenCompassPayload.class);
        helper.assertTrue(player.gameMode.useItem(player, player.level(), player.getMainHandItem(),
                InteractionHand.MAIN_HAND).consumesAction(), "using the compass does something");
    }

    /** A player with the compass in the main hand, high over the middle of a dimension. */
    private static ServerPlayer wayfarer(GameTestHelper helper, ResourceKey<Level> dimension, String name) {
        return QaPlayers.loginAt(level(helper, dimension), new GameProfile(UUID.randomUUID(), name),
                new Vec3(0.5, 200, 0.5), 0, player -> player.setItemInHand(InteractionHand.MAIN_HAND,
                        new ItemStack(GeneratedItems.WAYFARERS_COMPASS.get())));
    }

    private static ServerLevel level(GameTestHelper helper, ResourceKey<Level> dimension) {
        ServerLevel level = helper.getLevel().getServer().getLevel(dimension);
        helper.assertTrue(level != null, "the GameTest server has " + dimension.identifier());
        return level;
    }

    private static int compassesIn(GameTestHelper helper, ResourceKey<LootTable> table, ServerPlayer player) {
        return compassesIn(helper.getLevel(), table, player, helper.absoluteVec(QaPlayers.PLATFORM_MIDDLE));
    }

    /** How many compasses {@code table} gives {@code player} (or nobody) in a container at {@code at}. */
    private static int compassesIn(ServerLevel level, ResourceKey<LootTable> table, ServerPlayer player, Vec3 at) {
        LootParams params = new LootParams.Builder(level).withParameter(LootContextParams.ORIGIN, at)
                .withOptionalParameter(LootContextParams.THIS_ENTITY, player).create(LootContextParamSets.CHEST);
        return level.getServer().reloadableRegistries().getLootTable(table).getRandomItems(params).stream()
                .filter(stack -> stack.is(WayfarersCompass.COMPASSES)).mapToInt(ItemStack::getCount).sum();
    }

    private static ResourceKey<LootTable> vanilla(String path) {
        return ResourceKey.create(Registries.LOOT_TABLE, Identifier.withDefaultNamespace(path));
    }

    private static void leave(ServerPlayer player) {
        player.level().getServer().getPlayerList().remove(player);
    }
}
