package io.github.matejkadlec.realmforge.progression;

import static org.junit.jupiter.api.Assertions.assertEquals;

import io.github.matejkadlec.realmforge.progression.RaidWaveTracker.Status;
import org.junit.jupiter.api.Test;

/** A raid's waves as {@link RaidWaves} sees them once a second (RLM-717). */
class RaidWaveTrackerTest {
    private final RaidWaveTracker tracker = new RaidWaveTracker();

    private int ongoing(int spawned, int alive) {
        return tracker.observe(spawned, alive, false, Status.ONGOING);
    }

    private int unloaded(int spawned, int alive) {
        return tracker.observe(spawned, alive, true, Status.ONGOING);
    }

    @Test
    void everyWaveIsDefeatedOnceAndInOrder() {
        assertEquals(0, ongoing(0, 0));
        for (int wave = 1; wave <= 3; wave++) {
            assertEquals(0, ongoing(wave, 4));
            assertEquals(0, ongoing(wave, 1));
            assertEquals(wave, ongoing(wave, 0));
            assertEquals(0, ongoing(wave, 0));
        }
        assertEquals(0, tracker.observe(3, 0, false, Status.WON), "the last wave was counted before the victory");
    }

    @Test
    void theLastWaveCountsAtTheVictoryAtTheLatest() {
        ongoing(2, 3);
        assertEquals(2, ongoing(2, 0));
        ongoing(3, 2);
        assertEquals(3, tracker.observe(3, 0, false, Status.WON));
        assertEquals(0, tracker.observe(3, 0, false, Status.WON));
    }

    @Test
    void aLostRaidsUnfinishedWaveDoesNotCount() {
        ongoing(1, 5);
        assertEquals(1, ongoing(1, 0));
        ongoing(2, 5);
        assertEquals(0, tracker.observe(2, 5, false, Status.OVER));
        assertEquals(0, tracker.observe(2, 0, false, Status.OVER));
    }

    @Test
    void aWaveKilledWithinASecondCounts() {
        ongoing(0, 0);
        assertEquals(1, ongoing(1, 0));
    }

    @Test
    void aRaiderWhoJoinsADefeatedWaveDoesNotCountItAgain() {
        ongoing(1, 1);
        assertEquals(1, ongoing(1, 0));
        ongoing(1, 1);
        assertEquals(0, ongoing(1, 0));
    }

    @Test
    void aLoadedRaidWaitsForItsRaiders() {
        assertEquals(0, ongoing(2, 0), "its raiders are not loaded yet");
        assertEquals(0, ongoing(2, 0));
        ongoing(2, 3);
        assertEquals(2, ongoing(2, 0));
    }

    @Test
    void aRaidLoadedAfterItsVictoryCountsNothing() {
        assertEquals(0, tracker.observe(3, 0, false, Status.WON));
    }

    @Test
    void aWaveWaitsForItsUnloadedRaiders() {
        ongoing(1, 3);
        assertEquals(0, unloaded(1, 1));
        assertEquals(0, unloaded(1, 0), "the others are only unloaded");
        ongoing(1, 2);
        assertEquals(1, ongoing(1, 0), "they came back and were killed");
    }

    @Test
    void aWaveTheRaidMovedOnFromDoesNotCount() {
        ongoing(1, 3);
        unloaded(1, 0);
        assertEquals(0, ongoing(2, 3));
        assertEquals(2, ongoing(2, 0));
    }

    @Test
    void theVictoryCountsTheLastWaveWhateverUnloaded() {
        ongoing(3, 2);
        unloaded(3, 0);
        assertEquals(3, tracker.observe(3, 0, true, Status.WON));
    }
}
