package io.github.matejkadlec.realmforge.world.compass;

import static org.junit.jupiter.api.Assertions.assertEquals;

import io.github.matejkadlec.realmforge.Realmforge;
import io.github.matejkadlec.realmforge.testing.RoundTrip;
import io.github.matejkadlec.realmforge.world.compass.net.ClearCompassPayload;
import io.github.matejkadlec.realmforge.world.compass.net.CompassSearchingPayload;
import io.github.matejkadlec.realmforge.world.compass.net.OpenCompassPayload;
import io.github.matejkadlec.realmforge.world.compass.net.SearchPlacePayload;
import java.util.List;
import java.util.Optional;
import java.util.stream.LongStream;
import net.minecraft.core.BlockPos;
import net.minecraft.core.GlobalPos;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import org.junit.jupiter.api.Test;

/** RLM-319: what a Wayfarer's Compass keeps, and what its window and the server tell each other. */
class CompassTargetTest {
    private static final CompassGoal DUNGEONS = CompassGoal.group(Realmforge.id("dungeons"));
    private static final CompassTarget TARGET = new CompassTarget(DUNGEONS, Realmforge.id("catacombs"),
            GlobalPos.of(Level.OVERWORLD, new BlockPos(-1200, -20, 345)), List.of(5L, new ChunkPos(-75, 21).pack()));

    @Test
    void theTargetSurvivesSavingAndSending() {
        assertEquals(TARGET, RoundTrip.nbt(CompassTarget.CODEC, TARGET));
        assertEquals(TARGET, RoundTrip.json(CompassTarget.CODEC, TARGET));
        assertEquals(TARGET, RoundTrip.stream(CompassTarget.STREAM_CODEC, TARGET));
    }

    @Test
    void theOldestFindIsForgottenFirst() {
        ChunkPos chunk = new ChunkPos(3, 4);
        assertEquals(List.of(1L, chunk.pack()), CompassTarget.remembering(List.of(1L), chunk));
        List<Long> full = LongStream.range(0, CompassTarget.MAX_FOUND).boxed().toList();
        List<Long> next = CompassTarget.remembering(full, chunk);
        assertEquals(CompassTarget.MAX_FOUND, next.size());
        assertEquals(1L, next.getFirst());
        assertEquals(chunk.pack(), next.getLast());
    }

    @Test
    void thePayloadsSurviveSending() {
        OpenCompassPayload open = new OpenCompassPayload(List.of(Realmforge.id("fossil"), Realmforge.id("village")));
        assertEquals(open, RoundTrip.stream(OpenCompassPayload.STREAM_CODEC, open));
        SearchPlacePayload search = new SearchPlacePayload(DUNGEONS, true);
        assertEquals(search, RoundTrip.stream(SearchPlacePayload.STREAM_CODEC, search));
        for (CompassSearchingPayload searching : List.of(new CompassSearchingPayload(Optional.of(DUNGEONS)),
                new CompassSearchingPayload(Optional.empty()))) {
            assertEquals(searching, RoundTrip.stream(CompassSearchingPayload.STREAM_CODEC, searching));
        }
        assertEquals(ClearCompassPayload.INSTANCE,
                RoundTrip.stream(ClearCompassPayload.STREAM_CODEC, ClearCompassPayload.INSTANCE));
    }

    /** As the pipeline writes them: a place names its group by the bare id. */
    @Test
    void aPlacesGroupIsOurs() {
        WorldStructure place = RoundTrip.parseSnbt(WorldStructure.CODEC,
                "{name: 'a', realm: 'overworld', group: 'dungeons', title: 'b'}").getOrThrow();
        assertEquals(new WorldStructure("a", "b", Realmforge.id("dungeons")), place);
        assertEquals(place, RoundTrip.json(WorldStructure.CODEC, place));
    }
}
