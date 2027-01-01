package io.github.matejkadlec.realmforge.qa.gametest;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.boss.Boss;
import io.github.matejkadlec.realmforge.boss.BossMob;
import io.github.matejkadlec.realmforge.boss.BossRegistries;
import io.github.matejkadlec.realmforge.dungeon.instance.AltarUse;
import io.github.matejkadlec.realmforge.dungeon.instance.DataMarker;
import io.github.matejkadlec.realmforge.dungeon.instance.InstanceDimension;
import io.github.matejkadlec.realmforge.dungeon.instance.InstanceLayout;
import io.github.matejkadlec.realmforge.dungeon.instance.InstanceManager;
import io.github.matejkadlec.realmforge.dungeon.instance.LairBoss;
import io.github.matejkadlec.realmforge.dungeon.instance.Plot;
import io.github.matejkadlec.realmforge.dungeon.instance.PlotState;
import io.github.matejkadlec.realmforge.dungeon.instance.PortalLink;
import io.github.matejkadlec.realmforge.dungeon.instance.RoomPlacement;
import io.github.matejkadlec.realmforge.dungeon.plan.RoomRole;
import io.github.matejkadlec.realmforge.dungeon.portal.BossAltarBlock;
import io.github.matejkadlec.realmforge.generated.GeneratedBlocks;
import io.github.matejkadlec.realmforge.generated.GeneratedItems;
import io.github.matejkadlec.realmforge.mob.MobLevels;
import io.github.matejkadlec.realmforge.qa.RealmforgeQa;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedQuestBookExpectations.TaskSample;
import io.github.matejkadlec.realmforge.qa.instance.SpikeLayouts;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Optional;
import java.util.OptionalInt;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicReference;
import net.minecraft.advancements.AdvancementHolder;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.GlobalPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.permissions.PermissionSet;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;

/**
 * RLM-741 (architecture 15.5): a run that ends in a boss's lair is completed by its boss's death, and a boss that is
 * called comes once, at the altar. No dungeon type ends in a lair yet, so the layout is made here: the spike's start
 * room, then the QA lair ({@code tools/realmforge_tools/generate/gametest.py}), with the boss framework's test titan.
 */
public final class BossAltarGameTests {
    private static final int TIMEOUT = 1200;
    private static final int LAIR = 1;
    private static final int LEVEL = 14;
    private static final ResourceKey<Boss> TITAN =
            ResourceKey.create(BossRegistries.BOSS, Realmforge.id("test_titan"));

    private BossAltarGameTests() {
    }

    /** The whole run: the altar calls the boss once, the stone is kept, and the boss's death completes the run. */
    @QaGameTest(timeoutTicks = TIMEOUT)
    public static void theAltarCallsTheBossOnceAndItsDeathCompletesTheRun(GameTestHelper helper) {
        ServerPlayer player = login(helper, "qa-altar");
        ServerPlayer outsider = login(helper, "qa-altar-out");
        TaskSample sample = QuestGameTests.sample(helper, "dungeon", true);
        AdvancementHolder task = QuestGameTests.advancement(helper, sample);
        PortalLink link = new PortalLink(Identifier.parse(sample.target()),
                GlobalPos.of(helper.getLevel().dimension(), helper.absolutePos(new BlockPos(2, 1, 2))));
        Run run = open(helper, called(false), link, player);

        helper.startSequence()
                .thenWaitUntil(() -> run.assertState(PlotState.READY))
                .thenExecute(() -> {
                    helper.assertTrue(run.manager.enter(player, run.plot), "the party entered");
                    run.assertAltar(true);
                    helper.assertTrue(run.level.getBlockState(run.bossSpot()).isAir(), "the boss marker leaves air");
                    helper.assertTrue(run.bosses().isEmpty(), "the boss came before it was called");

                    helper.assertValueEqual(run.use(player), AltarUse.Outcome.NEEDS_ITEM, "no stone in hand");
                    hold(outsider, InteractionHand.MAIN_HAND);
                    helper.assertValueEqual(run.use(outsider), AltarUse.Outcome.SILENT, "the altar for a stranger");
                    helper.assertTrue(run.bosses().isEmpty(), "the boss came for nothing");

                    hold(player, InteractionHand.MAIN_HAND);
                    run.click(player);
                    BossMob boss = run.boss();
                    helper.assertTrue(boss.position().closerThan(Vec3.atBottomCenterOf(run.bossSpot()), 0.01),
                            "the boss stands at " + boss.position());
                    helper.assertTrue(Math.abs(boss.getYRot() - 90.0F) < 0.01F,
                            "the boss looks west at the altar, not at yaw " + boss.getYRot());
                    helper.assertValueEqual(MobLevels.level(boss), OptionalInt.of(LEVEL), "the boss's level");
                    helper.assertTrue(boss.requiresCustomPersistence(), "the boss may despawn");
                    helper.assertValueEqual(player.getMainHandItem().getCount(), 1, "stones left");
                    run.assertAltar(false);

                    run.click(player);
                    helper.assertValueEqual(run.use(player), AltarUse.Outcome.SPENT, "a spent altar");
                    helper.assertTrue(run.boss() == boss, "a second use changed the boss");
                    run.assertState(PlotState.ACTIVE);

                    boss.kill(run.level);
                    run.assertState(PlotState.COMPLETED);
                    helper.assertValueEqual(QuestGameTests.completed(player), 1, "the run counts once");
                    helper.assertTrue(QuestGameTests.isDone(player, task), "the dungeon's quest task is done");
                    helper.assertValueEqual(QuestGameTests.completed(outsider), 0, "it counts for the party alone");
                    helper.assertValueEqual(run.use(player), AltarUse.Outcome.SPENT, "the altar after the fight");
                    run.assertAltar(false);
                    run.manager.release(run.plot);
                })
                .thenWaitUntil(() -> run.assertState(PlotState.FREE))
                .thenExecute(() -> {
                    helper.assertTrue(run.plot.boss().isEmpty(), "a free plot remembers no boss");
                    CastGameTests.logout(player);
                    CastGameTests.logout(outsider);
                })
                .thenSucceed();
    }

    /** {@code consume: true} uses up one of the items, from the off hand as well. */
    @QaGameTest(timeoutTicks = TIMEOUT)
    public static void aDungeonMayUseUpTheItemThatCallsItsBoss(GameTestHelper helper) {
        ServerPlayer player = login(helper, "qa-altar-consume");
        Run run = open(helper, called(true), null, player);

        helper.startSequence()
                .thenWaitUntil(() -> run.assertState(PlotState.ACTIVE))
                .thenExecute(() -> {
                    hold(player, InteractionHand.OFF_HAND);
                    helper.assertValueEqual(run.use(player), AltarUse.Outcome.CALLED, "the altar with the stone");
                    run.boss();
                    helper.assertTrue(player.getOffhandItem().isEmpty(), "the stone is used up");
                    run.manager.release(run.plot);
                })
                .thenWaitUntil(() -> run.assertState(PlotState.FREE))
                .thenExecute(() -> CastGameTests.logout(player))
                .thenSucceed();
    }

    /** Without {@code summon}, the boss waits in its lair, no altar stands there, and its death completes the run. */
    @QaGameTest(timeoutTicks = TIMEOUT)
    public static void aBossNobodyCallsIsThereFromTheStart(GameTestHelper helper) {
        ServerPlayer player = login(helper, "qa-altar-none");
        Run run = open(helper, new LairBoss(TITAN, Optional.empty()), null, player);

        helper.startSequence()
                .thenWaitUntil(() -> run.assertState(PlotState.ACTIVE))
                .thenExecute(() -> {
                    helper.assertTrue(run.level.getBlockState(run.altar()).isAir(), "the altar marker leaves air");
                    BossMob boss = run.boss();
                    helper.assertValueEqual(run.plot.boss(), Optional.of(boss.getUUID()), "the run's boss");
                    helper.assertValueEqual(MobLevels.level(boss), OptionalInt.of(LEVEL), "the boss's level");
                    hold(player, InteractionHand.MAIN_HAND);
                    helper.assertValueEqual(run.use(player), AltarUse.Outcome.SILENT, "there is nothing to use");
                    helper.getLevel().getServer().getCommands().performPrefixedCommand(player.createCommandSourceStack()
                            .withPermission(PermissionSet.ALL_PERMISSIONS), "qa dungeon ending");
                    helper.assertTrue(run.plot.endingRoom().orElseThrow().isInside(player.blockPosition()),
                            "/qa dungeon ending moved to " + player.blockPosition().toShortString());
                    boss.kill(run.level);
                    run.assertState(PlotState.COMPLETED);
                    run.manager.release(run.plot);
                })
                .thenWaitUntil(() -> run.assertState(PlotState.FREE))
                .thenExecute(() -> CastGameTests.logout(player))
                .thenSucceed();
    }

    /**
     * Matěj's decision of 2026-12-28: a boss that kills the whole party stays, heals and goes back to its first
     * phase, the altar stays dark, and the player who comes back from the entrance fights the same boss without
     * calling it again.
     */
    @QaGameTest(timeoutTicks = TIMEOUT)
    public static void aBossThatKillsThePartyWaitsForItsReturn(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        ServerPlayer player = login(helper, "qa-altar-death");
        Run run = open(helper, called(false), null, player);
        AtomicReference<BossMob> called = new AtomicReference<>();
        AtomicReference<ServerPlayer> back = new AtomicReference<>();

        helper.startSequence()
                .thenWaitUntil(() -> run.assertState(PlotState.ACTIVE))
                .thenExecute(() -> {
                    hold(player, InteractionHand.MAIN_HAND);
                    run.standByTheBoss(player);
                    helper.assertValueEqual(run.use(player), AltarUse.Outcome.CALLED, "the altar with the stone");
                    called.set(run.boss());
                })
                .thenWaitUntil(() -> helper.assertTrue(called.get().home().isPresent(), "the boss has no home yet"))
                .thenExecute(() -> {
                    called.get().setTarget(player);
                    called.get().setHealth(called.get().getMaxHealth() * 0.4F);
                })
                .thenWaitUntil(() -> helper.assertTrue(called.get().phaseIndex() > 0, "the boss is in its first phase"))
                .thenExecute(() -> {
                    player.hurtServer(run.level, run.level.damageSources().mobAttack(called.get()), Float.MAX_VALUE);
                    helper.assertTrue(player.isDeadOrDying(), "the player survived the boss");
                    back.set(server.getPlayerList().respawn(player, false, Entity.RemovalReason.KILLED));
                    // As the game's respawn packet does: a teleport moves the connection's player.
                    player.connection.player = back.get();
                    Vec3 entrance = Vec3.atBottomCenterOf(run.plot.origin().offset(SpikeLayouts.ENTRANCE));
                    helper.assertTrue(back.get().level() == run.level
                                    && back.get().position().closerThan(entrance, 0.01),
                            "the player respawned at " + back.get().position() + ", not at the run's entrance");
                })
                .thenWaitUntil(() -> {
                    BossMob boss = run.boss();
                    helper.assertTrue(boss == called.get(), "another boss stands in the lair");
                    helper.assertValueEqual(boss.phaseIndex(), 0, "the boss's phase after its fight");
                    helper.assertTrue(boss.getHealth() == boss.getMaxHealth(), "the boss has " + boss.getHealth());
                    helper.assertTrue(boss.position().closerThan(Vec3.atBottomCenterOf(run.bossSpot()), 1.0),
                            "the boss waits at " + boss.position());
                })
                .thenExecute(() -> {
                    run.assertState(PlotState.ACTIVE);
                    run.assertAltar(false);
                    hold(back.get(), InteractionHand.MAIN_HAND);
                    helper.assertValueEqual(run.use(back.get()), AltarUse.Outcome.SPENT, "the altar after the death");
                    run.standByTheBoss(back.get());
                })
                .thenWaitUntil(() -> helper.assertTrue(run.boss().getTarget() == back.get(),
                        "the boss does not fight the player who came back"))
                .thenExecute(() -> {
                    run.boss().kill(run.level);
                    run.assertState(PlotState.COMPLETED);
                    run.manager.release(run.plot);
                })
                .thenWaitUntil(() -> run.assertState(PlotState.FREE))
                .thenExecute(() -> {
                    helper.assertTrue(called.get().isRemoved(), "the end of the run left the boss");
                    CastGameTests.logout(back.get());
                })
                .thenSucceed();
    }

    /** An altar outside a dungeon calls nothing. */
    @QaGameTest
    public static void anAltarOutsideADungeonIsSilent(GameTestHelper helper) {
        BlockPos pos = new BlockPos(2, 1, 2);
        helper.setBlock(pos, GeneratedBlocks.GATEWRIGHT_ALTAR.get());
        ServerPlayer player = login(helper, "qa-altar-outside");
        hold(player, InteractionHand.MAIN_HAND);
        InstanceManager manager = InstanceManager.get(helper.getLevel().getServer());
        helper.assertValueEqual(manager.useAltar(player, helper.absolutePos(pos)).outcome(), AltarUse.Outcome.SILENT,
                "an altar in the Overworld");
        helper.assertBlockProperty(pos, BossAltarBlock.LIT, true);
        CastGameTests.logout(player);
        helper.succeed();
    }

    // ---- Helpers ----

    /** A survival player with a character: creative ones use no item up, and no boss attacks them. */
    private static ServerPlayer login(GameTestHelper helper, String name) {
        ServerPlayer player = StatPointsGameTests.loginWithCharacter(helper, name);
        player.setGameMode(GameType.SURVIVAL);
        return player;
    }

    private static LairBoss called(boolean consume) {
        return new LairBoss(TITAN,
                Optional.of(new LairBoss.Summon(GeneratedItems.WEIGHING_STONE.getId(), consume)));
    }

    private static void hold(ServerPlayer player, InteractionHand hand) {
        player.setItemInHand(hand, new ItemStack(GeneratedItems.WEIGHING_STONE.get()));
    }

    private static Run open(GameTestHelper helper, LairBoss lair, PortalLink link, ServerPlayer... party) {
        MinecraftServer server = helper.getLevel().getServer();
        InstanceManager manager = InstanceManager.get(server);
        helper.assertTrue(manager != null, "the GameTest world has no realmforge:instances dimension");
        List<RoomPlacement> rooms = new ArrayList<>(SpikeLayouts.row(1, false).rooms());
        rooms.add(new RoomPlacement(RealmforgeQa.id("lair"), new BlockPos(15, 0, -3), Rotation.NONE));
        InstanceLayout layout = new InstanceLayout(rooms, Optional.empty(), Optional.of(
                new InstanceLayout.Ending(LAIR, RoomRole.BOSS, Optional.empty(), Optional.of(lair))));
        List<UUID> members = Arrays.stream(party).map(Entity::getUUID).toList();
        Plot plot = manager.open(layout, members, link, 20L * TIMEOUT, OptionalInt.of(LEVEL));
        return new Run(helper, manager, InstanceDimension.level(server), plot);
    }

    private record Run(GameTestHelper helper, InstanceManager manager, ServerLevel level, Plot plot) {
        BlockPos altar() {
            return marker(DataMarker.Kind.ALTAR);
        }

        BlockPos bossSpot() {
            return marker(DataMarker.Kind.BOSS);
        }

        private BlockPos marker(DataMarker.Kind kind) {
            return plot.origin().offset(plot.marker(kind, LAIR).orElseThrow().pos());
        }

        List<BossMob> bosses() {
            return level.getEntitiesOfClass(BossMob.class, AABB.of(plot.endingRoom().orElseThrow()));
        }

        /** The one boss in the lair. */
        BossMob boss() {
            List<BossMob> bosses = bosses();
            helper.assertValueEqual(bosses.size(), 1, "bosses in the lair");
            return bosses.getFirst();
        }

        AltarUse.Outcome use(ServerPlayer player) {
            return manager.useAltar(player, altar()).outcome();
        }

        /** Right-clicks the altar with what the player holds, as the game does. */
        void click(ServerPlayer player) {
            BlockHitResult hit = new BlockHitResult(Vec3.atCenterOf(altar()), Direction.WEST, altar(), false);
            helper.assertTrue(player.gameMode.useItemOn(player, level, player.getMainHandItem(),
                    InteractionHand.MAIN_HAND, hit).consumesAction(), "the altar took no click");
        }

        /** Three blocks in front of the boss's spot, as a player whose client has loaded the level. */
        void standByTheBoss(ServerPlayer player) {
            Vec3 spot = Vec3.atBottomCenterOf(bossSpot().west(3));
            player.teleportTo(level, spot.x, spot.y, spot.z, Set.of(), -90.0F, 0.0F, true);
            player.connection.markClientLoaded();
            player.hasChangedDimension();
            helper.assertTrue(player.position().closerThan(spot, 0.01), "the player stands at " + player.position());
        }

        void assertState(PlotState state) {
            helper.assertTrue(plot.state() == state, "plot is " + plot.state() + ", not " + state);
        }

        void assertAltar(boolean lit) {
            BlockState state = level.getBlockState(altar());
            helper.assertTrue(state.is(GeneratedBlocks.GATEWRIGHT_ALTAR.get()), "at the altar marker stands " + state);
            helper.assertValueEqual(state.getValue(BossAltarBlock.LIT), lit, "the altar is lit");
        }
    }
}
