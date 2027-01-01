package io.github.matejkadlec.realmforge.dungeon.instance;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.mojang.serialization.JsonOps;
import io.github.matejkadlec.realmforge.boss.BossRegistries;
import io.github.matejkadlec.realmforge.dungeon.plan.RoomRole;
import java.util.List;
import java.util.Optional;
import java.util.OptionalInt;
import java.util.OptionalLong;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.GlobalPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.phys.Vec3;
import org.junit.jupiter.api.Test;

class PlotTest {
    private static final UUID PLAYER = UUID.fromString("00000000-0000-0000-0000-000000000001");
    private static final InstanceLayout LAYOUT = new InstanceLayout(
            List.of(new RoomPlacement(Identifier.parse("realmforge_qa:spike/start"), BlockPos.ZERO,
                            Rotation.NONE),
                    new RoomPlacement(Identifier.parse("realmforge_qa:spike/hall"), new BlockPos(15, 0, -8),
                            Rotation.CLOCKWISE_90)),
            Optional.of(new BlockPos(14, 1, 7)));
    private static final List<BoundingBox> ROOMS =
            List.of(new BoundingBox(0, 64, 0, 14, 70, 14), new BoundingBox(-22, 64, 15, 8, 76, 45));
    private static final List<DataMarker> MARKERS = List.of(
            new DataMarker(DataMarker.Kind.ENTRANCE, 0, new BlockPos(7, 1, 7)),
            new DataMarker(DataMarker.Kind.EXIT, 1, new BlockPos(-12, 1, 30)));

    @Test
    void aBuildingPlotSurvivesSavingWithItsProgress() {
        Plot plot = new Plot(3);
        plot.startBuilding(LAYOUT, ROOMS, MARKERS, List.of(PLAYER), 7L, null, null, null, null);
        plot.advance();
        plot.advance();

        Plot loaded = reload(plot);

        assertEquals(3, loaded.id());
        assertEquals(PlotState.BUILDING, loaded.state());
        assertEquals(LAYOUT, loaded.layout().orElseThrow());
        assertEquals(ROOMS, loaded.rooms());
        assertEquals(MARKERS, loaded.markers());
        assertEquals(Optional.empty(), loaded.spawn(), "players arrive somewhere only once the rooms stand");
        assertEquals(2, loaded.step());
        assertEquals(List.of(PLAYER), loaded.party());
        assertEquals(plot.units(), loaded.units(), "the same work list is rebuilt after a restart");
        assertEquals(loaded.units().size() - 2, loaded.recorder().finish().units(),
                "a resumed job reports only the units left after the saved step");
    }

    @Test
    void aBuiltPlotKeepsItsSpawnAndMustBeClearedOfItsRoomsAndTheirMargin() {
        Plot plot = new Plot(0);
        plot.startBuilding(LAYOUT, ROOMS, MARKERS, List.of(PLAYER), 7L, null, null, null, null);
        Vec3 spawn = new Vec3(7.5, 1, 7.5);
        plot.finishBuilding(spawn);
        assertEquals(PlotState.READY, plot.state());
        assertEquals(PlotWork.withMargin(ROOMS), plot.dirty());
        assertEquals(Optional.of(spawn), reload(plot).spawn());
        assertEquals(Optional.of(MARKERS.get(1)), plot.marker(DataMarker.Kind.EXIT, 1));
        assertEquals(Optional.empty(), plot.marker(DataMarker.Kind.EXIT, 0));

        plot.startClosing();
        assertEquals(PlotState.CLOSING, plot.state());
        assertEquals(0, plot.step());
        assertTrue(plot.party().isEmpty() && plot.rooms().isEmpty() && plot.markers().isEmpty());
        assertEquals(Optional.empty(), plot.spawn());
        assertEquals(PlotWork.units(PlotWork.withMargin(ROOMS), List.of()), plot.units());

        plot.free();
        assertEquals(PlotState.FREE, plot.state());
        assertTrue(plot.dirty().isEmpty());
        assertTrue(plot.wantedChunks().isEmpty(), "a free plot holds no chunks");
    }

    @Test
    void closingAnUnfinishedBuildAlsoClearsItsRoomsAndTheirMargin() {
        Plot plot = new Plot(0);
        plot.startBuilding(LAYOUT, ROOMS, MARKERS, List.of(PLAYER), 7L, null, null, null, null);
        plot.advance();
        plot.startClosing();
        assertEquals(PlotWork.withMargin(ROOMS), plot.dirty());
    }

    @Test
    void closingABuildBeforeAnyUnitRanClearsNothing() {
        Plot plot = new Plot(0);
        plot.startBuilding(LAYOUT, ROOMS, MARKERS, List.of(PLAYER), 7L, null, null, null, null);
        plot.startClosing();
        assertEquals(List.of(), plot.dirty());
        assertEquals(List.of(), plot.units(), "nothing to clear, so the plot is free at its next turn");
        assertTrue(plot.wantedChunks().isEmpty(), "and loads no chunk for it");
    }

    @Test
    void aPlotWantsTheChunksOfItsRoomsWithTheirMarginFromOpeningToClosing() {
        Plot plot = new Plot(0);
        plot.startBuilding(LAYOUT, ROOMS, MARKERS, List.of(PLAYER), 7L, null, null, null, null);
        assertEquals(PlotWork.chunks(PlotWork.withMargin(ROOMS)), plot.wantedChunks());
        assertTrue(plot.wantedChunks().size() > PlotWork.chunks(ROOMS).size(),
                "the margin reaches into chunks the rooms do not touch");
        plot.finishBuilding(Vec3.ZERO);
        assertEquals(PlotWork.chunks(PlotWork.withMargin(ROOMS)), plot.wantedChunks());
        plot.startClosing();
        assertEquals(PlotWork.chunks(PlotWork.withMargin(ROOMS)), plot.wantedChunks());
    }

    @Test
    void aCompletedRunStaysPlayableAndCompleted() {
        Plot plot = new Plot(0);
        plot.startBuilding(LAYOUT, ROOMS, MARKERS, List.of(PLAYER), 7L, null, null, null, null);
        plot.finishBuilding(Vec3.ZERO);
        plot.activate();
        assertEquals(PlotState.ACTIVE, plot.state());
        plot.complete();
        plot.activate();
        assertEquals(PlotState.COMPLETED, plot.state(), "a player who comes back does not undo the completion");
        assertTrue(plot.state().isPlayable());
        assertFalse(plot.state().hasWork());
        assertEquals(PlotState.COMPLETED, reload(plot).state());
    }

    @Test
    void aPortalRunKeepsItsRunItsPortalAndItsTimerUntilItCloses() {
        PortalLink portal = new PortalLink(Identifier.parse("realmforge:test_dungeon"),
                GlobalPos.of(Level.OVERWORLD, new BlockPos(10, 70, -4)));
        Plot plot = new Plot(2);
        plot.startBuilding(LAYOUT, ROOMS, MARKERS, List.of(PLAYER), 42L, portal, 36_000L, null, null);
        Plot loaded = reload(plot);
        assertEquals(42L, loaded.run());
        assertEquals(Optional.of(portal), loaded.portal());
        assertEquals(OptionalLong.of(36_000L), loaded.closesAt());

        plot.finishBuilding(Vec3.ZERO);
        plot.activate();
        plot.complete();
        plot.setClosesAt(500L);
        assertEquals(OptionalLong.of(500L), reload(plot).closesAt(), "completing sets a new close time");

        plot.startClosing();
        assertEquals(0L, plot.run(), "a closing plot holds no run, so no portal leads to it");
        assertEquals(Optional.empty(), plot.portal());
        assertEquals(OptionalLong.empty(), reload(plot).closesAt());
    }

    @Test
    void aRunWithoutAPortalHasNoTimer() {
        Plot plot = new Plot(0);
        plot.startBuilding(LAYOUT, ROOMS, MARKERS, List.of(PLAYER), 1L, null, null, null, null);
        Plot loaded = reload(plot);
        assertEquals(Optional.empty(), loaded.portal());
        assertEquals(OptionalLong.empty(), loaded.closesAt());
    }

    @Test
    void aRunKeepsItsLevelUntilItCloses() {
        Plot plot = new Plot(0);
        plot.startBuilding(LAYOUT, ROOMS, MARKERS, List.of(PLAYER), 3L, null, null, 25, null);
        assertEquals(OptionalInt.of(25), reload(plot).level(), "the level is saved with the run");
        plot.finishBuilding(Vec3.ZERO);
        plot.activate();
        assertEquals(OptionalInt.of(25), reload(plot).level(), "and held while it is played");

        plot.startClosing();
        assertEquals(OptionalInt.empty(), plot.level(), "a closing plot holds no run, so no level");
        assertEquals(OptionalInt.empty(), reload(plot).level());
    }

    @Test
    void aRunKeepsItsDungeonTypeUntilItCloses() {
        Identifier type = Identifier.parse("realmforge:test_dungeon");
        Plot plot = new Plot(0);
        plot.startBuilding(LAYOUT, ROOMS, MARKERS, List.of(PLAYER), 3L, null, null, 25, type);
        assertEquals(Optional.of(type), reload(plot).dungeonType(), "a resumed build still gives its rooms the biome");
        plot.finishBuilding(Vec3.ZERO);
        assertEquals(Optional.of(type), reload(plot).dungeonType());

        plot.startClosing();
        assertEquals(Optional.empty(), plot.dungeonType(), "clearing gives the void back, whatever the type");
        assertEquals(Optional.empty(), reload(plot).dungeonType());
    }

    /** RLM-744: the room that ends a run and its reward survive a restart, so its reward chest still completes it. */
    @Test
    void aRunKeepsTheRoomThatEndsItUntilItCloses() {
        InstanceLayout.Ending ending = new InstanceLayout.Ending(1, RoomRole.TREASURE, Optional.of(ResourceKey.create(
                Registries.LOOT_TABLE, Identifier.parse("realmforge:dungeon/test/reward"))), Optional.empty());
        InstanceLayout layout = new InstanceLayout(LAYOUT.rooms(), LAYOUT.lookAt(), Optional.of(ending));
        Plot plot = new Plot(0);
        plot.startBuilding(layout, ROOMS, MARKERS, List.of(PLAYER), 4L, null, null, null, null);
        Plot loaded = reload(plot);
        assertEquals(layout, loaded.layout().orElseThrow());
        assertEquals(Optional.of(ROOMS.get(1)), loaded.endingRoom());

        plot.startClosing();
        assertEquals(Optional.empty(), plot.endingRoom());
        plot.startBuilding(LAYOUT, ROOMS, MARKERS, List.of(PLAYER), 5L, null, null, null, null);
        assertEquals(Optional.empty(), plot.endingRoom(), "a layout that no room ends");
    }

    /** RLM-741: a restart keeps a lair's boss, so its altar stays spent and its death still completes the run. */
    @Test
    void aRunKeepsItsBossUntilItCloses() {
        LairBoss lair = new LairBoss(ResourceKey.create(BossRegistries.BOSS, Identifier.parse("realmforge:test_titan")),
                Optional.of(new LairBoss.Summon(Identifier.parse("realmforge:weighing_stone"), true)));
        InstanceLayout layout = new InstanceLayout(LAYOUT.rooms(), LAYOUT.lookAt(), Optional.of(
                new InstanceLayout.Ending(1, RoomRole.BOSS, Optional.empty(), Optional.of(lair))));
        Plot plot = new Plot(0);
        plot.startBuilding(layout, ROOMS, MARKERS, List.of(PLAYER), 6L, null, null, null, null);
        assertEquals(layout, reload(plot).layout().orElseThrow());
        assertEquals(Optional.empty(), reload(plot).boss(), "nobody called it yet");
        plot.finishBuilding(Vec3.ZERO);
        UUID boss = new UUID(7, 41);
        plot.setBoss(boss);
        assertEquals(Optional.of(boss), reload(plot).boss());
        plot.complete();
        assertEquals(Optional.of(boss), reload(plot).boss(), "a dead boss leaves the altar spent");

        plot.startClosing();
        assertEquals(Optional.empty(), reload(plot).boss());
    }

    @Test
    void aRunOpenedWithoutADungeonTypeHasNoLevel() {
        Plot plot = new Plot(0);
        plot.startBuilding(LAYOUT, ROOMS, MARKERS, List.of(PLAYER), 1L, null, null, null, null);
        assertEquals(OptionalInt.empty(), reload(plot).level());
    }

    private static Plot reload(Plot plot) {
        return Plot.CODEC.parse(JsonOps.INSTANCE, Plot.CODEC.encodeStart(JsonOps.INSTANCE, plot).getOrThrow())
                .getOrThrow();
    }
}
