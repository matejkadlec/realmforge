package io.github.matejkadlec.realmforge.qa.instance;

import com.mojang.logging.LogUtils;
import io.github.matejkadlec.realmforge.dungeon.instance.InstanceDimension;
import io.github.matejkadlec.realmforge.dungeon.instance.InstanceManager;
import io.github.matejkadlec.realmforge.dungeon.instance.Plot;
import io.github.matejkadlec.realmforge.dungeon.instance.PlotState;
import io.github.matejkadlec.realmforge.qa.mixin.ServerLevelAccessor;
import it.unimi.dsi.fastutil.longs.LongOpenHashSet;
import it.unimi.dsi.fastutil.longs.LongSet;
import java.util.stream.Collectors;
import net.minecraft.gametest.framework.GameTestServer;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.entity.PersistentEntitySectionManager;
import org.slf4j.Logger;

/**
 * Paces the GameTest server with the chunks plots load in the background. A plot asks for its chunks with a loading
 * ticket and holds each one once it has loaded, its entities included (architecture 15.5). A server gives that loading
 * 50 ms per tick, but the GameTest server runs its ticks back to back, hundreds a second when little else runs, so a
 * test's tick timeout is no time at all: the first use of a plot cell (seconds of chunk generation) outlasts it, and
 * so does a chunk's entities, which an IO thread reads (opening a new region file for a new cell) however many ticks
 * go by meanwhile. A busy disk then fails whichever test waits for a plot (RLM-677: "plot 1 is BUILDING on tick 602").
 *
 * <p>Before each of its ticks this loads the chunks plots still wait for, on the server thread as vanilla loads a
 * chunk it needs at once, and then waits for their entities as vanilla waits for a joining player's
 * ({@code ServerLevel#waitForEntities}), so a plot's wait costs no tick whatever the machine is busy with; the plots
 * ask and hold as they do elsewhere. What a test holds back ({@link HeldBackEntities}) still reads as not loaded to
 * the plots. Other servers are not touched.
 */
public final class GameTestChunkLoads {
    /**
     * How long one tick waits for the entities of the chunks it loaded, in real time: far longer than a read takes on a
     * busy machine, and an end for a read that never comes back, so a broken world fails its tests instead of
     * hanging the server.
     */
    private static final long ENTITY_WAIT_NANOS = 30_000_000_000L;
    private static final Logger LOGGER = LogUtils.getLogger();
    /** Chunks whose entities did not load in time: no later tick waits for them again. */
    private static final LongSet GAVE_UP = new LongOpenHashSet();

    private GameTestChunkLoads() {
    }

    /** Called at the start of every server tick. */
    public static void beforeTick(MinecraftServer server) {
        if (!(server instanceof GameTestServer)) {
            return;
        }
        InstanceManager manager = InstanceManager.get(server);
        ServerLevel level = InstanceDimension.level(server);
        if (manager == null || level == null) {
            return;
        }
        LongSet loading = new LongOpenHashSet();
        for (Plot plot : manager.plots()) {
            if (plot.state() == PlotState.FREE || plot.chunks().containsAll(plot.wantedChunks())) {
                continue;
            }
            for (long chunk : plot.wantedChunks()) {
                if (!plot.chunks().contains(chunk)) {
                    level.getChunk(ChunkPos.getX(chunk), ChunkPos.getZ(chunk));
                    loading.add(chunk);
                }
            }
        }
        loading.removeAll(GAVE_UP);
        if (!loading.isEmpty()) {
            waitForEntities(server, level, loading);
        }
    }

    /**
     * Waits until the entity manager has taken in the entities of every chunk in {@code loading}. A loaded chunk asks
     * for them in a task of its chunk source, an IO thread reads them, a server task hands them over, and the entity
     * manager takes them in; this runs those tasks and that last step instead of leaving them to later ticks.
     */
    private static void waitForEntities(MinecraftServer server, ServerLevel level, LongSet loading) {
        PersistentEntitySectionManager<Entity> entities = ((ServerLevelAccessor) level).realmforgeQa$entityManager();
        long deadline = System.nanoTime() + ENTITY_WAIT_NANOS;
        server.managedBlock(() -> {
            // The server runs a chunk source's tasks only while it has time left in its tick, and it rarely has.
            while (level.getChunkSource().pollTask()) {
                // Each call runs one task.
            }
            entities.processPendingLoads();
            loading.removeIf(entities::areEntitiesLoaded);
            return loading.isEmpty() || System.nanoTime() >= deadline;
        });
        if (!loading.isEmpty()) {
            GAVE_UP.addAll(loading);
            LOGGER.error("The entities of {} chunk(s) of {} did not load within {} s: {}; no tick waits for them again",
                    loading.size(), level.dimension().identifier(), ENTITY_WAIT_NANOS / 1_000_000_000L,
                    loading.longStream().mapToObj(chunk -> ChunkPos.unpack(chunk).toString())
                            .collect(Collectors.joining(", ")));
        }
    }
}
