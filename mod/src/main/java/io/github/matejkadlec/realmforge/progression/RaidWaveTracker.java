package io.github.matejkadlec.realmforge.progression;

/**
 * When the waves of one raid are defeated (RLM-717): what {@link RaidWaves} sees of the raid once a second goes in, and
 * each defeated wave comes out once. A wave is defeated when none of its raiders is left, and a raid's last wave at the
 * latest when the raid is won.
 *
 * <p>A raid that was just loaded has no raiders until their chunks load, so "no raiders" alone says nothing: a wave
 * counts only once the tracker saw it spawn or saw raiders of it alive.
 */
final class RaidWaveTracker {
    /** How a raid stands, as far as its waves go. */
    enum Status {
        ONGOING,
        WON,
        /** Lost, or stopped. */
        OVER
    }

    private boolean seen;
    private boolean fought;
    private int spawned;
    private int defeated;

    /**
     * Takes what the raid is like now and returns the wave that was defeated since the last time, or 0 for none.
     *
     * @param groupsSpawned how many waves have spawned, the number of the current one
     * @param raidersAlive how many raiders are left
     */
    int observe(int groupsSpawned, int raidersAlive, Status status) {
        boolean first = !seen;
        seen = true;
        if (groupsSpawned > spawned) {
            spawned = groupsSpawned;
            fought = !first;
        }
        if (raidersAlive > 0) {
            fought = true;
        }
        boolean over = switch (status) {
            case ONGOING -> fought && raidersAlive == 0;
            // A raid first seen won was won before the server stopped, and its last wave counted then.
            case WON -> !first;
            case OVER -> false;
        };
        if (!over || spawned <= defeated) {
            return 0;
        }
        defeated = spawned;
        return spawned;
    }
}
