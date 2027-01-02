package io.github.matejkadlec.realmforge.world;

import java.util.List;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.LocalMobCapCalculator;
import net.minecraft.world.level.NaturalSpawner;
import net.neoforged.neoforge.event.entity.living.MobSpawnEvent;

/**
 * How many monsters may stand around a player in a dimension before no more spawn by themselves (RLM-937), where its
 * rules set a {@code monster_cap}: vanilla's own two counts ({@code NaturalSpawner.SpawnState}) with the dimension's
 * number in place of the 70 of {@link MobCategory#MONSTER}. One is the whole level's, for the chunks around all its
 * players; the other is each player's own, so that one of two players far apart never has both players' monsters. Only
 * natural spawns of monsters are held back: spawners, eggs, commands and dungeon runs spawn as before.
 */
public final class MonsterCap {
    /** Vanilla's cap, which a dimension may lower and not raise: vanilla stops trying at it. */
    public static final int VANILLA = MobCategory.MONSTER.getMaxInstancesPerChunk();
    /** The chunks around one player that mobs spawn in, 17 by 17: what vanilla's cap is counted for. */
    private static final int CHUNKS_PER_PLAYER = 17 * 17;

    private MonsterCap() {
    }

    /** How many monsters a level holds at most while mobs may spawn in {@code spawnableChunks} of its chunks. */
    public static int limit(int cap, int spawnableChunks) {
        return cap * spawnableChunks / CHUNKS_PER_PLAYER;
    }

    /** The monsters that vanilla counts around one player in this tick, those that spawned in it included. */
    public static int around(NaturalSpawner.SpawnState state, ServerPlayer player) {
        LocalMobCapCalculator.MobCounts counts = state.localMobCapCalculator.playerMobCounts.get(player);
        return counts == null ? 0 : counts.counts.getOrDefault(MobCategory.MONSTER, 0);
    }

    /**
     * Whether a monster may still spawn in {@code chunk}: the level is below its limit, and some player near the chunk
     * has fewer than {@code cap} around them, as vanilla asks with its 70. Without a player near, vanilla decides.
     */
    private static boolean hasRoom(NaturalSpawner.SpawnState state, int cap, ChunkPos chunk) {
        if (state.getMobCategoryCounts().getInt(MobCategory.MONSTER) >= limit(cap, state.getSpawnableChunkCount())) {
            return false;
        }
        List<ServerPlayer> near = state.localMobCapCalculator.getPlayersNear(chunk);
        return near.isEmpty() || near.stream().anyMatch(player -> around(state, player) < cap);
    }

    /** Fails a natural spawn of a monster where the dimension's cap leaves no room for it. */
    static void onSpawnPlacementCheck(MobSpawnEvent.SpawnPlacementCheck event) {
        if (event.getSpawnType() != EntitySpawnReason.NATURAL
                || event.getEntityType().getCategory() != MobCategory.MONSTER) {
            return;
        }
        ServerLevel level = event.getLevel().getLevel();
        DimensionRules.of(level.registryAccess(), level.dimension()).flatMap(DimensionRules::monsterCap)
                .ifPresent(cap -> {
                    // This tick's count, which vanilla raises with every mob it spawns; null before the first tick.
                    NaturalSpawner.SpawnState state = level.getChunkSource().getLastSpawnState();
                    if (state != null && !hasRoom(state, cap, ChunkPos.containing(event.getPos()))) {
                        event.setResult(MobSpawnEvent.SpawnPlacementCheck.Result.FAIL);
                    }
                });
    }
}
