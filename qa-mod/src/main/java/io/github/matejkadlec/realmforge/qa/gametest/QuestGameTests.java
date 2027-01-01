package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.character.Characters;
import io.github.matejkadlec.realmforge.dungeon.instance.InstanceDimension;
import io.github.matejkadlec.realmforge.dungeon.instance.InstanceLayout;
import io.github.matejkadlec.realmforge.dungeon.instance.InstanceManager;
import io.github.matejkadlec.realmforge.dungeon.instance.Plot;
import io.github.matejkadlec.realmforge.dungeon.instance.PlotState;
import io.github.matejkadlec.realmforge.dungeon.instance.PortalLink;
import io.github.matejkadlec.realmforge.dungeon.instance.RoomPlacement;
import io.github.matejkadlec.realmforge.dungeon.plan.RoomRole;
import io.github.matejkadlec.realmforge.generated.GeneratedItems;
import io.github.matejkadlec.realmforge.generated.GeneratedSpells;
import io.github.matejkadlec.realmforge.progression.ProgressionStats;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedQuestBookExpectations;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedQuestBookExpectations.TaskSample;
import io.github.matejkadlec.realmforge.qa.instance.SpikeLayouts;
import io.github.matejkadlec.realmforge.spell.CastResult;
import io.github.matejkadlec.realmforge.spell.Casting;
import io.github.matejkadlec.realmforge.spell.Spell;
import io.github.matejkadlec.realmforge.spell.SpellAim;
import io.github.matejkadlec.realmforge.spell.SpellCaster;
import io.github.matejkadlec.realmforge.spell.SpellRegistries;
import io.github.matejkadlec.realmforge.spell.Spells;
import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Optional;
import java.util.Set;
import java.util.concurrent.atomic.AtomicReference;
import net.minecraft.advancements.AdvancementHolder;
import net.minecraft.core.BlockPos;
import net.minecraft.core.GlobalPos;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.stats.Stats;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.monster.zombie.Husk;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.phys.Vec3;

/**
 * Q1-2 (RLM-422): our mod reaches FTB Quests only through advancements and statistics (architecture 16, ADR 0006). The
 * pipeline writes an advancement for each sample of our quest tasks into the QA mod's data
 * ({@link GeneratedQuestBookExpectations#TASK_SAMPLES}), as it writes one for a quest's task into the core mod's; these
 * tests complete them through the game's own paths: a level-up, a dungeon run's completion and a cast. They count the
 * dungeons statistic, and compare the quest book FTB Quests loaded in the GameTest server, which loads the pack's mods
 * and gets the pack's config (ADR 0042), with the pipeline's.
 */
public final class QuestGameTests {
    private static final int TIMEOUT = 1200;
    /** The packages of the compile-only pack mods the lean dev client lacks: FTB's, and Apotheosis's with Placebo. */
    private static final List<String> PACK_MOD_PACKAGES = List.of("dev.ftb.", "dev.shadowsoffire.");
    private static final BlockPos PORTAL = new BlockPos(2, 1, 4);

    private QuestGameTests() {
    }

    /** A level task's advancement is done once the character reaches its level or a higher one. */
    @QaGameTest
    public static void levelTasksCompleteOnceTheLevelIsReached(GameTestHelper helper) {
        ServerPlayer player = StatPointsGameTests.loginWithCharacter(helper, "qa-quest-level");
        TaskSample sample = sample(helper, "level", true);
        int level = Integer.parseInt(sample.target());
        AdvancementHolder advancement = advancement(helper, sample);
        Characters.rewardXp(player, Characters.xpToReach(player, level - 1).orElseThrow());
        helper.assertValueEqual(Characters.level(player), level - 1, "the level below the task's");
        helper.assertFalse(isDone(player, advancement), "not done one level below");
        Characters.rewardXp(player, Characters.xpToReach(player, level + 1).orElseThrow()
                - Characters.data(player).totalXp());
        helper.assertValueEqual(Characters.level(player), level + 1, "two levels at once");
        helper.assertTrue(isDone(player, advancement), "done above the task's level too");
        CastGameTests.logout(player);
        helper.succeed();
    }

    /**
     * A completed run counts for each party member online: the statistic and the trigger with the run's dungeon type, so
     * both the dungeon's task and any dungeon's are done. A run of no type (a QA command's) completes only any
     * dungeon's, and a player outside the party gets nothing.
     */
    @QaGameTest(timeoutTicks = TIMEOUT)
    public static void completedDungeonRunsCountAndCompleteDungeonTasks(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        InstanceManager manager = InstanceManager.get(server);
        ServerPlayer player = StatPointsGameTests.loginWithCharacter(helper, "qa-quest-dungeon");
        ServerPlayer outsider = StatPointsGameTests.loginWithCharacter(helper, "qa-quest-outsider");
        TaskSample typed = sample(helper, "dungeon", true);
        AdvancementHolder typedTask = advancement(helper, typed);
        AdvancementHolder anyTask = advancement(helper, sample(helper, "dungeon", false));
        PortalLink link = new PortalLink(Identifier.parse(typed.target()),
                GlobalPos.of(helper.getLevel().dimension(), helper.absolutePos(PORTAL)));
        Plot portalRun = manager.open(SpikeLayouts.spike(), List.of(player.getUUID()), link, TIMEOUT);
        AtomicReference<Plot> untyped = new AtomicReference<>();

        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(portalRun.state() == PlotState.READY,
                        "plot is " + portalRun.state()))
                .thenExecute(() -> {
                    helper.assertTrue(manager.enter(player, portalRun), "the party member entered");
                    helper.assertValueEqual(completed(player), 0, "no dungeon completed yet");
                    helper.assertTrue(manager.complete(portalRun), "the run completed");
                    helper.assertValueEqual(completed(player), 1, "the statistic counts the run");
                    helper.assertTrue(isDone(player, typedTask), "the run's dungeon type's task is done");
                    helper.assertTrue(isDone(player, anyTask), "and any dungeon's");
                    helper.assertValueEqual(completed(outsider), 0, "a player outside the party gets nothing");
                    helper.assertFalse(isDone(outsider, anyTask), "nor any task");
                    manager.leave(player);
                })
                .thenWaitUntil(() -> helper.assertTrue(portalRun.state() == PlotState.FREE,
                        "plot is " + portalRun.state()))
                .thenExecute(() -> untyped.set(manager.open(SpikeLayouts.spike(), List.of(outsider.getUUID()))))
                .thenWaitUntil(() -> helper.assertTrue(untyped.get().state() == PlotState.ACTIVE,
                        "plot is " + untyped.get().state()))
                .thenExecute(() -> {
                    helper.assertTrue(manager.complete(untyped.get()), "the run of no type completed");
                    helper.assertValueEqual(completed(outsider), 1, "it counts too");
                    helper.assertTrue(isDone(outsider, anyTask), "any dungeon's task is done");
                    helper.assertFalse(isDone(outsider, typedTask), "the typed task is not");
                    manager.leave(outsider);
                })
                .thenWaitUntil(() -> helper.assertTrue(untyped.get().state() == PlotState.FREE,
                        "plot is " + untyped.get().state()))
                .thenExecute(() -> {
                    CastGameTests.logout(player);
                    CastGameTests.logout(outsider);
                })
                .thenSucceed();
    }

    /**
     * RLM-713: a party member who stands in a room of the task's role, in a run of its dungeon type, completes the
     * task; not in a room of another role, and not a player outside the party.
     */
    @QaGameTest(timeoutTicks = TIMEOUT)
    public static void enteringARoomOfTheRoleCompletesDungeonRoomTasks(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        InstanceManager manager = InstanceManager.get(server);
        ServerPlayer player = StatPointsGameTests.loginWithCharacter(helper, "qa-quest-room");
        ServerPlayer outsider = StatPointsGameTests.loginWithCharacter(helper, "qa-quest-stranger");
        TaskSample sample = sample(helper, "dungeon_room", true);
        AdvancementHolder task = advancement(helper, sample);
        String[] target = sample.target().split(" ");
        RoomRole role = RoomRole.valueOf(target[1].toUpperCase(Locale.ROOT));
        List<RoomPlacement> rooms = SpikeLayouts.spike().rooms();
        InstanceLayout layout = new InstanceLayout(List.of(rooms.get(0).withRole(RoomRole.ENTRANCE),
                rooms.get(1).withRole(RoomRole.HALLWAY), rooms.get(2).withRole(role)), Optional.empty());
        PortalLink link = new PortalLink(Identifier.parse(target[0]),
                GlobalPos.of(helper.getLevel().dimension(), helper.absolutePos(PORTAL)));
        Plot run = manager.open(layout, List.of(player.getUUID()), link, TIMEOUT);

        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(run.state() == PlotState.READY, "plot is " + run.state()))
                .thenExecute(() -> helper.assertTrue(manager.enter(player, run), "the party member entered"))
                .thenExecuteAfter(25, () -> {
                    helper.assertValueEqual(run.roleAt(player.blockPosition()), Optional.of(RoomRole.ENTRANCE),
                            "the room players arrive in");
                    helper.assertFalse(isDone(player, task), "the entrance is not the task's room");
                    standIn(server, outsider, run.rooms().get(2));
                    standIn(server, player, run.rooms().get(1));
                })
                .thenExecuteAfter(25, () -> {
                    helper.assertFalse(isDone(player, task), "nor is the corridor");
                    standIn(server, player, run.rooms().get(2));
                })
                .thenExecuteAfter(25, () -> {
                    helper.assertTrue(isDone(player, task), "the room of the role is");
                    helper.assertFalse(isDone(outsider, task), "a player outside the party gets nothing");
                    manager.leave(player);
                    CastGameTests.logout(player);
                    CastGameTests.logout(outsider);
                })
                .thenWaitUntil(() -> helper.assertTrue(run.state() == PlotState.FREE, "plot is " + run.state()))
                .thenSucceed();
    }

    /** Puts the player into the middle of a run's room. */
    private static void standIn(MinecraftServer server, ServerPlayer player, BoundingBox room) {
        Vec3 at = Vec3.atBottomCenterOf(room.getCenter());
        player.teleportTo(InstanceDimension.level(server), at.x, at.y, at.z, Set.of(), 0.0F, 0.0F, true);
    }

    /** An instant spell completes its spell's task and any spell's when it is cast. */
    @QaGameTest
    public static void castingAnInstantSpellCompletesSpellTasks(GameTestHelper helper) {
        ServerPlayer player = CastGameTests.caster(helper, "qa-quest-spell");
        TaskSample named = sample(helper, "spell", true);
        AdvancementHolder namedTask = advancement(helper, named);
        AdvancementHolder anyTask = advancement(helper, sample(helper, "spell", false));
        ResourceKey<Spell> spell = ResourceKey.create(SpellRegistries.SPELL, Identifier.parse(named.target()));
        CastGameTests.learn(helper, player, spell);
        // The sample is an instant spell a player casts on themselves, free or for mana, which the caster has
        // (generate/quests.py, castable_sample; RLM-472).
        helper.assertFalse(isDone(player, namedTask), "not done before the cast");
        CastResult result = SpellCaster.cast(player, spell, SpellAim.NONE);
        helper.assertTrue(result.success() && !result.begun(), named.target() + " was not cast at once: "
                + result.failure());
        helper.assertTrue(isDone(player, namedTask), "the spell's task is done");
        helper.assertTrue(isDone(player, anyTask), "and any spell's");
        CastGameTests.logout(player);
        helper.succeed();
    }

    /**
     * A cast time completes a spell task when it completes, not when it begins; a cancelled one never does. The test
     * spell {@code test_slow_bolt} takes 2 s.
     */
    @QaGameTest
    public static void aCastTimeCompletesSpellTasksOnlyWhenItCompletes(GameTestHelper helper) {
        ServerPlayer player = CastGameTests.caster(helper, "qa-quest-cast-time");
        ServerPlayer cancelled = CastGameTests.caster(helper, "qa-quest-cancelled");
        Husk husk = CastGameTests.husk(helper, new BlockPos(2, 1, 3));
        AdvancementHolder anyTask = advancement(helper, sample(helper, "spell", false));
        CastGameTests.learn(helper, player, GeneratedSpells.TEST_SLOW_BOLT);
        CastGameTests.learn(helper, cancelled, GeneratedSpells.TEST_SLOW_BOLT);
        CastGameTests.assertBegun(helper, player, GeneratedSpells.TEST_SLOW_BOLT, husk);
        CastGameTests.assertBegun(helper, cancelled, GeneratedSpells.TEST_SLOW_BOLT, husk);
        helper.assertFalse(isDone(player, anyTask), "a cast that only began is not done");
        Spells.cancelCast(cancelled);
        helper.runAfterDelay(50, () -> {
            helper.assertFalse(Casting.isCasting(player), "the cast is over");
            helper.assertTrue(isDone(player, anyTask), "the completed cast completes the task");
            helper.assertFalse(isDone(cancelled, anyTask), "the cancelled one does not");
            CastGameTests.logout(player);
            CastGameTests.logout(cancelled);
            helper.succeed();
        });
    }

    /** The pipeline's custom statistics are registered, and each has its {@code Stat}, which a stat task reads. */
    @QaGameTest
    public static void ourStatisticsAreRegistered(GameTestHelper helper) {
        helper.assertFalse(GeneratedQuestBookExpectations.CUSTOM_STATS.isEmpty(), "no custom statistic was generated");
        for (String name : GeneratedQuestBookExpectations.CUSTOM_STATS) {
            Identifier registered = BuiltInRegistries.CUSTOM_STAT.getValue(Identifier.parse(name));
            helper.assertTrue(registered != null, name + " is not registered");
            helper.assertTrue(Stats.CUSTOM.contains(registered), name + " has no Stat");
        }
        helper.assertTrue(BuiltInRegistries.CUSTOM_STAT.getValue(ProgressionStats.DUNGEONS_COMPLETED)
                == ProgressionStats.DUNGEONS_COMPLETED, "the registry holds the instance the game counts by");
        helper.succeed();
    }

    /**
     * The quest book FTB Quests loaded is the pipeline's: the same pages, each with its quests, and each quest with its
     * dependencies, tasks and rewards, by id and type, every reward per player and auto-claimed as the pipeline
     * says and every item reward with its item (architecture 16). The comparison and its FTB Quests types live in
     * {@link QuestBook}.
     */
    @QaGameTest
    public static void theLoadedQuestBookMatchesThePipeline(GameTestHelper helper) {
        QuestBook.assertMatchesThePipeline(helper);
        helper.succeed();
    }

    /**
     * FTB Quests reads what the pipeline writes for a page in a group, a page without one, a repeatable quest,
     * structure tasks (a structure, a tag, a list), kills by entity tag (RLM-712) and a quest shop (RLM-886): it loads
     * the pipeline's sample book, since no quest of {@code content/quests/} uses them yet.
     */
    @QaGameTest
    public static void ftbQuestsReadsTheSampleBook(GameTestHelper helper) {
        QuestBook.assertReadsTheSampleBook(helper);
        helper.succeed();
    }

    /** A purchase without a limit (RLM-886) takes its price every time, and nothing without enough coins. */
    @QaGameTest
    public static void anUnlimitedPurchaseIsBoughtAgainAndAgain(GameTestHelper helper) {
        ServerPlayer player = StatPointsGameTests.loginWithCharacter(helper, "qa-shop-unlimited");
        QuestBook.SampleShop shop = new QuestBook.SampleShop(helper, player);
        int bread = count(player, Items.BREAD);
        give(player, GeneratedItems.COPPER_COIN.get(), 50);
        for (int purchase = 1; purchase <= 2; purchase++) {
            helper.assertTrue(shop.trade("sample_bread"), "purchase " + purchase + " with enough coins");
            helper.assertValueEqual(count(player, Items.BREAD), bread + purchase, "the bread after a purchase");
            helper.assertValueEqual(count(player, GeneratedItems.COPPER_COIN.get()), 50 - 20 * purchase,
                    "the coins after a purchase");
            helper.assertFalse(shop.isCompleted("sample_bread"), "a purchase without a limit starts over");
        }
        helper.assertFalse(shop.trade("sample_bread"), "a third purchase with 10 of the 20 coins it costs");
        helper.assertValueEqual(count(player, Items.BREAD), bread + 2, "the bread without enough coins");
        CastGameTests.logout(player);
        helper.succeed();
    }

    /**
     * A rising price (RLM-886): 50 copper, doubled by every purchase, so the third takes four times the first's, up to
     * the cap of 300, at which the last one is bought again and again. Each opens with the one before it.
     */
    @QaGameTest
    public static void aRisingPriceDoublesUpToItsCap(GameTestHelper helper) {
        ServerPlayer player = StatPointsGameTests.loginWithCharacter(helper, "qa-shop-rising");
        QuestBook.SampleShop shop = new QuestBook.SampleShop(helper, player);
        Item copper = GeneratedItems.COPPER_COIN.get();
        Item silver = GeneratedItems.SILVER_COIN.get();
        int paper = count(player, Items.PAPER);
        give(player, copper, 50);
        give(player, silver, 9);
        List<String> purchases = List.of("sample_paper", "sample_paper_2", "sample_paper_3", "sample_paper_4");
        for (String later : purchases.subList(1, 4)) {
            helper.assertFalse(shop.isOpen(later), later + " waits for the purchase before it");
        }
        int[] silverLeft = {9, 8, 6, 3};
        for (int i = 0; i < purchases.size(); i++) {
            helper.assertTrue(shop.trade(purchases.get(i)), purchases.get(i) + " with enough coins");
            helper.assertValueEqual(count(player, Items.PAPER), paper + i + 1, "the paper after " + purchases.get(i));
            helper.assertValueEqual(count(player, copper), 0, "the copper after " + purchases.get(i));
            helper.assertValueEqual(count(player, silver), silverLeft[i], "the silver after " + purchases.get(i));
        }
        helper.assertFalse(shop.trade("sample_paper"), "the first price is paid once");
        helper.assertTrue(shop.trade("sample_paper_4"), "the purchase at the cap repeats");
        helper.assertValueEqual(count(player, silver), 0, "the silver after the second purchase at the cap");
        helper.assertValueEqual(count(player, Items.PAPER), paper + 5, "the paper after five purchases");
        CastGameTests.logout(player);
        helper.succeed();
    }

    /** A free first purchase (RLM-886) gives its item once to a player without a coin; the next one takes the price. */
    @QaGameTest
    public static void aFreeFirstPurchaseIsFreeOnce(GameTestHelper helper) {
        ServerPlayer player = StatPointsGameTests.loginWithCharacter(helper, "qa-shop-free");
        QuestBook.SampleShop shop = new QuestBook.SampleShop(helper, player);
        Item copper = GeneratedItems.COPPER_COIN.get();
        int compasses = count(player, Items.COMPASS);
        helper.assertValueEqual(count(player, copper), 0, "the coins of a new player");
        helper.assertFalse(shop.isOpen("sample_compass_2"), "the paid purchase waits for the free one");
        helper.assertTrue(shop.trade("sample_compass"), "the free purchase without a coin");
        helper.assertValueEqual(count(player, Items.COMPASS), compasses + 1, "the compasses after the free purchase");
        helper.assertFalse(shop.trade("sample_compass"), "a second free purchase");
        helper.assertValueEqual(count(player, Items.COMPASS), compasses + 1, "the free purchase comes once");
        helper.assertFalse(shop.trade("sample_compass_2"), "a paid purchase without a coin");
        give(player, copper, 30);
        helper.assertTrue(shop.trade("sample_compass_2"), "a paid purchase with its price");
        helper.assertValueEqual(count(player, copper), 0, "the coins after the paid purchase");
        helper.assertValueEqual(count(player, Items.COMPASS), compasses + 2, "the compasses after the paid purchase");
        CastGameTests.logout(player);
        helper.succeed();
    }

    /** A sale (RLM-886) takes its 64 items and pays its coins, as often as the player has the items. */
    @QaGameTest
    public static void aSaleTakesItemsAndPaysCoinsEveryTime(GameTestHelper helper) {
        ServerPlayer player = StatPointsGameTests.loginWithCharacter(helper, "qa-shop-sale");
        QuestBook.SampleShop shop = new QuestBook.SampleShop(helper, player);
        give(player, Items.ROTTEN_FLESH, 130);
        for (int sale = 1; sale <= 2; sale++) {
            helper.assertTrue(shop.trade("sample_flesh"), "sale " + sale);
            helper.assertValueEqual(count(player, Items.ROTTEN_FLESH), 130 - 64 * sale, "the flesh after a sale");
            helper.assertValueEqual(count(player, GeneratedItems.SILVER_COIN.get()), sale, "the silver of a sale");
            helper.assertValueEqual(count(player, GeneratedItems.COPPER_COIN.get()), 10 * sale, "the copper of a sale");
        }
        helper.assertFalse(shop.trade("sample_flesh"), "a sale of the 2 left");
        helper.assertValueEqual(count(player, GeneratedItems.SILVER_COIN.get()), 2, "the silver after two sales");
        CastGameTests.logout(player);
        helper.succeed();
    }

    private static int count(ServerPlayer player, Item item) {
        return player.getInventory().countItem(item);
    }

    private static void give(ServerPlayer player, Item item, int count) {
        for (int left = count; left > 0; left -= item.getDefaultMaxStackSize()) {
            player.getInventory().add(new ItemStack(item, Math.min(left, item.getDefaultMaxStackSize())));
        }
    }

    /** The structure tag the pipeline writes for a structure task's list holds the listed structures. */
    @QaGameTest
    public static void aStructureTasksListIsATagOfItsStructures(GameTestHelper helper) {
        Registry<Structure> structures = helper.getLevel().registryAccess().lookupOrThrow(Registries.STRUCTURE);
        helper.assertFalse(GeneratedQuestBookExpectations.SAMPLE_STRUCTURE_TAGS.isEmpty(),
                "no sample tag was generated");
        GeneratedQuestBookExpectations.SAMPLE_STRUCTURE_TAGS.forEach((tag, expected) -> {
            List<String> loaded = structures.get(TagKey.create(Registries.STRUCTURE, Identifier.parse(tag)))
                    .stream().flatMap(holders -> holders.stream())
                    .map(holder -> holder.unwrapKey().orElseThrow().identifier().toString()).sorted().toList();
            helper.assertValueEqual(loaded, expected, "the structures of " + tag);
        });
        helper.succeed();
    }

    /**
     * No GameTest class names a type of a compile-only pack mod (FTB Quests, FTB Library, FTB Teams; Apotheosis,
     * Apothic Attributes, Placebo) in its methods' signatures, lambdas included: the QA mod lists those methods when it
     * is constructed ({@link QaGameTests}), which resolves those types, and the lean dev client ({@code -PleanClient})
     * has none of these mods, so it would not start. Such a type belongs in a helper class that a test calls, as
     * {@link QuestBook} and {@link ApotheosisLoot} are.
     */
    @QaGameTest
    public static void gameTestClassesNameNoPackModTypeInTheirMethods(GameTestHelper helper) {
        for (Class<?> holder : QaGameTests.holders()) {
            for (Method method : holder.getDeclaredMethods()) {
                List<Class<?>> types = new ArrayList<>(List.of(method.getParameterTypes()));
                types.add(method.getReturnType());
                for (Class<?> type : types) {
                    helper.assertFalse(PACK_MOD_PACKAGES.stream().anyMatch(type.getTypeName()::startsWith),
                            holder.getSimpleName() + "#" + method.getName() + " names " + type.getTypeName());
                }
            }
        }
        helper.succeed();
    }

    /** The sample of a kind with a target (a level always has one), or the one for any. */
    static TaskSample sample(GameTestHelper helper, String kind, boolean targeted) {
        return GeneratedQuestBookExpectations.TASK_SAMPLES.stream()
                .filter(sample -> sample.kind().equals(kind) && sample.target().isEmpty() != targeted)
                .findFirst()
                .orElseThrow(() -> new IllegalStateException("no " + kind + " task sample was generated"));
    }

    static AdvancementHolder advancement(GameTestHelper helper, TaskSample sample) {
        AdvancementHolder advancement = helper.getLevel().getServer().getAdvancements()
                .get(Identifier.parse(sample.advancement()));
        helper.assertTrue(advancement != null, "the sample advancement " + sample.advancement() + " is not loaded");
        return advancement;
    }

    static boolean isDone(ServerPlayer player, AdvancementHolder advancement) {
        return player.getAdvancements().getOrStartProgress(advancement).isDone();
    }

    static int completed(ServerPlayer player) {
        return player.getStats().getValue(Stats.CUSTOM.get(ProgressionStats.DUNGEONS_COMPLETED));
    }
}
