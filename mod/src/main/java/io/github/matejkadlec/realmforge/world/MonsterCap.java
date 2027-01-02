package io.github.matejkadlec.realmforge.world;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.level.NaturalSpawner;
import net.neoforged.neoforge.event.entity.living.MobSpawnEvent;

/**
 * How many monsters may stand around a player in a dimension before no more spawn by themselves (RLM-937), where its
 * rules set a {@code monster_cap}: vanilla's own count and formula ({@code NaturalSpawner.SpawnState}) with the
 * dimension's number in place of the 70 of {@link MobCategory#MONSTER}. Only natural spawns of monsters are held back:
 * spawners, eggs, commands and dungeon runs spawn as before.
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

    /** Fails a natural spawn of a monster in a level that holds as many as its dimension's cap allows. */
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
                    if (state != null && state.getMobCategoryCounts().getInt(MobCategory.MONSTER)
                            >= limit(cap, state.getSpawnableChunkCount())) {
                        event.setResult(MobSpawnEvent.SpawnPlacementCheck.Result.FAIL);
                    }
                });
    }
}
