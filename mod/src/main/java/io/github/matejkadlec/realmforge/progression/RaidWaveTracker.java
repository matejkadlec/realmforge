package io.github.matejkadlec.realmforge.progression;

/**
 * When the waves of one raid are defeated (RLM-717): what {@link RaidWaves} sees of the raid once a second goes in, and
 * each defeated wave comes out once. A wave is defeated when none of its raiders is left, and a raid's last wave at the
 * latest when the raid is won.
 *
 * <p>"No raiders" alone says nothing. A raid that was just loaded has none until their chunks load, so a wave counts only
 * once the tracker saw it spawn or saw raiders of it alive. And a raid lets go of raiders whose chunks unload, so a wave
 * with such raiders waits for them to come back, or for the victory, which the game itself declares.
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
     * @param raidersUnloaded whether raiders of this wave left the raid only because their chunks unloaded
     */
    int observe(int groupsSpawned, int raidersAlive, boolean raidersUnloaded, Status status) {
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
            case ONGOING -> fought && raidersAlive == 0 && !raidersUnloaded;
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
