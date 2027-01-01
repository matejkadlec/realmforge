package io.github.matejkadlec.realmforge.progression;

import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.raid.Raid;
import net.minecraft.world.entity.raid.Raider;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Tells players' advancements which waves of a raid they helped defeat (RLM-717, architecture 16), for
 * {@link RaidWaveDefeatedTrigger}: no event says so. It looks at every active raid once a second.
 */
public final class RaidWaves {
    /** How often the raids are looked at, in ticks: a wave is followed by 15 seconds of peace, or by the victory. */
    private static final int INTERVAL = 20;

    /** What was seen of each raid, until the game drops the raid; {@code Raid} compares by identity. */
    private static final Map<Raid, Watch> WATCHES = new HashMap<>();

    private RaidWaves() {
    }

    static void onServerTick(ServerTickEvent.Post event) {
        MinecraftServer server = event.getServer();
        if (server.getTickCount() % INTERVAL != 0) {
            return;
        }
        Set<Raid> raids = new HashSet<>();
        for (ServerLevel level : server.getAllLevels()) {
            for (Raid raid : level.getRaids().raidMap.values()) {
                raids.add(raid);
                observe(level, raid);
            }
        }
        WATCHES.keySet().retainAll(raids);
    }

    static void onServerStopped(ServerStoppedEvent event) {
        WATCHES.clear();
    }

    /**
     * Looks at {@code raid} now: if a wave was defeated since the last look, the raid's heroes (who killed a raider) and
     * the players within its radius defeated it. An inactive raid, whose center is not loaded, is left alone.
     */
    public static void observe(ServerLevel level, Raid raid) {
        if (!raid.isActive()) {
            return;
        }
        int wave = WATCHES.computeIfAbsent(raid, key -> new Watch()).look(level, raid);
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

    /** One raid's tracker, and its raiders as the last look saw them. */
    private static final class Watch {
        private final RaidWaveTracker tracker = new RaidWaveTracker();
        private final Set<UUID> unloaded = new HashSet<>();
        private Set<Raider> raiders = Set.of();
        private int spawned;

        int look(ServerLevel level, Raid raid) {
            if (raid.getGroupsSpawned() > spawned) {
                spawned = raid.getGroupsSpawned();
                unloaded.clear();
                raiders = Set.of();
            }
            Set<Raider> known = raid.getAllRaiders();
            known.addAll(raiders);
            known.stream().filter(raider -> isUnloaded(level, raider)).forEach(raider -> unloaded.add(raider.getUUID()));
            // The raid itself drops removed raiders only once a second.
            raiders = raid.getAllRaiders();
            raiders.removeIf(raider -> raider.isRemoved() || isUnloaded(level, raider));
            raiders.forEach(raider -> unloaded.remove(raider.getUUID()));
            return tracker.observe(spawned, raiders.size(), !unloaded.isEmpty(), status(raid));
        }

        /** Whether the level no longer holds {@code raider} although nothing killed or discarded them. */
        private static boolean isUnloaded(ServerLevel level, Raider raider) {
            Entity.RemovalReason reason = raider.getRemovalReason();
            return reason == null ? level.getEntity(raider.getUUID()) == null : !reason.shouldDestroy();
        }
    }

    private static RaidWaveTracker.Status status(Raid raid) {
        if (raid.isVictory()) {
            return RaidWaveTracker.Status.WON;
        }
        return raid.isLoss() || raid.isStopped() ? RaidWaveTracker.Status.OVER : RaidWaveTracker.Status.ONGOING;
    }
}
