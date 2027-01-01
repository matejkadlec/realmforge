package io.github.matejkadlec.realmforge.progression;

import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.raid.Raid;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Tells players' advancements which waves of a raid they helped defeat (RLM-717, architecture 16), for
 * {@link RaidWaveDefeatedTrigger}: no event says so. It looks at every active raid once a second.
 */
public final class RaidWaves {
    /** How often the raids are looked at, in ticks: a wave is followed by 15 seconds of peace, or by the victory. */
    private static final int INTERVAL = 20;

    /** What was seen of each raid, until the game drops the raid; {@code Raid} compares by identity. */
    private static final Map<Raid, RaidWaveTracker> TRACKERS = new WeakHashMap<>();

    private RaidWaves() {
    }

    static void onServerTick(ServerTickEvent.Post event) {
        MinecraftServer server = event.getServer();
        if (server.getTickCount() % INTERVAL != 0) {
            return;
        }
        for (ServerLevel level : server.getAllLevels()) {
            level.getRaids().raidMap.values().forEach(raid -> observe(level, raid));
        }
    }

    /**
     * Looks at {@code raid} now: if a wave was defeated since the last look, the raid's heroes (who killed a raider) and
     * the players within its radius defeated it. An inactive raid, whose center is not loaded, is left alone.
     */
    public static void observe(ServerLevel level, Raid raid) {
        if (!raid.isActive()) {
            return;
        }
        int wave = TRACKERS.computeIfAbsent(raid, key -> new RaidWaveTracker())
                .observe(raid.getGroupsSpawned(), raid.getTotalRaidersAlive(), status(raid));
        if (wave == 0) {
            return;
        }
        for (ServerPlayer player : level.getServer().getPlayerList().getPlayers()) {
            boolean near = player.level() == level && !player.isSpectator()
                    && raid.getCenter().distSqr(player.blockPosition()) < Raid.VALID_RAID_RADIUS_SQR;
            if (near || raid.heroesOfTheVillage.contains(player.getUUID())) {
                ProgressionTriggers.RAID_WAVE_DEFEATED.get().trigger(player, wave);
            }
        }
    }

    private static RaidWaveTracker.Status status(Raid raid) {
        if (raid.isVictory()) {
            return RaidWaveTracker.Status.WON;
        }
        return raid.isLoss() || raid.isStopped() ? RaidWaveTracker.Status.OVER : RaidWaveTracker.Status.ONGOING;
    }
}
